"""Preview plans, batch collision checks, and per-document transactions."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import shutil
import tempfile

import pdfplumber
from pypdf import PdfReader, PdfWriter

from .files import digest, linked, occupied, path_key, rename_exclusive
from .stamps import ReviewRequired, corrected_name, filename_id, stamp_for_page


@dataclass
class Plan:
    source: Path
    operation: str
    status: str = "READY"
    page_count: int = 0
    stamps: list[str] = field(default_factory=list)
    destination: Path | None = None
    sha256: str = ""
    reason: str = ""
    issues: list[dict] = field(default_factory=list)

    def review(self, reason: str, page: int | None = None):
        self.status = "REVIEW"
        self.issues.append({"page": page, "reason": reason})
        self.reason = "; ".join((f"Page {i['page']}: " if i['page'] else "") + i["reason"]
                                for i in self.issues)


def inspect_pdf(source: Path, operation: str) -> Plan:
    plan = Plan(source.absolute(), operation)
    try:
        if linked(source) or not source.is_file():
            raise ReviewRequired("PDF must be a regular file, not a symlink or junction.")
        before = digest(source)
        with source.open("rb") as stream:
            reader = PdfReader(stream, strict=True)
            if reader.is_encrypted:
                raise ReviewRequired("Encrypted PDF needs review; no password guessing.")
            plan.page_count = len(reader.pages)
            if operation == "rename" and plan.page_count != 1:
                raise ReviewRequired(f"Expected exactly one page; found {plan.page_count}. Use efta split.")
            if operation == "split" and plan.page_count == 1:
                plan.status, plan.reason = "SKIP", "Already single-page; use efta rename."
                return plan
            if plan.page_count == 0:
                raise ReviewRequired("PDF contains no pages.")
            match = filename_id(source.stem)
            with pdfplumber.open(source) as doc:
                if len(doc.pages) != plan.page_count:
                    raise ReviewRequired("PDF readers disagree about the page count.")
                for index, page in enumerate(doc.pages):
                    try:
                        plan.stamps.append(stamp_for_page(page, reader.pages[index]))
                    except Exception as error:
                        plan.stamps.append("")
                        plan.review(f"{type(error).__name__}: {error}", index + 1)
                    finally:
                        page.close()
            if plan.status == "REVIEW":
                return plan
            if operation == "rename":
                plan.destination = source.with_name(corrected_name(source, plan.stamps[0])).absolute()
                if plan.destination.name == plan.source.name:
                    plan.status, plan.reason = "CORRECT", "Filename matches the page stamp."
                elif path_key(plan.destination) == path_key(plan.source):
                    plan.review("Case-only filename correction needs manual review.")
            else:
                if int(match[1]) != int(plan.stamps[0][4:]):
                    plan.review("Source filename identifier disagrees with page 1.", 1)
                seen = set()
                for index, stamp in enumerate(plan.stamps):
                    if stamp in seen:
                        plan.review(f"Duplicate stamp {stamp}.", index + 1)
                    if index and int(stamp[4:]) != int(plan.stamps[index - 1][4:]) + 1:
                        plan.review("Numbering is not consecutive and increasing.", index + 1)
                    seen.add(stamp)
                plan.destination = source.with_suffix("").absolute()
        if digest(source) != before:
            raise ReviewRequired("Source changed during inspection; rerun after it stops changing.")
        plan.sha256 = before
    except Exception as error:
        plan.review(f"{type(error).__name__}: {error}")
    return plan


def check_collisions(plans: list[Plan]):
    targets: dict[str, list[Plan]] = {}
    for plan in plans:
        if plan.status != "READY" or plan.destination is None:
            continue
        if occupied(plan.destination):
            plan.review(f"Destination already exists: {plan.destination}")
        targets.setdefault(path_key(plan.destination), []).append(plan)
    for group in targets.values():
        if len(group) > 1:
            for plan in group:
                plan.review("Multiple inputs propose the same destination.")


def source_unchanged(plan: Plan):
    if linked(plan.source) or digest(plan.source) != plan.sha256:
        raise ReviewRequired("Source changed since inspection; nothing applied for this PDF.")


def apply_rename(plan: Plan, journal):
    source_unchanged(plan)
    if occupied(plan.destination):
        raise ReviewRequired("Destination appeared since inspection.")
    record = {"source": str(plan.source), "destination": str(plan.destination),
              "sha256": plan.sha256}
    # PREPARE is durable before the rename, so undo can recover a run interrupted
    # between the filesystem operation and its completion record.
    journal.write("rename_prepare", **record)
    try:
        rename_exclusive(plan.source, plan.destination)
    except BaseException:
        # A signal can arrive immediately after the OS commits the rename.
        if (not os.path.lexists(plan.source) and plan.destination.is_file()
                and digest(plan.destination) == plan.sha256):
            plan.status, plan.reason = "RENAMED", "Rename committed before interruption; PREPARE enables undo."
        raise
    plan.status, plan.reason = "RENAMED", "PDF bytes preserved."
    journal.write("rename_done", **record)


def apply_split(plan: Plan, journal):
    source_unchanged(plan)
    if occupied(plan.destination):
        raise ReviewRequired("Destination appeared since inspection.")
    stage = Path(tempfile.mkdtemp(prefix=".efta-stage-", dir=plan.source.parent))
    try:
        outputs = []
        with plan.source.open("rb") as stream:
            reader = PdfReader(stream, strict=True)
            for index, stamp in enumerate(plan.stamps):
                target = stage / (stamp + ".pdf")
                writer = PdfWriter()
                writer.add_page(reader.pages[index])
                with target.open("xb") as output:
                    writer.write(output)
                    output.flush()
                    os.fsync(output.fileno())
                # Reopen and re-identify each output, including its geometry.
                with target.open("rb") as check_stream:
                    check = PdfReader(check_stream, strict=True)
                    if len(check.pages) != 1:
                        raise ReviewRequired(f"Output verification failed at page {index + 1}.")
                    original, copy = reader.pages[index], check.pages[0]
                    if (copy.mediabox != original.mediabox or copy.cropbox != original.cropbox
                            or copy.rotation != original.rotation
                            or copy.get_contents().get_data() != original.get_contents().get_data()):
                        raise ReviewRequired(f"Page geometry/content changed at page {index + 1}.")
                    with pdfplumber.open(target) as doc:
                        if stamp_for_page(doc.pages[0], copy) != stamp:
                            raise ReviewRequired(f"Output stamp disagrees at page {index + 1}.")
                outputs.append({"filename": target.name, "sha256": digest(target)})
        source_unchanged(plan)
        record = {"source": str(plan.source), "destination": str(plan.destination),
                  "sha256": plan.sha256, "outputs": outputs}
        journal.write("split_prepare", **record)
        # The whole verified folder becomes visible in one same-volume rename.
        try:
            rename_exclusive(stage, plan.destination)
        except BaseException:
            if (not stage.exists() and plan.destination.is_dir()
                    and all(digest(plan.destination / item["filename"]) == item["sha256"]
                            for item in outputs)):
                plan.status, plan.reason = "SPLIT", "Complete folder committed before interruption; consult PREPARE."
            raise
        plan.status, plan.reason = "SPLIT", f"Created {plan.page_count} pages; source preserved."
        journal.write("split_done", **record)
    finally:
        # Only our uniquely-created private staging folder is ever removed.
        if stage.exists():
            if (linked(stage) or stage.parent.resolve() != plan.source.parent.resolve()
                    or not stage.name.startswith(".efta-stage-")):
                raise OSError(f"Refusing to remove an unexpected staging path: {stage}")
            shutil.rmtree(stage)


def undo_plans(journal_path: Path) -> list[Plan]:
    records = []
    with journal_path.open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            if record.get("event") == "rename_prepare":
                records.append(record)
    if not records:
        raise ValueError("Journal contains no rename operations to undo.")
    plans = []
    for record in reversed(records):
        source, target = Path(record["destination"]), Path(record["source"])
        if not source.is_absolute() or not target.is_absolute() or source.parent != target.parent:
            raise ValueError("Journal contains invalid rename paths.")
        plan = Plan(source, "undo", destination=target, sha256=record["sha256"])
        plans.append(plan)
        if not occupied(source) and target.is_file() and not linked(target) and digest(target) == plan.sha256:
            plan.status, plan.reason = "CORRECT", "Original name already present; no undo needed."
        elif occupied(target):
            plan.review("Original filename is occupied; refusing to overwrite it.")
        elif not source.is_file() or linked(source):
            plan.review("Renamed file is missing or is not a regular file.")
        elif digest(source) != plan.sha256:
            plan.review("Renamed file contents changed; refusing automatic undo.")
    check_collisions(plans)
    return plans

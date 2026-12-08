"""Exclusive report files and durable, append-only operation journals."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from uuid import uuid4

from .files import linked, occupied


def default_report(root: Path) -> Path:
    folder = root / ".efta-runs"
    if linked(folder):
        raise ValueError("Run-report directory cannot be a symlink or junction.")
    folder.mkdir(exist_ok=True)
    run = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]
    return folder / (run + ".csv")


class RunLog:
    def __init__(self, report: Path):
        self.path = report.absolute()
        if self.path.suffix.lower() != ".csv":
            raise ValueError("Report filename must end in .csv.")
        self.journal_path = self.path.with_suffix(".journal.jsonl")
        if occupied(self.path) or occupied(self.journal_path):
            raise FileExistsError("Report or journal already exists; choose a new --report filename.")
        # Fail before any PDF mutation if either log cannot be created.
        self.csv_stream = self.path.open("x", encoding="utf-8-sig", newline="")
        try:
            self.journal_stream = self.journal_path.open("x", encoding="utf-8")
        except BaseException:
            self.csv_stream.close()
            self.path.unlink()
            raise

    def write(self, event: str, **fields):
        self.journal_stream.write(json.dumps({"schema_version": 1, "event": event,
            "time": datetime.now(timezone.utc).isoformat(), **fields}, ensure_ascii=False) + "\n")
        self.journal_stream.flush()
        os.fsync(self.journal_stream.fileno())

    def report(self, plans):
        fields = ["operation", "status", "source", "destination", "page", "page_count", "stamp", "reason"]
        writer = csv.DictWriter(self.csv_stream, fieldnames=fields)
        writer.writeheader()
        for plan in plans:
            for index in range(max(1, len(plan.stamps))):
                stamp = plan.stamps[index] if plan.stamps else ""
                destination = plan.destination or ""
                if destination and plan.operation == "split" and stamp:
                    destination = destination / (stamp + ".pdf")
                writer.writerow(dict(operation=plan.operation, status=plan.status,
                    source=str(plan.source), destination=str(destination),
                    page=plan.page_number or (index + 1 if plan.stamps else ""), page_count=plan.page_count,
                    stamp=stamp, reason=plan.reason))
        self.csv_stream.flush()
        os.fsync(self.csv_stream.fileno())

    def close(self):
        self.csv_stream.close()
        self.journal_stream.close()

"""Offline image naming and source-note export for Millea Bros lot folders."""

from contextlib import ExitStack
import json
from pathlib import Path
import re

from .download import atomic_write, digest, load_manifest, output_lock, save_manifest


LOT_FOLDER = re.compile(r"^milleabros(?:-(select|estate))?(?:-lot-([0-9]+[a-z]?))?(?:-|$)", re.I)
LOT_NOTE = re.compile(r"^Lot\s+([0-9]+[a-z]?)\s*:", re.I)
IMAGE_EXTENSIONS = {".avif", ".bmp", ".gif", ".heic", ".heif", ".jpeg", ".jpg",
                    ".png", ".svg", ".tif", ".tiff", ".webp"}


def lot_prefix(folder: Path, notes: list[str]) -> str:
    match = LOT_FOLDER.match(folder.name)
    if not match:
        raise ValueError("expected a Millea Bros lot folder name")
    auction, lot = match.groups()
    if not auction:
        auction = next((parent.name.lower().removesuffix("-lots") for parent in folder.parents
                        if parent.name.lower() in {"select-lots", "estate-lots"}), None)
    if not lot:
        lot = next((match[1] for note in notes if (match := LOT_NOTE.match(note.strip()))), None)
    if not auction or not lot:
        raise ValueError("could not identify the auction or lot number")
    return f"milleabros-{auction.lower()}-lot-{lot.lower()}"


def rename_images(path: Path, lot: dict, prefix: str) -> int:
    folder = path.parent
    records = lot.get("images", [])
    if not isinstance(records, list) or any(
        not isinstance(image, dict) or not isinstance(image.get("file"), str)
        or not image["file"] or Path(image["file"]).name != image["file"] or "\\" in image["file"]
        for image in records
    ):
        raise ValueError("expected local image filenames in lot.json")
    files = {p.name: p for p in sorted(folder.iterdir())
             if p.suffix.lower() in IMAGE_EXTENSIONS and not p.is_symlink() and p.is_file()}
    numbered = re.compile(rf"{re.escape(prefix)}_([0-9]{{3,}})\.[^.]+", re.I)
    existing = {name: int(match[1]) for name in files if (match := numbered.fullmatch(name))}
    recorded = {image["file"]: image for image in records}

    # If a rename was interrupted before saving lot.json, recover its reference by checksum.
    renamed = {}
    missing = {name: image for name, image in recorded.items() if name not in files and image.get("sha256")}
    if missing:
        recovered = {}
        for name in existing.keys() - recorded.keys():
            key = (digest(files[name].read_bytes()), files[name].suffix.lower())
            recovered.setdefault(key, []).append(name)
        for name, image in missing.items():
            candidates = recovered.get((image["sha256"], Path(name).suffix.lower()), ())
            if len(candidates) == 1:
                renamed[name] = candidates[0]

    # Unique gallery files come first, followed by any unrecorded images in filename order.
    order = dict.fromkeys([*recorded, *files])
    moves = {}
    number = max(existing.values(), default=0)
    for name in order:
        if name in files and name not in existing:
            number += 1
            target = folder / f"{prefix}_{number:03d}{files[name].suffix}"
            if target.exists() or target.is_symlink():
                raise FileExistsError(f"destination already exists: {target.name}")
            moves[name] = target
    for name, target in moves.items():
        files[name].rename(target)
        renamed[name] = target.name

    changed = False
    for image in records:
        if image["file"] in renamed:
            image["file"] = renamed[image["file"]]
            changed = True
    if changed:
        atomic_write(path, (json.dumps(lot, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    return len(moves)


def update_manifest(root: Path, item: dict, folder: Path, records: list[dict]) -> bool:
    relative = folder.relative_to(root)
    if Path(item.get("folder") or ".") != relative:
        return False
    # Key and checksum identify the same photo even if lot.json was already saved on a prior run.
    files = {(image.get("key"), image.get("sha256")): image["file"] for image in records
             if image.get("key") and image.get("sha256")}
    changed = False
    for image in item.get("images", []):
        name = files.get((image.get("key"), image.get("sha256")))
        if name and (folder / name).is_file():
            relative_file = (relative / name).as_posix()
            if image["file"] != relative_file:
                image["file"] = relative_file
                changed = True
    return changed


def rename_lot_images(base: Path, emit=print) -> tuple[int, int, int, Path]:
    base = base.resolve()
    if not base.is_dir():
        raise ValueError(f"Base folder does not exist: {base}")
    root = next((folder for folder in (base, *base.parents) if (folder / "manifest.json").is_file()), base)
    report_path = base / "lot-notes.txt"
    blocks = []
    renamed = skipped = 0
    with ExitStack() as locks:
        locks.enter_context(output_lock(root))
        manifests = {root: load_manifest(root)}
        changed_manifests = {}
        try:
            for folder, dirs, files in base.walk():
                dirs[:] = sorted(name for name in dirs if not (folder / name).is_junction())
                if folder != root and "manifest.json" in files:
                    locks.enter_context(output_lock(folder))
                    manifests[folder] = load_manifest(folder)
                path = folder / "lot.json"
                if "lot.json" not in files or path.is_symlink():
                    continue
                try:
                    lot = json.loads(path.read_text(encoding="utf-8-sig"))
                    source = lot.get("source") if isinstance(lot, dict) else None
                    if not isinstance(source, dict) or not isinstance(source.get("url"), str) or not source["url"].strip():
                        raise ValueError("expected source.url in lot.json")
                    notes = source.get("notes", [])
                    if isinstance(notes, str):
                        notes = [notes] if notes else []
                    if not isinstance(notes, list) or any(not isinstance(note, str) for note in notes):
                        raise ValueError("expected text in source.notes")
                    blocks.append("\n".join([*notes, source["url"]]))
                    renamed += rename_images(path, lot, lot_prefix(folder, notes))
                    batch = next(parent for parent in (folder, *folder.parents) if parent in manifests)
                    manifest = manifests[batch]
                    item = manifest["items"].get(source["url"])
                    if item and update_manifest(batch, item, folder, lot.get("images", [])):
                        changed_manifests[batch] = manifest
                except (OSError, ValueError) as exc:
                    skipped += 1
                    emit(f"SKIP {path.relative_to(base)}: {exc}")
        finally:
            for batch, manifest in changed_manifests.items():
                save_manifest(batch, manifest)
        report = "\n\n".join(blocks) + ("\n" if blocks else "")
        atomic_write(report_path, report.encode("utf-8"))
    return len(blocks), renamed, skipped, report_path

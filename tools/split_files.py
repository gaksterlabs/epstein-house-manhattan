#!/usr/bin/env python3
"""Split a flat directory into batches without renaming or overwriting files.

Preview (no changes):
    python tools/split_files.py
Move the files:
    python tools/split_files.py --apply
Another folder or batch size:
    python tools/split_files.py "D:/archive/images" --files-per-dir 1000 --apply

Only files directly inside the source are moved. Existing batch folders are
filled first, so an interrupted run can be resumed with the same command.
Use the same batch size when resuming. Moving files changes their paths, so
existing indexes or scripts using the old flat paths may need updating.
"""

import argparse
import os
from pathlib import Path
import re
import sys


DEFAULT_SOURCE = r"L:\EPSTEIN\ds9_archive\DataSet 9\VOL00009\images"
BATCH_NAME = re.compile(r"batch_([0-9]{4,})\Z")


def make_plan(source: Path, limit: int):
    """Return sorted source names and (destination, offset, count) allocations."""
    if limit < 1:
        raise ValueError("Files per directory must be at least 1.")
    names = []
    batches = []
    with os.scandir(source) as entries:
        for entry in entries:
            match = BATCH_NAME.fullmatch(entry.name)
            if match:
                if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                    raise ValueError(f"Batch path is not a regular directory: {entry.path}")
                if Path(entry.path).is_junction():
                    raise ValueError(f"Batch directory cannot be a junction: {entry.path}")
                with os.scandir(entry.path) as children:
                    count = 0
                    for child in children:
                        if not child.is_file(follow_symlinks=False):
                            raise ValueError(f"Unexpected entry in batch: {child.path}")
                        count += 1
                if count > limit:
                    raise ValueError(
                        f"{entry.name} already contains {count:,} files, above the "
                        f"{limit:,} limit. Resume with the original batch size."
                    )
                batches.append((int(match[1]), entry.name, count))
            elif entry.is_file(follow_symlinks=False):
                names.append(entry.name)
    names.sort()
    batches.sort()
    allocations = []
    offset = 0
    for _, name, count in batches:
        take = min(limit - count, len(names) - offset)
        if take:
            allocations.append((source / name, offset, take))
            offset += take
    number = max((batch[0] for batch in batches), default=0)
    while offset < len(names):
        number += 1
        take = min(limit, len(names) - offset)
        allocations.append((source / f"batch_{number:04d}", offset, take))
        offset += take
    # Check every planned destination before moving anything.
    for destination, offset, count in allocations:
        if not destination.exists():
            continue
        for name in names[offset:offset + count]:
            if os.path.lexists(destination / name):
                raise FileExistsError(f"Refusing to overwrite: {destination / name}")
    return names, allocations


def split_files(source: Path, limit: int, apply: bool = False):
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError(f"Source is not a directory: {source}")
    print(f"Scanning {source} ...", flush=True)
    names, allocations = make_plan(source, limit)
    print(f"{len(names):,} loose files; {len(allocations):,} destination folders; "
          f"maximum {limit:,} files per folder.")
    shown = allocations if len(allocations) <= 10 else allocations[:5] + allocations[-5:]
    for destination, offset, count in shown:
        print(f"  {destination.name}: +{count:,} files "
              f"({names[offset]} ... {names[offset + count - 1]})")
    if len(shown) < len(allocations):
        print(f"  ({len(allocations) - len(shown):,} middle folders omitted)")
    if not apply:
        print("Preview only. Add --apply to move files.")
        return
    moved = 0
    try:
        for destination, offset, count in allocations:
            destination.mkdir(exist_ok=True)
            for name in names[offset:offset + count]:
                target = destination / name
                if os.path.lexists(target):
                    raise FileExistsError(f"Refusing to overwrite: {target}")
                # On Windows, rename also refuses to replace an existing file.
                # Both paths are on the same volume: file contents are not copied.
                os.rename(source / name, target)
                moved += 1
            print(f"Moved {moved:,}/{len(names):,} files ({destination.name})", flush=True)
    except (OSError, KeyboardInterrupt):
        print(f"Stopped after {moved:,} moves. Correct the problem and rerun "
              "the same command to resume.", file=sys.stderr)
        raise
    print(f"Done. Moved {moved:,} files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", nargs="?", type=Path, default=Path(DEFAULT_SOURCE))
    parser.add_argument("--files-per-dir", type=int, default=2000)
    parser.add_argument("--apply", action="store_true", help="Move files (default: preview only)")
    args = parser.parse_args()
    try:
        split_files(args.source, args.files_per_dir, args.apply)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Rerun the same command to resume.\n")


if __name__ == "__main__":
    main()

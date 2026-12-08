"""Filesystem operations that never replace an existing destination."""
from __future__ import annotations

import ctypes
import hashlib
import os
from pathlib import Path
import sys
import time


def retry_sharing_lock(action):
    """Briefly tolerate Windows scanners holding a just-written file open."""
    delays = (.05, .1, .2, .4, .8, 1.6)
    for attempt in range(len(delays) + 1):
        try:
            return action()
        except OSError as error:
            if getattr(error, "winerror", None) not in (32, 33) or attempt == len(delays):
                raise
            time.sleep(delays[attempt])


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def linked(path: Path) -> bool:
    return path.is_symlink() or path.is_junction()


def path_key(path: Path) -> str:
    # Deliberately use Windows case-insensitive rules on all supported hosts.
    return str(path.absolute()).casefold()


def occupied(path: Path) -> bool:
    """Include dangling links and differently-cased existing names."""
    if os.path.lexists(path):
        return True
    return path.parent.exists() and any(p.name.casefold() == path.name.casefold()
                                      for p in path.parent.iterdir())


def rename_exclusive(source: Path, target: Path):
    if occupied(target):
        raise FileExistsError(f"Destination already exists: {target}")
    if os.name == "nt":
        # Windows MoveFile semantics fail if a file OR directory already exists.
        retry_sharing_lock(lambda: os.rename(source, target))
    elif sys.platform.startswith("linux"):
        # Ordinary POSIX rename can replace even an empty output directory.
        libc = ctypes.CDLL(None, use_errno=True)
        renameat2 = getattr(libc, "renameat2", None)
        if renameat2 is None:
            raise OSError("This host lacks atomic rename-without-replacement support.")
        renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                             ctypes.c_char_p, ctypes.c_uint]
        renameat2.restype = ctypes.c_int
        if renameat2(-100, os.fsencode(source), -100, os.fsencode(target), 1):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error), str(target))
    else:
        raise OSError("Apply is supported on Windows and Linux; preview is available here.")


def pdf_files(root: Path, recursive: bool):
    """Snapshot inputs; never descend into links, run logs or staging folders."""
    root = root.absolute()
    if linked(root) or not root.is_dir():
        raise ValueError("Source must be a regular directory, not a symlink or junction.")
    paths = []

    def scan(directory):
        for entry in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
            if linked(entry):
                if entry.suffix.lower() == ".pdf":
                    paths.append(entry)
                continue
            if entry.is_file() and entry.suffix.lower() == ".pdf":
                paths.append(entry)
            elif (recursive and entry.is_dir() and entry.name != ".efta-runs"
                  and not entry.name.startswith(".efta-stage-")):
                scan(entry)

    scan(root)
    return paths

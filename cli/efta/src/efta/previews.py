"""Optional terminal image previews, independent of extraction transactions."""
from __future__ import annotations

import shutil
import subprocess


class ImagePreview:
    def __init__(self, mode, console):
        self.console = console
        # Check the actual stream: --color always must not enable images in logs.
        enabled = mode == "always" or (mode == "auto" and console.file.isatty())
        self.executable = shutil.which("mcat") if enabled else None
        if enabled and not self.executable:
            console.print("Image previews unavailable: mcat was not found on PATH. Extraction will continue.",
                          style="yellow", markup=False)

    def show(self, path, progress):
        if not self.executable:
            return
        # Release Rich's live display and stdout redirection before the child
        # writes graphics directly to the terminal. Resume below the image.
        progress.stop()
        try:
            self.console.print(f"Extracted: {path}", style="green", markup=False, soft_wrap=True)
            self.console.file.flush()
            # Inherit terminal handles, use an argument list for paths with spaces,
            # and disable paging so a batch never waits for the viewer to close.
            subprocess.run([self.executable, "-P", str(path)], check=True)
        except (OSError, subprocess.CalledProcessError) as error:
            self.executable = None
            self.console.print(f"Image previews disabled: {error}. Extraction will continue.",
                               style="yellow", markup=False)
        finally:
            progress.start()

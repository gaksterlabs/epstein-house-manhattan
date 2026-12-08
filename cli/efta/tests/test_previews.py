"""Terminal previews follow committed exports and cannot fail extraction."""
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import Mock, patch

from rich.console import Console

from efta.previews import ImagePreview
import test_efta


class PreviewTests(unittest.TestCase):
    setUp = test_efta.EftaTests.setUp
    pdf = test_efta.EftaTests.pdf
    cli = test_efta.EftaTests.cli

    def test_auto_uses_real_terminal_even_when_colour_is_disabled(self):
        stream = io.StringIO()
        stream.isatty = lambda: True
        console = Console(file=stream, no_color=True)
        with patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                patch("efta.previews.subprocess.run") as run:
            progress = Mock()
            progress.stop.side_effect = lambda: run.assert_not_called()
            progress.start.side_effect = lambda: run.assert_called_once()
            ImagePreview("auto", console).show(Path("images with spaces/page.png"), progress)
        run.assert_called_once_with(["mcat.exe", "-P", str(Path("images with spaces/page.png"))], check=True)
        progress.stop.assert_called_once()
        progress.start.assert_called_once()

    def test_progress_pause_supports_windows_cp1252_output(self):
        self.pdf()
        stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        self.addCleanup(stream.close)
        console = Console(file=stream, force_terminal=False, no_color=True)
        with patch("efta.cli.Console", return_value=console), \
                patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                patch("efta.previews.subprocess.run") as run:
            code, _ = self.cli("process", self.root, "--extract-images", "--apply",
                               "--image-preview", "always", "--no-color")
        self.assertEqual(code, 0)
        run.assert_called_once()

    def test_never_and_redirected_auto_skip_lookup_even_with_forced_colour(self):
        console = Console(file=io.StringIO(), force_terminal=True)
        with patch("efta.previews.shutil.which") as which, \
                patch("efta.previews.subprocess.run") as run:
            for mode in ("auto", "never"):
                ImagePreview(mode, console).show(Path("page.png"), Mock())
        which.assert_not_called()
        run.assert_not_called()

    def test_each_image_is_published_and_journalled_before_display_and_split(self):
        self.root = self.root / "PDFs with spaces"
        self.root.mkdir()
        source = self.pdf(stamps=("EFTA00000001", "EFTA00000002"))
        report = self.root / "previews.csv"
        displayed = []

        def display(arguments, **kwargs):
            image = Path(arguments[-1])
            self.assertTrue(image.is_file())
            self.assertFalse(source.with_suffix("").exists())
            records = [json.loads(line) for line in report.with_suffix(".journal.jsonl").read_text().splitlines()]
            self.assertEqual(records[-1]["event"], "extract_done")
            self.assertEqual(records[-1]["destination"], str(image))
            displayed.append(image.name)
            # Each preview runs before the next page is exported.
            self.assertEqual(len(list(self.root.glob("*.png"))), len(displayed))

        with patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                patch("efta.previews.subprocess.run", side_effect=display):
            code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                    "--image-preview", "always", "--report", report, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(displayed, ["EFTA00000001.png", "EFTA00000002.png"])
        self.assertTrue(source.with_suffix("").is_dir())

    def test_preview_failures_warn_once_and_keep_all_exports_and_pdf_operations(self):
        for error in (FileNotFoundError("viewer disappeared"), subprocess.CalledProcessError(1, "mcat")):
            with self.subTest(error=error):
                self.root = self.root / type(error).__name__
                self.root.mkdir()
                source = self.pdf(stamps=("EFTA00000001", "EFTA00000002"))
                with patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                        patch("efta.previews.subprocess.run", side_effect=error) as run:
                    code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                            "--image-preview", "always", "--no-color")
                self.assertEqual(code, 0, output)
                run.assert_called_once()
                self.assertEqual(output.count("Image previews disabled:"), 1)
                self.assertEqual(len(list(self.root.glob("*.png"))), 2)
                self.assertTrue(source.with_suffix("").is_dir())

    def test_missing_mcat_warns_and_continues(self):
        self.pdf()
        with patch("efta.previews.shutil.which", return_value=None), \
                patch("efta.previews.subprocess.run") as run:
            code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                    "--image-preview", "always", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertIn("mcat was not found on PATH", output)
        self.assertTrue((self.root / "EFTA00258282.png").exists())
        self.assertTrue((self.root / "EFTA00258282.pdf").exists())
        run.assert_not_called()

    def test_preview_only_and_no_extraction_never_start_viewer(self):
        self.pdf()
        with patch("efta.previews.shutil.which") as which, \
                patch("efta.previews.subprocess.run") as run:
            for flags in (("--extract-images",), ("--apply",)):
                code, output = self.cli("process", self.root, *flags, "--image-preview", "always", "--no-color")
                self.assertEqual(code, 0, output)
        which.assert_not_called()
        run.assert_not_called()

    def test_opt_out_never_starts_viewer_during_extraction(self):
        self.pdf()
        with patch("efta.previews.shutil.which") as which, \
                patch("efta.previews.subprocess.run") as run:
            code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                    "--no-image-preview", "--no-color")
        self.assertEqual(code, 0, output)
        which.assert_not_called()
        run.assert_not_called()

    def test_blocked_source_never_displays_an_image(self):
        self.pdf(stamps=(None,))
        with patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                patch("efta.previews.subprocess.run") as run:
            code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                    "--image-preview", "always", "--no-color")
        self.assertEqual(code, 1, output)
        run.assert_not_called()

    def test_interrupt_during_viewer_keeps_export_and_records_pending_rename(self):
        source = self.pdf()
        report = self.root / "interrupt.csv"
        with patch("efta.previews.shutil.which", return_value="mcat.exe"), \
                patch("efta.previews.subprocess.run", side_effect=KeyboardInterrupt):
            code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                    "--image-preview", "always", "--report", report, "--no-color")
        self.assertEqual(code, 130, output)
        self.assertTrue(source.exists())
        self.assertTrue((self.root / "EFTA00258282.png").exists())
        self.assertIn("EXTRACTED", report.read_text())
        self.assertIn("NOT_APPLIED", report.read_text())

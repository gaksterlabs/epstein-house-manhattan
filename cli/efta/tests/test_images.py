"""Visible-page exports preserve PDF overlays instead of exposing raw images."""
import csv
import io
import json
import unittest
from unittest.mock import patch

from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

from efta.files import digest, rename_exclusive
from efta.operations import apply_image, image_plans, inspect_pdf
import test_efta


class ImageTests(unittest.TestCase):
    setUp = test_efta.EftaTests.setUp
    pdf = test_efta.EftaTests.pdf
    cli = test_efta.EftaTests.cli

    def plan(self):
        return image_plans(inspect_pdf(self.pdf(), "process"))[0]

    def test_switch_is_opt_in_and_preview_writes_only_reports(self):
        source = self.pdf()
        before = digest(source)
        code, output = self.cli("process", self.root, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertFalse(list(self.root.glob("*.png")))
        report = self.root / "images.csv"
        code, output = self.cli("process", self.root, "--extract-images", "--report", report, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(digest(source), before)
        self.assertFalse(list(self.root.glob("*.png")))
        with report.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([r["operation"] for r in rows], ["extract", "rename"])
        self.assertEqual(rows[0]["page"], "1")
        self.assertTrue(rows[0]["destination"].endswith("EFTA00258282.png"))

    def test_exports_correctly_named_single_page_without_renaming_it(self):
        source = self.pdf("EFTA00258282.pdf")
        before = digest(source)
        code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(digest(source), before)
        with Image.open(self.root / "EFTA00258282.png") as image:
            image.load()
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (1250, 1667))
            self.assertEqual(image.mode, "RGB")

    def test_exports_all_pages_and_still_splits_and_renames(self):
        single = self.pdf("EFTA9.pdf", ("EFTA00000009",))
        multi = self.pdf(stamps=("EFTA00000001", "EFTA00000002"))
        before = digest(single)
        report = self.root / "images.csv"
        code, output = self.cli("process", self.root, "--extract-images", "--apply",
                                "--report", report, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(sorted(p.name for p in self.root.glob("*.png")),
                         ["EFTA00000001.png", "EFTA00000002.png", "EFTA00000009.png"])
        self.assertEqual(len(list(multi.with_suffix("").glob("*.pdf"))), 2)
        self.assertEqual(digest(self.root / "EFTA00000009.pdf"), before)
        self.assertTrue(multi.exists())
        with report.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([r["page"] for r in rows if r["operation"] == "extract"], ["1", "2", "1"])
        records = [json.loads(line) for line in report.with_suffix(".journal.jsonl").read_text().splitlines()]
        self.assertTrue(records[0]["extract_images"])
        self.assertEqual(sum(r["event"] == "extract_done" for r in records), 3)
        code, output = self.cli("undo", report.with_suffix(".journal.jsonl"), "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(digest(single), before)
        self.assertEqual(len(list(self.root.glob("*.png"))), 3)

    def test_existing_image_blocks_entire_source_and_is_not_overwritten(self):
        source = self.pdf()
        target = self.root / "EFTA00258282.png"
        target.write_bytes(b"keep existing image")
        code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertTrue(source.exists())
        self.assertEqual(target.read_bytes(), b"keep existing image")

    def test_duplicate_stamps_between_sources_block_all_their_operations(self):
        sources = [self.pdf(f"EFTA{i}-notes.pdf") for i in (1, 2)]
        code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertTrue(all(p.exists() for p in sources))
        self.assertFalse(list(self.root.glob("*.png")))

    def test_invalid_split_does_not_export_any_pages(self):
        self.pdf(stamps=("EFTA00000001", None))
        code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertFalse(list(self.root.glob("*.png")))

    def test_redaction_overlay_remains_black_in_export(self):
        # The raw embedded image is red. Extracting that raw image would bypass
        # the black PDF rectangle covering its centre; rendering must retain it.
        source = self.root / "EFTA1.pdf"
        data = io.BytesIO()
        pdf = canvas.Canvas(data, pagesize=(600, 800))
        pdf.drawImage(ImageReader(Image.new("RGB", (400, 400), "red")), 100, 300, 400, 400)
        pdf.setFillColorRGB(0, 0, 0)
        pdf.rect(200, 400, 200, 200, stroke=0, fill=1)
        pdf.drawRightString(590, 12, "EFTA00000001")
        pdf.save()
        source.write_bytes(data.getvalue())
        code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        with Image.open(self.root / "EFTA00000001.png") as image:
            self.assertEqual(image.getpixel((625, 625)), (0, 0, 0))
            r, g, b = image.getpixel((312, 312))
            self.assertGreater(r, 200)
            self.assertLess(g + b, 30)

    def test_rotation_crop_and_nonzero_origin_render_visible_geometry(self):
        for kwargs, expected in [({"rotation": 90}, (1667, 1250)),
                                 ({"origin": -22, "footer_y": -14}, (1250, 1713)),
                                 ({"crop": (100, 0, 600, 700)}, (1042, 1458))]:
            with self.subTest(kwargs=kwargs):
                source = self.pdf(**kwargs)
                plan = image_plans(inspect_pdf(source, "process"))[0]
                apply_image(plan, test_efta.MemoryJournal())
                with Image.open(plan.destination) as image:
                    self.assertEqual(image.size, expected)
                plan.destination.unlink()

    def test_changed_source_is_blocked_before_export(self):
        plan = self.plan()
        plan.source.write_bytes(plan.source.read_bytes() + b"\nchanged")
        with self.assertRaises(ValueError):
            apply_image(plan, test_efta.MemoryJournal())
        self.assertFalse(plan.destination.exists())

    def test_failed_prepare_and_publication_clean_staging(self):
        for target in ("journal", "publication"):
            with self.subTest(target=target):
                plan = self.plan()
                journal = test_efta.MemoryJournal()
                mocked = patch.object(journal, "write", side_effect=OSError("full")) if target == "journal" else \
                    patch("efta.operations.rename_exclusive", side_effect=OSError("locked"))
                with mocked, self.assertRaises(OSError):
                    apply_image(plan, journal)
                self.assertFalse(plan.destination.exists())
                self.assertFalse(list(self.root.glob(".efta-stage-*")))

    def test_failed_export_prevents_following_rename_but_other_sources_proceed(self):
        failed = self.pdf()
        other = self.pdf("EFTA9.pdf", ("EFTA00000009",))
        real_apply = apply_image

        def fail_one(plan, journal):
            if plan.source == failed:
                raise OSError("render failed")
            real_apply(plan, journal)

        with patch("efta.cli.apply_image", fail_one):
            code, output = self.cli("process", self.root, "--extract-images", "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertTrue(failed.exists())
        self.assertFalse(other.exists())
        self.assertTrue((self.root / "EFTA00000009.png").exists())

    def test_interruption_after_publication_reports_committed_image(self):
        plan = self.plan()

        def commit_then_interrupt(source, target):
            rename_exclusive(source, target)
            raise KeyboardInterrupt()

        with patch("efta.operations.rename_exclusive", commit_then_interrupt):
            with self.assertRaises(KeyboardInterrupt):
                apply_image(plan, test_efta.MemoryJournal())
        self.assertEqual(plan.status, "EXTRACTED")
        self.assertTrue(plan.destination.exists())
        self.assertFalse(list(self.root.glob(".efta-stage-*")))

    def test_failed_completion_journal_keeps_committed_status(self):
        plan = self.plan()
        journal = test_efta.MemoryJournal()
        with patch.object(journal, "write", side_effect=[None, OSError("full")]):
            with self.assertRaises(OSError):
                apply_image(plan, journal)
        self.assertEqual(plan.status, "EXTRACTED")
        self.assertTrue(plan.destination.exists())

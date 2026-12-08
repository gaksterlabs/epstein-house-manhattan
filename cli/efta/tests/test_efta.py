"""Behavioural checks use synthetic temporary PDFs, never the source archive."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from efta.cli import main
from efta.files import digest, pdf_files, rename_exclusive
from efta.operations import (apply_rename, apply_split, check_collisions,
                             inspect_pdf, undo_plans)
from efta.reports import RunLog


def make_pdf(path, stamps, *, rotation=0, origin=0, footer_y=12, crop=None,
             annotation=False, encrypted=False, render_mode=0, alpha=1):
    data = io.BytesIO()
    pdf = canvas.Canvas(data, pagesize=(600, 800))
    for index, stamp in enumerate(stamps):
        pdf.setFont("Helvetica", 11)
        pdf.drawString(30, 750, f"Original content {index + 1} EFTA99999999")
        pdf.saveState()
        pdf.setFillAlpha(alpha)
        if stamp:
            if render_mode:
                text = pdf.beginText(400, footer_y)
                text.setTextRenderMode(render_mode)
                text.textOut(stamp)
                pdf.drawText(text)
            else:
                pdf.drawRightString(590, footer_y, stamp)
        pdf.restoreState()
        if annotation:
            pdf.linkURL("https://example.com/", (30, 730, 200, 750))
        pdf.showPage()
    pdf.save()
    data.seek(0)
    reader, writer = PdfReader(data), PdfWriter()
    for page in reader.pages:
        copied = writer.add_page(page)
        copied.rotation = rotation
        copied.mediabox.lower_left = (0, origin)
        if crop:
            copied.cropbox.lower_left = crop[:2]
            copied.cropbox.upper_right = crop[2:]
    if encrypted:
        writer.encrypt("secret")
    with path.open("wb") as output:
        writer.write(output)
    return path


class MemoryJournal:
    def __init__(self):
        self.records = []

    def write(self, event, **values):
        self.records.append({"event": event, **values})


class EftaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def pdf(self, name="EFTA1.pdf", stamps=("EFTA00258282",), **kwargs):
        return make_pdf(self.root / name, stamps, **kwargs)

    def cli(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(list(map(str, args)))
        return code, output.getvalue()

    def test_rename_replaces_wrong_number_preserving_all_other_characters(self):
        source = self.pdf("F2--EFTA258302 - Powder rooms_notes.PDF")
        before = source.read_bytes()
        plan = inspect_pdf(source, "rename")
        self.assertEqual(plan.status, "READY", plan.reason)
        self.assertEqual(plan.destination.name, "F2--EFTA00258282 - Powder rooms_notes.PDF")
        journal = MemoryJournal()
        apply_rename(plan, journal)
        self.assertFalse(source.exists())
        self.assertEqual(plan.destination.read_bytes(), before)
        self.assertEqual([r["event"] for r in journal.records], ["rename_prepare", "rename_done"])

    def test_already_correct_file_is_still_checked(self):
        source = self.pdf("EFTA00258282.pdf", stamps=(None,))
        self.assertEqual(inspect_pdf(source, "rename").status, "REVIEW")
        make_pdf(source, ["EFTA00258282"])
        self.assertEqual(inspect_pdf(source, "rename").status, "CORRECT")

    def test_page_box_origin_below_zero_is_supported(self):
        plan = inspect_pdf(self.pdf(origin=-22, footer_y=-14), "rename")
        self.assertEqual(plan.status, "READY", plan.reason)
        self.assertEqual(plan.stamps, ["EFTA00258282"])

    def test_viewer_rotations_are_supported(self):
        for rotation in (90, 180, 270):
            with self.subTest(rotation=rotation):
                source = self.pdf(f"EFTA{rotation}.pdf", rotation=rotation)
                plan = inspect_pdf(source, "rename")
                self.assertEqual(plan.status, "READY", plan.reason)

    def test_hidden_outside_cropbox_stamp_is_not_accepted(self):
        plan = inspect_pdf(self.pdf(crop=(0, 100, 600, 800)), "rename")
        self.assertEqual(plan.status, "REVIEW")

    def test_body_identifiers_do_not_authorise_rename(self):
        plan = inspect_pdf(self.pdf(stamps=(None,)), "rename")
        self.assertEqual(plan.status, "REVIEW")

    def test_invisible_ocr_footer_never_authorises_rename(self):
        for mode in (3, 7):
            with self.subTest(mode=mode):
                plan = inspect_pdf(self.pdf(render_mode=mode), "rename")
                self.assertEqual(plan.status, "REVIEW")
                self.assertIn("visible text", plan.reason)

    def test_transparent_footer_never_authorises_rename(self):
        plan = inspect_pdf(self.pdf(alpha=0), "rename")
        self.assertEqual(plan.status, "REVIEW")
        self.assertIn("visible text", plan.reason)

    def test_no_color_environment_is_respected_by_auto_mode(self):
        self.pdf()
        with patch.dict(os.environ, {"NO_COLOR": "1"}):
            code, output = self.cli("rename", self.root)
        self.assertEqual(code, 0, output)
        self.assertNotIn("\x1b[", output)

    def test_ambiguous_malformed_and_missing_stamps_are_flagged(self):
        for text in (None, "EFTA00258282 EFTA00258283", "EFTA00258282 EFTA00258282",
                     "EFTA0025828", "EFTA002582820", "EFTAOO258282"):
            with self.subTest(text=text):
                source = self.pdf(stamps=(text,))
                before = digest(source)
                plan = inspect_pdf(source, "rename")
                self.assertEqual(plan.status, "REVIEW", plan.reason)
                self.assertEqual(digest(source), before)

    def test_ambiguous_and_absent_filename_identifiers_are_flagged(self):
        for name in ("notes.pdf", "EFTA1-EFTA2.pdf", "EFTA123456789.pdf", "EFTA1notes.pdf"):
            with self.subTest(name=name):
                self.assertEqual(inspect_pdf(self.pdf(name), "rename").status, "REVIEW")

    def test_case_only_changes_are_explicitly_flagged(self):
        self.assertEqual(inspect_pdf(self.pdf("efta00258282.pdf"), "rename").status, "REVIEW")

    def test_multi_page_rename_is_flagged_without_modification(self):
        source = self.pdf(stamps=("EFTA00000001", "EFTA00000002"))
        plan = inspect_pdf(source, "rename")
        self.assertEqual(plan.status, "REVIEW")
        self.assertIn("Use efta split", plan.reason)

    def test_corrupt_and_encrypted_pdfs_are_flagged(self):
        bad = self.root / "EFTA42.pdf"
        bad.write_bytes(b"not a PDF")
        for source in (bad, self.pdf(encrypted=True)):
            with self.subTest(source=source):
                self.assertEqual(inspect_pdf(source, "rename").status, "REVIEW")

    def test_empty_pdf_is_flagged(self):
        source = self.root / "EFTA1.pdf"
        with source.open("wb") as stream:
            PdfWriter().write(stream)
        self.assertEqual(inspect_pdf(source, "split").status, "REVIEW")

    def test_existing_destination_is_never_overwritten(self):
        source = self.pdf()
        destination = self.root / "EFTA00258282.pdf"
        destination.write_bytes(b"keep me")
        plan = inspect_pdf(source, "rename")
        check_collisions([plan])
        self.assertEqual(plan.status, "REVIEW")
        with self.assertRaises(FileExistsError):
            rename_exclusive(source, destination)
        self.assertEqual(destination.read_bytes(), b"keep me")

    def test_two_inputs_targeting_same_filename_are_both_flagged(self):
        plans = [inspect_pdf(self.pdf(f"EFTA{i}-notes.pdf"), "rename") for i in (1, 2)]
        check_collisions(plans)
        self.assertEqual([p.status for p in plans], ["REVIEW", "REVIEW"])

    def test_changed_source_is_blocked_before_rename(self):
        source = self.pdf()
        plan = inspect_pdf(source, "rename")
        source.write_bytes(source.read_bytes() + b"\nchanged")
        with self.assertRaises(ValueError):
            apply_rename(plan, MemoryJournal())
        self.assertTrue(source.exists())
        self.assertFalse(plan.destination.exists())

    def test_destination_created_after_preview_blocks_apply(self):
        plan = inspect_pdf(self.pdf(), "rename")
        plan.destination.write_bytes(b"another file")
        with self.assertRaises(ValueError):
            apply_rename(plan, MemoryJournal())
        self.assertTrue(plan.source.exists())
        self.assertEqual(plan.destination.read_bytes(), b"another file")

    def test_failed_prepare_journal_prevents_mutation(self):
        plan = inspect_pdf(self.pdf(), "rename")
        with patch.object(MemoryJournal, "write", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                apply_rename(plan, MemoryJournal())
        self.assertTrue(plan.source.exists())
        self.assertFalse(plan.destination.exists())

    def test_split_copies_verified_pages_preserving_source_and_annotations(self):
        source = self.pdf("EFTA1 - Drawings.pdf", ("EFTA00000001", "EFTA00000002"),
                          rotation=90, annotation=True)
        before = digest(source)
        plan = inspect_pdf(source, "split")
        self.assertEqual(plan.status, "READY", plan.reason)
        journal = MemoryJournal()
        apply_split(plan, journal)
        self.assertEqual(plan.status, "SPLIT")
        self.assertEqual(digest(source), before)
        self.assertEqual(plan.destination.name, "EFTA1 - Drawings")
        self.assertEqual(sorted(p.name for p in plan.destination.iterdir()),
                         ["EFTA00000001.pdf", "EFTA00000002.pdf"])
        for index in (1, 2):
            page = PdfReader(plan.destination / f"EFTA{index:08}.pdf").pages[0]
            self.assertEqual(page.rotation, 90)
            self.assertEqual(len(page["/Annots"]), 1)
            self.assertIn(f"Original content {index}", page.extract_text())
        self.assertEqual([r["event"] for r in journal.records], ["split_prepare", "split_done"])
        self.assertEqual(len(journal.records[-1]["outputs"]), 2)

    def test_discrepancy_on_any_page_blocks_the_whole_split(self):
        for stamps in [("EFTA00000001", None),
                       ("EFTA00000001", "EFTA00000001"),
                       ("EFTA00000001", "EFTA00000003"),
                       ("EFTA00000001", "EFTA00000000"),
                       ("EFTA00000002", "EFTA00000003")]:
            with self.subTest(stamps=stamps):
                source = self.pdf(stamps=stamps)
                plan = inspect_pdf(source, "split")
                self.assertEqual(plan.status, "REVIEW", plan.reason)
                self.assertFalse(source.with_suffix("").exists())

    def test_single_page_split_is_skipped(self):
        self.assertEqual(inspect_pdf(self.pdf(), "split").status, "SKIP")

    def test_existing_output_folder_even_empty_blocks_split(self):
        plan = inspect_pdf(self.pdf(stamps=("EFTA00000001", "EFTA00000002")), "split")
        plan.destination.mkdir()
        check_collisions([plan])
        self.assertEqual(plan.status, "REVIEW")
        with self.assertRaises(FileExistsError):
            rename_exclusive(self.root / "unused", plan.destination)
        self.assertEqual(list(plan.destination.iterdir()), [])

    def test_failed_split_cleans_staging_and_publishes_nothing(self):
        for failure in (OSError("write failed"), KeyboardInterrupt()):
            with self.subTest(failure=type(failure).__name__):
                plan = inspect_pdf(self.pdf(stamps=("EFTA00000001", "EFTA00000002")), "split")
                original_write = PdfWriter.write
                calls = []

                def broken_write(writer, stream):
                    calls.append(1)
                    if len(calls) == 2:
                        raise failure
                    return original_write(writer, stream)

                with patch.object(PdfWriter, "write", broken_write):
                    with self.assertRaises(type(failure)):
                        apply_split(plan, MemoryJournal())
                self.assertFalse(plan.destination.exists())
                self.assertEqual(list(self.root.glob(".efta-stage-*")), [])
                self.assertTrue(plan.source.exists())

    def test_failed_split_publication_cleans_staging(self):
        plan = inspect_pdf(self.pdf(stamps=("EFTA00000001", "EFTA00000002")), "split")
        with patch("efta.operations.rename_exclusive", side_effect=OSError("locked")):
            with self.assertRaises(OSError):
                apply_split(plan, MemoryJournal())
        self.assertFalse(plan.destination.exists())
        self.assertEqual(list(self.root.glob(".efta-stage-*")), [])

    def test_signal_immediately_after_rename_commit_reports_actual_result(self):
        plan = inspect_pdf(self.pdf(), "rename")

        def commit_then_interrupt(source, target):
            rename_exclusive(source, target)
            raise KeyboardInterrupt()

        with patch("efta.operations.rename_exclusive", commit_then_interrupt):
            with self.assertRaises(KeyboardInterrupt):
                apply_rename(plan, MemoryJournal())
        self.assertEqual(plan.status, "RENAMED")
        self.assertTrue(plan.destination.exists())

    def test_signal_immediately_after_split_commit_reports_complete_folder(self):
        plan = inspect_pdf(self.pdf(stamps=("EFTA00000001", "EFTA00000002")), "split")

        def commit_then_interrupt(source, target):
            rename_exclusive(source, target)
            raise KeyboardInterrupt()

        with patch("efta.operations.rename_exclusive", commit_then_interrupt):
            with self.assertRaises(KeyboardInterrupt):
                apply_split(plan, MemoryJournal())
        self.assertEqual(plan.status, "SPLIT")
        self.assertEqual(len(list(plan.destination.iterdir())), 2)

    def test_failed_completion_journal_keeps_committed_result(self):
        plan = inspect_pdf(self.pdf(), "rename")
        journal = MemoryJournal()
        with patch.object(journal, "write", side_effect=[None, OSError("disk full")]):
            with self.assertRaises(OSError):
                apply_rename(plan, journal)
        self.assertEqual(plan.status, "RENAMED")
        self.assertFalse(plan.source.exists())

    def test_cli_interruption_reports_completed_and_pending_operations(self):
        first = self.pdf("EFTA1-one.pdf")
        second = self.pdf("EFTA2-two.pdf")

        def interrupted(plan, journal):
            apply_rename(plan, journal)
            raise KeyboardInterrupt()

        with patch("efta.cli.apply_rename", interrupted):
            code, output = self.cli("rename", self.root, "--apply", "--no-color")
        self.assertEqual(code, 130, output)
        self.assertFalse(first.exists())
        self.assertTrue(second.exists())
        report = next((self.root / ".efta-runs").glob("*.csv"))
        with report.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["status"] for row in rows], ["RENAMED", "NOT_APPLIED"])

    def test_output_verification_failure_blocks_whole_split(self):
        plan = inspect_pdf(self.pdf(stamps=("EFTA00000001", "EFTA00000002")), "split")
        with patch("efta.operations.stamp_for_page", return_value="EFTA99999999"):
            with self.assertRaises(ValueError):
                apply_split(plan, MemoryJournal())
        self.assertFalse(plan.destination.exists())
        self.assertEqual(list(self.root.glob(".efta-stage-*")), [])

    def test_recursive_scan_ignores_logs_staging_and_non_pdfs(self):
        first = self.pdf()
        child = self.root / "child"
        child.mkdir()
        second = make_pdf(child / "EFTA2.PDF", ["EFTA00000002"])
        for name in (".efta-runs", ".efta-stage-unused"):
            folder = self.root / name
            folder.mkdir()
            make_pdf(folder / "EFTA3.pdf", ["EFTA00000003"])
        (self.root / "notes.txt").write_text("notes")
        self.assertEqual(pdf_files(self.root, False), [first])
        self.assertEqual(set(pdf_files(self.root, True)), {first, second})

    def test_symlink_pdf_is_reported_without_following_it(self):
        target = self.pdf()
        link = self.root / "EFTA2.pdf"
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest("Host does not permit symlink creation")
        self.assertIn(link, pdf_files(self.root, True))
        self.assertEqual(inspect_pdf(link, "rename").status, "REVIEW")

    def test_undo_uses_prepare_record_even_without_done(self):
        source = self.pdf()
        report = self.root / "rename.csv"
        log = RunLog(report)
        plan = inspect_pdf(source, "rename")
        log.write("rename_prepare", source=str(plan.source), destination=str(plan.destination), sha256=plan.sha256)
        log.close()
        rename_exclusive(plan.source, plan.destination)
        undo = undo_plans(report.with_suffix(".journal.jsonl"))
        self.assertEqual(undo[0].status, "READY", undo[0].reason)
        apply_rename(undo[0], MemoryJournal())
        self.assertTrue(source.exists())
        self.assertFalse(plan.destination.exists())
        self.assertEqual(undo_plans(report.with_suffix(".journal.jsonl"))[0].status, "CORRECT")

    def test_undo_blocks_changed_content_or_occupied_original_name(self):
        source = self.pdf()
        log = RunLog(self.root / "rename.csv")
        plan = inspect_pdf(source, "rename")
        apply_rename(plan, log)
        log.close()
        source.write_bytes(b"occupied")
        self.assertEqual(undo_plans(log.journal_path)[0].status, "REVIEW")
        source.unlink()
        plan.destination.write_bytes(b"changed")
        self.assertEqual(undo_plans(log.journal_path)[0].status, "REVIEW")

    def test_preview_reports_proposal_but_changes_no_pdfs(self):
        source = self.pdf()
        before = source.read_bytes()
        code, output = self.cli("rename", self.root, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertIn("PREVIEW", output)
        self.assertIn("READY", output)
        self.assertNotIn("\x1b[", output)
        self.assertEqual(source.read_bytes(), before)
        self.assertFalse((self.root / "EFTA00258282.pdf").exists())
        report = next((self.root / ".efta-runs").glob("*.csv"))
        with report.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]["status"], "READY")
        self.assertEqual(rows[0]["stamp"], "EFTA00258282")

    def test_rich_colour_can_be_forced(self):
        self.pdf()
        code, output = self.cli("rename", self.root, "--color", "always")
        self.assertEqual(code, 0, output)
        self.assertIn("\x1b[", output)

    def test_valid_files_proceed_while_other_sources_are_flagged(self):
        valid = self.pdf()
        invalid = self.pdf("EFTA2.pdf", stamps=(None,))
        code, output = self.cli("rename", self.root, "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertFalse(valid.exists())
        self.assertTrue((self.root / "EFTA00258282.pdf").exists())
        self.assertTrue(invalid.exists())

    def test_split_cli_flagged_source_creates_no_output_pages(self):
        source = self.pdf(stamps=("EFTA00000001", None))
        code, output = self.cli("split", self.root, "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertFalse(source.with_suffix("").exists())
        self.assertEqual(list(self.root.glob("*.pdf")), [source])
        report = next((self.root / ".efta-runs").glob("*.csv"))
        self.assertIn("Page 2", report.read_text(encoding="utf-8-sig"))

    def test_report_collision_prevents_all_mutation(self):
        source = self.pdf()
        report = self.root / "review.csv"
        report.write_text("keep report")
        code, output = self.cli("rename", self.root, "--apply", "--report", report, "--no-color")
        self.assertEqual(code, 2, output)
        self.assertTrue(source.exists())
        self.assertEqual(report.read_text(), "keep report")

    def test_cli_rename_then_undo_round_trip(self):
        source = self.pdf()
        before = digest(source)
        code, output = self.cli("rename", self.root, "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        journal = next((self.root / ".efta-runs").glob("*.journal.jsonl"))
        code, output = self.cli("undo", journal, "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(digest(source), before)

    def test_malformed_journal_fails_before_mutation(self):
        journal = self.root / "bad.journal.jsonl"
        journal.write_text('{"event": "rename_prepare"')
        code, output = self.cli("undo", journal, "--apply", "--no-color")
        self.assertEqual(code, 2, output)
        self.assertEqual(list(self.root.iterdir()), [journal])


if __name__ == "__main__":
    unittest.main()

"""Combined processing uses the same transactions as the individual commands."""
import csv
import json
import unittest

from efta.files import digest
from efta.operations import inspect_pdf
import test_efta


class ProcessTests(unittest.TestCase):
    setUp = test_efta.EftaTests.setUp
    pdf = test_efta.EftaTests.pdf
    cli = test_efta.EftaTests.cli

    def mixed_inputs(self):
        single = self.pdf("EFTA9 - Notes.PDF", ("EFTA00000009",))
        multi = self.pdf("EFTA1 - Drawings.pdf", ("EFTA00000001", "EFTA00000002"))
        correct = self.pdf("EFTA00000003.pdf", ("EFTA00000003",))
        return single, multi, correct

    def test_process_preview_selects_operations_without_changing_pdfs(self):
        sources = self.mixed_inputs()
        before = {p: digest(p) for p in sources}
        report = self.root / "preview.csv"
        code, output = self.cli("process", self.root, "--report", report, "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual({p: digest(p) for p in sources}, before)
        self.assertFalse(sources[1].with_suffix("").exists())
        self.assertFalse(self.root.joinpath("EFTA00000009 - Notes.PDF").exists())
        with report.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        by_source = {row["source"]: row for row in rows}
        for source, operation, status in zip(sources, ("rename", "split", "rename"),
                                             ("READY", "READY", "CORRECT")):
            self.assertEqual(by_source[str(source)]["operation"], operation)
            self.assertEqual(by_source[str(source)]["status"], status)

    def test_process_applies_both_operations_and_undo_restores_only_rename(self):
        single, multi, correct = self.mixed_inputs()
        before = {p: digest(p) for p in (single, multi, correct)}
        report = self.root / "process.csv"
        code, output = self.cli("process", self.root, "--apply", "--report", report, "--no-color")
        self.assertEqual(code, 0, output)
        target = self.root / "EFTA00000009 - Notes.PDF"
        self.assertFalse(single.exists())
        self.assertEqual(digest(target), before[single])
        self.assertEqual(digest(multi), before[multi])
        self.assertEqual(digest(correct), before[correct])
        folder = multi.with_suffix("")
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ["EFTA00000001.pdf", "EFTA00000002.pdf"])
        journal = report.with_suffix(".journal.jsonl")
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        self.assertEqual(records[0]["command"], "process")
        self.assertEqual({r["event"] for r in records},
                         {"run", "rename_prepare", "rename_done", "split_prepare", "split_done"})
        code, output = self.cli("undo", journal, "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertEqual(digest(single), before[single])
        self.assertFalse(target.exists())
        self.assertEqual(len(list(folder.iterdir())), 2)

    def test_process_blocked_split_stays_unchanged_while_rename_proceeds(self):
        single = self.pdf("EFTA9.pdf", ("EFTA00000009",))
        multi = self.pdf(stamps=("EFTA00000001", None))
        before = digest(multi)
        plan = inspect_pdf(multi, "process")
        self.assertEqual((plan.operation, plan.status), ("split", "REVIEW"))
        code, output = self.cli("process", self.root, "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertFalse(single.exists())
        self.assertTrue(self.root.joinpath("EFTA00000009.pdf").exists())
        self.assertEqual(digest(multi), before)
        self.assertFalse(multi.with_suffix("").exists())

    def test_process_checks_collisions_between_rename_and_split(self):
        single = self.pdf("EFTA9.pdf", ("EFTA00000001",))
        multi = self.pdf("EFTA00000001.pdf.pdf", ("EFTA00000001", "EFTA00000002"))
        code, output = self.cli("process", self.root, "--apply", "--no-color")
        self.assertEqual(code, 1, output)
        self.assertTrue(single.exists())
        self.assertTrue(multi.exists())
        self.assertFalse(multi.with_suffix("").exists())

    def test_process_recursive_includes_nested_single_and_multi_page_pdfs(self):
        child = self.root / "nested"
        child.mkdir()
        self.root = child
        single, multi, _ = self.mixed_inputs()
        code, output = self.cli("process", child.parent, "--recursive", "--apply", "--no-color")
        self.assertEqual(code, 0, output)
        self.assertFalse(single.exists())
        self.assertTrue(child.joinpath("EFTA00000009 - Notes.PDF").exists())
        self.assertEqual(len(list(multi.with_suffix("").iterdir())), 2)

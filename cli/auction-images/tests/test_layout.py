from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from auction_images.download import digest, lot_folder, organize, report, run
from auction_images.sources import read_sources
from test_auction_images import FakeNetwork, INV, LIVE, png


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.body = png()
        self.checksum = digest(self.body)
        self.old_image = f"images/{self.checksum}.png"
        self.old_page = "pages/fixture.html"
        (self.root / "images").mkdir()
        (self.root / "pages").mkdir()
        (self.root / self.old_image).write_bytes(self.body)
        (self.root / self.old_page).write_bytes(b"<html>saved original</html>")
        (self.root / "pages/unreferenced.html").write_bytes(b"older capture")
        source = read_sources(INV + "\n0209\n")[0]
        item = {"source": asdict(source), "status": "complete", "adapter": "invaluable",
                "title": "Fixture lot", "lot_id": "197306469", "expected": 1,
                "page_file": self.old_page,
                "images": [{"key": "front", "file": self.old_image,
                            "sha256": self.checksum, "source_url": "https://images.example/front.png"}],
                "errors": []}
        self.manifest = {"schema_version": 1, "items": {INV: item}}
        self.write_old_manifest()
        (self.root / "report.csv").write_bytes(b"old report\n")

    def tearDown(self):
        self.temp.cleanup()

    def write_old_manifest(self):
        self.original = json.dumps(self.manifest).encode("utf8")
        (self.root / "manifest.json").write_bytes(self.original)

    def test_migration_groups_files_and_preserves_complete_legacy_tree(self):
        manifest = organize(self.root, emit=lambda _: None)
        self.assertEqual(manifest["schema_version"], 2)
        item = manifest["items"][INV]
        folder = self.root / item["folder"]
        self.assertIn("invaluable-bed", folder.name)
        self.assertEqual((self.root / item["images"][0]["file"]).read_bytes(), self.body)
        self.assertEqual((self.root / item["page_file"]).parent, folder)
        self.assertTrue((folder / "lot.json").exists())
        self.assertEqual((self.root / "_legacy-v1/manifest.json").read_bytes(), self.original)
        self.assertEqual((self.root / "_legacy-v1" / self.old_image).read_bytes(), self.body)
        self.assertEqual((self.root / "_legacy-v1/pages/unreferenced.html").read_bytes(), b"older capture")
        self.assertFalse((self.root / "images").exists())
        self.assertFalse((self.root / "pages").exists())
        self.assertIn("folder", (self.root / "report.csv").read_text(encoding="utf-8-sig"))
        second = organize(self.root, emit=lambda _: None)
        self.assertEqual(second["items"], manifest["items"])
        offline = FakeNetwork(failures={"page": AssertionError("must not fetch")})
        self.assertEqual(run(read_sources(INV), self.root, offline, emit=lambda _: None), {"complete": 1})
        self.assertEqual(offline.pages, [])

    def test_previously_shared_image_is_local_to_each_lot(self):
        other = deepcopy(self.manifest["items"][INV])
        other["source"] = asdict(read_sources(LIVE)[0])
        other["adapter"] = "liveauctioneers"
        self.manifest["items"][LIVE] = other
        self.write_old_manifest()
        manifest = organize(self.root, emit=lambda _: None)
        first, second = manifest["items"].values()
        self.assertNotEqual(first["folder"], second["folder"])
        for item in (first, second):
            self.assertEqual((self.root / item["images"][0]["file"]).read_bytes(), self.body)
            self.assertEqual((self.root / item["images"][0]["file"]).parent, self.root / item["folder"])

    def test_unchanged_report_does_not_need_replacement(self):
        manifest = organize(self.root, emit=lambda _: None)
        with patch("auction_images.download.atomic_write", side_effect=AssertionError("No replacement needed")):
            report(self.root, manifest)

    def test_checksum_failure_leaves_original_manifest_and_files(self):
        path = self.root / self.old_image
        path.write_bytes(b"owner change")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            organize(self.root, emit=lambda _: None)
        self.assertEqual((self.root / "manifest.json").read_bytes(), self.original)
        self.assertEqual(path.read_bytes(), b"owner change")

    def test_destination_conflict_preserves_both_versions(self):
        path = self.root / lot_folder(INV, "invaluable") / f"{self.checksum}.png"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"owner file")
        with self.assertRaisesRegex(ValueError, "Preserved differing"):
            organize(self.root, emit=lambda _: None)
        self.assertEqual((self.root / "manifest.json").read_bytes(), self.original)
        self.assertEqual((self.root / self.old_image).read_bytes(), self.body)
        self.assertEqual(path.read_bytes(), b"owner file")

    def test_interrupted_archive_finishes_on_retry(self):
        rename = Path.rename
        def interrupted(path, target):
            if path.name == "pages":
                raise KeyboardInterrupt()
            return rename(path, target)
        with patch.object(Path, "rename", interrupted), self.assertRaises(KeyboardInterrupt):
            organize(self.root, emit=lambda _: None)
        pending = json.loads((self.root / "manifest.json").read_text(encoding="utf8"))
        self.assertEqual(pending["schema_version"], 2)
        self.assertTrue(pending["migration"]["archive_pending"])
        result = organize(self.root, emit=lambda _: None)
        self.assertFalse(result["migration"]["archive_pending"])
        self.assertTrue((self.root / "_legacy-v1/pages/unreferenced.html").exists())

    def test_paths_outside_output_are_rejected_without_manifest_changes(self):
        self.manifest["items"][INV]["page_file"] = "../outside.html"
        self.write_old_manifest()
        with self.assertRaisesRegex(ValueError, "escapes output"):
            organize(self.root, emit=lambda _: None)
        self.assertEqual((self.root / "manifest.json").read_bytes(), self.original)


if __name__ == "__main__":
    unittest.main()

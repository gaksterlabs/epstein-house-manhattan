from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from auction_images.cli import main
from auction_images.download import digest


class LotFileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make_lot(self, relative, url, notes, images):
        folder = self.root / relative
        folder.mkdir(parents=True)
        records = []
        for name, data in images.items():
            (folder / name).write_bytes(data)
            records.append({"key": name, "file": name, "sha256": digest(data)})
        lot = {"source": {"url": url, "notes": notes}, "images": records, "schema_version": 2}
        (folder / "lot.json").write_text(json.dumps(lot), encoding="utf-8")
        return folder, lot

    def run_cli(self, base=None):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = main(["organize", "--output", str(base or self.root), "--rename-lot-images"])
        return result, out.getvalue(), err.getvalue()

    def test_recurses_exports_unicode_notes_and_preserves_gallery_order(self):
        select, lot = self.make_lot("rooms/F2-K · Study/milleabros-select-lot-1107-lamps", "https://example.org/select",
                                    ["Lot 1107: Torchières", "Pair of lamps"],
                                    {"z.jpg": b"front", "a.PNG": b"back"})
        lot["images"].append(dict(lot["images"][0], key="repeated"))
        (select / "lot.json").write_text(json.dumps(lot), encoding="utf-8")
        (select / "extra.webp").write_bytes(b"detail")
        (select / "page.html").write_bytes(b"saved lot page")
        estate, _ = self.make_lot("estate-lots/milleabros-lot-0204-chair", "https://example.org/estate",
                                 [], {"image.jpeg": b"chair"})
        (self.root / "outside.jpg").write_bytes(b"not in a lot folder")

        result, out, err = self.run_cli()
        self.assertEqual((result, err), (0, ""))
        self.assertIn("Renamed 4 images", out)
        prefix = "milleabros-select-lot-1107"
        self.assertEqual((select / f"{prefix}_001.jpg").read_bytes(), b"front")
        self.assertEqual((select / f"{prefix}_002.PNG").read_bytes(), b"back")
        self.assertEqual((select / f"{prefix}_003.webp").read_bytes(), b"detail")
        self.assertEqual((estate / "milleabros-estate-lot-0204_001.jpeg").read_bytes(), b"chair")
        self.assertTrue((select / "page.html").is_file())
        self.assertTrue((self.root / "outside.jpg").is_file())
        updated = json.loads((select / "lot.json").read_text(encoding="utf-8"))
        self.assertEqual([image["file"] for image in updated["images"]],
                         [f"{prefix}_001.jpg", f"{prefix}_002.PNG", f"{prefix}_001.jpg"])
        self.assertEqual((self.root / "lot-notes.txt").read_text(encoding="utf-8"),
                         "https://example.org/estate\n\nLot 1107: Torchières\nPair of lamps\nhttps://example.org/select\n")
        self.assertIn("Renamed 0 images", self.run_cli()[1])

    def test_exports_unidentified_lot_and_uses_numbered_note_when_available(self):
        unidentified, _ = self.make_lot("room/milleabros-lot-3238-lamp", "https://example.org/unknown",
                                       ["Unclassified lot"], {"original.png": b"image"})
        identified, _ = self.make_lot("room/milleabros-estate-lamp", "https://example.org/estate",
                                     "Lot 3238A: Lamp", {"original.png": b"other image"})
        result, _, err = self.run_cli()
        self.assertEqual(result, 1)
        self.assertIn("could not identify the auction or lot number", err)
        self.assertTrue((unidentified / "original.png").is_file())
        self.assertTrue((identified / "milleabros-estate-lot-3238a_001.png").is_file())
        self.assertIn("Unclassified lot\nhttps://example.org/unknown",
                      (self.root / "lot-notes.txt").read_text(encoding="utf-8"))

    def test_destination_collision_preserves_files_and_reports_lot(self):
        folder, lot = self.make_lot("milleabros-estate-lot-0005", "https://example.org/estate", [],
                                    {"front.jpg": b"front", "back.jpg": b"back"})
        (folder / "milleabros-estate-lot-0005_002.jpg").mkdir()
        result, _, err = self.run_cli()
        self.assertEqual(result, 1)
        self.assertIn("destination already exists", err)
        self.assertEqual((folder / "front.jpg").read_bytes(), b"front")
        self.assertEqual((folder / "back.jpg").read_bytes(), b"back")
        self.assertEqual(json.loads((folder / "lot.json").read_text(encoding="utf-8")), lot)

    def test_retries_after_interruption_and_updates_ancestor_manifest(self):
        url = "https://example.org/select"
        relative = "rooms/milleabros-select-lot-1107"
        folder, lot = self.make_lot(relative, url, [], {"front.jpg": b"front", "back.jpg": b"back"})
        manifest_path = self.root / "manifest.json"
        manifest_path.write_text(json.dumps({"schema_version": 2, "items": {url: {
            "folder": relative, "images": [dict(image, file=f"{relative}/{image['file']}") for image in lot["images"]]
        }}}), encoding="utf-8")
        move = Path.rename

        def interrupt(path, target):
            if path.name == "back.jpg":
                raise KeyboardInterrupt()
            return move(path, target)

        with patch.object(Path, "rename", interrupt):
            self.assertEqual(self.run_cli(folder.parent)[0], 130)
        self.assertEqual(self.run_cli(folder.parent)[0], 0)
        local = json.loads((folder / "lot.json").read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = ["milleabros-select-lot-1107_001.jpg", "milleabros-select-lot-1107_002.jpg"]
        self.assertEqual([image["file"] for image in local["images"]], expected)
        self.assertEqual([image["file"] for image in manifest["items"][url]["images"]],
                         [f"{relative}/{name}" for name in expected])
        self.assertEqual([p.read_bytes() for p in (folder / name for name in expected)], [b"front", b"back"])

    def test_handles_missing_legacy_files_and_updates_nested_manifest(self):
        url = "https://example.org/estate"
        name = "milleabros-estate-lot-2041"
        folder, lot = self.make_lot(f"batch/{name}", url, [], {"missing.jpg": b"old", "image.jpg": b"new"})
        (folder / "missing.jpg").unlink()
        manifest_path = folder.parent / "manifest.json"
        manifest_path.write_text(json.dumps({"schema_version": 2, "items": {url: {
            "folder": name, "images": [dict(image, file=f"{name}/{image['file']}") for image in lot["images"]]
        }}}), encoding="utf-8")

        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual((folder / f"{name}_001.jpg").read_bytes(), b"new")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual([image["file"] for image in manifest["items"][url]["images"]],
                         [f"{name}/missing.jpg", f"{name}/{name}_001.jpg"])

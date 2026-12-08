"""Transient Windows file locks must not defeat no-overwrite publication."""
import unittest
from unittest.mock import Mock, patch

from efta.files import rename_exclusive, retry_sharing_lock
from efta.operations import apply_image, image_plans, inspect_pdf
import test_efta


def sharing_error():
    error = PermissionError("file in use")
    error.winerror = 32
    return error


class SharingLockTests(unittest.TestCase):
    setUp = test_efta.EftaTests.setUp
    pdf = test_efta.EftaTests.pdf

    def test_windows_publication_retries_and_preserves_no_overwrite(self):
        source = self.root / "stage"
        source.write_bytes(b"export")
        target = self.root / "export.png"
        real_rename = __import__("os").rename
        calls = []

        def locked_once(src, dst):
            calls.append(1)
            if len(calls) == 1:
                raise sharing_error()
            real_rename(src, dst)

        with patch("efta.files.os.name", "nt"), patch("efta.files.os.rename", locked_once), \
                patch("efta.files.time.sleep"):
            rename_exclusive(source, target)
            source.write_bytes(b"new")
            with self.assertRaises(FileExistsError):
                rename_exclusive(source, target)
        self.assertEqual(len(calls), 2)
        self.assertEqual(target.read_bytes(), b"export")

    def test_permanent_lock_stops_after_bounded_retries(self):
        action = Mock(side_effect=sharing_error())
        with patch("efta.files.time.sleep") as sleep:
            with self.assertRaises(PermissionError):
                retry_sharing_lock(action)
        self.assertEqual(action.call_count, 7)
        self.assertEqual(sleep.call_count, 6)

    def test_access_denied_and_destination_collisions_are_not_retried(self):
        for error in (PermissionError("access denied"), FileExistsError("occupied")):
            action = Mock(side_effect=error)
            with patch("efta.files.time.sleep") as sleep:
                with self.assertRaises(type(error)):
                    retry_sharing_lock(action)
            self.assertEqual(action.call_count, 1)
            sleep.assert_not_called()

    def test_cleanup_lock_does_not_hide_publication_failure(self):
        plan = image_plans(inspect_pdf(self.pdf(), "process"))[0]
        with patch("efta.operations.rename_exclusive", side_effect=OSError("publication failed")), \
                patch("pathlib.Path.unlink", side_effect=sharing_error()), patch("efta.files.time.sleep"):
            with self.assertRaisesRegex(OSError, "publication failed") as caught:
                apply_image(plan, test_efta.MemoryJournal())
        self.assertIn("Staging cleanup also failed", caught.exception.__notes__[0])
        self.assertFalse(plan.destination.exists())

"""Old flat (PyInstaller 5, v2.1.2) layout leftovers after updating to the _internal/ layout."""
import logging
import os
import tempfile
import unittest
from unittest import mock

from audio_describer.utils import layout_cleanup
from audio_describer.utils.layout_cleanup import remove_stale_flat_layout, stale_flat_layout_entries

# Part of what v2.1.2 left in the app folder, plus the new build and user data.
OLD_FLAT = ["omni_describer.exe", "updater.exe", "sapi32.exe", "python311.dll", "VCRUNTIME140.dll",
            "_ssl.pyd", "base_library.zip", "bin", "locale", "notifs", "doc", "wx", "tcl", "tk",
            "googleapiclient", "grpc", "tqdm-4.69.0.dist-info"]
USER_DATA = ["app_log.txt", "updater_log.txt", "early_crash_2026-01-01.txt", "temp_processing",
             "debug_ai_outputs", "settings.dat2", "prompts.json", "voices.json", "updater.exe.new",
             "my_film_descriptions.srt", "My Exports"]
# Things a user may have in Downloads/Desktop next to an "Extract here" install.
UNRELATED = ["holiday.mp4", "some_driver.dll", "plugin.pyd", "doc", "bin", "notes.dist-info",
             "Report.docx", "libcrypto-1_1.dll"]
NEW_TOP = ["omni_describer.exe", "updater.exe", "sapi32.exe", "_internal"]
FILE_SUFFIXES = (".exe", ".dll", ".pyd", ".zip", ".txt", ".json", ".mp4", ".docx", ".srt", ".dat2", ".new")


def _log():
    return logging.getLogger("test_layout_cleanup")


def _make(root, names):
    for name in names:
        path = os.path.join(root, name)
        if name.endswith(FILE_SUFFIXES):
            open(path, "w").close()
        else:
            os.makedirs(os.path.join(path, "inside"), exist_ok=True)
            open(os.path.join(path, "inside", "file.txt"), "w").close()


class StaleEntriesTest(unittest.TestCase):
    def test_flat_to_internal_removes_only_v212_names_marker_last(self):
        names = stale_flat_layout_entries(OLD_FLAT + USER_DATA + ["_internal"])
        self.assertEqual(names[-1], "base_library.zip")
        self.assertEqual(sorted(names),
                         sorted(set(OLD_FLAT) - {"omni_describer.exe", "updater.exe", "sapi32.exe"}))

    def test_without_marker_nothing(self):
        # Fresh _internal install extracted into a folder full of unrelated files.
        self.assertEqual(stale_flat_layout_entries(NEW_TOP + UNRELATED + USER_DATA), [])

    def test_without_internal_nothing(self):
        self.assertEqual(stale_flat_layout_entries(OLD_FLAT + USER_DATA), [])

    def test_unknown_dll_and_user_files_never_listed(self):
        top = NEW_TOP + ["base_library.zip", "some_driver.dll", "plugin.pyd", "notes.dist-info", "Report.docx"]
        self.assertEqual(stale_flat_layout_entries(top), ["base_library.zip"])

    def test_list_shape(self):
        lst = layout_cleanup.V212_TOP_LEVEL
        self.assertIn("base_library.zip", lst)
        self.assertIn("msvcp140.dll", lst)
        for kept in ("omni_describer.exe", "updater.exe", "sapi32.exe", "_internal"):
            self.assertNotIn(kept, lst)


class RemoveTest(unittest.TestCase):
    def test_fresh_install_among_user_files_deletes_nothing(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + UNRELATED + USER_DATA)
            before = sorted(os.listdir(app))
            remove_stale_flat_layout(app, _log())
            self.assertEqual(sorted(os.listdir(app)), before)
            self.assertTrue(os.path.exists(os.path.join(app, "doc", "inside", "file.txt")))

    def test_clean_install_deletes_nothing(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + USER_DATA)
            before = sorted(os.listdir(app))
            remove_stale_flat_layout(app, _log())
            self.assertEqual(sorted(os.listdir(app)), before)

    def test_flat_update_removes_old_files_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, OLD_FLAT + USER_DATA + ["_internal", "some_driver.dll"])
            for _ in range(2):
                remove_stale_flat_layout(app, _log())
                self.assertEqual(sorted(os.listdir(app)), sorted(NEW_TOP + USER_DATA + ["some_driver.dll"]))

    def test_locked_entry_keeps_marker_for_retry(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + ["python311.dll", "_ssl.pyd", "base_library.zip"])
            real_remove = os.remove

            def locked(path):
                if path.endswith("python311.dll"):
                    raise PermissionError("in use")
                real_remove(path)
            with mock.patch("os.remove", side_effect=locked):
                remove_stale_flat_layout(app, _log())
            left = os.listdir(app)
            self.assertIn("python311.dll", left)
            self.assertIn("base_library.zip", left)
            self.assertNotIn("_ssl.pyd", left)
            remove_stale_flat_layout(app, _log())  # next start, no longer locked
            self.assertEqual(sorted(os.listdir(app)), sorted(NEW_TOP))

    def test_missing_dir_does_not_raise(self):
        remove_stale_flat_layout(os.path.join(tempfile.gettempdir(), "no-such-app-dir-xyz"), _log())


if __name__ == "__main__":
    unittest.main()

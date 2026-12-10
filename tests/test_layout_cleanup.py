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


# What v2.1.2 put in the folders it may have merged into a user's folder.
SHIPPED_IN = {"doc": "en/help.html", "locale": "fr/LC_MESSAGES/omni_describer.mo",
              "notifs": "start.mp3", "bin": "vlc/plugins/libfoo.dll"}


def _make(root, names, shipped=False):
    """Files, or folders with a user file inside (with shipped=True, the folders
    v2.1.2 merged hold one of its own files instead)."""
    for name in names:
        path = os.path.join(root, name)
        if name.endswith(FILE_SUFFIXES):
            open(path, "w").close()
        elif shipped and name in SHIPPED_IN:
            inner = os.path.join(path, *SHIPPED_IN[name].split("/"))
            os.makedirs(os.path.dirname(inner), exist_ok=True)
            open(inner, "w").close()
        else:
            os.makedirs(os.path.join(path, "inside"), exist_ok=True)
            open(os.path.join(path, "inside", "file.txt"), "w").close()


class StaleEntriesTest(unittest.TestCase):
    def test_flat_to_internal_removes_only_v212_names_marker_last(self):
        names = stale_flat_layout_entries(OLD_FLAT + USER_DATA + ["_internal"])
        self.assertEqual(names[-2:], ["notifs", "base_library.zip"])
        self.assertEqual(sorted(names),
                         sorted(set(OLD_FLAT) - {"omni_describer.exe", "updater.exe", "sapi32.exe"}))

    def test_other_pyinstaller5_app_without_notifs_nothing(self):
        # Another flat PyInstaller 5 app in the same folder as a fresh Omni install.
        other = ["base_library.zip", "python311.dll", "wx", "tcl", "_ssl.pyd"]
        self.assertEqual(stale_flat_layout_entries(NEW_TOP + other + UNRELATED), [])

    def test_without_marker_nothing(self):
        # Fresh _internal install extracted into a folder full of unrelated files.
        self.assertEqual(stale_flat_layout_entries(NEW_TOP + UNRELATED + USER_DATA), [])

    def test_without_internal_nothing(self):
        self.assertEqual(stale_flat_layout_entries(OLD_FLAT + USER_DATA), [])

    def test_unknown_dll_and_user_files_never_listed(self):
        top = NEW_TOP + ["base_library.zip", "notifs", "some_driver.dll", "plugin.pyd", "notes.dist-info",
                         "Report.docx"]
        self.assertEqual(stale_flat_layout_entries(top), ["notifs", "base_library.zip"])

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
            _make(app, OLD_FLAT + USER_DATA + ["_internal", "some_driver.dll"], shipped=True)
            for _ in range(2):
                remove_stale_flat_layout(app, _log())
                self.assertEqual(sorted(os.listdir(app)), sorted(NEW_TOP + USER_DATA + ["some_driver.dll"]))

    def test_locked_entry_keeps_marker_for_retry(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + ["python311.dll", "_ssl.pyd", "base_library.zip", "notifs"], shipped=True)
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

    def test_user_files_in_merged_folders_are_kept(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + ["base_library.zip", "python311.dll"])
            shipped = ["doc/en/help.html", "doc/fr/license.txt", "locale/fr/LC_MESSAGES/omni_describer.mo",
                       "notifs/start.mp3", "bin/ffmpeg.exe", "bin/yt-dlp.exe", "bin/vlc/plugins/a/b.dll"]
            user = ["doc/my_thesis.docx", "doc/en/notes.txt", "bin/mytool.exe", "locale/readme.txt"]
            for rel in shipped + user:
                p = os.path.join(app, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "w").close()
            remove_stale_flat_layout(app, _log())
            for rel in user:
                self.assertTrue(os.path.exists(os.path.join(app, *rel.split("/"))), rel)
            for rel in shipped:
                self.assertFalse(os.path.exists(os.path.join(app, *rel.split("/"))), rel)
            self.assertFalse(os.path.exists(os.path.join(app, "doc", "fr")))  # emptied: removed
            self.assertFalse(os.path.exists(os.path.join(app, "bin", "vlc")))
            self.assertEqual(sorted(os.listdir(app)), sorted(NEW_TOP + ["bin", "doc", "locale"]))
            remove_stale_flat_layout(app, _log())  # markers gone: second start changes nothing
            self.assertTrue(os.path.exists(os.path.join(app, "doc", "my_thesis.docx")))

    def test_junction_is_skipped_without_blocking_the_markers(self):
        with tempfile.TemporaryDirectory() as app:
            _make(app, NEW_TOP + ["wx", "python311.dll", "base_library.zip", "notifs"], shipped=True)
            real = layout_cleanup._is_link
            with mock.patch.object(layout_cleanup, "_is_link",
                                   side_effect=lambda p: p.endswith("wx") or real(p)):
                remove_stale_flat_layout(app, _log())
            # The "junction" is left alone, and the cleanup still completes once.
            self.assertEqual(sorted(os.listdir(app)), sorted(NEW_TOP + ["wx"]))

    def test_missing_dir_does_not_raise(self):
        remove_stale_flat_layout(os.path.join(tempfile.gettempdir(), "no-such-app-dir-xyz"), _log())


if __name__ == "__main__":
    unittest.main()
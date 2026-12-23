"""Escape stops a yt-dlp download and removes what it left (#22 follow-up)."""
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from audio_describer import app_state
from audio_describer.core import youtube_downloader as yd


class DownloadCancelTest(unittest.TestCase):
    def tearDown(self):
        app_state.set_cancel_event(None)

    def test_escape_kills_the_process_and_cleans_up(self):
        event = threading.Event()
        app_state.set_cancel_event(event)
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        cleaned = []
        threading.Timer(0.3, event.set).start()
        start = time.monotonic()
        with self.assertRaises(app_state.GenerationCancelled):
            yd._communicate_cancellable(proc, 60, on_cancel=lambda: cleaned.append(True))
        self.assertLess(time.monotonic() - start, 10)
        self.assertIsNotNone(proc.poll())
        self.assertEqual(cleaned, [True])

    @unittest.skipUnless(os.name == "nt", "taskkill")
    def test_escape_stops_the_child_that_does_the_download(self):
        # yt-dlp.exe is a one-file build: the parent only waits for the real process, which
        # shares its pipes. If the child survived, communicate() would block until it ends.
        event = threading.Event()
        app_state.set_cancel_event(event)
        child = "import subprocess, sys; subprocess.run([sys.executable, '-c', 'import time; time.sleep(30)'])"
        proc = subprocess.Popen([sys.executable, "-c", child], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        threading.Timer(1, event.set).start()
        start = time.monotonic()
        with self.assertRaises(app_state.GenerationCancelled):
            yd._communicate_cancellable(proc, 60)
        self.assertLess(time.monotonic() - start, 10)

    def test_timeout_still_raises_timeout(self):
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                yd._communicate_cancellable(proc, 0.5)
        finally:
            proc.kill()
            proc.communicate()

    def test_remove_partial_downloads_only_touches_this_video(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("abc123.mp4.part", "abc123.f137.mp4", "abc123x.mp4", "other.mp4"):
                open(os.path.join(d, name), "w").close()
            yd._remove_partial_downloads(d, "abc123")
            self.assertEqual(sorted(os.listdir(d)), ["abc123x.mp4", "other.mp4"])


if __name__ == "__main__":
    unittest.main()

"""Player hold for long descriptions: a user action must never leave a stale pause or resume behind."""
import unittest

from audio_describer.core.description_hold import DescriptionHold, overflow_seconds


class FakePlayer:
    def __init__(self):
        self.playing = True

    def is_playing(self):
        return self.playing

    def set_pause(self, on):
        self.playing = not on

    def play(self):
        self.playing = True


class DescriptionHoldTest(unittest.TestCase):
    def setUp(self):
        self.player, self.timers = FakePlayer(), []
        self.hold = DescriptionHold(lambda: self.player, lambda ms, f: self.timers.append((ms, f)))
        self.hold.schedule(2, 3)

    def _fire(self):
        ms, function = self.timers.pop(0)
        function()
        return ms

    def test_holds_then_resumes(self):
        self.assertEqual(self._fire(), 2000)
        self.assertTrue(self.hold.held)
        self.assertFalse(self.player.playing)
        self.assertEqual(self._fire(), 3000)
        self.assertFalse(self.hold.held)
        self.assertTrue(self.player.playing)

    def test_seek_before_the_hold_cancels_it(self):
        self.hold.cancel_and_resume()
        self._fire()
        self.assertTrue(self.player.playing)
        self.assertEqual(self.timers, [])

    def test_seek_during_the_hold_resumes_now_and_only_once(self):
        self._fire()
        self.hold.cancel_and_resume()
        self.assertTrue(self.player.playing)
        self.player.set_pause(1)  # the user pauses: the old timer must not restart the video
        self._fire()
        self.assertFalse(self.player.playing)

    def test_seek_does_not_start_a_video_the_user_paused(self):
        self.player.set_pause(1)
        self.hold.cancel_and_resume()
        self.assertFalse(self.player.playing)

    def test_ask_more_during_the_hold_stays_paused_and_counts_as_playing(self):
        self._fire()
        self.assertTrue(self.hold.cancel())
        self._fire()
        self.assertFalse(self.player.playing)

    def test_dialog_during_the_hold_resumes_only_when_it_closes(self):
        self._fire()
        with self.hold.suspended():
            self._fire()
            self.assertFalse(self.player.playing)
        self.assertTrue(self.player.playing)

    def test_dialog_leaves_a_user_pause_alone(self):
        self.player.set_pause(1)
        with self.hold.suspended():
            pass
        self.assertFalse(self.player.playing)

    def test_new_description_replaces_the_pending_hold(self):
        self.hold.schedule(5, 1)
        self._fire()
        self.assertTrue(self.player.playing)
        self._fire()
        self.assertTrue(self.hold.held)

    def test_closed_player_is_ignored(self):
        self._fire()
        self.player = None
        self._fire()

    def test_faster_reading_speed_shortens_or_removes_the_hold(self):
        text = "word " * 15
        self.assertAlmostEqual(overflow_seconds(text, 2, 150), 4)
        self.assertAlmostEqual(overflow_seconds(text, 2, 300), 1)
        self.assertLessEqual(overflow_seconds(text, 2, 450), 0)


if __name__ == "__main__":
    unittest.main()

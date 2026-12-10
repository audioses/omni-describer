"""Extended description: the original pauses instead of a description covering speech."""
import unittest

from audio_describer.core import timing


class ExtendedAdScheduleTest(unittest.TestCase):
    def test_fits_in_pause_no_hold(self):
        self.assertEqual(timing.extended_ad_schedule([(1.0, 2.0)], [(0.0, 5.0)]), ([1.0], []))

    def test_long_description_holds_where_speech_resumes(self):
        self.assertEqual(timing.extended_ad_schedule([(0.5, 3.0)], [(0.0, 2.0)]), ([0.5], [(2.0, 1.5)]))

    def test_next_description_waits_and_shifts(self):
        starts, pauses = timing.extended_ad_schedule([(0.5, 3.0), (2.1, 1.0)], [(0.0, 2.0), (4.0, 10.0)])
        self.assertEqual(pauses, [(2.0, 1.5), (2.3, 1.0)])
        self.assertEqual(starts, [0.5, 3.8])

    def test_description_over_speech_holds_immediately(self):
        self.assertEqual(timing.extended_ad_schedule([(3.0, 2.0)], [(0.0, 1.0)]), ([3.0], [(3.0, 2.0)]))


if __name__ == "__main__":
    unittest.main()

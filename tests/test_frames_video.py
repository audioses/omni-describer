"""Frames backend: segments, frame times, reply parsing, partial results (no ffmpeg, no network)."""
import importlib.util
import json
import sys
import types
import unittest
from unittest import mock

if importlib.util.find_spec("wx") is None:  # i18n_setup needs wx; gettext passthrough is enough here
    _i18n = types.ModuleType("audio_describer.i18n_setup")
    _i18n._ = lambda s: s
    sys.modules.setdefault("audio_describer.i18n_setup", _i18n)

try:
    from audio_describer.core import frames_video
    from audio_describer.core.gemini_helpers import GeminiAPIError
except ImportError:  # app dependencies missing
    frames_video = None


@unittest.skipIf(frames_video is None, "app dependencies not installed")
class FramesVideoTest(unittest.TestCase):
    def test_segments_cover_the_video(self):
        segs = frames_video._segments(60)
        self.assertEqual(segs[0][0], 0)
        self.assertEqual(segs[-1][1], 60)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(segs, segs[1:])))

    def test_frame_times_capped(self):
        times, _step = frames_video._frame_times(0, 100)
        self.assertLessEqual(len(times), frames_video.MAX_FRAMES)

    def test_parse_clamps_and_lasts_the_time_to_say_it(self):
        raw = json.dumps({"audio_descriptions": [
            {"start_sec": 3, "description_text": "A door opens."},   # before the segment: clamped
            {"start_sec": 12, "description_text": "She smiles."},   # not stretched to a pause end
            {"start_sec": "x", "description_text": "bad"},
            {"start_sec": 20, "description_text": ""}],
            "character_glossary": [{"id": "woman", "description": "A woman."}, {"description": "no id"}]})
        descs, glossary = frames_video.parse_segment(raw, 10, 35)
        self.assertEqual([d[0] for d in descs], [10, 12])
        self.assertAlmostEqual(descs[1][1], 12 + frames_video._speech_seconds("She smiles."))
        self.assertEqual([g["id"] for g in glossary], ["woman"])

    def test_parse_invalid_reply_is_a_failure(self):
        for raw in ("not json", "[]", '{"audio_descriptions": "x"}', None, "{}", '{"note": 1}'):
            with self.assertRaises(frames_video.SegmentFailed):
                frames_video.parse_segment(raw, 0, 25)

    def test_parse_empty_list_is_valid(self):
        self.assertEqual(frames_video.parse_segment('{"audio_descriptions": []}', 0, 25), ([], []))

    def test_sequential_never_overlaps(self):
        D = frames_video.timing.Description
        out = frames_video.sequential([D(5, 9, "b"), D(1, 6, "a"), D(5.5, 7, "c")])
        self.assertEqual([d[2] for d in out], ["a", "b", "c"])
        self.assertTrue(all(nxt[0] > cur[1] for cur, nxt in zip(out, out[1:])))
        self.assertAlmostEqual(out[1][1] - out[1][0], 4)

    def _describe(self, outcomes, segments=4, frames=None):
        reply = json.dumps({"audio_descriptions": [{"start_sec": 1, "description_text": "x"}]})
        effects = [reply if r == "ok" else r for r in outcomes]
        statuses = []
        with mock.patch.object(frames_video.os.path, "exists", return_value=True), \
             mock.patch.object(frames_video.video_processor, "FFMPEG_IS_AVAILABLE", True), \
             mock.patch.object(frames_video.video_processor, "get_video_duration", return_value=25 * segments), \
             mock.patch.object(frames_video.openai_vision, "settings", return_value=("u", "k", "m")), \
             mock.patch.object(frames_video.openai_vision, "chat", side_effect=effects) as chat, \
             mock.patch.object(frames_video, "_extract_frames", side_effect=frames,
                               return_value=[(0.0, "AAAA")]), \
             mock.patch.object(frames_video.prompts, "build_unified_prompts", return_value=("s", "u")) as build, \
             mock.patch.object(frames_video.config_model, "get_setting", return_value=False):
            try:
                return frames_video.describe_video("v.mp4", status=statuses.append), chat
            finally:
                self.statuses, self.build = statuses, build

    def _final_notices(self):
        return [s for s in self.statuses if isinstance(s, frames_video.app_state.Notice) and s.final]

    def test_failed_segment_keeps_the_others_and_says_so(self):
        (descs, _g), chat = self._describe(["ok", GeminiAPIError("busy"), "ok", "ok"])
        self.assertEqual(len(descs), 3)
        self.assertEqual(chat.call_count, 4)
        notices = self._final_notices()
        self.assertEqual(len(notices), 1)
        self.assertIn("00:25", notices[0])
        self.assertIn("busy", notices[0])

    def test_stops_after_failures_in_a_row_but_keeps_work(self):
        (descs, _g), chat = self._describe(["ok", GeminiAPIError("a"), GeminiAPIError("b"), "ok"])
        self.assertEqual(len(descs), 1)
        self.assertEqual(chat.call_count, 3)
        self.assertIn("01:40", self._final_notices()[0])  # everything up to the end is reported missing

    def test_bad_json_counts_as_a_failure(self):
        (descs, _g), chat = self._describe(["ok", "sorry, no", "prose {not json}", "ok"])
        self.assertEqual(len(descs), 1)
        self.assertEqual(chat.call_count, 3)
        self.assertTrue(self._final_notices())

    def test_frame_extraction_failure_counts(self):
        fail = frames_video.SegmentFailed("ffmpeg too old")
        (descs, _g), _chat = self._describe(["ok", "ok"], frames=[[(0.0, "A")], fail, [(50.0, "A")], fail])
        self.assertEqual(len(descs), 2)
        self.assertIn("ffmpeg too old", self._final_notices()[0])

    def test_nothing_described_gives_the_reason(self):
        fail = frames_video.SegmentFailed("ffmpeg too old")
        with self.assertRaises(GeminiAPIError) as ctx:
            self._describe([], frames=[fail, fail])
        self.assertIn("ffmpeg too old", str(ctx.exception))

    def test_first_segment_error_is_shown(self):
        with self.assertRaises(GeminiAPIError):
            self._describe([GeminiAPIError("bad key")])

    def test_no_translation_line_for_models_that_cannot_hear(self):
        self._describe(["ok"], segments=1)
        self.assertIs(self.build.call_args.kwargs.get("can_hear"), False)


if __name__ == "__main__":
    unittest.main()

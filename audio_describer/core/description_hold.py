# audio_describer/core/description_hold.py
"""Extended description in the player: hold the video while a long description is read.
No wx and no VLC import, so it can be unit-tested in CI."""
from contextlib import contextmanager


def overflow_seconds(text, time_left, words_per_minute):
    """How much longer than `time_left` the text takes to read (<= 0: it fits in the pause)."""
    return len(text.split()) * 60.0 / words_per_minute - time_left


class DescriptionHold:
    """One hold at a time: pending (the pause in the dialogue is not over yet), then held (video
    paused by us, will resume by itself). Any user action that moves or stops the video cancels it.

    get_player: returns the VLC player, or None once the window is closing.
    call_later(ms, function): wx.CallLater in the app."""

    def __init__(self, get_player, call_later):
        self._get_player = get_player
        self._call_later = call_later
        self._token = None
        self.held = False

    def schedule(self, delay_sec, hold_sec):
        """Pause the video in delay_sec, for hold_sec."""
        token = self._token = object()
        self.held = False

        def resume():
            if self._token is token:
                self.cancel()
                self._play()

        def hold():
            player = self._get_player()
            if self._token is token and player and player.is_playing():
                player.set_pause(1)
                self.held = True
                self._call_later(int(hold_sec * 1000), resume)

        self._call_later(max(0, int(delay_sec * 1000)), hold)

    def cancel(self):
        """Forget the pending or current hold. True if the video was held: to the user it was
        playing, so the caller decides whether to resume it."""
        was_held, self.held, self._token = self.held, False, None
        return was_held

    def cancel_and_resume(self):
        """After a seek: the hold belonged to the old position."""
        if self.cancel():
            self._play()

    @contextmanager
    def suspended(self):
        """While a dialog is open: a held video stays paused, and resumes when the dialog closes."""
        was_held = self.held and self.cancel()
        try:
            yield
        finally:
            if was_held:
                self._play()

    def _play(self):
        player = self._get_player()
        if player:
            player.play()

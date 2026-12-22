"""Clips said one after another, then what comes next: once Anki's player has nothing left,
or by the timeout when it never says so."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.lent import ClipQueue
from omnia.plugins.reviewing.voice_answer.listening.lent.playback import TIMEOUT_MS


class _Player:
    def __init__(self) -> None:
        self.played: list[list[str]] = []
        self.left = 0
        self.timers: list[tuple[int, object]] = []

    def play(self, paths: list[str]) -> None:
        self.played.append(paths)
        self.left = len(paths)

    def queue(self) -> ClipQueue:
        return ClipQueue(
            play=self.play,
            still_playing=lambda: self.left > 0,
            timer=lambda ms, cb: self.timers.append((ms, cb)),
        )


class TestClipQueue:
    def test_nothing_to_say_goes_on_at_once(self, gui_hooks):
        done: list[str] = []

        _Player().queue().play((), lambda: done.append("next"))

        assert done == ["next"]

    def test_it_goes_on_once_the_last_clip_has_ended(self, gui_hooks):
        player, done = _Player(), []
        queue = player.queue()
        queue.play(("a.mp3", "b.mp3"), lambda: done.append("next"))
        assert player.played == [["a.mp3", "b.mp3"]]

        player.left = 1
        gui_hooks.av_player_did_end_playing.fire(None)
        assert done == []
        player.left = 0
        gui_hooks.av_player_did_end_playing.fire(None)

        assert done == ["next"]
        # Once only, and the hook is let go.
        assert gui_hooks.av_player_did_end_playing.count() == 0
        gui_hooks.av_player_did_end_playing.fire(None)
        assert done == ["next"]

    def test_a_player_that_never_says_it_ended_times_out(self, gui_hooks):
        player, done = _Player(), []
        player.queue().play(("a.mp3",), lambda: done.append("next"))

        ((ms, timeout),) = player.timers
        timeout()  # type: ignore[operator]

        assert (ms, done) == (TIMEOUT_MS, ["next"])

    def test_the_timeout_is_per_clip_so_a_long_queue_plays_out(self, gui_hooks):
        player, done = _Player(), []
        player.queue().play(("a.mp3", "b.mp3"), lambda: done.append("next"))
        first = player.timers[0][1]

        player.left = 1
        gui_hooks.av_player_did_end_playing.fire(None)  # a.mp3 ended, b.mp3 plays on
        first()  # type: ignore[operator]  # the first clip's timer, run out
        assert done == []

        player.timers[-1][1]()  # type: ignore[operator]  # b.mp3 never says it ended
        assert (len(player.timers), done) == (2, ["next"])

    def test_cancelled_it_never_goes_on(self, gui_hooks):
        player, done = _Player(), []
        queue = player.queue()
        queue.play(("a.mp3",), lambda: done.append("next"))

        queue.cancel()
        assert gui_hooks.av_player_did_end_playing.count() == 0
        player.left = 0
        gui_hooks.av_player_did_end_playing.fire(None)
        player.timers[0][1]()  # type: ignore[operator]

        assert done == []

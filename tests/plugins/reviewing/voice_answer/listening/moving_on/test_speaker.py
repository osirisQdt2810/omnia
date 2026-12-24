"""The back's own clips and the page (:class:`BackSpeaker`), headless: the template's HTML5 audio
waits while one of them plays, and is dropped when the card goes.
"""

from __future__ import annotations

from omnia.core.reviewer.media_watch import MediaWatch
from omnia.plugins.reviewing.voice_answer.listening.moving_on.speaker import (
    PAGE_HOLD_S,
    PAGE_HOLDER,
    BackSpeaker,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge

_HOLD = MediaWatch.hold_script(PAGE_HOLD_S, PAGE_HOLDER)
_RELEASE = MediaWatch.release_script(PAGE_HOLDER)
_CANCEL = MediaWatch.cancel_script()


class _Bridge(FakeBridge):
    """Keeps what the page was told and what was played, in one order."""

    def __init__(self) -> None:
        super().__init__(side="answer")
        self.order: list[str] = []
        self.missing = False

    def eval(self, script: str) -> None:
        self.order.append(script)

    def play_file(self, path: str) -> None:
        if self.missing:
            raise OSError("no such file")
        self.order.append(path)


class TestThePageWaitsForTheClip:
    def test_it_is_held_before_the_clip_and_freed_as_it_ends(self):
        bridge = _Bridge()
        speaker = BackSpeaker(bridge)

        assert speaker.play("prompt.mp3")
        assert bridge.order == [_HOLD, "prompt.mp3"]
        speaker.free_page()
        speaker.free_page()  # only once: another holder's plays are not its own

        assert bridge.order == [_HOLD, "prompt.mp3", _RELEASE]

    def test_a_clip_that_cannot_play_frees_it(self):
        bridge = _Bridge()
        bridge.missing = True
        speaker = BackSpeaker(bridge)

        assert not speaker.play("prompt.mp3")

        assert bridge.order == [_HOLD, _RELEASE] and not speaker.speaking

    def test_a_press_that_stops_the_clip_frees_it(self):
        bridge = _Bridge()
        speaker = BackSpeaker(bridge)
        speaker.play("prompt.mp3")

        speaker.stop()

        assert bridge.order[-1] == _RELEASE and not speaker.speaking

    def test_leaving_the_card_drops_what_was_held(self):
        bridge = _Bridge()
        speaker = BackSpeaker(bridge)
        speaker.play("prompt.mp3")

        speaker.leave()

        assert _CANCEL in bridge.order and _RELEASE not in bridge.order

    def test_with_no_clip_the_page_is_left_alone(self):
        bridge = _Bridge()
        speaker = BackSpeaker(bridge)

        speaker.stop()
        speaker.leave()

        assert bridge.order == []

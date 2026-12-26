"""What Omnia still says once the microphone is open again (:class:`ReadingAloud`), by itself: its
steps in turn, and which late events move it on."""

from __future__ import annotations

from pathlib import Path

from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    ITEM,
    PAUSE,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.reading import (
    ReadingAloud,
)

_PAUSE, _WORD = Step(PAUSE, 200), Step(ITEM, text="calm")


class _Speaker:
    """Every clip is ready at once and plays, unless ``broken``."""

    def __init__(self) -> None:
        self.did: list[str] = []
        self.broken = False

    def make(self, step, _done, ready) -> None:
        ready(Path(f"{step.text}.mp3"))

    def play(self, path: str) -> bool:
        self.did.append(path)
        return not self.broken

    def stop(self) -> None:
        self.did.append("stop")

    def release(self) -> None:
        self.did.append("release")


class _Rig:
    def __init__(self) -> None:
        self.speaker = _Speaker()
        self.timers: list = []
        self.reading = ReadingAloud(
            self.speaker,
            done=DoneSetup,
            timer=lambda _ms, callback: self.timers.append(callback),
            here=lambda: True,
        )

    def tick(self) -> None:
        self.timers.pop(0)()


class TestTheRun:
    def test_after_the_clip_already_playing_each_step_in_turn(self):
        rig = _Rig()
        rig.reading.begin([_PAUSE, _WORD], said=True)
        assert rig.timers == [] and rig.reading.on

        rig.reading.clip_ended()
        rig.tick()
        assert rig.speaker.did == ["calm.mp3"] and rig.reading.on
        rig.reading.clip_ended()

        assert rig.speaker.did == ["calm.mp3", "release"] and not rig.reading.on

    def test_a_clip_that_cannot_play_is_passed_over(self):
        rig = _Rig()
        rig.speaker.broken = True

        rig.reading.begin([_WORD], said=False)

        assert not rig.reading.on

    def test_stopped_it_says_nothing_more(self):
        rig = _Rig()
        rig.reading.begin([_PAUSE, _WORD], said=False)

        rig.reading.stop()
        rig.tick()
        rig.reading.clip_ended()

        assert rig.speaker.did == ["stop", "release"]

    def test_handed_over_it_gives_back_what_was_not_said(self):
        rig = _Rig()
        rig.reading.begin([_PAUSE, _WORD, _PAUSE], said=False)

        assert rig.reading.hand_over() == [_WORD, _PAUSE]
        assert rig.speaker.did == [] and not rig.reading.on


class TestALateEnd:
    def test_a_stopped_clip_reported_ended_in_a_pause_does_not_shorten_it(self):
        rig = _Rig()
        rig.reading.begin([_PAUSE, _WORD], said=False)

        rig.reading.clip_ended()  # of the clip the learner cut, a moment ago

        assert rig.speaker.did == []
        rig.tick()
        assert rig.speaker.did == ["calm.mp3"]

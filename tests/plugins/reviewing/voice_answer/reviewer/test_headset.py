"""``HeadsetSession``: what the Bluetooth headset setting does over one review session, with
the devices, the clock, the timers, the kept stream and Anki's player faked."""

from __future__ import annotations

import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.core.intelligence.speech.audio.headset import AudioSettle
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.reviewer.headset import (
    PAGE_OWNER,
    HeadsetSession,
)

_HEADSET = "AeroPhones X2"


class _Probe:
    """Says which headset the microphone and the speakers are, and counts each look."""

    def __init__(self, shared: Optional[str] = _HEADSET) -> None:
        self.shared_value = shared
        self.asked: list[str] = []

    def shared(self, microphone: str = "") -> Optional[str]:
        self.asked.append(microphone)
        return self.shared_value


class _Keeper:
    """The stream kept open: counts its opens and closes; ``stop_with`` is Qt stopping it."""

    def __init__(self) -> None:
        self.active = False
        self.starts = 0
        self.stops = 0
        self.fail: Optional[Exception] = None
        self._stopped: Any = None

    def start(self, on_chunk, on_stopped) -> None:
        if self.fail is not None:
            raise self.fail
        on_chunk(b"\x00\x00")  # its sound goes nowhere
        self.starts += 1
        self.active = True
        self._stopped = on_stopped

    def stop(self) -> None:
        if self.active:
            self.stops += 1
        self.active = False

    def stop_with(self, why: str) -> None:
        self.active = False
        self._stopped(why)


class _Web:
    """The web injector: who registered a per-side script."""

    def __init__(self) -> None:
        self.dynamic: dict[str, dict[str, Any]] = {}

    def add_dynamic(self, owner: str, *, on_question=None, on_answer=None) -> None:
        self.dynamic[owner] = {"question": on_question, "answer": on_answer}

    def remove(self, owner: str) -> None:
        self.dynamic.pop(owner, None)


class _Clock:
    def __init__(self) -> None:
        self.now = 50.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def played(monkeypatch) -> Iterator[list]:
    """What Anki's player is asked to play (its wrap taken off after each test)."""
    import aqt.sound

    calls: list = []
    monkeypatch.setattr(aqt.sound.av_player, "play_tags", calls.append, raising=False)
    yield calls
    anki_compat.restore_audio_play(AudioSettle.OWNER)


@pytest.fixture
def space(tmp_path, played):
    clock = _Clock()
    return types.SimpleNamespace(
        clock=clock,
        settle=AudioSettle(
            tmp_path, clock=clock, tag=lambda path: ("tag", Path(path).name)
        ),
        keeper=_Keeper(),
        web=_Web(),
        js=[],
        timers=[],
        probe=_Probe(),
        played=played,
    )


def _session(space, mode: str, wait_s: float = 0.8) -> HeadsetSession:
    return HeadsetSession(
        mode,
        wait_s,
        lambda: "",
        settle=space.settle,
        keeper=space.keeper,
        web=space.web,
        run_js=space.js.append,
        timer=lambda ms, then: space.timers.append((ms, then)),
        probe=space.probe,
    )


def _play(clips: list) -> None:
    import aqt.sound

    aqt.sound.av_player.play_tags(clips)


class TestOff:
    def test_it_hooks_nothing_and_holds_nothing(self, space):
        session = _session(space, "off")

        session.mic_closed()
        _play(["correct.mp3"])

        assert session.hooks() == [] and session.settle is None
        assert space.played == [["correct.mp3"]]
        assert space.probe.asked == [] and space.keeper.starts == 0

    def test_the_default_session_is_off(self):
        assert HeadsetSession().hooks() == []

    def test_a_value_it_does_not_know_is_off(self, space):
        assert _session(space, "always").hooks() == []


class TestWaitForTheSwitch:
    def test_the_next_clip_waits_the_set_time_after_the_microphone_closes(self, space):
        session = _session(space, "wait", 0.8)
        session.on_side()

        session.mic_closed()
        space.clock.now += 0.2
        _play(["correct.mp3"])

        assert space.played == [[("tag", "settle-600ms.wav"), "correct.mp3"]]

    def test_a_clip_after_the_wait_plays_at_once(self, space):
        session = _session(space, "wait", 0.8)
        session.on_side()

        session.mic_closed()
        space.clock.now += 1.0
        _play(["card.mp3"])

        assert space.played == [["card.mp3"]]

    def test_the_wait_follows_the_setting(self, space):
        session = _session(space, "wait", 1.5)
        session.on_side()

        session.mic_closed()
        _play(["card.mp3"])

        assert space.played[0][0] == ("tag", "settle-1500ms.wav")

    def test_the_templates_own_audio_is_held_on_the_page_too(self, space):
        session = _session(space, "wait", 0.8)
        session.on_side()
        session.mic_closed()

        page = space.web.dynamic[PAGE_OWNER]["answer"]

        assert page(None).endswith("hold(800);")

    def test_a_new_side_drops_what_the_page_held_of_the_one_before(self, space):
        session = _session(space, "wait", 0.8)
        session.on_side()
        session.mic_closed()
        space.web.dynamic[PAGE_OWNER]["answer"](None)

        session.on_side()

        assert space.js == [
            "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.cancel(); }"
        ]

    def test_the_headset_is_looked_for_once_a_session(self, space):
        session = _session(space, "wait")

        for _side in range(4):
            session.on_side()

        assert space.probe.asked == [""]

    def test_two_devices_hold_nothing(self, space):
        space.probe.shared_value = ""
        session = _session(space, "wait")
        session.on_side()

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]] and space.web.dynamic == {}

    def test_devices_it_cannot_read_hold_nothing(self, space):
        space.probe.shared_value = None
        session = _session(space, "wait")
        session.on_side()

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]]

    def test_leaving_the_review_lets_go_of_everything(self, space):
        session = _session(space, "wait")
        session.on_side()
        session.mic_closed()

        session.end()
        _play(["card.mp3"])

        assert space.played == [["card.mp3"]] and space.web.dynamic == {}
        assert session.headset == ""

    def test_a_new_session_looks_again(self, space):
        session = _session(space, "wait")
        session.on_side()
        session.end()

        session.on_side()

        assert space.probe.asked == ["", ""]


class TestKeepTheMicOpen:
    def test_the_stream_opens_once_a_session_and_closes_on_leave(self, space):
        session = _session(space, "keep_open")

        for _side in range(5):
            session.on_side()
            session.mic_closed()  # a take's own stream closing changes nothing
        session.end()

        assert (space.keeper.starts, space.keeper.stops) == (1, 1)

    def test_the_takes_never_hold_the_audio(self, space):
        session = _session(space, "keep_open")
        session.on_side()
        space.clock.now += 5

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]]

    def test_the_first_cards_audio_waits_through_the_one_switch(self, space):
        session = _session(space, "keep_open", 0.8)

        session.on_side()
        _play(["question.mp3"])

        assert space.played == [[("tag", "settle-800ms.wav"), "question.mp3"]]

    def test_a_stream_qt_stopped_is_opened_again_a_few_times_at_most(self, space):
        session = _session(space, "keep_open")
        session.on_side()

        reopens = 0
        for _stop in range(5):
            space.keeper.stop_with("IOError")
            while space.timers:
                ms, then = space.timers.pop(0)
                assert ms == 1000
                reopens += 1
                then()

        assert reopens == 3 and space.keeper.starts == 4

    def test_a_stream_stopped_is_opened_again_on_the_next_side_too(self, space):
        session = _session(space, "keep_open")
        session.on_side()
        space.keeper.active = False

        session.on_side()

        assert space.keeper.starts == 2

    def test_a_stream_that_cannot_open_costs_the_keeping_only(self, space):
        space.keeper.fail = OSError("no microphone is connected")
        session = _session(space, "keep_open")

        session.on_side()
        _play(["question.mp3"])

        assert space.played == [["question.mp3"]]

    def test_two_devices_keep_nothing_open(self, space):
        space.probe.shared_value = ""
        session = _session(space, "keep_open")

        session.on_side()

        assert space.keeper.starts == 0


class TestBuiltFromTheSettings:
    @staticmethod
    def _settings(mode: str) -> Any:
        return types.SimpleNamespace(bluetooth_headset=mode, headset_wait_seconds=0.8)

    def test_off_builds_one_that_does_nothing(self, tmp_path):
        session = HeadsetSession.of(self._settings("off"), None, None, None, tmp_path)

        assert session.hooks() == [] and session.settle is None

    def test_wait_hooks_the_sides_and_the_reviewer_closing(self, tmp_path):
        bridge = types.SimpleNamespace(eval=lambda _js: None, single_shot=None)

        session = HeadsetSession.of(
            self._settings("wait"), None, bridge, _Web(), tmp_path
        )

        assert [hook for hook, _callback in session.hooks()] == [
            "reviewer_will_play_question_sounds",
            "reviewer_will_play_answer_sounds",
            "reviewer_will_end",
        ]
        assert session.settle is not None

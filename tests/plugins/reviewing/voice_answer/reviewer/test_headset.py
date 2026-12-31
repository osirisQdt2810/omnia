"""``HeadsetSession``: what the Bluetooth headset setting does over one review session, with
the devices, the speakers' profile, the clock, the timers, the kept stream and Anki's player
faked."""

from __future__ import annotations

import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.core.intelligence.speech.audio.headset import (
    AudioEndpoint,
    AudioSettle,
    OutputState,
)
from omnia.core.intelligence.speech.audio.headset.switch import MARGIN_S
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.reviewer.headset import (
    PAGE_OWNER,
    HeadsetSession,
    QuietSound,
)

_HEADSET = "AeroPhones X2"
_SILENCE = ("tag", "settle-300s.wav")
_MUSIC = OutputState(AudioEndpoint("", uid="00-11:output"), rate=44_100.0)
_CALL = OutputState(AudioEndpoint("", uid="00-11:output"), rate=16_000.0)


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


class _Speakers:
    """The speakers' profile now, and the settle's polls, run by hand as time passes."""

    def __init__(self, clock: _Clock) -> None:
        self.clock = clock
        self.state: Optional[OutputState] = _MUSIC
        self.polls: list[Any] = []
        self.dropped: list[tuple[Any, bool]] = []

    def output(self) -> Optional[OutputState]:
        return self.state

    def timer(self, _ms: int, then) -> None:
        self.polls.append(then)

    def drop(self, tag: Any, playing: bool) -> None:
        self.dropped.append((tag, playing))

    def wait(self, seconds: float, steps: int = 4) -> None:
        for _step in range(steps):
            self.clock.now += seconds / steps
            due, self.polls = self.polls, []
            for then in due:
                then()


@pytest.fixture
def played(monkeypatch) -> Iterator[list]:
    """What Anki's player is asked to play (its wrap taken off after each test)."""
    import aqt.sound

    calls: list = []
    monkeypatch.setattr(aqt.sound.av_player, "play_tags", calls.append, raising=False)
    monkeypatch.setattr(anki_compat, "subscribe_hook", lambda *_a: None)
    monkeypatch.setattr(anki_compat, "unsubscribe_hook", lambda *_a: None)
    yield calls
    anki_compat.restore_audio_play(AudioSettle.OWNER)


@pytest.fixture
def space(tmp_path, played):
    clock = _Clock()
    speakers = _Speakers(clock)
    return types.SimpleNamespace(
        clock=clock,
        speakers=speakers,
        settle=AudioSettle(
            tmp_path,
            speakers.timer,
            output=speakers.output,
            clock=clock,
            tag=lambda path: ("tag", Path(path).name),
            drop=speakers.drop,
        ),
        keeper=_Keeper(),
        web=_Web(),
        js=[],
        timers=[],
        probe=_Probe(),
        played=played,
    )


def _session(space, mode: str) -> HeadsetSession:
    return HeadsetSession(
        mode,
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


class TestBeforeTheFeatureIsOn:
    def test_the_session_it_starts_with_hooks_nothing_and_holds_nothing(self, space):
        session = HeadsetSession()

        session.mic_closed()
        _play(["correct.mp3"])

        assert session.hooks() == [] and session.settle is None
        assert space.played == [["correct.mp3"]]


class TestTheHeadsetKeptPlaying:
    def test_it_plays_from_the_first_side_and_on_every_page_until_the_session_ends(
        self, space
    ):
        session = _session(space, "wait")

        session.on_side()
        assert space.js == [QuietSound.start()]
        page = space.web.dynamic[PAGE_OWNER]
        assert page["question"](None) == page["answer"](None) == QuietSound.start()

        session.end()
        session.end()
        assert space.js == [QuietSound.start(), QuietSound.stop()]

    def test_the_microphone_kept_open_needs_no_silent_sound(self, space):
        session = _session(space, "keep_open")

        session.on_side()

        assert QuietSound.start() not in space.js
        assert QuietSound.start() not in space.web.dynamic[PAGE_OWNER]["answer"](None)

    def test_two_devices_play_nothing(self, space):
        space.probe.shared_value = ""
        session = _session(space, "wait")

        session.on_side()
        session.end()

        assert space.js == []

    def test_the_cards_audio_watcher_never_hears_it(self):
        # An <audio> element would be followed as the card's own, and never end.
        assert "new Audio(" not in QuietSound.start()
        assert "createElement" not in QuietSound.start()


class TestWaitForTheSwitch:
    def test_the_next_clip_waits_until_the_headset_is_back_then_plays(self, space):
        session = _session(space, "wait")
        session.on_side()
        space.speakers.state = _CALL

        session.mic_closed()
        _play(["correct.mp3"])
        space.speakers.wait(2.0)

        assert space.played == [[_SILENCE, "correct.mp3"]]
        assert space.speakers.dropped == []

        space.speakers.state = _MUSIC
        space.speakers.wait(MARGIN_S + 0.1)

        # The silence is cut: the verdict plays the moment the switch is over.
        assert space.speakers.dropped == [(_SILENCE, False)]

    def test_with_no_switch_seen_the_clip_plays_at_once(self, space):
        session = _session(space, "wait")
        session.on_side()

        session.mic_closed()  # the speakers never left their music profile
        _play(["card.mp3"])

        assert space.played == [["card.mp3"]]

    def test_the_templates_own_audio_is_held_on_the_page_until_then(self, space):
        session = _session(space, "wait")
        session.on_side()
        space.speakers.state = _CALL
        session.mic_closed()

        page = space.web.dynamic[PAGE_OWNER]["answer"]

        assert page(None).endswith('hold(300000, "audio_settle");')
        space.speakers.state = _MUSIC
        space.speakers.wait(MARGIN_S + 0.1)
        assert space.js == [QuietSound.start(), AudioSettle.page_release()]

    def test_a_new_side_drops_what_the_page_held_of_the_one_before(self, space):
        session = _session(space, "wait")
        session.on_side()
        space.speakers.state = _CALL
        session.mic_closed()
        space.web.dynamic[PAGE_OWNER]["answer"](None)

        session.on_side()

        assert space.js == [
            QuietSound.start(),
            "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.cancel(); }",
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
        space.speakers.state = _CALL

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]] and space.web.dynamic == {}

    def test_devices_it_cannot_read_hold_nothing(self, space):
        space.probe.shared_value = None
        session = _session(space, "wait")
        session.on_side()
        space.speakers.state = _CALL

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]]

    def test_leaving_the_review_lets_go_of_everything(self, space):
        session = _session(space, "wait")
        session.on_side()
        space.speakers.state = _CALL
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
        space.speakers.state = _CALL
        space.speakers.wait(5)

        session.mic_closed()
        _play(["correct.mp3"])

        assert space.played == [["correct.mp3"]]

    def test_the_first_cards_audio_waits_through_the_one_switch(self, space):
        session = _session(space, "keep_open")

        session.on_side()
        _play(["question.mp3"])
        space.speakers.wait(0.6)
        space.speakers.state = _CALL
        space.speakers.wait(MARGIN_S + 0.1)

        assert space.played == [[_SILENCE, "question.mp3"]]
        assert space.speakers.dropped == [(_SILENCE, False)]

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
        return types.SimpleNamespace(bluetooth_headset=mode)

    _BRIDGE = types.SimpleNamespace(eval=lambda _js: None, single_shot=None)

    def test_wait_hooks_the_sides_and_the_reviewer_closing_only(self, tmp_path):
        session = HeadsetSession.of(
            self._settings("wait"), None, self._BRIDGE, _Web(), tmp_path
        )

        # Anki's player is hooked only once a session finds a shared headset.
        assert [hook for hook, _callback in session.hooks()] == [
            "reviewer_will_play_question_sounds",
            "reviewer_will_play_answer_sounds",
            "reviewer_will_end",
        ]
        assert session.settle is not None

    @pytest.mark.parametrize("stored", ["off", "always", ""])
    def test_any_other_stored_value_waits_for_the_switch(self, tmp_path, stored):
        session = HeadsetSession.of(
            self._settings(stored), None, self._BRIDGE, _Web(), tmp_path
        )

        assert session.settle is not None and len(session.hooks()) == 3


class _Outputs:
    """Says why a microphone may not listen over the speakers, and what it was asked with."""

    def __init__(self, why: Optional[str]) -> None:
        self.why = why
        self.asked: list[tuple[str, bool]] = []

    def listen_over(self, microphone: str = "", kept_open: bool = False):
        self.asked.append((microphone, kept_open))
        return self.why


class TestListeningOverTheAudio:
    """The gate of TODO 77, read as each back is shown."""

    @pytest.mark.parametrize(
        ("why", "may"),
        [("", True), ("speakers", False), ("unknown", False), ("switches", False)],
    )
    def test_only_headphones_that_switch_nothing(self, why, may):
        outputs = _Outputs(why)
        session = HeadsetSession("wait", lambda: "Desk Mic", probe=outputs)

        assert session.private_output() is may
        assert outputs.asked == [("Desk Mic", False)]

    def test_devices_that_cannot_be_read_never(self):
        assert HeadsetSession("wait", probe=_Outputs(None)).private_output() is False

    def test_keep_the_mic_open_tells_the_probe_nothing_switches(self):
        outputs = _Outputs("")
        session = HeadsetSession("keep_open", lambda: "", probe=outputs)

        session.private_output()

        assert outputs.asked == [("", True)]

    def test_it_is_read_afresh_each_time(self):
        outputs = _Outputs("")
        session = HeadsetSession("wait", probe=outputs)

        assert session.private_output() is True
        outputs.why = "speakers"
        assert session.private_output() is False

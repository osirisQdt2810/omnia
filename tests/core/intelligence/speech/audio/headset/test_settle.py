"""``AudioSettle``: after a headset starts switching, the next audio waits until the switch is
seen over (a fake clock stands in for time, a fake timeline of the speakers for the system, a
fake player for Anki's)."""

from __future__ import annotations

import io
import logging
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Optional

import pytest

from omnia.core.intelligence.speech.audio.headset import (
    AudioEndpoint,
    AudioSettle,
    OutputState,
)
from omnia.core.intelligence.speech.audio.headset.settle import POLL_MS
from omnia.core.intelligence.speech.audio.headset.switch import (
    CAP_S,
    FALLBACK_S,
    MARGIN_S,
)

_MAC = "00-11-22-33-44-55:output"
_MUSIC = OutputState(AudioEndpoint("", uid=_MAC), rate=44_100.0)
_CALL = OutputState(AudioEndpoint("", uid=_MAC), rate=16_000.0)


class _Clock:
    """Seconds that move only when a test says so."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


class _Machine:
    """The speakers, a one-shot timer run by hand, and Anki's player's drops."""

    def __init__(self, clock: _Clock) -> None:
        self.clock = clock
        self.state: Optional[OutputState] = _MUSIC
        self.reads = 0
        self.due: list[tuple[float, Callable[[], None]]] = []
        self.dropped: list[tuple[object, bool]] = []
        self.settled = 0

    def output(self) -> Optional[OutputState]:
        self.reads += 1
        return self.state

    def timer(self, ms: int, callback: Callable[[], None]) -> None:
        self.due.append((self.clock.now + ms / 1000, callback))

    def drop(self, tag: object, playing: bool) -> None:
        self.dropped.append((tag, playing))

    def run(self, seconds: float) -> None:
        """Let ``seconds`` pass, the timer firing on time; the speakers as they are."""
        end = self.clock.now + seconds
        while self.due and min(at for at, _cb in self.due) <= end + 1e-9:
            self.due.sort(key=lambda item: item[0])
            at, callback = self.due.pop(0)
            self.clock.now = max(self.clock.now, at)
            callback()
        self.clock.now = end


def _tag(path: str) -> tuple[str, str]:
    """A sound tag a test can read: the file's name."""
    return ("tag", Path(path).name)


@pytest.fixture
def machine() -> _Machine:
    return _Machine(_Clock())


@pytest.fixture(autouse=True)
def _hooks(monkeypatch) -> list:
    """Anki's hooks it subscribes to, recorded instead."""
    from omnia.core.system import anki_compat

    subscribed: list = []
    monkeypatch.setattr(
        anki_compat, "subscribe_hook", lambda hook, _cb: subscribed.append(hook)
    )
    monkeypatch.setattr(
        anki_compat, "unsubscribe_hook", lambda hook, _cb: subscribed.remove(hook)
    )
    return subscribed


@pytest.fixture
def settle(tmp_path, machine, monkeypatch) -> AudioSettle:
    from omnia.core.system import anki_compat

    monkeypatch.setattr(anki_compat, "wrap_audio_play", lambda *_a: None)
    monkeypatch.setattr(anki_compat, "restore_audio_play", lambda *_a: None)
    held = AudioSettle(
        tmp_path / "voice_answer",
        machine.timer,
        output=machine.output,
        clock=machine.clock,
        tag=_tag,
        drop=machine.drop,
    )

    def told() -> None:
        machine.settled += 1

    held.when_settled(told)
    held.install()  # the speakers, read now, are in their music profile
    return held


def _seconds(path: Path) -> float:
    with wave.open(io.BytesIO(path.read_bytes())) as clip:
        return clip.getnframes() / clip.getframerate()


class TestTheWaitAfterATake:
    def test_it_holds_until_the_music_rate_is_back_then_the_margin(
        self, settle, machine
    ):
        machine.state = _CALL
        settle.mic_closed()
        played = settle.settled(["correct.mp3"])
        machine.run(2.3)

        assert played == [("tag", "settle-300s.wav"), "correct.mp3"]
        assert machine.dropped == []

        machine.state = _MUSIC
        machine.run(POLL_MS / 1000)
        machine.run(MARGIN_S - 0.01)
        assert machine.dropped == []

        machine.run(POLL_MS / 1000)
        # Cut the moment the hold ends: taken out of the queue (it is not playing yet).
        assert machine.dropped == [(("tag", "settle-300s.wav"), False)]
        assert machine.settled == 1
        assert settle.remaining() == 0.0

    def test_the_silence_playing_is_stopped_so_the_clip_starts(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()
        silence, _clip = settle.settled(["correct.mp3"])
        settle.clip_started(silence)
        machine.state = _MUSIC
        machine.run(MARGIN_S + 0.1)

        assert machine.dropped == [(silence, True)]

    def test_the_silence_outlasts_the_longest_hold(self, settle, machine, tmp_path):
        machine.state = _CALL
        settle.mic_closed()
        settle.settled(["clip"])

        assert _seconds(tmp_path / "voice_answer" / "settle-300s.wav") == CAP_S

    def test_with_no_switch_seen_nothing_waits(self, settle, machine):
        settle.mic_closed()  # the speakers never left their music profile

        assert settle.settled(["clip"]) == ["clip"]
        assert settle.page_hold() == ""
        assert machine.due == []

    def test_it_holds_five_minutes_at_most(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()
        settle.settled(["clip"])
        machine.run(CAP_S - 1)
        assert machine.dropped == []

        machine.run(1 + POLL_MS / 1000)

        assert len(machine.dropped) == 1
        assert settle.remaining() == 0.0
        assert machine.due == []

    def test_the_callers_list_is_never_changed(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()
        own = ["card-audio"]

        settle.settled(own)

        # Often a card's own cached tags: a later replay click indexes them.
        assert own == ["card-audio"]

    def test_nothing_to_play_is_left_as_it_is(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()

        assert settle.settled([]) == []


class TestNothingToRead:
    def test_it_waits_the_fixed_time(self, tmp_path, machine, monkeypatch, caplog):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "wrap_audio_play", lambda *_a: None)
        machine.state = None
        held = AudioSettle(
            tmp_path,
            machine.timer,
            output=machine.output,
            clock=machine.clock,
            tag=_tag,
            drop=machine.drop,
        )
        held.install()
        with caplog.at_level(logging.INFO):
            held.mic_closed()
            held.settled(["clip"])
            held.mic_closed()

        assert held.remaining() == pytest.approx(FALLBACK_S)
        machine.run(FALLBACK_S + POLL_MS / 1000)
        assert len(machine.dropped) == 1
        # Said once, however many switches follow.
        assert caplog.text.count("cannot be read here") == 1


class TestALeadInPutFirstByAFeature:
    def test_a_list_that_starts_with_it_is_not_held_twice(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()
        sounds = [*settle.lead_in(), "verdict", "pause"]

        assert settle.settled(sounds) is sounds

    def test_nothing_is_held_with_nothing_left(self, settle):
        assert settle.lead_in() == []

    def test_a_silence_that_cannot_be_written_costs_the_hold_only(
        self, tmp_path, machine, monkeypatch
    ):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "wrap_audio_play", lambda *_a: None)
        blocked = tmp_path / "file"
        blocked.write_text("not a folder")
        held = AudioSettle(
            blocked / "cache",
            machine.timer,
            output=machine.output,
            clock=machine.clock,
            tag=_tag,
        )
        held.install()
        machine.state = _CALL
        held.mic_closed()

        assert held.settled(["clip"]) == ["clip"]


class TestTheTemplatesOwnAudio:
    def test_the_page_holds_it_by_name_until_the_hold_ends(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()

        assert settle.page_hold().endswith(
            f'hold({round(CAP_S * 1000)}, "audio_settle");'
        )
        assert settle.page_release().endswith('release("audio_settle"); }')

    def test_nothing_is_held_once_settled(self, settle):
        assert settle.page_hold() == ""


class TestTheMicrophoneKeptOpen:
    def test_the_first_audio_waits_for_the_call_profile(self, settle, machine):
        settle.mic_opened()
        settle.settled(["question.mp3"])
        machine.run(0.7)
        assert machine.dropped == []

        machine.state = _CALL
        machine.run(MARGIN_S + 0.1)

        assert len(machine.dropped) == 1


class TestAnkisPlayer:
    @pytest.fixture
    def player(self, monkeypatch):
        import aqt.sound

        from omnia.core.system import anki_compat

        played: list = []
        monkeypatch.setattr(
            aqt.sound.av_player, "play_tags", played.append, raising=False
        )
        yield played
        anki_compat.restore_audio_play(AudioSettle.OWNER)

    def test_installed_every_play_goes_through_it_and_uninstalled_none_does(
        self, tmp_path, machine, player
    ):
        import aqt.sound

        held = AudioSettle(
            tmp_path,
            machine.timer,
            output=machine.output,
            clock=machine.clock,
            tag=_tag,
        )
        held.install()
        held.install()  # idempotent: one wrap
        machine.state = _CALL
        held.mic_closed()
        aqt.sound.av_player.play_tags(["correct.mp3"])
        held.uninstall()
        aqt.sound.av_player.play_tags(["again.mp3"])

        assert player == [[("tag", "settle-300s.wav"), "correct.mp3"], ["again.mp3"]]

    def test_it_follows_the_players_clips_only_while_installed(
        self, tmp_path, machine, _hooks, player
    ):
        held = AudioSettle(tmp_path, machine.timer, output=machine.output, tag=_tag)
        held.install()
        assert _hooks == ["av_player_will_play", "av_player_did_end_playing"]

        held.uninstall()
        assert _hooks == []

    def test_uninstalled_a_switch_still_watched_is_forgotten(self, settle, machine):
        machine.state = _CALL
        settle.mic_closed()
        silence, _clip = settle.settled(["clip"])
        settle.clip_started(silence)
        settle.uninstall()
        machine.run(1.0)

        assert settle.remaining() == 0.0
        # The silence playing is cut at once, never left to run its five minutes.
        assert machine.dropped == [(silence, True)]
        assert machine.settled == 0

    def test_before_it_is_installed_a_switch_holds_nothing(self, tmp_path, machine):
        held = AudioSettle(tmp_path, machine.timer, output=machine.output)
        machine.state = _CALL
        held.mic_closed()

        assert held.remaining() == 0.0

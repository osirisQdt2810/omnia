"""``AudioSettle``: after a headset starts switching, the next audio waits for what is left of
the wait (a fake clock stands in for time, a fake player for Anki's)."""

from __future__ import annotations

import io
import wave
from pathlib import Path

import pytest

from omnia.core.intelligence.speech.audio.headset import AudioSettle


class _Clock:
    """Seconds that move only when a test says so."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def _tag(path: str) -> tuple[str, str]:
    """A sound tag a test can read: the file's name."""
    return ("tag", Path(path).name)


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def settle(tmp_path, clock) -> AudioSettle:
    held = AudioSettle(tmp_path / "voice_answer", clock=clock, tag=_tag)
    held.wait(0.8)
    return held


def _seconds(path: Path) -> float:
    with wave.open(io.BytesIO(path.read_bytes())) as clip:
        return clip.getnframes() / clip.getframerate()


class TestTheWait:
    def test_the_next_clip_waits_the_whole_wait_right_after_a_switch(
        self, settle, tmp_path
    ):
        settle.switched()

        played = settle.settled(["correct.mp3"])

        assert played == [("tag", "settle-800ms.wav"), "correct.mp3"]
        assert _seconds(tmp_path / "voice_answer" / "settle-800ms.wav") == 0.8

    def test_it_waits_only_what_is_left_rounded_up_to_a_tenth(self, settle, clock):
        settle.switched()
        clock.now += 0.33

        assert settle.settled(["clip"])[0] == ("tag", "settle-500ms.wav")

    def test_a_tenth_left_exactly_is_that_tenth(self, settle, clock):
        settle.switched()
        clock.now += 0.3  # 0.5 left, give or take a float's error

        assert settle.settled(["clip"])[0] == ("tag", "settle-500ms.wav")

    def test_once_the_wait_is_over_the_clip_plays_at_once(self, settle, clock):
        settle.switched()
        clock.now += 0.8

        assert settle.settled(["clip"]) == ["clip"]
        assert settle.remaining() == 0.0

    def test_with_no_switch_nothing_waits(self, settle):
        assert settle.settled(["clip"]) == ["clip"]

    def test_a_wait_of_zero_holds_nothing(self, settle):
        settle.wait(0)
        settle.switched()

        assert settle.settled(["clip"]) == ["clip"]

    def test_the_callers_list_is_never_changed(self, settle):
        settle.switched()
        own = ["card-audio"]

        settle.settled(own)

        # Often a card's own cached tags: a later replay click indexes them.
        assert own == ["card-audio"]

    def test_nothing_to_play_is_left_as_it_is(self, settle):
        settle.switched()

        assert settle.settled([]) == []


class TestALeadInPutFirstByAFeature:
    def test_a_list_that_starts_with_it_is_not_held_twice(self, settle):
        settle.switched()
        sounds = [*settle.lead_in(), "verdict", "pause"]

        assert settle.settled(sounds) is sounds

    def test_nothing_is_held_with_nothing_left(self, settle):
        assert settle.lead_in() == []

    def test_a_silence_that_cannot_be_written_costs_the_wait_only(
        self, tmp_path, clock
    ):
        blocked = tmp_path / "file"
        blocked.write_text("not a folder")
        held = AudioSettle(blocked / "cache", clock=clock, tag=_tag)
        held.wait(0.8)
        held.switched()

        assert held.settled(["clip"]) == ["clip"]


class TestTheTemplatesOwnAudio:
    def test_the_page_holds_it_for_what_is_left(self, settle, clock):
        settle.switched()
        clock.now += 0.3

        assert settle.page_hold().endswith("hold(500);")

    def test_nothing_is_held_once_settled(self, settle):
        assert settle.page_hold() == ""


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
        self, settle, player
    ):
        import aqt.sound

        settle.install()
        settle.install()  # idempotent: one wrap
        settle.switched()
        aqt.sound.av_player.play_tags(["correct.mp3"])
        settle.uninstall()
        aqt.sound.av_player.play_tags(["again.mp3"])

        assert player == [[("tag", "settle-800ms.wav"), "correct.mp3"], ["again.mp3"]]

    def test_uninstalled_a_switch_still_pending_is_forgotten(self, settle):
        settle.switched()
        settle.uninstall()

        assert settle.remaining() == 0.0

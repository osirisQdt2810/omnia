"""Robust: a loud frame is voice only when it is voice-coloured and its level moves."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import Strictness, VoiceScore
from omnia.core.intelligence.speech.listening.activity.robust import SHAPE_FRAMES
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    ROBUST,
    Endpointing,
    NoiseHandling,
)
from omnia.core.intelligence.speech.listening.features import (
    SILENCE_DB,
    FrameFeatures,
    SpectralShape,
)

ROOM = -60.0
VOICE_SHAPE = SpectralShape(voice_ratio=0.95, flatness=0.05)
HISS_SHAPE = SpectralShape(voice_ratio=0.4, flatness=0.6)


def _score(strictness: str = MEDIUM, sensitivity: str = MEDIUM) -> VoiceScore:
    return VoiceScore.build(
        Endpointing(
            sensitivity=sensitivity,
            noise=NoiseHandling(mode=ROBUST, strictness=strictness),
        )
    )


class TestTheCues:
    def test_a_quiet_frame_is_never_voice(self):
        assert not _score().voiced(
            FrameFeatures(-58.0, VOICE_SHAPE), ROOM, holding=True
        )

    def test_a_loud_voice_coloured_frame_is_voice(self):
        assert _score().voiced(FrameFeatures(-22.0, VOICE_SHAPE), ROOM, holding=False)

    def test_a_loud_hiss_is_not_once_averaged(self):
        score = _score()
        for _ in range(SHAPE_FRAMES):
            heard = score.voiced(FrameFeatures(-30.0, HISS_SHAPE), ROOM, holding=True)

        assert heard is False

    def test_a_level_that_holds_still_becomes_noise(self):
        score = _score()
        window = Strictness.of(MEDIUM).steady_ms // 20
        heard = [
            score.voiced(FrameFeatures(-30.0 + (at % 2) * 0.5), ROOM, holding=True)
            for at in range(window + 1)
        ]

        assert heard[0] is True and heard[-1] is False

    def test_a_moving_level_stays_voice(self):
        score = _score(HIGH)
        heard = [
            score.voiced(FrameFeatures(-22.0 - (at % 10) * 1.5), ROOM, holding=True)
            for at in range(200)
        ]

        assert all(heard)

    def test_without_a_spectrum_only_the_level_cues_judge(self):
        assert _score().voiced(FrameFeatures(-22.0), ROOM, holding=False)

    def test_it_reads_the_spectrum_and_its_floor_keeps_learning(self):
        assert VoiceScore.needs_spectrum and VoiceScore.learns_floor_during_speech


class TestAgainstTheRoom:
    """ADR-117: voice-likeness judged against the room's level and colour (SNR-aware)."""

    FAN = SpectralShape(voice_ratio=0.5, flatness=0.6)
    #: A far voice 6 dB over that fan: flatter and more spread than High allows on its own.
    MIXTURE = SpectralShape(voice_ratio=0.70, flatness=0.40)
    FAN_DB = -50.0
    FAR_DB = -44.0

    def test_high_refuses_the_mixture_judged_alone(self):
        score = _score(HIGH, sensitivity=HIGH)
        for _ in range(SHAPE_FRAMES):
            heard = score.voiced(
                FrameFeatures(self.FAR_DB, self.MIXTURE), self.FAN_DB, holding=False
            )

        assert heard is False

    def test_with_the_fan_learnt_the_voice_inside_it_counts(self):
        score = _score(HIGH, sensitivity=HIGH)
        for _ in range(20):
            score.room(FrameFeatures(self.FAN_DB, self.FAN))
        for _ in range(SHAPE_FRAMES):
            heard = score.voiced(
                FrameFeatures(self.FAR_DB, self.MIXTURE), self.FAN_DB, holding=False
            )

        assert heard is True

    def test_a_voice_low_over_the_floor_is_not_asked_to_move_more_than_it_can(self):
        # 8 dB over the floor, moving 4.4 dB: steady by High's 5 dB, not by its height.
        score = _score(HIGH, sensitivity=HIGH)
        heard = [
            score.voiced(
                FrameFeatures(-44.0 - (at % 5) * 1.1, VOICE_SHAPE), -52.0, holding=True
            )
            for at in range(100)
        ]

        assert all(heard)

    def test_digital_silence_is_left_out_of_every_cue(self):
        score = _score(HIGH)
        score.room(FrameFeatures(SILENCE_DB, HISS_SHAPE))

        assert not score.voiced(FrameFeatures(SILENCE_DB), ROOM, holding=True)
        assert not score._room.known


class TestStrictness:
    def test_stricter_is_stricter_on_every_cue(self):
        low, medium, high = (Strictness.of(v) for v in (LOW, MEDIUM, HIGH))

        assert low.max_flatness > medium.max_flatness > high.max_flatness
        assert low.min_voice_ratio < medium.min_voice_ratio < high.min_voice_ratio
        assert low.steady_ms > medium.steady_ms > high.steady_ms

    def test_an_unknown_strictness_reads_as_medium(self):
        assert Strictness.of("extreme") == Strictness.of(MEDIUM)

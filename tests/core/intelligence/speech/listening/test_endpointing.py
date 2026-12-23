"""The endpointing parameters: from the settings, and what each sensitivity means."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    ROBUST,
    STANDARD,
    Endpointing,
    NoiseHandling,
    sensitivity,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings


class TestFromTheSettings:
    def test_the_defaults(self):
        # The minimum speech length moved to each VoiceActivity (ADR-122), so Endpointing no
        # longer carries it.
        settings = VoiceAnswerSettings()

        assert Endpointing.from_settings(settings) == Endpointing(
            start_timeout_ms=6000,
            end_silence_ms=round(settings.end_silence_seconds * 1000),
            max_speech_ms=60_000,
            sensitivity=MEDIUM,
            calibration_ms=300,
        )

    def test_seconds_become_milliseconds(self):
        settings = VoiceAnswerSettings(
            start_timeout_seconds=2.5, end_silence_seconds=0.7, max_duration_seconds=15
        )

        timing = Endpointing.from_settings(settings)

        assert (
            timing.start_timeout_ms,
            timing.end_silence_ms,
            timing.max_speech_ms,
        ) == (
            2500,
            700,
            15_000,
        )


class TestSensitivity:
    def test_more_sensitive_needs_less_above_the_floor(self):
        floor = -60.0

        assert (
            sensitivity(HIGH).start_db(floor)
            < sensitivity(MEDIUM).start_db(floor)
            < sensitivity(LOW).start_db(floor)
        )

    def test_a_dead_silent_room_does_not_make_a_breath_speech(self):
        assert sensitivity(MEDIUM).start_db(-90.0) == -52.0

    def test_an_unknown_value_reads_as_medium(self):
        assert sensitivity("whisper") == sensitivity(MEDIUM)
        assert Endpointing(sensitivity="whisper").levels == sensitivity(MEDIUM)


class TestNoiseHandling:
    def test_the_default_is_standard_as_it_always_was(self):
        assert Endpointing().noise == NoiseHandling()
        assert NoiseHandling().mode == STANDARD

    def test_it_is_read_from_the_settings(self):
        settings = VoiceAnswerSettings(
            noise_handling=ROBUST, voice_strictness=HIGH, speech_threshold=0.7
        )

        noise = Endpointing.from_settings(settings).noise

        assert (noise.mode, noise.strictness, noise.speech_threshold) == (
            ROBUST,
            HIGH,
            0.7,
        )

    def test_settings_without_it_listen_as_standard(self):
        from types import SimpleNamespace

        assert NoiseHandling.from_settings(SimpleNamespace()) == NoiseHandling()

"""The live meter's readings, and the microphone level check's verdict (ADR-117)."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.features import SILENCE_DB
from omnia.core.intelligence.speech.listening.runtime import (
    METER_MS,
    QUIET,
    SILENT,
    SOUND,
    WAITING,
    InputCheck,
    LevelMeter,
)
from omnia.core.intelligence.speech.listening.runtime.input_check import CHECK_MS
from omnia.core.intelligence.speech.listening.turn import TurnDetector


class TestLevelMeter:
    def test_one_reading_every_interval_with_its_loudest_frame(self):
        detector = TurnDetector(Endpointing())
        meter = LevelMeter()
        readings = []
        for level in [-60.0] * 5 + [-30.0] + [-60.0] * 4 + [-58.0] * 10:
            detector.feed(level)
            reading = meter.feed(level, 20, detector)
            if reading is not None:
                readings.append(reading)

        assert METER_MS == 200
        assert [r.level_db for r in readings] == [-30.0, -58.0]
        assert readings[0].floor_db < readings[0].start_db
        assert not readings[0].silent

    def test_digital_silence_reads_as_silent(self):
        detector = TurnDetector(Endpointing())
        meter = LevelMeter(every_ms=20)

        reading = meter.feed(SILENCE_DB, 20, detector)

        assert reading is not None and reading.silent and not reading.voiced


class TestInputCheck:
    @staticmethod
    def _check(level: float, ms: int) -> InputCheck:
        check = InputCheck()
        for _ in range(ms // 20):
            check.feed(level, 20)
        return check

    def test_it_waits_until_it_has_heard_enough(self):
        assert self._check(SILENCE_DB, CHECK_MS - 20).verdict == WAITING

    def test_only_digital_silence_is_no_sound(self):
        assert self._check(SILENCE_DB, CHECK_MS).verdict == SILENT

    def test_a_faint_room_is_quiet(self):
        assert self._check(-80.0, CHECK_MS).verdict == QUIET

    def test_a_room_or_a_voice_is_sound_at_once(self):
        assert self._check(-50.0, 100).verdict == SOUND

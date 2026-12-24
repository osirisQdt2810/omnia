"""The room's floor: the calibration's quiet quarter, then followed slowly up, quickly down."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.listening.noise import (
    FLOOR_MAX_DB,
    FLOOR_MIN_DB,
    NoiseFloorTracker,
)


class TestTheFloor:
    def test_the_calibration_gives_its_lower_quartile(self):
        floor = NoiseFloorTracker()
        for level in (-60.0, -61.0, -59.0, -55.0, -55.0, -55.0, -55.0, -55.0):
            floor.calibrate(level)

        floor.settle()

        assert floor.floor_db == -59.0

    def test_a_calibration_talked_over_gives_its_quietest_frame(self):
        # A word filled it: its lower quartile would be the voice, and the word lost.
        floor = NoiseFloorTracker()
        for level in (-47.0, -40.0, -38.0, -29.0, -28.0, -30.0, -33.0, -37.0):
            floor.calibrate(level)

        floor.settle()

        assert floor.floor_db == -47.0

    def test_it_falls_fast_and_rises_slowly(self):
        down, up = NoiseFloorTracker(), NoiseFloorTracker()
        down.floor_db = up.floor_db = -50.0

        down.follow(-60.0)
        up.follow(-40.0)

        assert down.floor_db == pytest.approx(-53.0)
        assert up.floor_db == pytest.approx(-49.8)

    def test_it_stays_inside_its_range(self):
        floor = NoiseFloorTracker()
        floor.calibrate(-100.0)
        floor.settle()
        assert floor.floor_db == FLOOR_MIN_DB

        floor.floor_db = FLOOR_MAX_DB
        floor.follow(0.0)
        assert floor.floor_db == FLOOR_MAX_DB

    def test_standard_is_frozen_during_speech_robust_learns(self):
        assert NoiseFloorTracker().learns_during_speech is False
        assert NoiseFloorTracker(learns_during_speech=True).learns_during_speech

    def test_digital_silence_is_never_the_room(self):
        # ADR-117: a headset's noise gate sends exact zeros between syllables.
        floor = NoiseFloorTracker()
        for level in (-100.0, -100.0, -60.0, -100.0):
            floor.calibrate(level)
        floor.settle()
        floor.follow(-100.0)

        assert floor.floor_db == pytest.approx(-60.0)

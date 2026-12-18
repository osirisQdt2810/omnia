"""Standard: voice is loud enough over the room, and a little less keeps it going."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import (
    HYSTERESIS_DB,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.features import FrameFeatures

ROOM = -60.0


class TestTheGate:
    def test_it_starts_at_the_sensitivitys_margin_and_holds_a_little_lower(self):
        gate = EnergyGate.build(Endpointing())
        start = gate.start_db(ROOM)

        assert start == Endpointing().levels.start_db(ROOM)
        assert gate.voiced(FrameFeatures(start), ROOM, holding=False)
        assert not gate.voiced(FrameFeatures(start - 1), ROOM, holding=False)
        assert gate.voiced(FrameFeatures(start - HYSTERESIS_DB), ROOM, holding=True)
        assert not gate.voiced(
            FrameFeatures(start - HYSTERESIS_DB - 0.1), ROOM, holding=True
        )

    def test_it_reads_the_level_only(self):
        assert not EnergyGate.needs_spectrum and not EnergyGate.needs_samples
        assert EnergyGate.unavailable() == ""

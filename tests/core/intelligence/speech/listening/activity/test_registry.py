"""The activity a listen asks for, else Standard: never a refused listen."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.listening.activity import (
    ACTIVITIES,
    EnergyGate,
    ModelGate,
    VoiceActivities,
    VoiceActivity,
    VoiceScore,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    NEURAL,
    NOISE_MODES,
    ROBUST,
    STANDARD,
    Endpointing,
    NoiseHandling,
)


def _create(mode: str) -> VoiceActivity:
    return ACTIVITIES.create(Endpointing(noise=NoiseHandling(mode=mode)))


class TestCreate:
    def test_every_noise_mode_is_registered(self):
        assert set(ACTIVITIES) == set(NOISE_MODES)
        assert (ACTIVITIES[STANDARD], ACTIVITIES[ROBUST], ACTIVITIES[NEURAL]) == (
            EnergyGate,
            VoiceScore,
            ModelGate,
        )

    def test_standard_and_robust_are_built_as_asked(self):
        assert isinstance(_create(STANDARD), EnergyGate)
        assert isinstance(_create(ROBUST), VoiceScore)

    def test_an_unknown_mode_listens_as_standard(self):
        assert isinstance(_create("quantum"), EnergyGate)

    def test_neural_is_unavailable_and_listens_as_standard(self):
        assert set(ACTIVITIES.unavailable()) == {NEURAL}
        assert isinstance(_create(NEURAL), EnergyGate)


class TestRegister:
    def test_an_id_is_required_and_taken_once(self):
        registry = VoiceActivities()
        registry.register(EnergyGate)

        class _NoId(EnergyGate):
            id = ""

        class _Twin(EnergyGate):
            pass

        with pytest.raises(ValueError):
            registry.register(_NoId)
        with pytest.raises(ValueError):
            registry.register(_Twin)

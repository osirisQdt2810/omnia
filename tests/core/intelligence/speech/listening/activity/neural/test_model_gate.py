"""Neural: a loud frame is voice while the model hears speech; unavailable until served."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import ModelGate, VadClient
from omnia.core.intelligence.speech.listening.activity.neural import (
    BATCH_WINDOWS,
    WINDOW_SAMPLES,
)
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.features import FrameFeatures

ROOM = -60.0
#: Enough 20 ms frames at 16 kHz to fill one batch of model windows.
_FRAMES_PER_BATCH = BATCH_WINDOWS * WINDOW_SAMPLES // 320 + 1


def _frame(level: float = -22.0) -> FrameFeatures:
    return FrameFeatures(level, samples=(0.1, -0.1) * 160, sample_rate=16000)


def _gate(probability: float, *, fail: bool = False) -> ModelGate:
    def transport(_endpoint, _model, _mode, windows):
        if fail:
            from omnia.core.intelligence.providers.errors import ProviderError

            raise ProviderError("down")
        return [probability] * len(windows)

    client = VadClient("custom:box", "silero-vad", transport=transport)
    return ModelGate(EnergyGate.build(Endpointing()), client, threshold=0.5)


def _feed(gate: ModelGate, count: int) -> list[bool]:
    return [gate.voiced(_frame(), ROOM, holding=True) for _ in range(count)]


class TestTheModel:
    def test_speech_heard_by_the_model_is_voice(self):
        assert all(_feed(_gate(0.9), _FRAMES_PER_BATCH + 5))

    def test_a_loud_sound_the_model_calls_not_speech_is_not_voice(self):
        heard = _feed(_gate(0.1), _FRAMES_PER_BATCH + 5)

        assert heard[0] is True and heard[-1] is False

    def test_a_failing_model_leaves_the_energy_gate_alone(self):
        assert all(_feed(_gate(0.1, fail=True), _FRAMES_PER_BATCH + 5))

    def test_a_quiet_frame_is_never_voice(self):
        assert not _gate(0.9).voiced(_frame(-58.0), ROOM, holding=True)


class TestAvailability:
    def test_unavailable_until_a_model_is_served(self):
        assert ModelGate.unavailable() == VadClient.unavailable() != ""
        assert ModelGate.needs_samples

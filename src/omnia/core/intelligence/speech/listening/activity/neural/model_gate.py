"""Neural noise handling: a voice-activity model says which sound is speech.

:class:`ModelGate` keeps Standard's energy gate (a frame quieter than the Sensitivity allows is
never voice) and adds the model's verdict: the listen's samples are cut into model windows
(:class:`~.windowing.VadWindows`), sent :data:`BATCH_WINDOWS` at a time to the chosen model
(:class:`~.client.VadClient`), and a loud frame is voice while the latest batch's highest
speech probability reaches the learner's "Speech threshold". Until the first batch answers, and
for the rest of the listen if the model fails, the energy gate alone decides.

Unavailable while no model is served (:meth:`~.client.VadClient.unavailable`).
"""

from __future__ import annotations

from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.listening.activity.activity import VoiceActivity
from omnia.core.intelligence.speech.listening.activity.neural.client import VadClient
from omnia.core.intelligence.speech.listening.activity.neural.windowing import (
    VadWindows,
)
from omnia.core.intelligence.speech.listening.activity.registry import (
    register_activity,
)
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import NEURAL, Endpointing
from omnia.core.intelligence.speech.listening.features import FrameFeatures
from omnia.core.language.i18n import Text

logger = get_logger("speech_input")

#: Windows sent per request (about a quarter of a second of audio).
BATCH_WINDOWS = 8
#: Neural also asks a voice-activity model, so it can trust a shorter burst than Standard's
#: loudness-only gate: a short one-syllable word's ~150-250 ms of loud voiced sound still clears
#: it (ADR-122).
MIN_SPEECH_MS = 120


@register_activity
class ModelGate(VoiceActivity):
    """Voice is loud and the model hears speech (see the module docstring).

    Args:
        gate: The energy gate (the Sensitivity's levels).
        client: The voice-activity model.
        threshold: The speech probability that makes a loud frame voice.
    """

    id = NEURAL
    label = Text("Neural", "Mô hình AI")
    min_speech_ms = MIN_SPEECH_MS
    needs_samples = True

    def __init__(self, gate: EnergyGate, client: VadClient, threshold: float) -> None:
        self._gate = gate
        self._client = client
        self._threshold = threshold
        self._windows = VadWindows()
        self._batch: list[bytes] = []
        self._speech: Optional[bool] = None
        self._failed = False

    @classmethod
    def build(cls, endpointing: Endpointing) -> ModelGate:
        noise = endpointing.noise
        client = VadClient(noise.vad_provider, noise.vad_model, noise.vad_mode)
        return cls(EnergyGate.build(endpointing), client, noise.speech_threshold)

    @classmethod
    def unavailable(cls) -> str:
        return VadClient.unavailable()

    def start_db(self, floor_db: float) -> float:
        return self._gate.start_db(floor_db)

    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        self._listen(frame)
        if not self._gate.voiced(frame, floor_db, holding=holding):
            return False
        return self._speech is not False

    def _listen(self, frame: FrameFeatures) -> None:
        """Send the frame's samples on once a batch of windows is complete."""
        if self._failed or not frame.samples:
            return
        self._batch.extend(self._windows.feed(frame.samples, frame.sample_rate))
        if len(self._batch) < BATCH_WINDOWS:
            return
        batch, self._batch = self._batch, []
        try:
            heard = self._client.probabilities(batch)
        except ProviderError as exc:
            logger.warning("speech_input: the voice-activity model failed: %s", exc)
            self._failed, self._speech = True, None
            return
        self._speech = bool(heard) and max(heard) >= self._threshold

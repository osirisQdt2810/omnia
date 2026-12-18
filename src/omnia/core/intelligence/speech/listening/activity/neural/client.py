"""A voice-activity model on one of the learner's endpoints, asked for speech probabilities.

Neural noise handling sends the listen's audio, a batch of model windows at a time, to the
voice-activity model chosen in "Noise handling" (an endpoint and a model, picked like the speech
model), and reads one speech probability (0..1) per window back.

**Not served yet.** omnia-infer has no voice-activity endpoint or model today, so
:meth:`VadClient.unavailable` says why and the setting greys Neural with that line; a listen
that asks for it anyway listens as Standard (:mod:`..registry`). The client stays behind the
:class:`~..contract.VoiceActivity` contract (it is handed to :class:`~.model_gate.ModelGate`),
so serving a model later means giving it a transport and making :meth:`VadClient.unavailable`
look the model up, with no change to the turn detector or its callers.

Blocking when it sends: it runs on the listening thread, never the Qt main thread.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, tr

#: Why Neural cannot be picked yet.
NOT_SERVED = Text(
    "Needs a voice-activity model on omnia-infer, which does not serve one yet.",
    "Cần một model nhận biết giọng nói trên omnia-infer, mà nó chưa có.",
)

#: ``(endpoint, model, mode, windows) -> one probability per window``.
Transport = Callable[[str, str, str, Sequence[bytes]], Sequence[float]]


class VadClient:
    """Asks one endpoint's voice-activity model whether windows hold speech.

    Args:
        endpoint: The endpoint id (``custom:<label>``).
        model: The model id on it.
        mode: Where the endpoint runs it (``cpu`` / ``gpu`` / ``""``).
        transport: Sends the windows and reads the probabilities back; none is served yet.
    """

    def __init__(
        self,
        endpoint: str,
        model: str,
        mode: str = "",
        *,
        transport: Optional[Transport] = None,
    ) -> None:
        self._endpoint = endpoint
        self._model = model
        self._mode = mode
        self._transport = transport

    @staticmethod
    def unavailable() -> str:
        """Why no voice-activity model can be asked on this computer, or ``""``."""
        return tr(NOT_SERVED)

    def probabilities(self, windows: Sequence[bytes]) -> list[float]:
        """One speech probability per window, oldest first.

        Raises:
            ProviderError: No model is served, or the endpoint failed.
        """
        if self._transport is None:
            raise ProviderError(tr(NOT_SERVED))
        found = self._transport(self._endpoint, self._model, self._mode, windows)
        return [min(1.0, max(0.0, float(value))) for value in found]

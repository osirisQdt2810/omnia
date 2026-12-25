"""``EndpointKind``/``EndpointKinds``: what kind of endpoint a ``custom:<label>`` id is (§5.4).

The one fact :class:`~omnia.core.intelligence.providers.hub.views.provider_labels.ProviderLabels` needs beyond an
endpoint's own label: is it THIS computer's own omnia-infer (ADR-068), an omnia-infer-compatible
server elsewhere, or any other OpenAI-compatible endpoint? Composes
:class:`~omnia.core.system.native_runtimes.omnia_infer.served_endpoints.ServedEndpoints` (the address check) with
the endpoint's own card (whether it has ever reported per-model modes — D6/ADR-067's
``text_mode``/``stt_mode``/``tts_mode``/``image_mode``/``ocr_mode``/
``vad_mode``, which only an omnia-infer answers with),
so neither needs a repo of their own at the labelling layer.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from omnia.core.components.config.repository import ConfigRepository

#: The card fields only an omnia-infer endpoint ever answers with (ADR-067).
_MODE_FIELDS = (
    "text_mode",
    "image_mode",
    "stt_mode",
    "tts_mode",
    "ocr_mode",
    "vad_mode",
)


@dataclass(frozen=True)
class EndpointKind:
    """What a ``custom:<label>`` id is, for :meth:`ProviderLabels.hint`."""

    omnia_infer: bool = False
    this_computer: bool = False


class EndpointKinds:
    """``EndpointKind`` for one of the learner's own endpoints, read from ``repo``."""

    def __init__(self, repo: ConfigRepository) -> None:
        self._repo = repo

    def of(self, provider: str) -> EndpointKind:
        """``provider``'s kind, or the "not an endpoint" default for anything else."""
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.system.native_runtimes.omnia_infer.served_endpoints import (
            ServedEndpoints,
        )

        label = custom_provider_label(provider)
        if not label:
            return EndpointKind()
        this_computer = ServedEndpoints(self._repo).is_served(provider)
        return EndpointKind(
            omnia_infer=this_computer or self._reported_modes(provider),
            this_computer=this_computer,
        )

    def _reported_modes(self, provider: str) -> bool:
        """Whether this endpoint's card has ever stored a per-model mode (ADR-067): the one
        thing only an omnia-infer server answers a pick with."""
        settings = self._repo.llm_settings().subsection(provider)
        return any(str(getattr(settings, field, "") or "") for field in _MODE_FIELDS)


def endpoint_kinds_reader(repo: Any) -> Callable[[str], EndpointKind]:
    """``EndpointKinds(repo).of``, bound — what ``ProviderLabels(..., endpoint_kinds=)`` wants."""
    return EndpointKinds(repo).of

"""What a Pronunciation check's sounds model picker offers (no ``aqt``/``anki`` import).

Sounds mode (ADR-101) needs a model that hears sounds (kind ``phonemes``): only the learner's own
endpoints serve one, each asked for its own when the shared two-source control opens it. A model
is downloaded on its endpoint's card in AI settings → 🔑 Keys; the window links there. Anything
the provider hub cannot say leaves the picker working with less, never failing the panel.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views import ModelSources
from omnia.core.intelligence.speech.pronunciation.check.options import ModelPick

logger = get_logger("pronunciation")


class SoundsPicker:
    """The sounds model picker's sources, starting on a pick.

    Args:
        providers: Returns the provider hub (its endpoints).
    """

    def __init__(self, providers: Callable[[], Any]) -> None:
        self._providers = providers

    def payload(self, selected: ModelPick) -> dict[str, Any]:
        """The picker as the panel draws it: ``{sources, labels, selected, empty}``; ``empty``
        when no endpoint could serve one yet (the window says where to get one)."""
        endpoints = self._endpoints()
        sources = ModelSources({}, endpoints, kind="phonemes")
        return {
            "sources": sources.payload(),
            "labels": sources.labels(),
            "selected": selected.payload(),
            "empty": not endpoints,
        }

    def _endpoints(self) -> list[str]:
        """The learner's own endpoints (none when the hub cannot say)."""
        try:
            return list(self._providers().endpoints())
        # Boundary: the picker still draws, with nothing to pick.
        except Exception:
            logger.exception("pronunciation: could not list the endpoints for sounds")
            return []

"""What an omnia-infer server serves now, and in which mode each model runs (pure, no I/O).

``GET /admin/selection`` answers the typed ``Selection``: per kind, the model chosen and the mode
it runs in (``text``, ``image`` and ``embeddings`` one model each; ``stt`` and ``tts`` a list).
:class:`ServedSelection` is the one reading of it, for the endpoint card, the model pickers and
the model list on Native runtimes alike.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import Selection

#: The kinds a server selects models for, in the Keys card's order.
SELECTED_KINDS = ("text", "image", "stt", "tts", "embeddings")
#: The kinds a server serves several models of at once.
LIST_KINDS = frozenset({"stt", "tts"})


@dataclass(frozen=True)
class ServedModel:
    """One model a server serves, and the mode it runs it in.

    ``filtered``: still served, but the server's own filter no longer offers it, so a
    selection that names it again is refused whole (``400 model_not_offered``).
    """

    model: str
    mode: str = ""
    filtered: bool = False


@dataclass(frozen=True)
class ServedSelection:
    """The models a server serves per kind, each with its mode."""

    #: ``{kind: served models}``, in the server's order.
    models: Mapping[str, tuple[ServedModel, ...]] = field(default_factory=dict)

    @classmethod
    def read(cls, selection: Optional[Selection]) -> ServedSelection:
        """Read the typed ``Selection`` (None: nothing served)."""
        if selection is None:
            return cls()
        models: dict[str, tuple[ServedModel, ...]] = {}
        for kind in SELECTED_KINDS:
            raw = getattr(selection, kind, None)
            choices = raw if isinstance(raw, tuple) else (raw,)
            found = tuple(
                ServedModel(choice.model, choice.mode, choice.filtered)
                for choice in choices
                if choice is not None and choice.model
            )
            if found:
                models[kind] = found
        return cls(models)

    def served(self, kind: str) -> tuple[ServedModel, ...]:
        """Every model served for ``kind``."""
        return tuple(self.models.get(kind, ()))

    def first(self, kind: str) -> Optional[ServedModel]:
        """The (first) model served for ``kind``, or None."""
        served = self.served(kind)
        return served[0] if served else None

    def mode_of(self, kind: str, model: str) -> str:
        """The mode ``model`` runs in as ``kind`` (``""``: not served)."""
        for served in self.served(kind):
            if served.model == model:
                return served.mode
        return ""

    def is_served(self, kind: str, model: str) -> bool:
        """Whether ``model`` is served for ``kind``."""
        return any(served.model == model for served in self.served(kind))

    def uses(self, model: str) -> bool:
        """Whether ``model`` is served as any kind (the model list's "In use")."""
        return any(
            served.model == model for kinds in self.models.values() for served in kinds
        )

    @property
    def gpu_in_use(self) -> bool:
        """Whether any model the server serves runs on its GPU (what Stop GPU would free)."""
        return any(
            served.mode == "gpu" for kinds in self.models.values() for served in kinds
        )

    def payload(self) -> dict[str, Any]:
        """The selection as a page reads it: every kind's models with their modes."""
        return {
            "models": {
                kind: [
                    {"model": served.model, "mode": served.mode}
                    for served in self.served(kind)
                ]
                for kind in SELECTED_KINDS
            }
        }

"""What an omnia-infer server serves now, and in which mode each model runs (pure, no I/O).

omnia-infer 0.4 runs every model in one mode: ``selection = {"mode", "text", "stt": [ids]}``.
From 0.5 each model has its own mode (ADR-067): beside the 0.4 keys, which it keeps for older
clients, ``selection.choices`` names each kind's ``{"model", "mode", "runs_on", "viable"}``
(``stt`` a list of them; ``image`` only for a server with an image model), and
``selection.on_gpu`` the models that compute on a GPU (what ``POST /stop {"device": "gpu"}``
stops). An entry with no mode of its own runs in the 0.4 server-wide ``mode``.

:class:`ServedSelection` is the one reading of it, for the capability report, a setup job and the
endpoint model lists alike. Tolerant: a malformed entry is skipped, never an exception.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

#: The kinds a server selects models for, in the Keys card's order.
SELECTED_KINDS = ("text", "image", "stt")
#: Where a 0.5 server keeps its per-model entries, beside the 0.4 keys.
_CHOICES = "choices"


@dataclass(frozen=True)
class ServedModel:
    """One model a server serves, the mode it runs it in (``""``: not said), and where it
    computes there (``runs_on``; ``""``: not said — a speech model in GPU mode on a Mac runs on
    the processor)."""

    model: str
    mode: str = ""
    runs_on: str = ""


@dataclass(frozen=True)
class ServedSelection:
    """The models a server serves per kind, each with its mode."""

    #: The 0.4 server-wide mode (``""`` when the server says none).
    mode: str = ""
    #: ``{kind: served models}``, in the server's order.
    models: Mapping[str, tuple[ServedModel, ...]] = field(default_factory=dict)
    #: Whether the server named a mode per model (0.5+): only then can one kind's mode change
    #: without moving the others.
    per_model: bool = False
    #: The models that compute on a GPU, as the server says (0.5+); None: not said.
    on_gpu: Optional[tuple[str, ...]] = None

    @classmethod
    def parse(cls, raw: Any) -> ServedSelection:
        """Read a ``selection``; anything not shaped as expected reads as absent."""
        selection = raw if isinstance(raw, dict) else {}
        legacy = selection.get("mode")
        legacy = legacy if isinstance(legacy, str) else ""
        nested = selection.get(_CHOICES)
        nested = nested if isinstance(nested, dict) else {}
        models: dict[str, tuple[ServedModel, ...]] = {}
        per_model = False
        for kind in SELECTED_KINDS:
            source = nested.get(kind, selection.get(kind))
            # Speech is a list of models; text and image one model each.
            if kind == "stt":
                entries = source if isinstance(source, list) else []
            else:
                entries = [source]
            found: list[ServedModel] = []
            for entry in entries:
                served = _served(entry, legacy)
                if served is not None and all(m.model != served.model for m in found):
                    found.append(served)
                    per_model = per_model or (
                        isinstance(entry, dict) and bool(entry.get("mode"))
                    )
            if found:
                models[kind] = tuple(found)
        on_gpu = selection.get("on_gpu")
        return cls(
            mode=legacy,
            models=models,
            per_model=per_model or isinstance(on_gpu, list),
            on_gpu=(
                tuple(m for m in on_gpu if isinstance(m, str))
                if isinstance(on_gpu, list)
                else None
            ),
        )

    @staticmethod
    def names(raw: Any, kind: str) -> bool:
        """Whether a raw ``selection`` says anything about ``kind`` (``""`` and ``[]`` too: an
        answer that leaves a kind out says nothing of it, and must not clear it)."""
        if not isinstance(raw, dict):
            return False
        choices = raw.get(_CHOICES)
        return kind in raw or (isinstance(choices, dict) and kind in choices)

    def served(self, kind: str) -> tuple[ServedModel, ...]:
        """Every model served for ``kind``."""
        return tuple(self.models.get(kind, ()))

    def first(self, kind: str) -> Optional[ServedModel]:
        """The (first) model served for ``kind``, or None."""
        served = self.served(kind)
        return served[0] if served else None

    def mode_of(self, kind: str, model: str) -> str:
        """The mode ``model`` runs in as ``kind`` (``""``: not served, or not said)."""
        for served in self.served(kind):
            if served.model == model:
                return served.mode
        return ""

    def is_served(self, kind: str, model: str) -> bool:
        """Whether ``model`` is served for ``kind``."""
        return any(served.model == model for served in self.served(kind))

    def payload(self) -> dict[str, Any]:
        """The selection as a page reads it: the 0.4 keys, and every model with its mode."""
        text, image = self.first("text"), self.first("image")
        return {
            "mode": self.mode,
            "text": text.model if text else "",
            "image": image.model if image else "",
            "stt": [served.model for served in self.served("stt")],
            "models": {
                kind: [
                    {"model": served.model, "mode": served.mode}
                    for served in self.served(kind)
                ]
                for kind in SELECTED_KINDS
            },
            "per_model": self.per_model,
        }


def _served(entry: Any, legacy: str) -> Optional[ServedModel]:
    """One entry, a bare id (0.4) or ``{"model", "mode"}`` (0.5); None when it is neither."""
    if isinstance(entry, str):
        return ServedModel(entry, legacy) if entry else None
    if not isinstance(entry, dict):
        return None
    model = entry.get("model")
    if not isinstance(model, str) or not model:
        return None
    mode = entry.get("mode")
    runs_on = entry.get("runs_on")
    return ServedModel(
        model,
        mode if isinstance(mode, str) and mode else legacy,
        runs_on if isinstance(runs_on, str) else "",
    )

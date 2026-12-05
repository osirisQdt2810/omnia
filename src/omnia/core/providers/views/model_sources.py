"""What a two-source model picker offers: Builtin providers or Remote endpoints (pure).

Every model choice has two sources. **Builtin**: a model Omnia runs itself on this computer,
picked from the sizes its provider offers. **Remote**: an endpoint reached over the network (a
cloud provider of the kind, or any endpoint of the user's own, the way Smart Notes picks one),
with the model it names typed in. :class:`ModelSources` builds what the shared control
(``gui/web/model-source.js``) draws, each provider tagged by :class:`ProviderLabels`; the value it
gives back is a plain ``{provider, model}`` pair, the same ids a hub is asked with.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from omnia.core.i18n import Text, t, tr
from omnia.core.providers.base import BUILTIN
from omnia.core.providers.views.provider_labels import ProviderLabels

#: The control's words (``gui/web/model-source.js`` holds none of its own).
LABELS = {
    "source": Text("Source", "Nguồn"),
    "builtin": Text("Builtin (on this computer)", "Builtin (trên máy này)"),
    "remote": Text("Remote (an endpoint)", "Remote (một endpoint)"),
    "engine": Text("Engine", "Engine"),
    "endpoint": Text("Endpoint", "Endpoint"),
    "model": Text("Model", "Model"),
    "model_default": Text("(default)", "(mặc định)"),
    "no_endpoint": Text(
        "No endpoint yet: add one under 🔑 Keys",
        "Chưa có endpoint: hãy thêm trong 🔑 Key",
    ),
}


class ModelSources:
    """The two lists of one kind's providers, with their models.

    Args:
        registry: The kind's registry; a class's ``offered_models`` are its builtin choices.
        endpoints: The user's own endpoint ids (``custom:<label>``), offered as remote.
        size_mb: What a builtin model downloads on first use, in MB (0: nothing to say).
        cached: Whether a builtin model is downloaded already; None: never say.
    """

    def __init__(
        self,
        registry: Mapping[str, type],
        endpoints: Iterable[str] = (),
        *,
        size_mb: Callable[[str], int] = lambda _model: 0,
        cached: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self._registry = registry
        self._labels = ProviderLabels(registry)
        self._endpoints = list(endpoints)
        self._size_mb = size_mb
        self._cached = cached

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language, for the control."""
        return {key: tr(text) for key, text in LABELS.items()}

    def payload(self) -> dict[str, list[dict[str, Any]]]:
        """``{"builtin": [...], "remote": [...]}``, each ``{id, label, models}``.

        ``models`` is ``[{value, label}]`` for a builtin provider and empty for a remote one,
        whose model is typed (a server names its own).
        """
        builtin: list[dict[str, Any]] = []
        remote: list[dict[str, Any]] = []
        for name in sorted(self._registry):
            entry: dict[str, Any] = {
                "id": name,
                "label": self._labels.label(name),
                "models": [],
            }
            if self._labels.locality(name) == BUILTIN:
                entry["models"] = [
                    {"value": model, "label": self.model_label(model)}
                    for model in getattr(self._registry[name], "offered_models", ())
                ]
                builtin.append(entry)
            else:
                remote.append(entry)
        remote += [
            {"id": name, "label": self._labels.label(name), "models": []}
            for name in self._endpoints
        ]
        return {"builtin": builtin, "remote": remote}

    def model_label(self, model: str) -> str:
        """``"medium.en"``, or ``"medium.en · downloads ~1528 MB"`` before its first use."""
        size = self._size_mb(model)
        if self._cached is None or not size or self._cached(model):
            return model
        return t(
            "{model} · downloads ~{size} MB",
            "{model} · tải về ~{size} MB",
            model=model,
            size=size,
        )

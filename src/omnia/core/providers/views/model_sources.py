"""What a two-source model picker offers: Builtin providers or Remote endpoints (pure).

Every model choice has two sources. **Builtin**: a model Omnia runs itself on this computer,
picked from the sizes its provider offers, each saying where it runs (``small.en · CPU``).
**Remote**: an endpoint reached over the network — a cloud provider of the kind, with the models
Omnia knows it has, or one of the user's own endpoints, whose models the control asks the
endpoint itself for (``live``: :class:`~omnia.core.providers.endpoints.model_listing.
EndpointModelLister`, through the page's ``omniaModelLoader``). The learner never types a model
name. :class:`ModelSources` builds what the shared control
(``gui/web/model-source.js``) draws, each provider tagged by :class:`ProviderLabels`; the value it
gives back is a plain ``{provider, model}`` pair, the same ids a hub is asked with — and, for an
endpoint that runs each model in a mode of its own (omnia-infer), ``mode`` (ADR-067).

A choice that may also be left to Omnia (a feature's own choice for one kind of AI work) offers a
third source, **Omnia's default**: the blank pair, shown with what it resolves to now
("Omnia's default — builtin::kokoro · af_heart").
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, Optional

from omnia.core.i18n import Text, t, tr
from omnia.core.providers.base import BUILTIN
from omnia.core.providers.views.provider_labels import ProviderLabels

#: The control's words (``gui/web/model-source.js`` holds none of its own).
LABELS = {
    "provider": Text("Provider", "Nhà cung cấp"),
    "builtin": Text("Builtin (on this computer)", "Builtin (trên máy này)"),
    "remote": Text("Remote (an endpoint)", "Remote (một endpoint)"),
    "model": Text("Model", "Model"),
    "model_default": Text("(default)", "(mặc định)"),
    "no_endpoint": Text(
        "No endpoint yet: add one under 🔑 Keys",
        "Chưa có endpoint: hãy thêm trong 🔑 Key",
    ),
    "inherit": Text("Omnia’s default", "Mặc định của Omnia"),
    # A stored model the provider's list does not offer (a newer build's, or typed by hand):
    # kept and shown rather than swapped for the first one offered. ``{model}`` is filled by
    # the control.
    "kept": Text("{model} (saved)", "{model} (đã lưu)"),
    "loading": Text("Loading models…", "Đang tải danh sách model…"),
    # An entry inside the list that asks the endpoint again, after it could not answer.
    "retry": Text("Retry", "Thử lại"),
    # The third column of the full layout: where an endpoint runs the model (CPU | GPU), or
    # the device a builtin engine runs on (ADR-067).
    "mode": Text("Mode", "Chế độ"),
    # A mode the endpoint cannot run, said where it is offered; ``{mode}`` is CPU or GPU,
    # ``{reason}`` the server's reason.
    "mode_unsupported": Text(
        "{mode} — not supported: {reason}", "{mode} — không hỗ trợ: {reason}"
    ),
    # A mode the endpoint runs, with no model of this kind in it.
    "mode_empty": Text(
        "No model for this in {mode} mode",
        "Không có model cho việc này ở chế độ {mode}",
    ),
    # An endpoint chosen with no model yet (an older stored choice): what the button says.
    "pick_model": Text("pick a model", "hãy chọn một model"),
    # A page that cannot ask an endpoint (none should be left): where its models are set.
    "no_loader": Text(
        "This endpoint's models are listed in AI settings → 🔑 Keys.",
        "Danh sách model của endpoint này nằm trong Cài đặt AI → 🔑 Key.",
    ),
}


class ModelSources:
    """The two lists of one kind's providers, with their models.

    Args:
        registry: The kind's registry; a class's ``offered_models`` are its builtin choices.
        endpoints: The user's own endpoint ids (``custom:<label>``), offered as remote.
        size_mb: What a builtin model downloads on first use, in MB (0: nothing to say).
        cached: Whether a builtin model is downloaded already; None: never say.
        inherited: What Omnia's default for the kind resolves to now, ``(provider, model)``
            or ``(provider, model, mode)``, for a choice that may be left to it; None (the
            default) offers no such source.
        endpoint_models: The models an endpoint is known to serve for this kind (its card's,
            ``LLMSettings.endpoint_models``), offered until the control has asked the endpoint.
        kind: The kind of AI work (``text``, ``image``, ``stt``, ``tts``): what the control
            asks an endpoint for.
        remote_models: The models a shipped remote provider offers (its curated list); by
            default its class's ``offered_models``.
    """

    def __init__(
        self,
        registry: Mapping[str, type],
        endpoints: Iterable[str] = (),
        *,
        size_mb: Callable[[str], int] = lambda _model: 0,
        cached: Optional[Callable[[str], bool]] = None,
        inherited: Optional[tuple[str, ...]] = None,
        endpoint_models: Callable[[str], Sequence[str]] = lambda _endpoint: (),
        kind: str = "",
        remote_models: Optional[Callable[[str], Sequence[str]]] = None,
    ) -> None:
        self._registry = registry
        self._endpoint_models = endpoint_models
        self._kind = kind
        self._remote_models = remote_models or (
            lambda name: tuple(getattr(registry.get(name), "offered_models", ()))
        )
        self._labels = ProviderLabels(registry)
        self._endpoints = list(endpoints)
        self._size_mb = size_mb
        self._cached = cached
        self._inherited = inherited

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language, for the control."""
        return {key: tr(text) for key, text in LABELS.items()}

    def payload(self) -> dict[str, Any]:
        """``{"kind", "builtin": [...], "remote": [...]}``, each ``{id, label, models}``.

        ``models`` is ``[{value, label}]``: a builtin provider's sizes, a shipped remote
        provider's curated models, and for one of the user's endpoints (``"live": true``) the
        models its card names, until the control has the endpoint's own list. With
        ``inherited``, also ``"inherit": {"label"}``: Omnia's default and what it resolves to.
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
                runs_on = str(getattr(self._registry[name], "runs_on", "") or "")
                entry["models"] = [
                    self.model_entry(model, runs_on)
                    for model in getattr(self._registry[name], "offered_models", ())
                ]
                builtin.append(entry)
            else:
                entry["models"] = [
                    {"value": model, "label": model}
                    for model in self._remote_models(name)
                ]
                remote.append(entry)
        remote += [
            {
                "id": name,
                "label": self._labels.label(name),
                "live": True,
                "models": [
                    {"value": model, "label": model}
                    for model in self._endpoint_models(name)
                ],
            }
            for name in self._endpoints
        ]
        payload: dict[str, Any] = {
            "kind": self._kind,
            "builtin": builtin,
            "remote": remote,
        }
        if self._inherited is not None:
            payload["inherit"] = {"label": self.inherit_label(*self._inherited)}
        return payload

    def inherit_label(self, provider: str, model: str, mode: str = "") -> str:
        """``"Omnia’s default — builtin::kokoro · af_heart"`` (``… · GPU`` where an endpoint
        runs it in a mode), or the bare words when unknown.

        Provider labels and model ids are names, never translated, so they are joined as they
        are; only the sentence around them is a pair.
        """
        shown = (
            self._labels.label(provider) if provider else "",
            model,
            mode.upper() if model else "",
        )
        resolved = " · ".join(part for part in shown if part)
        if not resolved:
            return tr(LABELS["inherit"])
        return t(
            "Omnia’s default — {choice}",
            "Mặc định của Omnia — {choice}",
            choice=resolved,
        )

    def model_entry(self, model: str, runs_on: str = "") -> dict[str, str]:
        """One builtin model as the control reads it.

        ``label`` is the one-line form a select shows (:meth:`model_label`); ``name``,
        ``runs_on`` and ``note`` are the same facts apart, for the cascading menu, which draws
        where a model runs as a badge and what it downloads in a muted line.
        """
        return {
            "value": model,
            "label": self.model_label(model, runs_on),
            "name": model,
            "runs_on": runs_on,
            "note": self._download_note(model),
        }

    def model_label(self, model: str, runs_on: str = "") -> str:
        """``"medium.en · CPU"``, or ``"medium.en · CPU · downloads ~1528 MB"`` before its first
        use; ``runs_on`` is where the provider runs it (``""``: not said)."""
        shown = f"{model} · {runs_on}" if runs_on else model
        note = self._download_note(model)
        return f"{shown} · {note}" if note else shown

    def _download_note(self, model: str) -> str:
        """``"downloads ~1528 MB"`` before a builtin model's first use; ``""`` otherwise."""
        size = self._size_mb(model)
        if self._cached is None or not size or self._cached(model):
            return ""
        return t("downloads ~{size} MB", "tải về ~{size} MB", size=size)

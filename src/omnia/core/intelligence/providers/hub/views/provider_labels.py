"""How every picker names a provider: itself, with a quiet kind hint — never a source prefix.

Once no model runs inside Omnia (§5.1), "builtin vs remote" means nothing (ADR-073): a provider
is shown by its own name — a cloud provider's display name, or an endpoint's label. The hint
(never stored, shown beside the label) says what KIND the provider is, so a learner can tell
"my-mac" (their own omnia-infer, this computer) apart from "openai" (a cloud API) without
remembering which endpoint is which: *this computer* / *omnia-infer* / *OpenAI-compatible*.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Optional

from omnia.core.language.i18n import Text, tr

#: *omnia-infer · this computer*: the learner's own runtime, recognised by address (ADR-068).
_HINT_THIS_COMPUTER = Text("omnia-infer · this computer", "omnia-infer · máy này")
#: *omnia-infer*: an omnia-infer-compatible endpoint elsewhere (a shared server, a colleague's own).
_HINT_OMNIA_INFER = Text("omnia-infer", "omnia-infer")  # i18n: keep (a product name)
#: *OpenAI-compatible*: any other endpoint (a stock vLLM/Ollama/LM Studio server).
_HINT_OPENAI_COMPATIBLE = Text(
    "OpenAI-compatible", "OpenAI-compatible"
)  # i18n: keep (a protocol name)


def _endpoint_label(name: str) -> str:
    """The label of one of the user's endpoints, ``""`` for any other id.

    Imported here, not at module scope: ``core.components.config.models`` imports the provider
    packages for its own defaults, so a top-level import would close a cycle (as ``accounts``
    notes too).
    """
    from omnia.core.components.config.models import custom_provider_label

    return custom_provider_label(name)


class ProviderLabels:
    """Names, hints and orders the providers of one kind (ADR-073).

    Args:
        registry: The kind's ``name -> provider class`` registry (``STT_REGISTRY``,
            ``TTS_REGISTRY``, ``LLM_REGISTRY``): where a shipped provider's own display name
            lives.
        endpoint_kinds: What kind of endpoint a ``custom:<label>`` id is
            (:class:`~omnia.core.intelligence.providers.hub.views.endpoint_kinds.EndpointKind`), for the hint.
            Defaults to "no hint" (a bare registry, a snapshot hub) — every endpoint then reads
            as its label alone, same as a cloud provider.
    """

    def __init__(
        self,
        registry: Mapping[str, type],
        endpoint_kinds: Optional[Callable[[str], object]] = None,
    ) -> None:
        self._registry = registry
        self._endpoint_kinds = endpoint_kinds or (lambda _name: _NO_HINT)

    def label(self, name: str) -> str:
        """The provider's own name: a cloud provider's display name, or an endpoint's label.

        A name with none falls back to its bare id — what every picker showed before a display
        name existed, and what a class a test defines on the fly still gets.
        """
        endpoint = _endpoint_label(name)
        if endpoint:
            return endpoint
        cls = self._registry.get(name)
        shown = getattr(cls, "display_names", {}).get(name, "") if cls else ""
        return shown or name

    def hint(self, name: str) -> str:
        """The muted kind hint beside ``name``'s label (``""`` for a cloud provider: no hint)."""
        if not _endpoint_label(name):
            return ""
        kind = self._endpoint_kinds(name)
        if kind.omnia_infer and kind.this_computer:
            return tr(_HINT_THIS_COMPUTER)
        if kind.omnia_infer:
            return tr(_HINT_OMNIA_INFER)
        return tr(_HINT_OPENAI_COMPATIBLE)

    def needs_hint(self, name: str, others: Iterable[str]) -> bool:
        """Whether ``name``'s label collides with another of ``others`` (§5.4): the closed
        button then carries the hint too, not only the menu."""
        label = self.label(name)
        return any(other != name and self.label(other) == label for other in others)

    def ordered(self, names: Iterable[str]) -> list[str]:
        """``names`` in the picker order (§5.4): the learner's endpoints (this computer's
        first, Keys order kept within each group), then cloud providers by display name.
        """
        listed = list(names)
        endpoints = [n for n in listed if _endpoint_label(n)]
        shipped = [n for n in listed if not _endpoint_label(n)]
        endpoints.sort(key=lambda n: not self._endpoint_kinds(n).this_computer)
        shipped.sort(key=self.label)
        return endpoints + shipped

    def tags(self, names: Iterable[str]) -> dict[str, dict[str, object]]:
        """``{name: {"label", "hint", "endpoint"}}`` for each of ``names``, for a page that
        lists every provider of a kind (the AI settings defaults)."""
        listed = list(names)
        return {
            name: {
                "label": self.label(name),
                "hint": self.hint(name),
                "endpoint": bool(_endpoint_label(name)),
            }
            for name in listed
        }


class _NoHint:
    """The default ``endpoint_kinds`` answer: no endpoint is ever omnia-infer or this computer."""

    omnia_infer = False
    this_computer = False


_NO_HINT = _NoHint()

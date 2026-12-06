"""How every picker names a provider: ``builtin::piper``, ``remote::gemini`` (pure).

A provider's tag says where its model runs: ``builtin`` for a model Omnia runs itself on this
computer (a managed runtime: the faster-whisper sidecar, piper, kokoro, viettts), ``remote`` for
everything reached over the network: a cloud API, and every endpoint, even one serving from
localhost. The tag is the provider class's :attr:`~omnia.core.providers.base.ProviderBase.locality`;
an endpoint of the user's own (``custom:<label>``) is always remote and shows its label.

Display only: the stored provider id never carries the tag (ADR-010), so a picker keeps sending
``piper`` and ``custom:gpu`` while it shows ``builtin::piper`` and ``remote::gpu``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from omnia.core.providers.base import BUILTIN, REMOTE


def _endpoint_label(name: str) -> str:
    """The label of one of the user's endpoints, ``""`` for any other id.

    Imported here, not at module scope: ``core.config.models`` imports the provider packages
    for its defaults, so a top-level import would close a cycle (as ``accounts`` notes too).
    """
    from omnia.core.config.models import custom_provider_label

    return custom_provider_label(name)


class ProviderLabels:
    """Tags and orders the providers of one kind.

    Args:
        registry: The kind's ``name -> provider class`` registry (``STT_REGISTRY``,
            ``TTS_REGISTRY``, ``LLM_REGISTRY``): where each class declares its locality.
    """

    def __init__(self, registry: Mapping[str, type]) -> None:
        self._registry = registry

    def locality(self, name: str) -> str:
        """:data:`~omnia.core.providers.base.BUILTIN` or ``REMOTE`` for provider id ``name``.

        An endpoint of the user's own, or a name this build does not know, is remote: only a
        class shipped with Omnia can run its model inside Omnia.
        """
        if _endpoint_label(name):
            return REMOTE
        cls = self._registry.get(name)
        return str(getattr(cls, "locality", REMOTE)) if cls is not None else REMOTE

    def label(self, name: str) -> str:
        """``"builtin::faster-whisper"``, ``"remote::Gemini (Vertex)"``, ``"remote::gpu"``.

        After the tag, the provider's display name when its class declares one
        (:attr:`~omnia.core.providers.base.ProviderBase.display_names`), an endpoint's label,
        or else the id itself.
        """
        cls = self._registry.get(name)
        shown = getattr(cls, "display_names", {}).get(name, "") if cls else ""
        return f"{self.locality(name)}::{_endpoint_label(name) or shown or name}"

    def tags(self, names: Iterable[str]) -> dict[str, dict[str, object]]:
        """``{name: {"label", "builtin"}}`` for each of ``names``, for a page that sorts them.

        A page whose provider list lives in its own catalog (the AI settings defaults) puts each
        provider under Builtin or Remote and names it, without a rule of its own.
        """
        return {
            name: {"label": self.label(name), "builtin": self.locality(name) == BUILTIN}
            for name in names
        }

    def ordered(self, names: Iterable[str]) -> list[str]:
        """``names`` with every builtin provider before every remote one, order kept within."""
        listed = list(names)
        return [n for n in listed if self.locality(n) == BUILTIN] + [
            n for n in listed if self.locality(n) != BUILTIN
        ]

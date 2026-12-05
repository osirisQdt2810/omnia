"""The learner's setup as the model may see it: a strict allowlist, shown verbatim in "What is sent".

"Why does my card get Hard?" is answered better when the model knows Overdue Guard is on with
a 2-day cap. So, unless the learner turns "Use my collection" off, the switched-on features are
sent with their settings — but only settings that cannot be personal:

* **sent**: the ids and names of the switched-on features, and their settings of kind
  ``bool``, ``int``, ``float``, ``choice``, ``shortcut`` and ``color``;
* **never sent**: settings of kind ``text``, ``secret``, ``deck``, ``note_type``,
  ``note_field``, ``field_map``, ``note_fields`` or ``note_type_map`` (a deck's name, a note
  type, a prompt someone wrote, a key); a custom endpoint's label, address or key (a choice
  that names one reads "a self-hosted endpoint"); and any note or deck content. The learner's
  decks and note types are the collection facts' to send (``core/assistant/collection``), under
  their own rules, never this text's.

The text this writes IS what the prompt carries; the pane's "What is sent" shows it verbatim
(a test holds the two equal), so the learner can check the rule rather than trust it.

Pure, apart from the repository and the registry it is handed.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, ClassVar

from omnia.core.logging import get_logger

logger = get_logger("assistant")

#: What a choice naming one of the learner's endpoints reads as.
SELF_HOSTED = "a self-hosted endpoint"


class SetupSnapshot:
    """Writes the setup text (see the module docstring).

    Args:
        repo: The config repository (what is switched on, each feature's settings).
        registry: The registered plugins by id.
    """

    #: The setting kinds that may be sent. Every other kind is left out.
    SENT_KINDS: ClassVar[frozenset[str]] = frozenset(
        {"bool", "int", "float", "choice", "shortcut", "color"}
    )

    def __init__(self, repo: Any, registry: Mapping[str, type[Any]]) -> None:
        self._repo = repo
        self._registry = registry

    def enabled(self) -> list[str]:
        """The ids of the features switched on (and of those always on), sorted."""
        return [
            plugin_id
            for plugin_id in sorted(self._registry)
            if self._is_on(plugin_id, self._registry[plugin_id])
        ]

    def text(self, *, only: Collection[str] = ()) -> str:
        """The setup, in English (it is read by a model), as the prompt carries it.

        Args:
            only: Plugin ids whose settings to include (``()``: every switched-on feature);
                the list of switched-on features is always whole.
        """
        enabled = self.enabled()
        names = ", ".join(
            f"{pid} ({getattr(self._registry[pid], 'name', '') or pid})"
            for pid in enabled
        )
        lines = [f"Features switched on: {names or 'none'}."]
        for plugin_id in enabled:
            if only and plugin_id not in only:
                continue
            settings = self._settings(plugin_id)
            if settings:
                lines.append(f"{plugin_id} settings: {settings}.")
        return "\n".join(lines)

    def _is_on(self, plugin_id: str, cls: type[Any]) -> bool:
        if not getattr(cls, "switchable", True):
            return True
        try:
            return bool(self._repo.is_enabled(plugin_id))
        # Boundary: a config that cannot be read sends nothing about this feature.
        except Exception:
            logger.exception("assistant: cannot read whether %s is on", plugin_id)
            return False

    def _settings(self, plugin_id: str) -> str:
        """``key=value; …`` for the plugin's settings of a sent kind."""
        cls = self._registry[plugin_id]
        try:
            fields = cls().config_schema(self._repo)
        # Boundary: a schema that cannot be built sends no settings, never a crash.
        except Exception:
            logger.exception("assistant: cannot read %s's settings schema", plugin_id)
            return ""
        values = self._values(plugin_id)
        parts = []
        for field in fields:
            if field.kind not in self.SENT_KINDS or field.key not in values:
                continue
            parts.append(f"{field.key}={self._shown(values[field.key])}")
        return "; ".join(parts)

    def _values(self, plugin_id: str) -> dict[str, Any]:
        try:
            settings = self._repo.feature_settings(plugin_id)
        # Boundary: an unreadable section is read raw; only schema keys are ever sent.
        except Exception:
            return dict(self._repo.raw_section(plugin_id))
        return settings.dict() if settings is not None else {}

    @staticmethod
    def _shown(value: Any) -> str:
        if isinstance(value, bool):
            return "on" if value else "off"
        if isinstance(value, (int, float)):
            return f"{value:g}"
        text = " ".join(str(value).split())
        if text.startswith("custom:"):
            return SELF_HOSTED
        return text[:60]

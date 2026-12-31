"""Each feature's AI model choices (ADR-034), as stored and as translated from older settings."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any

from omnia.core.components.config.models import OmniaConfig
from omnia.core.components.config.storage import BaseConfigLoader
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import (
    AI_PRESETS_SECTION,
    AIChoice,
    AIConsumer,
    AIPreset,
    AIPresetBook,
)
from omnia.core.registry import get_registered

_logger = get_logger("config")


class AIPresetStore:
    """Reads and writes ``[ai_presets]``: what each feature, and Omnia itself, runs on.

    Holds no copy of the config: it reads the repository's current merged sections and core
    config through the callables it is given, so it always sees the last reload.
    """

    def __init__(
        self,
        loader: BaseConfigLoader,
        file: str,
        *,
        merged: Callable[[], Mapping[str, Any]],
        config: Callable[[], OmniaConfig],
        reload: Callable[[], None],
    ) -> None:
        """Args:
        loader: Reads and writes the live files.
        file: The live file ``[ai_presets]`` belongs to.
        merged: The repository's current merged raw sections.
        config: The repository's current validated core config.
        reload: Re-reads the config after a write.
        """
        self._loader = loader
        self._file = file
        self._merged = merged
        self._config = config
        self._reload = reload
        # Plugins whose older-AI-setting hook has raised: said once, not on every generation.
        self._broken_legacy_hooks: set[str] = set()

    def stored_ai_preset(self, plugin_id: str) -> AIPreset:
        """The model choices stored for ``plugin_id`` in its pane, and only those.

        Read through a view of the merged config, never a copy: a provider hub asks this once
        per generation, and the parse it feeds only reads.
        """
        return AIPresetBook(self._merged().get(AI_PRESETS_SECTION)).preset(plugin_id)

    def ai_preset(self, plugin_id: str) -> AIPreset:
        """``plugin_id``'s effective preset: what is stored, over its translated older setting.

        Read fresh on every call — a plugin's provider hub asks per generation — so an edit
        applies to the next request without a reload of the plugin.
        """
        return self.stored_ai_preset(plugin_id).over(self._legacy_ai_preset(plugin_id))

    def _legacy_ai_preset(self, plugin_id: str) -> AIPreset:
        """The plugin's older provider/model setting, translated by its own class (ADR-024).

        The hook reads a read-only view of the plugin's raw section (no copy per generation).
        Only ``{kind: AIChoice}`` entries are taken from what it returns. A hook that raises
        costs only the translation, never the generation: the feature follows what is stored,
        or Omnia's default, and the failure is logged the first time only.
        """
        # Only a feature has an older AI setting to translate (``FeaturePlugin``); any other
        # component, or an unknown id, has none.
        legacy_ai_choices = getattr(
            get_registered().get(plugin_id), "legacy_ai_choices", None
        )
        if legacy_ai_choices is None:
            return AIPreset()
        section = self._merged().get(plugin_id)
        try:
            returned = legacy_ai_choices(
                MappingProxyType(section if isinstance(section, dict) else {}),
                self._active_providers(),
            )
            choices = {
                kind: choice
                for kind, choice in dict(returned).items()
                if isinstance(kind, str) and isinstance(choice, AIChoice)
            }
        # Boundary: an older setting must not stop a generation.
        except Exception:
            if plugin_id not in self._broken_legacy_hooks:
                self._broken_legacy_hooks.add(plugin_id)
                _logger.exception("%s: could not read its older AI setting", plugin_id)
            return AIPreset()
        return AIPreset(choices)

    def set_ai_choice(self, plugin_id: str, kind: str, choice: AIChoice) -> None:
        """Store ``choice`` for ``plugin_id``'s ``kind`` (a blank one too) and reload.

        Merged onto the stored section, so other features, kinds and keys — another device's
        included — survive the write. ``plugin_id`` may also be one of Omnia's own AI
        consumers (``OMNIA_AI_CONSUMERS``, ADR-048), stored the same way.

        Raises:
            ValueError: ``plugin_id`` is neither a registered plugin nor an Omnia AI consumer,
                or declares no ``kind`` need: nothing would ever read the choice.
        """
        plugin_cls = get_registered().get(plugin_id)
        consumer = AIConsumer.find(plugin_id)
        needs = consumer.needs if consumer else getattr(plugin_cls, "ai_needs", ())
        kinds = {need.kind for need in needs}
        if kind not in kinds:
            raise ValueError(f"{plugin_id!r} has no {kind!r} AI need")
        data = self._loader.read_file(self._file)
        data[AI_PRESETS_SECTION] = AIPresetBook(
            data.get(AI_PRESETS_SECTION)
        ).with_choice(plugin_id, kind, choice)
        self._loader.write_file(self._file, data)
        self._reload()

    def _active_providers(self) -> dict[str, str]:
        """Omnia's default provider per AI kind on this machine."""
        llm = str(self._config().llm.provider)
        return {
            "text": llm,
            "image": llm,
            "translate": llm,
            "stt": str(self._config().stt.provider),
        }

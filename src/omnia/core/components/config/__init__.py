"""Typed configuration layer (Pydantic v1 + TOML).

Config is split into three domains — ``omnia`` (``log_level`` + ``[plugins.*]``), ``features``
(per-feature sections), and ``providers`` (``[llm]`` with one subsection per provider +
``[tts]``) — behind a swappable storage backend (ADR-006). The DEFAULT backend keeps ``omnia``/
``features`` in the Anki collection (``col.get_config``/``set_config``, synced) via
:class:`CollectionConfigLoader`; the ``toml`` backend keeps all three in live ``*.toml`` files
via :class:`TomlConfigLoader` (both implement :class:`BaseConfigLoader`; the runtime choice is
the ``PersistenceDispatcher``'s, from ``OMNIA_CONFIG_STORAGE``). ``providers.toml`` always stays
on disk under the live config dir (credentials must never enter a synced collection), seeded on
first run from the tracked ``*.example.toml`` templates; credential files live under
``.secrets/``. The :class:`ConfigRepository` is the read/write facade plugins use; it merges +
validates the CORE sections into a typed :class:`OmniaConfig`. Per-feature settings are owned by
each plugin (``plugins/<plugin>/config.py``) and resolved via the registry by
:meth:`ConfigRepository.feature_settings` — so this core package never imports ``plugins/*``.

* :mod:`.base` — :class:`~.base.PersistedModel`, the base of every stored model (frozen: user
  tools import it, ADR-039);
* :mod:`.models`, :mod:`.schema` — the core sections' models, and a model's settings-form schema;
* :mod:`.fields` — what that schema is made of: :class:`~.fields.ConfigField`, and the
  :class:`~.fields.Bands` track several cutoffs share, a :class:`~.fields.Group` heading, and
  the :class:`~.fields.Views` switch between sets of rows (each view's :class:`~.fields.SubTab`
  tabs);
* :mod:`.repository` — the read/write facade and its collaborators (the AI presets, the
  provider sections, the learner's endpoints, secret resolution, and the one-time move of the
  retired self-hosted slot, ADR-022);
* :mod:`.storage` — where it is stored: the loaders, the secret store and the dispatcher;
* :mod:`.note_types` — the settings a note type has of its own (ADR-090), and a feature's
  settings as they read on a card.
"""

from __future__ import annotations

from omnia.core.components.config.fields import (
    Band,
    Bands,
    ConfigField,
    Group,
    SubTab,
    Views,
)
from omnia.core.components.config.models import (
    LLMSettings,
    OmniaConfig,
    STTSettings,
    TTSSettings,
)
from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.config.storage import (
    BaseConfigLoader,
    CollectionConfigLoader,
    ConfigLoader,
    TomlConfigLoader,
    build_config_loader,
)
from omnia.core.components.config.storage.secrets_store import SecretsStore

__all__ = [
    "Band",
    "Bands",
    "BaseConfigLoader",
    "CollectionConfigLoader",
    "ConfigField",
    "ConfigLoader",
    "ConfigRepository",
    "Group",
    "LLMSettings",
    "OmniaConfig",
    "STTSettings",
    "SecretsStore",
    "SubTab",
    "TTSSettings",
    "TomlConfigLoader",
    "Views",
    "build_config_loader",
    "schema_from_model",
]

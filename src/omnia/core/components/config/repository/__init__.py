"""The read/write facade over the typed config (:class:`ConfigRepository`), and what it delegates to.

- ``facade``: :class:`ConfigRepository`, the one object plugins and the settings
  GUI talk to: the enable map, the per-feature sections, the core config and the reload.
- ``ai_preset_store``: :class:`AIPresetStore`, each feature's AI model choices (ADR-034).
- ``provider_writer``: :class:`ProviderSettingsWriter`, writes to the provider sections and
  their credentials.
- ``custom_endpoints``: :class:`CustomEndpoints`, the learner's own LLM endpoints.
- ``secret_resolver``: :class:`SecretResolver`, credential references resolved on every load.
- ``legacy_endpoint``: :class:`LegacyEndpointMigration`, the one-time move of the retired
  self-hosted slot (ADR-022).
- ``section_rename``: :class:`SectionRename`, a renamed component's stored config moved to its
  new id (ADR-094).

Callers import from this package; inside it, modules import one another by module path.
"""

from omnia.core.components.config.repository.ai_preset_store import AIPresetStore
from omnia.core.components.config.repository.custom_endpoints import CustomEndpoints
from omnia.core.components.config.repository.facade import ConfigRepository
from omnia.core.components.config.repository.legacy_endpoint import (
    LegacyEndpointMigration,
)
from omnia.core.components.config.repository.provider_writer import (
    ProviderSettingsWriter,
)
from omnia.core.components.config.repository.secret_resolver import SecretResolver
from omnia.core.components.config.repository.section_rename import SectionRename

__all__ = [
    "AIPresetStore",
    "ConfigRepository",
    "CustomEndpoints",
    "LegacyEndpointMigration",
    "ProviderSettingsWriter",
    "SecretResolver",
    "SectionRename",
]

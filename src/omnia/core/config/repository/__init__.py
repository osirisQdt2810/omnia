"""The read/write facade over the typed config (:class:`ConfigRepository`), and what it delegates to.

- ``config_repository``: :class:`ConfigRepository`, the one object plugins and the settings
  GUI talk to: the enable map, the per-feature sections, the core config and the reload.
- ``ai_preset_store``: :class:`AIPresetStore`, each feature's AI model choices (ADR-034).
- ``provider_writer``: :class:`ProviderSettingsWriter`, writes to the provider sections and
  their credentials.
- ``custom_endpoints``: :class:`CustomEndpoints`, the learner's own LLM endpoints.
- ``secret_resolver``: :class:`SecretResolver`, credential references resolved on every load.
- ``legacy_endpoint``: :class:`LegacyEndpointMigration`, the one-time move of the retired
  self-hosted slot (ADR-022).

Callers import from this package; inside it, modules import one another by module path.
"""

from omnia.core.config.repository.ai_preset_store import AIPresetStore
from omnia.core.config.repository.config_repository import ConfigRepository
from omnia.core.config.repository.custom_endpoints import CustomEndpoints
from omnia.core.config.repository.legacy_endpoint import LegacyEndpointMigration
from omnia.core.config.repository.provider_writer import ProviderSettingsWriter
from omnia.core.config.repository.secret_resolver import SecretResolver

__all__ = [
    "AIPresetStore",
    "ConfigRepository",
    "CustomEndpoints",
    "LegacyEndpointMigration",
    "ProviderSettingsWriter",
    "SecretResolver",
]

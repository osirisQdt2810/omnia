"""The read/write facade over the typed config.

Plugins and the settings GUI talk to a :class:`ConfigRepository`, never to the raw files.
The core sections (``log_level``/``plugins``/``llm``/``tts``) are validated into an
:class:`OmniaConfig`; the per-feature sections are validated lazily by each plugin's OWN
``config_model``, resolved through the registry. The repository keeps the raw merged dict so
it can hand a plugin's namespace to that model — which is how ``core`` stays decoupled from
``plugins`` (the registry holds plugin classes but lives in ``core``; plugins import IT).
Writes update the owning domain live file (``plugins``→``omnia.toml``, feature sections→
``features.toml``, ``llm``/``tts``→``providers.toml``) and re-validate; there is no override
layer.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from typing import Any, Optional

from pydantic import BaseModel

from omnia.core.components.config.models import (
    PROVIDER_SECTIONS,
    EmbeddingSettings,
    LLMSettings,
    OmniaConfig,
    STTSettings,
    TTSSettings,
)
from omnia.core.components.config.repository.ai_preset_store import AIPresetStore
from omnia.core.components.config.repository.custom_endpoints import CustomEndpoints
from omnia.core.components.config.repository.provider_writer import (
    ProviderSettingsWriter,
)
from omnia.core.components.config.repository.secret_resolver import SecretResolver
from omnia.core.components.config.repository.section_rename import SectionRename
from omnia.core.components.config.storage import BaseConfigLoader
from omnia.core.components.config.storage.secrets_store import SecretsStore
from omnia.core.intelligence.providers.presets import (
    AI_PRESETS_SECTION,
    AIChoice,
    AIPreset,
)
from omnia.core.registry import get_registered

#: The live file of what belongs to this computer only (never in the synced collection).
_MACHINE_FILE = "machine.toml"


class ConfigRepository:
    """Typed config access + persistence to the owning domain live files.

    Provider credentials are kept OUT of the plaintext TOML: the config stores only a
    ``secret:`` / ``secret-file:`` reference (see :class:`SecretsStore`), which this repository
    resolves to the real value/path after every load (:class:`SecretResolver`) so the rest of
    the app — providers, the hub — sees plain credentials transparently. Writes go the other
    way (value → secret file + reference), so a secret never lands back in the TOML.

    A facade: the enable map, the per-feature sections and the reload are its own; the AI
    presets (:class:`AIPresetStore`), the provider sections (:class:`ProviderSettingsWriter`)
    and the learner's endpoints (:class:`CustomEndpoints`) are each a collaborator's, reached
    through one-line methods here so every caller keeps one object to talk to.
    """

    def __init__(
        self, loader: BaseConfigLoader, secrets: Optional[SecretsStore] = None
    ) -> None:
        self._loader = loader
        # Secrets live under the live config dir (``<config_dir>/.secrets``) unless one is
        # injected (bootstrap injects it explicitly; tests pass their own). The reference scheme
        # keeps keys/JSON out of providers.toml.
        self._secrets = secrets or SecretsStore(loader.config_dir / ".secrets")
        self._resolver = SecretResolver(self._secrets)
        self._config: OmniaConfig = self._resolver.resolved(loader.load())
        # Retained so a plugin's namespace can be validated by its own config_model.
        self._merged: dict[str, Any] = loader.load_merged()
        self._presets = AIPresetStore(
            loader,
            self._file_for(AI_PRESETS_SECTION),
            merged=lambda: self._merged,
            config=lambda: self._config,
            reload=self._reload,
        )
        self._providers = ProviderSettingsWriter(
            loader, self._secrets, config=lambda: self._config, reload=self._reload
        )
        self._endpoints = CustomEndpoints(loader, self._secrets, reload=self._reload)

    @property
    def config(self) -> OmniaConfig:
        """The current validated CORE configuration."""
        return self._config

    # --- enabled state --------------------------------------------------------------
    def is_enabled(self, plugin_id: str) -> bool:
        """Return whether ``plugin_id`` is enabled.

        A stored ``enabled`` decides. Without one — no table, or a table that holds other
        keys but not ``enabled`` (``__fields_set__`` tells the two apart from a stored
        ``false``) — the plugin's ``enabled_by_default`` does (False for an unregistered id),
        read through the registry like ``feature_settings`` so this module still never
        imports ``plugins/*``.
        """
        stored = self.stored_enabled(plugin_id)
        if stored is None:
            plugin_cls = get_registered().get(plugin_id)
            return bool(getattr(plugin_cls, "enabled_by_default", False))
        return stored

    def stored_enabled(self, plugin_id: str) -> Optional[bool]:
        """The ``enabled`` flag stored for ``plugin_id``, or None when none is stored.

        Only what is stored, with no default: what reads the switch of a plugin that is no
        longer registered (a sample feature reads the one it had as a plugin, ADR-040) has no
        class to take a default from.
        """
        toggle = self._config.plugins.get(plugin_id)
        if toggle is None or "enabled" not in toggle.__fields_set__:
            return None
        return bool(toggle.enabled)

    def set_enabled(self, plugin_id: str, enabled: bool) -> None:
        """Persist the enabled flag for ``plugin_id`` (in ``omnia.toml``) and reload."""
        data = self._loader.read_file("omnia.toml")
        data.setdefault("plugins", {}).setdefault(plugin_id, {})["enabled"] = bool(
            enabled
        )
        self._loader.write_file("omnia.toml", data)
        self._reload()

    # --- typed settings access ------------------------------------------------------
    def feature_settings(self, plugin_id: str) -> Optional[BaseModel]:
        """Return the plugin's typed settings, parsed from its raw config namespace.

        Resolves the plugin's ``config_model`` via the registry and validates the merged
        ``[<plugin_id>]`` section against it. Returns None for an unregistered plugin or one
        that declares no ``config_model``. Keeping the lookup in the registry (which lives in
        ``core``) is what lets this stay coupling-clean: ``core/components/config`` never imports
        ``plugins/*``.

        A section setting's :attr:`~omnia.core.components.sections.SectionSetting.switch_setting` that is not stored
        yet reads the plugin's old stored ``enabled`` flag. Done here, at the one read, so the
        running plugin and the settings panel that shows the value cannot disagree; nothing is
        written.
        """
        plugin_cls = get_registered().get(plugin_id)
        model_cls = getattr(plugin_cls, "config_model", None) if plugin_cls else None
        if model_cls is None:
            return None
        section = self._merged.get(plugin_id, {})
        replaced = getattr(plugin_cls, "switch_setting", "")
        stored = self.stored_enabled(plugin_id) if replaced else None
        if stored is not None and isinstance(section, dict) and replaced not in section:
            section = {**section, replaced: stored}
        return model_cls.parse_obj(section)

    def section_rejects(self, plugin_id: str, values: dict[str, Any]) -> str:
        """Why merging ``values`` into ``plugin_id``'s section would not parse, or ``""``.

        The write side of :meth:`feature_settings`, and the reason it exists: a section is
        validated LAZILY, so :meth:`update_section` will happily persist a value the plugin's
        own model rejects. Nothing raises at write time; what breaks is everything after it —
        the plugin cannot be activated (``PluginManager._activate`` catches the
        ``ValidationError`` and reports a failed enable), and ``feature_settings`` raises for
        the whole section from then on, so the panel that wrote the value cannot be reopened
        to correct it. The user is left hand-editing TOML.

        The check is the real merge, not a field-by-field one: a model may constrain two
        fields against each other, and a value only valid beside the one already stored would
        pass a per-field check and fail the save.

        Args:
            plugin_id: The plugin whose section is being written.
            values: The keys the caller intends to merge in.

        Returns:
            A message naming the offending fields, or ``""`` when the merge would parse (which
            includes a plugin that declares no ``config_model`` — there is nothing to reject).
        """
        plugin_cls = get_registered().get(plugin_id)
        model_cls = getattr(plugin_cls, "config_model", None) if plugin_cls else None
        if model_cls is None:
            return ""
        merged = {**self.raw_section(plugin_id), **values}
        try:
            model_cls.parse_obj(merged)
        except Exception as exc:
            return _rejection(exc)
        return ""

    def raw_section(self, section: str) -> dict[str, Any]:
        """Return the merged RAW ``section``, unvalidated — the read side of a shallow write.

        :meth:`update_section` merges SHALLOWLY, so a caller that rewrites a whole sub-map has
        to start from what is actually STORED — including the keys and shapes its own model
        cannot parse — or its write deletes them (the ADR-010 hazard, one layer above the
        models). :meth:`feature_settings` cannot serve that: it is all-or-nothing, and a single
        unreadable value makes it raise for the entire section, leaving the caller with nothing
        to merge onto.

        Args:
            section: A top-level key like ``"note_maintenance"`` or ``"llm"``.

        Returns:
            A deep copy of the section as stored (so editing it cannot mutate the repository's
            merged config), or ``{}`` when it is absent or is not a table.
        """
        value = self._merged.get(section)
        return deepcopy(value) if isinstance(value, dict) else {}

    # --- secrets that belong to no provider section -----------------------------------
    def secret(self, name: str) -> str:
        """The value stored under ``name`` in the secrets store, or ``""`` when none is.

        For a credential Omnia makes for itself (a local runtime's key), which no provider
        table references: it lives in ``.secrets/`` like every key, never in a TOML.
        """
        return str(self._secrets.resolve(SecretsStore.value_ref(name)) or "")

    def store_secret(self, name: str, value: str) -> None:
        """Keep ``value`` under ``name`` in the secrets store (see :meth:`secret`)."""
        self._secrets.store_value(name, value)

    # --- per-feature AI presets (ADR-034), kept by AIPresetStore ----------------------
    def stored_ai_preset(self, plugin_id: str) -> AIPreset:
        """The model choices stored for ``plugin_id`` in its pane, and only those.

        See :meth:`AIPresetStore.stored_ai_preset`.
        """
        return self._presets.stored_ai_preset(plugin_id)

    def ai_preset(self, plugin_id: str) -> AIPreset:
        """``plugin_id``'s effective preset: what is stored, over its translated older setting.

        See :meth:`AIPresetStore.ai_preset`.
        """
        return self._presets.ai_preset(plugin_id)

    def set_ai_choice(self, plugin_id: str, kind: str, choice: AIChoice) -> None:
        """Store ``choice`` for ``plugin_id``'s ``kind`` (a blank one too) and reload.

        See :meth:`AIPresetStore.set_ai_choice`.
        """
        self._presets.set_ai_choice(plugin_id, kind, choice)

    def llm_settings(self) -> LLMSettings:
        """Return the LLM provider settings."""
        return self._config.llm

    def tts_settings(self) -> TTSSettings:
        """Return the TTS provider settings."""
        return self._config.tts

    def stt_settings(self) -> STTSettings:
        """Return the speech-to-text provider settings."""
        return self._config.stt

    def embeddings_settings(self) -> EmbeddingSettings:
        """Return the sentence-vectors provider settings (ADR-071)."""
        return self._config.embeddings

    # --- writes (used by the settings GUI) ------------------------------------------
    def update_section(self, section: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into ``section`` in its owning live file and reload.

        ``section`` is a top-level key like ``"auto_flip"`` or ``"llm"``; the owning file is
        resolved by :meth:`_file_for`. The section's :meth:`machine_keys` go to the same section
        of ``machine.toml`` instead, which is merged over it when the config is read.
        """
        local_keys = self.machine_keys(section)
        local = {key: value for key, value in values.items() if key in local_keys}
        fname = self._file_for(section)
        data = self._loader.read_file(fname)
        data.setdefault(section, {}).update(
            {key: value for key, value in values.items() if key not in local_keys}
        )
        self._loader.write_file(fname, data)
        if local:
            machine = self._loader.read_file(_MACHINE_FILE)
            machine.setdefault(section, {}).update(local)
            self._loader.write_file(_MACHINE_FILE, machine)
        self._reload()

    def drop_section_keys(self, section: str, keys: Iterable[str]) -> None:
        """Remove ``keys`` from ``section`` in its owning live file, and reload.

        For a retired key (``update_section`` merges and cannot delete). Nothing is written
        when the section holds none of them; ``machine.toml`` is not touched.
        """
        fname = self._file_for(section)
        data = self._loader.read_file(fname)
        own = data.get(section)
        if not isinstance(own, dict):
            return
        gone = [key for key in keys if key in own]
        if not gone:
            return
        for key in gone:
            del own[key]
        self._loader.write_file(fname, data)
        self._reload()

    def machine_keys(self, section: str) -> frozenset[str]:
        """The keys of a feature's ``section`` that belong to this computer only.

        Declared ``Field(..., per_machine=True)`` on the plugin's settings model (a microphone):
        written to ``machine.toml``, so they never
        ride the synced collection, and never sent to or taken from another machine.
        """
        plugin_cls = get_registered().get(section)
        model_cls = getattr(plugin_cls, "config_model", None) if plugin_cls else None
        if model_cls is None:
            return frozenset()
        return frozenset(
            name
            for name, field in model_cls.__fields__.items()
            if field.field_info.extra.get("per_machine") is True
        )

    def release_machine_keys(self, section: str) -> None:
        """Move what ``machine.toml`` still keeps of ``section`` that no longer belongs to this
        computer (a field that dropped ``per_machine``) into the section's own file, once.

        ``machine.toml`` is merged over the section on read, so a copy left there would shadow
        every later change. A key the section already holds keeps its value; either way the
        machine's copy is dropped. Nothing is written when there is nothing to move, nor for a
        section no registered settings model describes; a section whose own file was not
        written (no collection yet) keeps the machine's copy for the next start. Raises what
        the storage raises: the caller logs it and starts the component on what it finds.
        """
        plugin_cls = get_registered().get(section)
        fname = self._file_for(section)
        if getattr(plugin_cls, "config_model", None) is None or fname == _MACHINE_FILE:
            return
        machine = self._loader.read_file(_MACHINE_FILE)
        local = machine.get(section)
        if not isinstance(local, dict):
            return
        keep = self.machine_keys(section)
        released = {key: value for key, value in local.items() if key not in keep}
        if not released:
            return
        data = self._loader.read_file(fname)
        own = data.setdefault(section, {})
        missing = {key: value for key, value in released.items() if key not in own}
        if missing:
            own.update(missing)
            if not self._loader.write_file(fname, data):
                return
        kept = {key: value for key, value in local.items() if key in keep}
        if kept:
            machine[section] = kept
        else:
            del machine[section]
        self._loader.write_file(_MACHINE_FILE, machine)
        self._reload()

    def adopt_section(self, new: str, former: tuple[str, ...]) -> None:
        """Move what is stored under a renamed component's ``former`` ids to ``new``.

        Its section (with its note types' own settings) and its switch, each written back only
        when it changed; nothing at all is written once they have moved (ADR-094). Raises what
        the storage raises: the caller logs it and starts the component on what it finds.
        """
        if not former:
            return
        features_file = self._file_for(new)
        features = self._loader.read_file(features_file)
        omnia = self._loader.read_file("omnia.toml")
        plugins = omnia.get("plugins")
        plugins = plugins if isinstance(plugins, dict) else {}
        before = (deepcopy(features), deepcopy(plugins))
        if not SectionRename(new, former).apply(features, plugins):
            return
        if features != before[0]:
            self._loader.write_file(features_file, features)
        if plugins != before[1]:
            omnia["plugins"] = plugins
            self._loader.write_file("omnia.toml", omnia)
        self._reload()

    # --- provider sections, written by ProviderSettingsWriter -------------------------
    def set_active_llm(
        self,
        provider: str,
        *,
        text_model: Optional[str] = None,
        image_model: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> None:
        """Set the active LLM provider (and optionally its text/image model), preserving creds.

        See :meth:`ProviderSettingsWriter.set_active_llm`.
        """
        self._providers.set_active_llm(
            provider, text_model=text_model, image_model=image_model, mode=mode
        )

    def set_active_tts(
        self,
        provider: str,
        *,
        model: Optional[str] = None,
        mode: Optional[str] = None,
        voice: Optional[str] = None,
    ) -> None:
        """Set the active TTS provider, its model and its voice (Provider → Model → Voice).

        See :meth:`ProviderSettingsWriter.set_active_tts`.
        """
        self._providers.set_active_tts(provider, model=model, mode=mode, voice=voice)

    def set_active_stt(
        self, provider: str, *, model: Optional[str] = None, mode: Optional[str] = None
    ) -> None:
        """Set the active speech-to-text provider (and optionally its model), keeping the rest.

        See :meth:`ProviderSettingsWriter.set_active_stt`.
        """
        self._providers.set_active_stt(provider, model=model, mode=mode)

    def set_auto_voice(self, lang: str, value: str) -> None:
        """Set (or clear) the global Auto-detect voice for ``lang`` in ``[tts.auto_voices]``.

        See :meth:`ProviderSettingsWriter.set_auto_voice`.
        """
        self._providers.set_auto_voice(lang, value)

    def set_provider_secret(
        self, domain: str, provider: str, field: str, value: str
    ) -> None:
        """Set one NON-secret provider field inline (e.g. ``project`` / ``location``).

        See :meth:`ProviderSettingsWriter.set_provider_secret`.
        """
        self._providers.set_provider_secret(domain, provider, field, value)

    def set_provider_fields(
        self,
        domain: str,
        provider: str,
        updates: list[tuple[str, str, str]],
    ) -> None:
        """Persist a batch of provider fields in one write (one Save button per card).

        See :meth:`ProviderSettingsWriter.set_provider_fields`.
        """
        self._providers.set_provider_fields(domain, provider, updates)

    def set_provider_credential_file(
        self, domain: str, provider: str, field: str, src_path: str
    ) -> str:
        """Import a credential file into the secrets store; return the resolved absolute path.

        See :meth:`ProviderSettingsWriter.set_provider_credential_file`.
        """
        return self._providers.set_provider_credential_file(
            domain, provider, field, src_path
        )

    # --- the learner's own endpoints, kept by CustomEndpoints -------------------------
    def add_custom_provider(self, domain: str, label: str) -> str:
        """Create an empty endpoint called ``label`` and return its provider id.

        See :meth:`CustomEndpoints.add`.
        """
        return self._endpoints.add(domain, label)

    def remove_custom_provider(self, domain: str, provider: str) -> None:
        """Delete one of the user's endpoints, and the secrets it stored.

        See :meth:`CustomEndpoints.remove`.
        """
        self._endpoints.remove(domain, provider)

    def rename_custom_provider(self, domain: str, provider: str, label: str) -> str:
        """Give one of the user's endpoints a new label; returns its new provider id.

        See :meth:`CustomEndpoints.rename`.
        """
        return self._endpoints.rename(domain, provider, label)

    def migrate_legacy_endpoint(self) -> str:
        """Move a configured ``[llm.openai_compatible]`` into a named endpoint (ADR-022).

        See :meth:`CustomEndpoints.migrate_legacy_endpoint`.
        """
        return self._endpoints.migrate_legacy_endpoint()

    @staticmethod
    def _file_for(section: str) -> str:
        """Return the live file that owns ``section``."""
        if section in PROVIDER_SECTIONS:
            # Provider sections can hold a key, so they never go to the synced collection.
            return "providers.toml"
        if section in ("log_level", "plugins"):
            return "omnia.toml"
        if section in ("sync", "omnia_infer", "omnia_llm"):
            # Per-machine, and it has to stay that way: features.toml lives in the collection,
            # so a synced sharing switch would turn sharing on over there too, and a synced
            # machine key would give two machines one identity. omnia-infer's port and its
            # running/stopped choice describe the runtime installed on THIS computer (ADR-049);
            # ``omnia_llm`` is the same section under its 0.3 name, still read (ADR-010).
            return _MACHINE_FILE
        return "features.toml"

    def _reload(self) -> None:
        """Re-read the config, and publish it only once its credentials are resolved.

        A provider hub reads the settings from generation threads. Assigned first and resolved
        after, a thread reading in between could build a provider whose key is the literal
        ``secret:`` reference, and the request would be rejected for a key that is fine.
        """
        config = self._resolver.resolved(self._loader.load())
        merged = self._loader.load_merged()
        self._config = config
        self._merged = merged


def _rejection(exc: Exception) -> str:
    """Render a validation failure as one line a person can act on.

    Names the FIELD and what it wanted. Pydantic's own ``str(exc)`` is several lines of model
    name, location tuples and a repeated "(type=value_error.number.not_le; limit_value=…)" —
    accurate, and not something to put in a settings panel.
    """
    errors = getattr(exc, "errors", None)
    details: list[str] = []
    if callable(errors):
        try:
            for error in errors():
                where = ".".join(
                    str(part) for part in error.get("loc", ()) if part != ""
                )
                why = str(error.get("msg", "is not valid"))
                details.append(f"{where}: {why}" if where else why)
        except (
            Exception
        ):  # a model that renders its own errors oddly is not worth raising over
            details = []
    if not details:
        details = [" ".join(str(exc).split())[:200]]
    return "; ".join(details[:3])

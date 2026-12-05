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

import contextlib
from copy import deepcopy
from pathlib import Path
from types import MappingProxyType
from typing import Any, Optional

from pydantic import BaseModel

from omnia.core.config.legacy_endpoint import LegacyEndpointMigration
from omnia.core.config.models import (
    LEGACY_ENDPOINT_PROVIDER,
    PROVIDER_SECTIONS,
    LLMSettings,
    OmniaConfig,
    STTSettings,
    TTSSettings,
    label_in_use,
)
from omnia.core.config.storage.loader import BaseConfigLoader
from omnia.core.config.storage.secrets import SecretsStore
from omnia.core.i18n import Text
from omnia.core.logging import get_logger
from omnia.core.providers.presets import (
    AI_PRESETS_SECTION,
    AIChoice,
    AIConsumer,
    AIPreset,
    AIPresetBook,
)
from omnia.core.registry import get_registered

_logger = get_logger("config")


def _require_custom_domain(domain: str) -> None:
    """Only ``llm`` can hold a user's own endpoints; anything else is refused.

    ``tts`` was accepted and the write went through, but ``TTSSettings`` has no ``custom``
    field and no ``subsection()``, so ``active()`` could never resolve the name: the section
    was write-only. Nothing calls it that way today, which is the moment to close it —
    accepting a domain whose settings model cannot read the result is a promise the API does
    not keep.
    """
    if domain != "llm":
        raise ValueError(f"custom endpoints are not supported for: {domain}")


#: Said by every writer that is handed an endpoint the config no longer has: the AI settings
#: window shows it as the answer to the click (``message_of``).
_NO_SUCH_ENDPOINT = Text(
    "There is no endpoint called “{label}”.", "Không có endpoint nào tên “{label}”."
)


class ConfigRepository:
    """Typed config access + persistence to the owning domain live files.

    Provider credentials are kept OUT of the plaintext TOML: the config stores only a
    ``secret:`` / ``secret-file:`` reference (see :class:`SecretsStore`), which this repository
    resolves to the real value/path after every load so the rest of the app — providers, the
    hub — sees plain credentials transparently. Writes go the other way (value → secret file +
    reference), so a secret never lands back in the TOML.
    """

    def __init__(
        self, loader: BaseConfigLoader, secrets: Optional[SecretsStore] = None
    ) -> None:
        self._loader = loader
        # Secrets live under the live config dir (``<config_dir>/.secrets``) unless one is
        # injected (bootstrap injects it explicitly; tests pass their own). The reference scheme
        # keeps keys/JSON out of providers.toml.
        self._secrets = secrets or SecretsStore(loader.config_dir / ".secrets")
        self._config: OmniaConfig = self._resolved(loader.load())
        # Retained so a plugin's namespace can be validated by its own config_model.
        self._merged: dict[str, Any] = loader.load_merged()
        # Plugins whose older-AI-setting hook has raised: said once, not on every generation.
        self._broken_legacy_hooks: set[str] = set()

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
        ``core``) is what lets this stay coupling-clean: ``core/config`` never imports
        ``plugins/*``.

        A section setting's :attr:`~omnia.core.sections.SectionSetting.switch_setting` that is not stored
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

    # --- per-feature AI presets (ADR-034) ----------------------------------------------
    def stored_ai_preset(self, plugin_id: str) -> AIPreset:
        """The model choices stored for ``plugin_id`` in its pane, and only those.

        Read through a view of the merged config, never a copy: a provider hub asks this once
        per generation, and the parse it feeds only reads.
        """
        return AIPresetBook(self._merged.get(AI_PRESETS_SECTION)).preset(plugin_id)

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
        section = self._merged.get(plugin_id)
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
        fname = self._file_for(AI_PRESETS_SECTION)
        data = self._loader.read_file(fname)
        data[AI_PRESETS_SECTION] = AIPresetBook(
            data.get(AI_PRESETS_SECTION)
        ).with_choice(plugin_id, kind, choice)
        self._loader.write_file(fname, data)
        self._reload()

    def _active_providers(self) -> dict[str, str]:
        """Omnia's default provider per AI kind on this machine."""
        llm = str(self._config.llm.provider)
        return {"text": llm, "image": llm, "stt": str(self._config.stt.provider)}

    def llm_settings(self) -> LLMSettings:
        """Return the LLM provider settings."""
        return self._config.llm

    def tts_settings(self) -> TTSSettings:
        """Return the TTS provider settings."""
        return self._config.tts

    def stt_settings(self) -> STTSettings:
        """Return the speech-to-text provider settings."""
        return self._config.stt

    # --- writes (used by the settings GUI) ------------------------------------------
    def update_section(self, section: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into ``section`` in its owning live file and reload.

        ``section`` is a top-level key like ``"auto_flip"`` or ``"llm"``; the owning file is
        resolved by :meth:`_file_for`.
        """
        fname = self._file_for(section)
        data = self._loader.read_file(fname)
        data.setdefault(section, {}).update(values)
        self._loader.write_file(fname, data)
        self._reload()

    def set_active_llm(
        self,
        provider: str,
        *,
        text_model: Optional[str] = None,
        image_model: Optional[str] = None,
    ) -> None:
        """Set the active LLM provider (and optionally its text/image model), preserving creds.

        Writes ``[llm].provider`` plus the chosen model field on that provider's subsection in
        providers.toml, then reloads. Other fields (api keys, base urls) are left untouched.
        Used by the Account default-model picker (text → ``text_model``, image →
        ``image_model``).

        Goes through ``_provider_table`` for the same reason ``set_provider_fields`` does: a
        custom endpoint lives at ``[llm.custom.<label>]``, and writing it flat produced a
        SECOND table, ``[llm."custom:mine"]``, that nothing reads. The picker accepted the
        choice, the file changed, and the setting had no effect.
        """
        data = self._loader.read_file("providers.toml")
        llm = data.setdefault("llm", {})
        llm["provider"] = provider
        if text_model is not None or image_model is not None:
            sub = self._provider_table(data, "llm", provider)
            if text_model is not None:
                sub["text_model"] = text_model
            if image_model is not None:
                sub["image_model"] = image_model
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_active_tts(self, provider: str, *, voice: Optional[str] = None) -> None:
        """Set the active TTS provider (and optionally its voice, where the provider has one).

        A blank/None ``voice`` only switches the provider. A non-empty value is written to the
        provider's voice field — ``voice`` for most, but ``model`` for piper (whose selectable
        "voice" is its ``.onnx`` model, not a named voice) — and skipped for a voice-less
        provider like google_translate, which has no voice field for the value to land in.
        """
        data = self._loader.read_file("providers.toml")
        tts = data.setdefault("tts", {})
        tts["provider"] = provider
        field = self._tts_voice_field(provider)
        if voice and field:
            tts.setdefault(provider, {})[field] = voice
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_active_stt(self, provider: str, *, model: Optional[str] = None) -> None:
        """Set the active speech-to-text provider (and optionally its model), keeping the rest.

        Writes ``[stt].provider`` plus, when given, ``model`` on that provider's subsection in
        providers.toml, then reloads. A blank/None ``model`` only switches the provider. Used by
        the AI settings Speech recognition default picker.

        An endpoint of the user's own (``custom:<label>``) has no speech section: its model is
        ``[stt].endpoint_model``, always written with it (blank: the endpoint's own default), so
        one endpoint's model never carries over to another.

        Raises:
            ValueError: for an endpoint that does not exist.
        """
        from omnia.core.config.models import custom_provider_label

        data = self._loader.read_file("providers.toml")
        if custom_provider_label(provider):
            self._provider_table(data, "llm", provider)  # refuses a removed endpoint
            stt = data.setdefault("stt", {})
            stt["provider"] = provider
            stt["endpoint_model"] = model or ""
            self._loader.write_file("providers.toml", data)
            self._reload()
            return
        data.setdefault("stt", {})["provider"] = provider
        if model:
            self._provider_table(data, "stt", provider)["model"] = model
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_auto_voice(self, lang: str, value: str) -> None:
        """Set (or clear) the global Auto-detect voice for ``lang`` in ``[tts.auto_voices]``.

        ``value`` is a ``"provider:voice"`` string; an empty value removes the language's
        mapping. Persists to providers.toml (the same file ``[tts]`` lives in) and reloads.

        Args:
            lang: The ISO-639-1 language code (e.g. ``"ja"``).
            value: The ``"provider:voice"`` mapping, or ``""`` to delete the language's entry.
        """
        data = self._loader.read_file("providers.toml")
        auto = data.setdefault("tts", {}).setdefault("auto_voices", {})
        if value:
            auto[lang] = value
        else:
            auto.pop(lang, None)
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_provider_secret(
        self, domain: str, provider: str, field: str, value: str
    ) -> None:
        """Set one NON-secret provider field inline (e.g. ``project`` / ``location``).

        ``domain`` is one of :data:`PROVIDER_SECTIONS`. For actual secrets use
        :meth:`set_provider_fields` / :meth:`set_provider_credential_file`, which route the
        value into the secrets store instead of writing it to the TOML.
        """
        self._write_provider_field(domain, provider, field, value)

    def set_provider_fields(
        self,
        domain: str,
        provider: str,
        updates: list[tuple[str, str, str]],
    ) -> None:
        """Persist a batch of provider fields in one write (one Save button per card).

        Each update is ``(field, kind, value)`` where ``kind`` is ``"secret"`` (routed into
        the secrets store, only a ``secret:`` ref written to the TOML), ``"file"`` (skipped —
        files are imported via :meth:`set_provider_credential_file` on Browse), or anything
        else (written inline). One file write + reload for the whole card.
        """
        if domain not in PROVIDER_SECTIONS:
            raise ValueError(f"unknown provider domain: {domain}")
        # Resolved once, here, so the secret below is named for the table it lands in.
        provider = self._write_target(domain, provider)
        data = self._loader.read_file("providers.toml")
        sub = self._provider_table(data, domain, provider)
        for field, kind, value in updates:
            if kind == "file":
                continue
            if kind == "secret":
                sub[field] = (
                    self._secrets.store_value(
                        self._secret_name(domain, provider, field), value
                    )
                    if value
                    else ""
                )
            else:
                sub[field] = value
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_provider_credential_file(
        self, domain: str, provider: str, field: str, src_path: str
    ) -> str:
        """Import a credential file into the secrets store; return the resolved absolute path.

        Copies ``src_path`` into ``.secrets/<provider>__<field><ext>`` and writes a
        ``secret-file:`` reference to the TOML, so the JSON itself never lives in the config
        dir and the stored value is portable (it follows the add-on, not the source path).
        """
        provider = self._write_target(domain, provider)
        name = self._secret_name(domain, provider, field) + Path(src_path).suffix
        ref = self._secrets.import_file(name, src_path)
        self._write_provider_field(domain, provider, field, ref)
        return str(self._secrets.resolve(ref))

    def _write_target(self, domain: str, provider: str) -> str:
        """The provider a write to ``provider`` lands on, the retired LLM slot resolved.

        Reads of ``openai_compatible`` resolve to the endpoint the slot moved to
        (:meth:`LLMSettings.subsection`), so a write must too, or it is accepted and then never
        read. Only for ``llm``: TTS has an ``openai_compatible`` of its own that nothing retired.
        """
        if domain != "llm":
            return provider
        return self._config.llm.canonical_provider(provider)

    def _provider_table(self, data: dict, domain: str, provider: str) -> dict:
        """The TOML table a provider's fields live in.

        A user's own endpoint lives one level deeper, under ``[llm.custom.<label>]``, so that
        any number of them can exist without each needing a key of its own at the top of the
        domain — and so a label can never collide with a shipped provider's section.

        A shipped provider's table is created on demand: the name is compiled in, so an absent
        section only means nothing has been written to it yet. A custom one is NOT, because
        there the section IS the endpoint — creating it would bring an endpoint into existence
        as a side effect of writing a field to it.

        That is not hypothetical. Delete the active endpoint and the Account panel keeps the
        id it was holding in a picker built when the dialog opened; changing the model there
        writes ``text_model``, which recreated the section, and a card reappeared in Keys for
        an endpoint with no URL, no key, and a credential already shredded. Removal has to
        stay removed, so every writer but :meth:`add_custom_provider` must find it or fail.

        The retired ``openai_compatible`` LLM slot is resolved first (:meth:`_write_target`),
        so a write through it lands on its endpoint — and, once that endpoint is removed, is
        refused like a write to any other removed endpoint.

        Raises:
            ValueError: for a custom endpoint that does not exist.
        """
        from omnia.core.config.models import custom_provider_label

        provider = self._write_target(domain, provider)
        label = custom_provider_label(provider)
        if label:
            table = data.setdefault(domain, {}).setdefault("custom", {})
            if label not in table:
                raise ValueError(_NO_SUCH_ENDPOINT.format(label=label))
            return table[label]
        return data.setdefault(domain, {}).setdefault(provider, {})

    def add_custom_provider(self, domain: str, label: str) -> str:
        """Create an empty endpoint called ``label`` and return its provider id.

        Empty rather than pre-filled: the card that appears is then the thing the user fills
        in, and there is one place the values come from instead of two that could disagree.

        Raises:
            ValueError: on a blank label, a label already in use, or a bad domain. Refusing a
                duplicate rather than merging into it: two endpoints sharing a name would be
                one endpoint, and the second Save would silently overwrite the first.
        """
        _require_custom_domain(domain)
        label = label.strip()
        if not label:
            raise ValueError(
                Text("Give the endpoint a name.", "Hãy đặt tên cho endpoint.")
            )
        data = self._loader.read_file("providers.toml")
        existing = data.setdefault(domain, {}).setdefault("custom", {})
        # Case-insensitive — see `label_in_use` for why `gpu` and `GPU` are one endpoint.
        if label_in_use(existing, label):
            raise ValueError(
                Text(
                    "There is already an endpoint called “{label}”.",
                    "Đã có một endpoint tên “{label}”.",
                ).format(label=label)
            )
        _refuse_former_label(existing, label)
        existing[label] = {"base_url": "", "api_key": "", "text_model": ""}
        self._loader.write_file("providers.toml", data)
        self._reload()
        from omnia.core.config.models import custom_provider_name

        return custom_provider_name(label)

    def remove_custom_provider(self, domain: str, provider: str) -> None:
        """Delete one of the user's endpoints, and the secrets it stored.

        The secrets go too: leaving an orphaned key behind means a credential outliving every
        reference to it, which is the kind of thing nobody ever goes back and cleans up.

        Raises:
            ValueError: when ``provider`` is not a custom endpoint. A shipped provider has no
                delete — removing ``gemini`` would mean removing support for it.
        """
        from omnia.core.config.models import custom_provider_label

        _require_custom_domain(domain)
        label = custom_provider_label(provider)
        if not label:
            raise ValueError(f"not a removable endpoint: {provider}")
        data = self._loader.read_file("providers.toml")
        table = data.get(domain, {}).get("custom", {})
        for field in list(table.get(label, {})):
            with contextlib.suppress(Exception):
                # `forget_all`, not `forget`: a credential file is stored under the same stem
                # plus the extension it arrived with, so forgetting the stem alone left it on
                # disk with nothing referencing it.
                self._secrets.forget_all(self._secret_name(domain, provider, field))
        if label not in table:
            # Like `_provider_table` and unlike the old silent `pop`: every other custom path
            # refuses a label that is not there, and a removal reporting success for an
            # endpoint it did not find is the asymmetry that bites the next caller.
            raise ValueError(_NO_SUCH_ENDPOINT.format(label=label))
        table.pop(label)
        slot = data.get(domain, {}).get(LEGACY_ENDPOINT_PROVIDER)
        shared = SecretsStore.value_ref(self._secret_name(domain, provider, "api_key"))
        if (
            domain == "llm"
            and isinstance(slot, dict)
            and slot.get("moved_to") == label
            and slot.get("api_key") == shared
        ):
            # The retired slot names the very key file just shredded (ADR-022). Left as it is,
            # it points at nothing, and an endpoint added again under this label would store
            # its key in that file, handing a new server's token to the slot's old address.
            # `moved_to` stays, so the removal stays a removal.
            slot["api_key"] = ""
        # Otherwise the domain goes on naming an endpoint that is gone. `active()` returns None,
        # so the hub falls back to a bare `openai_compatible` with no base URL and no key, and
        # every generation — plus language-detect, Auto-prompt and Improve — fails with
        # "requires an api_key", pointing the user at a credential rather than at the endpoint
        # they deleted. A shipped provider at least still reaches "Unknown provider"; the
        # `custom:` branch rewrites the name first and loses even that.
        section = data.setdefault(domain, {})
        if section.get("provider") == provider:
            section["provider"] = self._default_provider(domain)
        self._loader.write_file("providers.toml", data)
        self._reload()

    def rename_custom_provider(self, domain: str, provider: str, label: str) -> str:
        """Give one of the user's endpoints a new label; returns its new provider id.

        The old label stays a valid id: it is recorded in the endpoint's ``former_labels``,
        which :meth:`LLMSettings.canonical_provider` resolves, because a preset or a Smart Notes
        field in the SYNCED collection may pin it and nothing rewrites the collection (ADR-010,
        the rule ADR-022 set for the retired slot). What this machine's own ``providers.toml``
        names — a domain's ``provider`` — is rewritten. Each secret moves to the file named for
        the new label: the new file first, then the TOML naming it, then the old file, the
        order in which a failure at any step leaves no reference to a missing key.

        Raises:
            ValueError: ``provider`` is not an endpoint, it does not exist, or ``label`` is
                blank or already taken by another endpoint.
        """
        from omnia.core.config.models import custom_provider_label, custom_provider_name

        _require_custom_domain(domain)
        old_label = custom_provider_label(provider)
        label = label.strip()
        if not old_label or not label:
            raise ValueError(f"not a renamable endpoint: {provider!r} -> {label!r}")
        data = self._loader.read_file("providers.toml")
        section = data.setdefault(domain, {})
        table = section.setdefault("custom", {})
        if old_label not in table:
            raise ValueError(_NO_SUCH_ENDPOINT.format(label=old_label))
        if label_in_use([name for name in table if name != old_label], label):
            raise ValueError(
                Text(
                    "There is already an endpoint called “{label}”.",
                    "Đã có một endpoint tên “{label}”.",
                ).format(label=label)
            )
        _refuse_former_label(
            {name: value for name, value in table.items() if name != old_label}, label
        )
        renamed = custom_provider_name(label)
        if old_label.casefold() == label.casefold():
            # One file on a case-insensitive disk: moving its secrets would delete them.
            return provider
        entry = dict(table.pop(old_label))
        stale: list[str] = []
        for field, value in list(entry.items()):
            old_name = self._secret_name(domain, provider, field)
            if value != SecretsStore.value_ref(old_name):
                continue
            secret = str(self._secrets.resolve(value) or "")
            entry[field] = self._secrets.store_value(
                self._secret_name(domain, renamed, field), secret
            )
            stale.append(old_name)
        former = [str(item) for item in entry.get("former_labels", []) or []]
        entry["former_labels"] = [*former, old_label]
        table[label] = entry
        for name in PROVIDER_SECTIONS:
            kind = data.get(name)
            if isinstance(kind, dict) and kind.get("provider") == provider:
                kind["provider"] = renamed
        self._loader.write_file("providers.toml", data)
        for name in stale:
            with contextlib.suppress(Exception):
                # As `remove_custom_provider`: a credential file is stem + extension.
                self._secrets.forget_all(name)
        self._reload()
        _logger.info("renamed endpoint '%s' to '%s'", old_label, label)
        return renamed

    def migrate_legacy_endpoint(self) -> str:
        """Move a configured ``[llm.openai_compatible]`` into a named endpoint (ADR-022).

        Once per machine, at startup: the move marks the slot, so every later call finds
        nothing to do unless an older build wrote the slot's id back into ``[llm].provider``,
        which it points at the endpoint again. Touches ``providers.toml`` and ``.secrets/``
        only — both local files under either storage backend — and never the collection.

        An explicit call rather than part of the constructor, so building a repository stays
        free of side effects for the tests and tools that do it.

        Returns:
            The endpoint's label when this call moved the slot, else ``""``.
        """
        data = self._loader.read_file("providers.toml")
        migration = LegacyEndpointMigration(self._secrets.resolve, self._secret_name)
        result = migration.run(data)
        # The new key, then the TOML naming it, then the old key — the one order in which a
        # failure at any step leaves a key file behind every reference on disk.
        if result.changed:
            if result.moved_to:
                self._keep_pre_move_copy()
            if result.new_secret is not None:
                self._secrets.store_value(
                    result.new_secret.name, result.new_secret.value
                )
            self._loader.write_file("providers.toml", data)
        # On every run, even one that wrote nothing: nothing on disk names these, and a crash
        # before this line on the run that moved the key is only cleaned up here.
        for name in result.stale_secrets:
            self._secrets.forget(name)
        if not result.changed:
            # Nothing written, and that matters: tomli_w drops every comment in the file, so
            # a write that changed nothing would still strip the user's notes on every start.
            return ""
        self._reload()
        # The label only: never the key, and never the host it points at.
        if result.moved_to:
            _logger.info(
                "moved [llm.openai_compatible] to endpoint '%s'", result.moved_to
            )
        else:
            _logger.info(
                "[llm].provider named [llm.openai_compatible] again; pointed it at the "
                "endpoint the slot moved to"
            )
        return result.moved_to

    #: Where :meth:`migrate_legacy_endpoint` keeps providers.toml as it was before the move.
    _PRE_MOVE_COPY = "providers.toml.pre-022"

    def _keep_pre_move_copy(self) -> None:
        """Copy providers.toml, as it is before the move rewrites it, into ``.secrets/``.

        tomli_w writes no comments, so the move's write drops every comment the user put in the
        file, and it is the one write this build makes without being asked. The copy is how
        they get them back. In ``.secrets/`` because the file may hold an inline key, and that
        is the one place Omnia keeps files that must never leak.

        Never overwritten: a second real move takes hand-editing ``moved_to`` away, and by then
        the file has already lost its comments. A copy that cannot be made raises, so the move
        does not happen without one; the slot then keeps resolving unmoved.
        """
        ref = SecretsStore.FILE_SCHEME + self._PRE_MOVE_COPY
        kept = Path(str(self._secrets.resolve(ref)))
        if kept.exists():
            return
        source = self._loader.config_dir / "providers.toml"
        self._secrets.import_file(self._PRE_MOVE_COPY, str(source))
        # The path only: the copy itself may hold a key.
        _logger.info(
            "kept providers.toml as it was before the move at %s; copy the comments you want "
            "out of it, as restoring the whole file needs the key entered again",
            kept,
        )

    @staticmethod
    def _default_provider(domain: str) -> str:
        """The provider a domain falls back to, read from the settings model's own default."""
        model = {"llm": LLMSettings, "tts": TTSSettings, "stt": STTSettings}[domain]
        return str(model.__fields__["provider"].default)

    #: Characters Windows forbids in a filename. A custom endpoint's provider id contains a
    #: colon (``custom:mine``), which is legal on Linux and macOS and not on Windows — where
    #: the write simply fails and the credential is never stored. Caught by the CI matrix's
    #: Windows leg, which is exactly what it is for.
    _UNSAFE_IN_FILENAMES = ':*?"<>|/\\'

    @classmethod
    def _secret_name(cls, domain: str, provider: str, field: str) -> str:
        """The secrets filename for a credential field: ``<domain>.<provider>.<field>``.

        Dotted + domain-prefixed: the domain keeps ``llm.openai.api_key`` and
        ``tts.openai.api_key`` (same provider name across domains) from colliding on one file.

        Characters no filesystem in the matrix accepts are percent-encoded. Encoding rather
        than substituting keeps the mapping injective: collapsing them all to ``-`` made the
        labels ``a:b`` and ``a-b`` share one file, so adding the second endpoint overwrote the
        first one's key. A shipped provider's name contains none of these characters, so its
        filename is unchanged and existing secrets keep resolving.
        """
        # `%` first, or an encoded name and a literal one could still collide.
        safe = provider.replace("%", "%25")
        for char in cls._UNSAFE_IN_FILENAMES:
            safe = safe.replace(char, f"%{ord(char):02X}")
        return f"{domain}.{safe}.{field}"

    def _write_provider_field(
        self, domain: str, provider: str, field: str, value: str
    ) -> None:
        """Write one raw value to ``[<domain>.<provider>].<field>`` and reload."""
        if domain not in PROVIDER_SECTIONS:
            raise ValueError(f"unknown provider domain: {domain}")
        data = self._loader.read_file("providers.toml")
        # Through `_provider_table` like every other writer: a custom endpoint nests, and the
        # flat write this used to do produced a second table nothing reads — the setting was
        # accepted, the file changed, and nothing happened. Not reachable today (custom cards
        # declare no file-typed field) which is why it is worth closing now rather than after
        # one does.
        self._provider_table(data, domain, provider)[field] = value
        self._loader.write_file("providers.toml", data)
        self._reload()

    def _resolved(self, config: OmniaConfig) -> OmniaConfig:
        """``config`` with every credential reference resolved (see :meth:`_resolve_secrets`)."""
        self._resolve_secrets(config)
        return config

    def _resolve_secrets(self, config: OmniaConfig) -> None:
        """Replace any ``secret:`` / ``secret-file:`` reference in ``config``'s provider sections.

        Runs on every load, BEFORE the config is published, so providers receive plain
        credentials; the reference scheme is an on-disk concern only.

        Walks the DICT-valued subsections too, which is where the user's own endpoints live.
        Only direct ``BaseModel`` attributes were visited before, so a custom endpoint's
        ``secret:`` reference was handed to the provider verbatim — it authenticated with the
        literal string ``secret:llm.custom-mine.api_key`` and every request was rejected.
        """
        for domain in sorted(PROVIDER_SECTIONS):
            section = getattr(config, domain)
            for name in type(section).__fields__:
                self._resolve_in(getattr(section, name, None))

    def _resolve_in(self, value: Any) -> None:
        """Replace every credential reference inside ``value``, whatever shape it arrives in.

        One function for both shapes rather than two loops: the next settings model to hold a
        map of subsections gets this for free, and cannot be forgotten the way ``custom`` was.
        """
        if isinstance(value, dict):
            for item in value.values():
                self._resolve_in(item)
            return
        if not isinstance(value, BaseModel):
            return
        for field in type(value).__fields__:
            field_value = getattr(value, field, None)
            if self._secrets.is_ref(field_value):
                setattr(value, field, self._secrets.resolve(field_value))

    @staticmethod
    def _tts_voice_field(provider: str) -> Optional[str]:
        """The settings field a TTS provider stores its selectable voice in (or None).

        Most providers use ``voice``; piper has no named voice — its selectable value is the
        ``.onnx`` model, so it stores into ``model``. A voice-less provider (google_translate)
        returns None: its settings model has neither field, so the value has nowhere to land.
        """
        sub = getattr(TTSSettings(), provider, None)
        if sub is None:
            return None
        fields = type(sub).__fields__
        if "voice" in fields:
            return "voice"
        if "model" in fields:
            return "model"
        return None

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
            return "machine.toml"
        return "features.toml"

    def _reload(self) -> None:
        """Re-read the config, and publish it only once its credentials are resolved.

        A provider hub reads the settings from generation threads. Assigned first and resolved
        after, a thread reading in between could build a provider whose key is the literal
        ``secret:`` reference, and the request would be rejected for a key that is fine.
        """
        config = self._resolved(self._loader.load())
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


def _refuse_former_label(endpoints: dict[str, Any], label: str) -> None:
    """Refuse ``label`` when another endpoint was once called that.

    Its former label still resolves to it (synced choices and presets pin it): a new endpoint
    of that name would take them over.

    Raises:
        ValueError: ``label`` is one of those endpoints' ``former_labels``.
    """
    former = [
        str(name)
        for table in endpoints.values()
        if isinstance(table, dict)
        for name in (table.get("former_labels") or [])
    ]
    if label_in_use(former, label):
        raise ValueError(
            Text(
                "“{label}” is the former name of another endpoint, and choices synced from "
                "other computers still use it: pick another name.",
                "“{label}” là tên cũ của một endpoint khác, và các lựa chọn đồng bộ từ máy "
                "khác vẫn dùng tên đó: hãy chọn tên khác.",
            ).format(label=label)
        )

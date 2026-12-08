"""Writes to the provider sections of ``providers.toml`` (:class:`ProviderSettingsWriter`)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Optional

from omnia.core.components.config.models import (
    PROVIDER_SECTIONS,
    LLMSettings,
    OmniaConfig,
    STTSettings,
    TTSSettings,
)
from omnia.core.components.config.storage.loader import BaseConfigLoader
from omnia.core.components.config.storage.secrets_store import SecretsStore
from omnia.core.language.i18n import Text

#: Said by every writer that is handed an endpoint the config no longer has: the AI settings
#: window shows it as the answer to the click (``message_of``).
NO_SUCH_ENDPOINT = Text(
    "There is no endpoint called “{label}”.", "Không có endpoint nào tên “{label}”."
)


class ProviderSettingsWriter:
    """The active provider per kind, its fields and credentials, and the Auto-detect voices.

    Every write lands in ``providers.toml`` (never the synced collection: it can hold a key),
    routes a secret into the :class:`SecretsStore` so only a reference reaches the TOML, and
    reloads the repository.
    """

    def __init__(
        self,
        loader: BaseConfigLoader,
        secrets: SecretsStore,
        *,
        config: Callable[[], OmniaConfig],
        reload: Callable[[], None],
    ) -> None:
        """Args:
        loader: Reads and writes the live files.
        secrets: Where a credential goes instead of the TOML.
        config: The repository's current validated core config.
        reload: Re-reads the config after a write.
        """
        self._loader = loader
        self._secrets = secrets
        self._config = config
        self._reload = reload

    def set_active_llm(
        self,
        provider: str,
        *,
        text_model: Optional[str] = None,
        image_model: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> None:
        """Set the active LLM provider (and optionally its text/image model), preserving creds.

        ``mode`` (an endpoint with per-model modes, ADR-067) is written beside the model given,
        as ``text_mode`` / ``image_mode``; ``""`` clears it.

        Writes ``[llm].provider`` plus the chosen model field on that provider's subsection in
        providers.toml, then reloads. Other fields (api keys, base urls) are left untouched.
        Used by the Account default-model picker (text → ``text_model``, image →
        ``image_model``).

        Goes through ``provider_table`` for the same reason ``set_provider_fields`` does: a
        custom endpoint lives at ``[llm.custom.<label>]``, and writing it flat produced a
        SECOND table, ``[llm."custom:mine"]``, that nothing reads. The picker accepted the
        choice, the file changed, and the setting had no effect.
        """
        data = self._loader.read_file("providers.toml")
        llm = data.setdefault("llm", {})
        llm["provider"] = provider
        if text_model is not None or image_model is not None:
            sub = self.provider_table(data, "llm", provider)
            if text_model is not None:
                sub["text_model"] = text_model
                if mode is not None:
                    sub["text_mode"] = mode
            if image_model is not None:
                sub["image_model"] = image_model
                if mode is not None:
                    sub["image_mode"] = mode
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_active_tts(
        self,
        provider: str,
        *,
        model: Optional[str] = None,
        mode: Optional[str] = None,
        voice: Optional[str] = None,
    ) -> None:
        """Set the active TTS provider, its model and its voice (Provider → Model → Voice).

        A blank/None ``voice`` keeps the provider's stored voice. A non-empty value is written
        to the provider's voice field — ``voice`` for most, but ``model`` for piper (whose
        selectable "voice" is its ``.onnx`` model, not a named voice) — and skipped for a
        voice-less provider like google_translate. A non-empty ``model`` goes to the
        provider's ``model`` field where it has one (an OpenAI-family voice's TTS model).

        An endpoint of the user's own (``custom:<label>``) keeps its section under
        ``[llm.custom.<label>]``: its model, mode and voice are ``[tts].endpoint_model`` /
        ``endpoint_mode`` / ``endpoint_voice``, always written with it (blank: the card's own
        Sound model, the server's choice of mode, the model's own voice), so one endpoint's
        choice never carries over to another.

        A ``voice`` of :data:`~omnia.core.intelligence.providers.presets.AUTO_VOICES` is
        Auto-detect: kept as ``[tts].auto_detect_voice``, never as the provider's voice (no
        provider has it); any other ``voice`` said (``""``: the model's own) switches it off,
        and ``None`` keeps it (a model removed from under it, say).
        """
        data = self._loader.read_file("providers.toml")
        from omnia.core.components.config.models import custom_provider_label
        from omnia.core.intelligence.providers.presets import AUTO_VOICES

        tts = data.setdefault("tts", {})
        tts["provider"] = provider
        if voice is not None:
            tts["auto_detect_voice"] = voice == AUTO_VOICES
        if voice == AUTO_VOICES:
            voice = None
        endpoint = bool(custom_provider_label(provider))
        # Cleared when switching away from an endpoint, so a later custom default never
        # speaks with a model or voice saved for a DIFFERENT endpoint it never named.
        tts["endpoint_voice"] = voice or "" if endpoint else ""
        tts["endpoint_model"] = model or "" if endpoint else ""
        tts["endpoint_mode"] = mode or "" if endpoint else ""
        if not endpoint:
            field = self._tts_voice_field(provider)
            if voice and field:
                tts.setdefault(provider, {})[field] = voice
            if model and self._tts_has_model(provider):
                tts.setdefault(provider, {})["model"] = model
        self._loader.write_file("providers.toml", data)
        self._reload()

    def set_active_stt(
        self, provider: str, *, model: Optional[str] = None, mode: Optional[str] = None
    ) -> None:
        """Set the active speech-to-text provider (and optionally its model), keeping the rest.

        Writes ``[stt].provider`` plus, when given, ``model`` on that provider's subsection in
        providers.toml, then reloads. A blank/None ``model`` only switches the provider. Used by
        the AI settings Speech recognition default picker.

        An endpoint of the user's own (``custom:<label>``) has no speech section: its model is
        ``[stt].endpoint_model``, always written with it (blank: the endpoint's own default), so
        one endpoint's model never carries over to another; so is its ``endpoint_mode``
        (``mode``, ADR-067; blank: the server's own choice).

        Raises:
            ValueError: for an endpoint that does not exist.
        """
        from omnia.core.components.config.models import custom_provider_label

        data = self._loader.read_file("providers.toml")
        if custom_provider_label(provider):
            self.provider_table(data, "llm", provider)  # refuses a removed endpoint
            stt = data.setdefault("stt", {})
            stt["provider"] = provider
            stt["endpoint_model"] = model or ""
            stt["endpoint_mode"] = mode or ""
            self._loader.write_file("providers.toml", data)
            self._reload()
            return
        data.setdefault("stt", {})["provider"] = provider
        if model:
            self.provider_table(data, "stt", provider)["model"] = model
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
        provider = self.write_target(domain, provider)
        data = self._loader.read_file("providers.toml")
        sub = self.provider_table(data, domain, provider)
        for field, kind, value in updates:
            if kind == "file":
                continue
            if kind == "secret":
                sub[field] = (
                    self._secrets.store_value(
                        self.secret_name(domain, provider, field), value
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
        provider = self.write_target(domain, provider)
        name = self.secret_name(domain, provider, field) + Path(src_path).suffix
        ref = self._secrets.import_file(name, src_path)
        self._write_provider_field(domain, provider, field, ref)
        return str(self._secrets.resolve(ref))

    def write_target(self, domain: str, provider: str) -> str:
        """The provider a write to ``provider`` lands on, the retired LLM slot resolved.

        Reads of ``openai_compatible`` resolve to the endpoint the slot moved to
        (:meth:`LLMSettings.subsection`), so a write must too, or it is accepted and then never
        read. Only for ``llm``: TTS has an ``openai_compatible`` of its own that nothing retired.
        """
        if domain != "llm":
            return provider
        return self._config().llm.canonical_provider(provider)

    def provider_table(self, data: dict, domain: str, provider: str) -> dict:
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
        stay removed, so every writer but ``CustomEndpoints.add`` must find it or fail.

        The retired ``openai_compatible`` LLM slot is resolved first (:meth:`write_target`),
        so a write through it lands on its endpoint — and, once that endpoint is removed, is
        refused like a write to any other removed endpoint.

        Raises:
            ValueError: for a custom endpoint that does not exist.
        """
        from omnia.core.components.config.models import custom_provider_label

        provider = self.write_target(domain, provider)
        label = custom_provider_label(provider)
        if label:
            table = data.setdefault(domain, {}).setdefault("custom", {})
            if label not in table:
                raise ValueError(NO_SUCH_ENDPOINT.format(label=label))
            return table[label]
        return data.setdefault(domain, {}).setdefault(provider, {})

    def _write_provider_field(
        self, domain: str, provider: str, field: str, value: str
    ) -> None:
        """Write one raw value to ``[<domain>.<provider>].<field>`` and reload."""
        if domain not in PROVIDER_SECTIONS:
            raise ValueError(f"unknown provider domain: {domain}")
        data = self._loader.read_file("providers.toml")
        # Through `provider_table` like every other writer: a custom endpoint nests, and the
        # flat write this used to do produced a second table nothing reads — the setting was
        # accepted, the file changed, and nothing happened. Not reachable today (custom cards
        # declare no file-typed field) which is why it is worth closing now rather than after
        # one does.
        self.provider_table(data, domain, provider)[field] = value
        self._loader.write_file("providers.toml", data)
        self._reload()

    @staticmethod
    def default_provider(domain: str) -> str:
        """The provider a domain falls back to, read from the settings model's own default."""
        model = {"llm": LLMSettings, "tts": TTSSettings, "stt": STTSettings}[domain]
        return str(model.__fields__["provider"].default)

    #: Characters Windows forbids in a filename. A custom endpoint's provider id contains a
    #: colon (``custom:mine``), which is legal on Linux and macOS and not on Windows — where
    #: the write simply fails and the credential is never stored. Caught by the CI matrix's
    #: Windows leg, which is exactly what it is for.
    _UNSAFE_IN_FILENAMES = ':*?"<>|/\\'

    @classmethod
    def secret_name(cls, domain: str, provider: str, field: str) -> str:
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

    @staticmethod
    def _tts_has_model(provider: str) -> bool:
        """Whether a TTS provider's settings name a model beside its voice (OpenAI's)."""
        sub = getattr(TTSSettings(), provider, None)
        fields = type(sub).__fields__ if sub is not None else {}
        return "model" in fields and "voice" in fields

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

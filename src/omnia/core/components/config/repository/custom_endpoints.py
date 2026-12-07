"""The learner's own LLM endpoints: added, removed and renamed, and the retired slot moved (ADR-022)."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from omnia.core.components.config.models import (
    LEGACY_ENDPOINT_PROVIDER,
    PROVIDER_SECTIONS,
    label_in_use,
)
from omnia.core.components.config.repository.legacy_endpoint import (
    LegacyEndpointMigration,
)
from omnia.core.components.config.repository.provider_writer import (
    NO_SUCH_ENDPOINT,
    ProviderSettingsWriter,
)
from omnia.core.components.config.storage.loader import BaseConfigLoader
from omnia.core.components.config.storage.secrets_store import SecretsStore
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text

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


class CustomEndpoints:
    """The ``[llm.custom.<label>]`` endpoints: one table each, credentials in the secrets store.

    A label is an id other devices may have stored (presets, Smart Notes fields), so a rename
    keeps the old label resolvable and a removal shreds the secrets it stored (ADR-010,
    ADR-022). Every change lands in ``providers.toml`` and reloads the repository.
    """

    def __init__(
        self,
        loader: BaseConfigLoader,
        secrets: SecretsStore,
        *,
        reload: Callable[[], None],
    ) -> None:
        self._loader = loader
        self._secrets = secrets
        self._reload = reload

    def add(self, domain: str, label: str) -> str:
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
        from omnia.core.components.config.models import custom_provider_name

        return custom_provider_name(label)

    def remove(self, domain: str, provider: str) -> None:
        """Delete one of the user's endpoints, and the secrets it stored.

        The secrets go too: leaving an orphaned key behind means a credential outliving every
        reference to it, which is the kind of thing nobody ever goes back and cleans up.

        Raises:
            ValueError: when ``provider`` is not a custom endpoint. A shipped provider has no
                delete — removing ``gemini`` would mean removing support for it.
        """
        from omnia.core.components.config.models import custom_provider_label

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
                self._secrets.forget_all(
                    ProviderSettingsWriter.secret_name(domain, provider, field)
                )
        if label not in table:
            # Like `ProviderSettingsWriter.provider_table` and unlike the old silent `pop`: every other custom path
            # refuses a label that is not there, and a removal reporting success for an
            # endpoint it did not find is the asymmetry that bites the next caller.
            raise ValueError(NO_SUCH_ENDPOINT.format(label=label))
        table.pop(label)
        slot = data.get(domain, {}).get(LEGACY_ENDPOINT_PROVIDER)
        shared = SecretsStore.value_ref(
            ProviderSettingsWriter.secret_name(domain, provider, "api_key")
        )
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
            section["provider"] = ProviderSettingsWriter.default_provider(domain)
        self._loader.write_file("providers.toml", data)
        self._reload()

    def rename(self, domain: str, provider: str, label: str) -> str:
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
        from omnia.core.components.config.models import (
            custom_provider_label,
            custom_provider_name,
        )

        _require_custom_domain(domain)
        old_label = custom_provider_label(provider)
        label = label.strip()
        if not old_label or not label:
            raise ValueError(f"not a renamable endpoint: {provider!r} -> {label!r}")
        data = self._loader.read_file("providers.toml")
        section = data.setdefault(domain, {})
        table = section.setdefault("custom", {})
        if old_label not in table:
            raise ValueError(NO_SUCH_ENDPOINT.format(label=old_label))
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
            old_name = ProviderSettingsWriter.secret_name(domain, provider, field)
            if value != SecretsStore.value_ref(old_name):
                continue
            secret = str(self._secrets.resolve(value) or "")
            entry[field] = self._secrets.store_value(
                ProviderSettingsWriter.secret_name(domain, renamed, field), secret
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
                # As `remove`: a credential file is stem + extension.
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
        migration = LegacyEndpointMigration(
            self._secrets.resolve, ProviderSettingsWriter.secret_name
        )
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

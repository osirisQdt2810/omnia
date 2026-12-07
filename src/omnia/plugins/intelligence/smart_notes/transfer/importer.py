"""A reviewed import plan carried out: tools, note type, then configuration (:class:`BundleImporter`)."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import USER_TOOL_PREFIX
from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
    NoteTypeBundle,
)
from omnia.plugins.intelligence.smart_notes.transfer.import_planner import (
    MODE_OVERWRITE,
    ImportPlan,
)
from omnia.plugins.intelligence.smart_notes.transfer.remap import (
    RemapReport,
    remap_note_type_config,
)
from omnia.plugins.intelligence.smart_notes.transfer.target import (
    TransferError,
    TransferTarget,
)


@dataclass
class ImportResult:
    """What an import actually did."""

    note_type: str
    created_note_type: bool
    fields_configured: int
    tools_written: list[str] = dataclass_field(default_factory=list)
    tools_failed: list[str] = dataclass_field(default_factory=list)
    remap: Optional[RemapReport] = None


class BundleImporter:
    """Writes what an :class:`ImportPlan` says, in the order that keeps the result consistent."""

    def __init__(self, col: Any) -> None:
        self._col = col
        self._target = TransferTarget(col)

    # --- applying an import ----------------------------------------------------------------------
    def apply(
        self,
        bundle: NoteTypeBundle,
        plan: ImportPlan,
        *,
        tool_loader: Any = None,
    ) -> ImportResult:
        """Carry out ``plan``. Writes the tools, the note type, and the configuration.

        Order matters, and "tools first" means WRITTEN AND LOADED first. Writing the file is not
        enough: a chain resolves a tool through the registry, and :func:`remap_note_type_config`
        asks the registry which of a tool's params name fields. A tool that is on disk but
        unregistered is invisible to both — so its ``sentence_field`` keeps the OLD name while
        ``depends_on`` is rewritten to the new one, leaving the graph and the tool disagreeing,
        and the tool reading a field the note type does not have. It is also dead for the rest of
        the session, since nothing loads ``user_files/tools`` again until the next Anki start.
        """
        written: list[str] = []
        failed: list[str] = []
        if tool_loader is not None:
            for tool_name in plan.tools_to_install:
                outcome = self._install_tool(
                    tool_loader, tool_name, bundle.user_tools[tool_name]
                )
                (written if outcome is None else failed).append(
                    tool_name if outcome is None else f"{tool_name}: {tr(outcome)}"
                )

        created = False
        if plan.creates_note_type:
            self._add_note_type(bundle, plan.target_note_type)
            created = True

        config, report = remap_note_type_config(
            bundle.smart_notes, plan.renames, note_type_name=plan.target_note_type
        )
        config = config.copy(update={"decks": self._target.deck_ids(bundle.deck_names)})
        if plan.mode == MODE_OVERWRITE:
            config = self._merged_with_local(config, plan.target_note_type)
        self._target.write_config_entry(config)

        return ImportResult(
            note_type=plan.target_note_type,
            created_note_type=created,
            fields_configured=len(config.fields),
            tools_written=written,
            tools_failed=failed,
            remap=report,
        )

    def _merged_with_local(
        self, config: SmartNotesNoteTypeConfig, note_type: str
    ) -> SmartNotesNoteTypeConfig:
        """Return ``config`` with everything the imported file did not speak to left as it was.

        Overwrite means "put the file's setup onto this note type" — not "delete the parts the
        file has nothing to say about". That has to cover the WHOLE config, not just the rules:
        the first version of this merged ``fields`` alone, so a bundle whose base field had no
        counterpart here cleared the local one, and every kept rule with an empty prompt then
        compiled with ``source_field=""`` and generated from nothing. Kept but inert is worse than
        dropped, because nothing says it happened.

        Per key, and each for its own reason:

        ``fields``
            The file's rules, then the local rules for fields it does not configure, in the order
            the target had them. Their edges stay valid — overwrite does not touch the note type's
            fields, so everything they name still exists.
        ``base_field``
            The file's, unless the mapping gave it no counterpart here (then it is ``""``), in
            which case the local one stays. A config with no base field generates nothing.
        ``decks``
            The file's, unless it names none that resolve here. ``[]`` does not mean "no
            restriction was carried", it means **all decks** — so taking the file's empty list
            would silently switch generation on in decks the user had deliberately excluded.
        ``node_positions``
            Both, the file's winning. They are per field name, so the kept rules keep their place
            on the graph canvas instead of the layout jumping.
        anything else
            Local values survive when the file has no key for them, which is what keeps a config
            written by a NEWER Omnia intact through an import from an older one (ADR-010).

        Args:
            config: The remapped configuration about to be written.
            note_type: The target note type's name.

        Returns:
            ``config``, or the merge of it over what is already there.
        """
        existing = self._target.settings().note_type_config(note_type)
        if existing is None:
            return config
        imported = {rule.field for rule in config.fields}
        merged = {**existing.dict(), **config.dict()}
        merged.update(
            fields=[
                *config.fields,
                *[rule for rule in existing.fields if rule.field not in imported],
            ],
            base_field=config.base_field or existing.base_field,
            decks=config.decks or existing.decks,
            node_positions={**existing.node_positions, **config.node_positions},
        )
        return SmartNotesNoteTypeConfig(**merged)

    @staticmethod
    def _install_tool(
        tool_loader: Any, tool_name: str, source_text: str
    ) -> Optional[str]:
        """Write a carried tool and register it. Returns None on success, else the reason.

        The write-then-load pair mirrors what the Tools tab does when the user saves one
        (``UserToolsController.on_save``): the store owns the file, the loader owns the registry,
        and only the second makes the tool resolvable. A bundle from an older Omnia carries
        tools written against the old module paths; their imports are moved first (ADR-078).
        """
        from omnia.plugins.intelligence.smart_notes.toolbox.imports import (
            ImportRewriter,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
            UserToolSource,
        )

        slug = tool_name[len(USER_TOOL_PREFIX) :]
        source_text = ImportRewriter().rewrite(source_text).text
        try:
            tool_loader.store.write(UserToolSource.parse(slug, source_text))
        except Exception as exc:
            return Text(
                "could not be saved ({error})", "không lưu được ({error})"
            ).format(error=exc)
        load = tool_loader.load(slug)
        if not getattr(load, "ok", False):
            # The import still applies — but the chain using this tool will not run, and saying so
            # is the difference between a known gap and a mystery.
            return getattr(load, "error", "") or Text(
                "could not be loaded", "không nạp được"
            )
        return None

    def _add_note_type(self, bundle: NoteTypeBundle, name: str) -> None:
        """Add the bundle's note type under ``name``.

        ``id = 0`` is what tells Anki to mint a fresh one: keeping the source collection's id would
        either collide with an unrelated local note type or silently graft this configuration onto
        it. ``usn``/``mod`` are ZEROED rather than removed for the same reason — they describe the
        OTHER collection's sync state, and Anki stamps its own on add — but the backend deserialises
        the legacy dict with both keys REQUIRED, so dropping them fails the add outright
        (``JsonError: missing field 'mod'``).
        """
        col = self._col
        schema = dict(bundle.anki_note_type or {})
        schema["name"] = name
        schema["id"] = 0
        schema["usn"] = 0
        schema["mod"] = 0
        try:
            col.models.add_dict(schema)
        except Exception as exc:
            raise TransferError(
                Text(
                    "Anki refused the note type: {error}",
                    "Anki từ chối note type này: {error}",
                ).format(error=exc)
            ) from exc

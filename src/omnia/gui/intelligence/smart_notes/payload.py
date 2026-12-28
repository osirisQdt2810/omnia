"""The Smart Notes page's data: table rows to and from the note-type config, and what each op returns.

Pure: the config models, the provider catalog and the tool registry, nothing from ``aqt``/``anki``.
The page itself is built by :mod:`~omnia.gui.intelligence.smart_notes.document`.

- :class:`FieldRowCodec`: one table row per field, mapped to and from
  :class:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesFieldConfig`.
- :class:`PagePayload`: what the ``load`` op answers, and the catalog the page is baked with.

The dependency graph's payload is :mod:`~omnia.gui.intelligence.smart_notes.dependency_graph`'s.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from omnia.core.intelligence.providers.tts import TTS_PROVIDERS, TTSVoice
from omnia.gui.intelligence.smart_notes.dependency_graph import DependencyGraphPayload
from omnia.plugins.intelligence.smart_notes.config import (
    DEFAULT_TOOL_NAME,
    CompiledToolSpec,
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
    chain_reads_prompt,
)
from omnia.plugins.intelligence.smart_notes.engine.voice.voice_pick import (
    random_voice_catalog,
)

#: The kinds of field a row can generate, in the order the page offers them.
FIELD_TYPES = ("text", "tts", "image")
_DEP_KINDS = ("hard", "soft")

#: What ``row_to_payload`` shows for a row with no stored chain: the legacy ``ai`` default,
#: written out so the page can display and edit it like any other chain.
_DEFAULT_CHAIN_PAYLOAD: list[dict[str, object]] = [
    {"tool": DEFAULT_TOOL_NAME, "params": {}}
]


class FieldRowCodec:
    """The table rows of one note type, to and from its config."""

    @staticmethod
    def rows_for_note_type(
        config: SmartNotesNoteTypeConfig | None,
        all_fields: list[str],
        base_field: str,
    ) -> list[SmartNotesFieldConfig]:
        """Return one :class:`SmartNotesFieldConfig` per NON-base field, merging saved + live.

        Every current field of the note type except ``base_field`` gets a row: a previously saved
        row is reused as-is (preserving the user's prompt/type/overrides), and a field with no
        saved row appears with defaults. Saved rows whose field no longer exists on the note type
        are dropped, and a saved row matching the base field is excluded. Order follows the note
        type's live field order so the table mirrors the editor.

        Args:
            config: The saved note-type config, or None when the note type has none yet.
            all_fields: The note type's current field names, in order.
            base_field: The designated base (input) field, never generated.

        Returns:
            The per-field rows the table renders, in ``all_fields`` order.
        """
        saved = {row.field: row for row in config.fields} if config is not None else {}
        rows: list[SmartNotesFieldConfig] = []
        for name in all_fields:
            if name == base_field:
                continue
            existing = saved.get(name)
            rows.append(
                existing.copy()
                if existing is not None
                else SmartNotesFieldConfig(field=name)
            )
        return rows

    @staticmethod
    def resolve_base_field(
        config: SmartNotesNoteTypeConfig | None, all_fields: list[str]
    ) -> str:
        """Return the base field to show: the saved one (if still present) else the first field."""
        if config is not None and config.base_field in all_fields:
            return config.base_field
        return all_fields[0] if all_fields else ""

    @staticmethod
    def field_configs_from_payload(
        rows: list[dict[str, object]],
        stored: list[SmartNotesFieldConfig] | None = None,
    ) -> list[SmartNotesFieldConfig]:
        """Build :class:`SmartNotesFieldConfig`s from the JS-posted row dicts (one per non-base field).

        Each dict carries the row's editable state (``field``, ``enabled``, ``type``, ``prompt``,
        ``prompt_locked``, ``provider``, ``model``, ``voice``, ``language``, ``speed``,
        ``audio_split``, ``applies_when``, ``overwrite``, ``depends_on``, ``tools``). A row with
        no ``field`` name is skipped; an invalid ``type`` falls back to ``"text"`` so a
        malformed payload can't raise during validation.

        ``stored`` is the note type's CURRENTLY PERSISTED rows, and it stays load-bearing even now
        that the table renders a tools column: the payload wins ONLY when it actually carries a
        ``tools`` key. A caller that posts rows without one (an older page, a partial payload) must
        keep the stored chain rather than clear it — otherwise "clear this row's chain" and "never
        rendered a chain" would be the same message. Omitting ``stored`` (the graph/preview
        callers, which never persist) simply yields the default empty chain.

        Args:
            rows: The row dicts posted from the page.
            stored: The note type's persisted rows, to carry unrendered state forward from.

        Returns:
            Validated field configs, ready to assemble into a note-type config.
        """
        saved = {row.field: row for row in stored or []}
        configs: list[SmartNotesFieldConfig] = []
        for row in rows:
            name = str(row.get("field", "")).strip()
            if not name:
                continue
            field_type = str(row.get("type", "text"))
            if field_type not in FIELD_TYPES:
                field_type = "text"
            previous = saved.get(name)
            # `tools` is passed only when there is something to say. Passing it ALWAYS would put it
            # in `__fields_set__` on every row, and `dict()` keys the ADR-010 pruning on exactly
            # that — so merely opening the dialog and saving would write the key into the synced
            # blob for every field of every note type. None means "leave it unset".
            chain = FieldRowCodec._tools_for_row(row, previous)
            extra: dict[str, object] = {} if chain is None else {"tools": chain}
            if previous is not None and previous.list_cleanup is not None:
                # Not on the page: carried forward, or saving the dialog would drop it.
                extra["list_cleanup"] = previous.list_cleanup
            if previous is not None and previous.audio_tag:
                extra["audio_tag"] = previous.audio_tag  # not on the page either
            split = FieldRowCodec._audio_split_for_row(row, previous, field_type)
            if split:
                extra["audio_split"] = split
            if previous is not None and previous.prompt_mode:
                extra["prompt_mode"] = previous.prompt_mode  # nor is this
            condition = FieldRowCodec._applies_when_for_row(row, previous)
            if condition:
                extra["applies_when"] = condition
            configs.append(
                SmartNotesFieldConfig(
                    field=name,
                    enabled=bool(row.get("enabled", False)),
                    type=field_type,
                    prompt=str(row.get("prompt", "")),
                    prompt_locked=bool(row.get("prompt_locked", False)),
                    provider=str(row.get("provider", "")),
                    model=str(row.get("model", "")),
                    voice=str(row.get("voice", "")),
                    language=str(row.get("language", "")),
                    speed=FieldRowCodec._speed_for_row(row, previous),
                    overwrite=bool(row.get("overwrite", False)),
                    depends_on=FieldRowCodec.deps_from_payload(
                        row.get("depends_on", [])
                    ),
                    **extra,
                )
            )
        return configs

    @staticmethod
    def _audio_split_for_row(
        row: dict[str, object], previous: SmartNotesFieldConfig | None, field_type: str
    ) -> str:
        """One row's "One clip per item": the POSTED choice when the page sends one, else the
        stored one (a page that never drew the picker must not clear it).

        Only a sound row speaks clips; an unknown value (a newer build's) is kept as it is.
        """
        if field_type != "tts":
            return ""
        if "audio_split" in row:
            return str(row.get("audio_split") or "")
        return previous.audio_split if previous is not None else ""

    @staticmethod
    def _applies_when_for_row(
        row: dict[str, object], previous: SmartNotesFieldConfig | None
    ) -> str:
        """One row's "Only notes with …" field: the POSTED one when the page sends it, else the
        stored one (a page that never drew the picker must not clear it)."""
        if "applies_when" in row:
            return str(row.get("applies_when") or "").strip()
        return previous.applies_when if previous is not None else ""

    @staticmethod
    def _speed_for_row(
        row: dict[str, object], previous: SmartNotesFieldConfig | None
    ) -> float:
        """Resolve one row's TTS pace: the POSTED one when the payload carries it, else the stored.

        The same distinction ``_tools_for_row`` draws, for the same reason. A page that renders the
        Speed picker posts ``speed`` on every row, so a zero there is a real "inherit the central
        rate" and must be persisted. A payload with NO ``speed`` key never rendered the picker — an
        older page, a partial payload — and clearing the rate would silently undo a choice made on
        a newer release or another device.

        A value that will not read as a number falls back to the stored one for the same reason: a
        malformed payload is not a user asking for the default.

        Args:
            row: The posted row dict.
            previous: The row's persisted counterpart, or None when it has none.

        Returns:
            The pace to persist: a multiplier, or ``0.0`` for "use the central rate".
        """
        stored = previous.speed if previous is not None else 0.0
        if "speed" not in row:
            return stored
        try:
            return max(0.0, float(row["speed"] or 0.0))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return stored

    @staticmethod
    def _chain_payload(row: SmartNotesFieldConfig) -> list[dict[str, object]]:
        """One row's chain as the page edits it, with the legacy default MADE EXPLICIT.

        Three states, and the page has to be able to show and re-post all three:

        * never set — generates with ``ai``, so the page is shown a real ``ai`` entry. Sending the
          bare ``[]`` instead would make the Tools column read "none" and the preview refuse, for a
          field that generates perfectly well: the old lie ("AI" when nothing was ticked) inverted
          rather than corrected.
        * set to empty — the user turned every tool off. Shown as empty, so reopening the dialog
          does not quietly re-tick AI and the next save does not put it back.
        * a real chain — shown as itself.

        Distinguishing the first two is why this reads ``__fields_set__`` rather than truthiness.
        It is also what makes an empty POSTED chain unambiguous: the page only ever sends one
        because somebody emptied it.

        Params are copied so the page can never alias (and mutate) the loaded config.
        """
        if not row.tools:
            return [] if "tools" in row.__fields_set__ else list(_DEFAULT_CHAIN_PAYLOAD)
        return [
            {"tool": entry.tool, "params": dict(entry.params)} for entry in row.tools
        ]

    @staticmethod
    def _tools_for_row(
        row: dict[str, object], previous: SmartNotesFieldConfig | None
    ) -> list[FieldToolConfig] | None:
        """Resolve one row's tool chain, or ``None`` to leave the field unset.

        The distinction matters both ways round. A page that renders the picker posts ``tools`` on
        every row, so an empty list there is a real "this row has no chain" and must be persisted.
        A payload with no ``tools`` key at all never rendered one, so the stored chain — possibly
        written by a newer release, or on another device — is carried forward untouched.

        Args:
            row: The posted row dict.
            previous: The row's persisted counterpart, or None when it has none.

        Returns:
            The chain to persist, or None to leave ``tools`` unset on the new config — which is
            what keeps a legacy row's persisted blob byte-identical.
        """
        posted = row.get("tools")
        if posted is None:
            if previous is None:
                return None
            return list(previous.tools) if FieldRowCodec._was_set(previous) else None
        chain = FieldRowCodec._tools_from_payload(posted)
        if FieldRowCodec._is_default_chain(chain) and not FieldRowCodec._was_set(
            previous
        ):
            # The page is HANDED the default explicitly (see row_to_payload), so a row nobody
            # touched posts it straight back. Persisting that would write a `tools` key into the
            # synced blob for every user who merely opens the dialog and saves — and a pre-ADR-010
            # device validates with extra="forbid" and no try/except, so an unknown key there is a
            # crash on every note-add hook rather than an ignored setting. Leaving it unset keeps
            # the blob byte-identical while meaning exactly the same thing.
            return None
        return chain

    @staticmethod
    def _is_default_chain(chain: list[FieldToolConfig]) -> bool:
        """Whether ``chain`` is exactly the implicit legacy default — one bare ``ai``, no params."""
        return (
            len(chain) == 1
            and chain[0].tool == DEFAULT_TOOL_NAME
            and not chain[0].params
        )

    @staticmethod
    def _was_set(previous: SmartNotesFieldConfig | None) -> bool:
        """Whether the stored row actually carries a ``tools`` key.

        ``__fields_set__`` rather than truthiness, because an EMPTY stored chain is a real choice
        ("no tool") and must not be confused with never having chosen.
        """
        return previous is not None and "tools" in previous.__fields_set__

    @staticmethod
    def _tools_from_payload(tools: object) -> list[FieldToolConfig]:
        """Build a row's ordered tool chain from its posted ``tools`` list.

        Tolerant in the same way as :func:`_deps_from_payload`: each entry is ``{tool, params}``;
        an entry that is not a dict, or that names no tool, is dropped, and non-dict ``params``
        degrade to ``{}`` — a malformed payload must never raise during validation. A tool NAME
        this build does not know is deliberately kept verbatim (it may be a user tool authored on
        another device); the pipeline degrades an unresolvable name to ``unknown_tool`` and tries
        the next tool, so preserving it is what lets the chain survive the round trip home.

        Args:
            tools: The ``tools`` value posted from the page (expected: a list of dicts).

        Returns:
            The chain entries, in posted order.
        """
        result: list[FieldToolConfig] = []
        if not isinstance(tools, list):
            return result
        for entry in tools:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("tool", "")).strip()
            if not name:
                continue
            params = entry.get("params")
            result.append(
                FieldToolConfig(
                    tool=name, params=dict(params) if isinstance(params, dict) else {}
                )
            )
        return result

    @staticmethod
    def chain_reads_prompt_payload(tools: object) -> bool:
        """Whether a row's chain, as the page holds it, reads the field's prompt.

        The Prompt cell fades for a chain that never reads it. That answer is the engine's own
        (:func:`~omnia.plugins.intelligence.smart_notes.engine.tools.registry.chain_reads_prompt`), asked here
        rather than re-derived in the page: ``reads_prompt`` is a tool's Python classmethod and
        depends on its params (``cloze`` reads the prompt only while ``sentence_field`` is blank),
        and a user tool may answer it any way it likes. A tool that never declares it, or that this
        build cannot resolve, counts as reading the prompt, so the cell stays lit.

        Args:
            tools: The row's chain as posted from (or handed to) the page — ``[{tool, params}]``,
                tolerated the same way :func:`_tools_from_payload` tolerates it.

        Returns:
            True when some tool in the chain reads the prompt (and for an empty chain).
        """
        return chain_reads_prompt(
            CompiledToolSpec(name=entry.tool, params=dict(entry.params))
            for entry in FieldRowCodec._tools_from_payload(tools)
        )

    @staticmethod
    def deps_from_payload(deps: object) -> list[FieldDep]:
        """Build the explicit dependency edges from a row's posted ``depends_on`` list.

        Each entry is ``{field, kind, auto}``; an entry with no ``field`` name is skipped and an
        invalid ``kind`` falls back to ``"hard"`` so a malformed payload can't raise during
        validation. The ``auto`` provenance flag (a classifier-written edge) round-trips so the page
        preserving it through ``collectRows``/``readDependsOn`` keeps a classifier kind from being
        downgraded to a user edge on the next save.

        Args:
            deps: The ``depends_on`` value posted from the page (expected: a list of dicts).

        Returns:
            Validated dependency edges, in posted order.
        """
        result: list[FieldDep] = []
        if not isinstance(deps, list):
            return result
        for dep in deps:
            if not isinstance(dep, dict):
                continue
            field = str(dep.get("field", "")).strip()
            if not field:
                continue
            kind = str(dep.get("kind", "hard"))
            if kind not in _DEP_KINDS:
                kind = "hard"
            result.append(
                FieldDep(
                    field=field,
                    kind=kind,
                    auto=bool(dep.get("auto", False)),
                    recompute=bool(dep.get("recompute", False)),
                )
            )
        return result

    @staticmethod
    def note_type_config_from_payload(
        note_type: str,
        base_field: str,
        rows: list[dict[str, object]],
        decks: list[int] | None = None,
        positions: Mapping[str, object] | None = None,
        stored: SmartNotesNoteTypeConfig | None = None,
    ) -> SmartNotesNoteTypeConfig:
        """Assemble a :class:`SmartNotesNoteTypeConfig` from the posted note type, base, rows, decks.

        ``positions`` is the page's pinned-node map (``{field: [x, y]}``); malformed entries (a
        value that is not a two-element list/tuple) are dropped so a bad payload can't raise.
        ``stored`` is the note type's persisted config, whose rows carry forward the per-row state
        the table cannot render (see :func:`field_configs_from_payload`) — the SAVE path passes it;
        the graph/preview paths, which never persist, do not.
        """
        return SmartNotesNoteTypeConfig(
            note_type=note_type,
            base_field=base_field,
            fields=FieldRowCodec.field_configs_from_payload(
                rows, stored.fields if stored is not None else None
            ),
            decks=[int(d) for d in (decks or [])],
            node_positions={
                str(name): [float(value[0]), float(value[1])]
                for name, value in (positions or {}).items()
                if isinstance(value, (list, tuple)) and len(value) == 2
            },
        )

    @staticmethod
    def merge_note_type_into(
        note_types: list[SmartNotesNoteTypeConfig], updated: SmartNotesNoteTypeConfig
    ) -> list[SmartNotesNoteTypeConfig]:
        """Return ``note_types`` with ``updated`` replacing its same-name entry (or appended).

        Used by the save handler: the dialog edits one note type at a time, so persisting it must
        merge that note type into the existing list without disturbing the others.
        """
        merged = [nt for nt in note_types if nt.note_type != updated.note_type]
        merged.append(updated)
        return merged

    @staticmethod
    def row_to_payload(row: SmartNotesFieldConfig) -> dict[str, object]:
        """Serialize one field config to the dict the page consumes (kept in sync with the JS)."""
        return {
            "field": row.field,
            "enabled": row.enabled,
            "type": row.type,
            "prompt": row.prompt,
            "prompt_locked": row.prompt_locked,
            "provider": row.provider,
            "model": row.model,
            "voice": row.voice,
            "language": row.language,
            # Carried to the page or the picker cannot show it — and a picker showing "inherit" for
            # a field that has a pace is not merely cosmetic: `collectRows` posts what the picker
            # shows, so the next save of ANY field on this note type would write that 0 back and
            # erase the choice. `_speed_for_row` guards the other half of this round trip.
            "speed": row.speed,
            # Carried for the same reason as speed: the Clips picker posts what it shows.
            "audio_split": row.audio_split,
            # And the "Only notes with …" picker under the field's name.
            "applies_when": row.applies_when,
            "overwrite": row.overwrite,
            "depends_on": [dep.dict() for dep in row.depends_on],
            # The ordered tool chain the Tools picker edits, with the LEGACY DEFAULT MADE
            # EXPLICIT: a row whose stored chain is unset generates with `ai`, so that is what the
            # page is shown. Sending the bare [] instead makes the Tools column read "none" and the
            # preview refuse, for a field that generates perfectly well — the old lie ("AI" when
            # nothing was ticked) inverted rather than corrected. It is also what makes an empty
            # chain UNAMBIGUOUS coming back: the page only ever posts [] because somebody emptied
            # it. Params are copied so the page can never alias (and mutate) the loaded config.
            "tools": FieldRowCodec._chain_payload(row),
            # Display only, derived from `tools` (never posted back): whether the Prompt cell
            # applies to this chain. The page re-asks through the `chain_reads_prompt` op whenever
            # the chain is edited.
            "reads_prompt": FieldRowCodec.chain_reads_prompt_payload(
                FieldRowCodec._chain_payload(row)
            ),
        }


class PagePayload:
    """What the page's ops answer, built from a note type's config."""

    @staticmethod
    def load_payload(
        note_type: str,
        config: SmartNotesNoteTypeConfig | None,
        all_fields: list[str],
        providers: list[str],
        all_decks: list[dict[str, object]] | None = None,
    ) -> dict[str, object]:
        """Build the ``load`` op's response: base field, fields, rows, providers, and decks.

        ``all_decks`` is the full ``[{id, name}, ...]`` deck list for the picker; ``decks`` is the
        config's selected deck-id subset ([] = all decks).
        """
        base_field = FieldRowCodec.resolve_base_field(config, all_fields)
        rows = FieldRowCodec.rows_for_note_type(config, all_fields, base_field)
        return {
            "note_type": note_type,
            "base_field": base_field,
            "all_fields": all_fields,
            "rows": [FieldRowCodec.row_to_payload(row) for row in rows],
            "providers": providers,
            "decks": list(config.decks) if config else [],
            "all_decks": all_decks or [],
            "graph": DependencyGraphPayload.graph_payload(
                FieldRowCodec.note_type_config_from_payload(
                    note_type,
                    base_field,
                    [FieldRowCodec.row_to_payload(row) for row in rows],
                    positions=config.node_positions if config else {},
                )
            ),
        }

    @staticmethod
    def smart_notes_catalog(
        catalog: dict[str, object],
        fetched_voices: Mapping[str, Sequence[TTSVoice]] | None = None,
    ) -> dict[str, object]:
        """``catalog`` (the provider catalog) plus each TTS provider's "Random voice" options.

        Added here, not in the provider catalog, because what a random choice means belongs to
        Smart Notes, and the provider catalog is shared with the AI settings window, which must not
        depend on a feature. A cloud provider's come from the curated seed only, never
        ``fetched_voices``: generation picks among the curated voices, so the picker must list
        exactly those. The learner's own endpoints have no seed; theirs come from
        ``fetched_voices``, and the value picked remembers them (``voice_pick``).
        """
        randoms = random_voice_catalog(TTS_PROVIDERS, fetched=fetched_voices)
        return {**catalog, "random_voices": randoms}

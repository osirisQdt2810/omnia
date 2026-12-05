"""Pure HTML/CSS/JS builder + row↔config mapping for the Smart Notes config page.

The Smart Notes dialog (``dialog.py``) is thin Qt/webview glue; this module assembles the
page from asset files under the sibling ``web/`` folder (``web/page.html`` / ``web/page.css``
and the ordered ``web/0N-*.js`` script pieces) and holds the pure mapping between the
note-type config model and the table rows, so both unit-test headless.
Everything is inlined into one document (no external <link>/<script src>) because the host
:class:`~omnia.gui.web_dialog.WebDialog` applies a strict CSP.

The page is note-type-centric: one always-present BASE (input) field that is never
generated, and one table row per other field describing how to generate it. It talks back to
Python through the WebDialog bridge with these ops:

* ``list_note_types`` → ``[name, ...]``
* ``load`` ``{note_type}`` → the note type's base field, all fields, rows, providers, decks
* ``set_base_field`` ``{note_type, base_field}`` → re-rendered rows for the new base
* ``create_field`` ``{note_type, field_name}`` → the note type's updated field names
* ``chain_reads_prompt`` ``{tools}`` → ``{reads_prompt}``: whether an edited row's chain reads
  its prompt (the Prompt cell fades when not); SYNCHRONOUS, asked after every Tools-picker edit
* ``auto_smart`` ``{note_type, base_field, rows, decks}`` → rows with prompts/types filled in
  (pushed via ``window.__snAutoResult``, optionally carrying a ``deps`` map alongside ``rows``)
* ``improve_prompt`` ``{note_type, base_field, field, prompt}`` → a polished prompt (pushed)
* ``improve_all`` ``{note_type, base_field, rows, decks}`` → ``{improved: {field: prompt}}``
  (pushed via ``window.__snImproveAllResult``, optionally carrying a ``deps`` map)
* ``classify_deps`` ``{note_type, base_field, rows:[{field, prompt, depends_on}]}`` → the
  prompt→graph sync: off-thread, classifies each row's NEW refs hard/soft and reconciles, then
  pushes ``window.__snDepsResult([{field, depends_on:[{field, kind, auto}]}])``
* ``validate_prompt`` ``{note_type, base_field, target_field, prompt, intended_depends_on:
  [{field, kind}]}`` → the graph→prompt popover's live guard rail: SYNCHRONOUS, no LLM, returns
  ``{syntax_errors:[...], consistency:{ok, added_fields, removed_fields, kind_changes,
  messages}}`` — the candidate must derive the SAME edge set as the full intended deps
* ``rewrite_edges`` ``{note_type, base_field, changes:[{target, old_prompt, kept_deps,
  change:{action,src,old_kind,new_kind}, intended_depends_on}]}`` → the graph→prompt sync:
  off-thread, rewrites each changed node's prompt (guard-railed), pushes
  ``window.__snRewriteResult([{field, old_prompt, new_prompt, ok, reason}])``
* ``improve_prompt_pinned`` ``{note_type, base_field, target_field, prompt, fixed_deps}`` → the
  popover's ✨ Improve: off-thread, polishes wording while PINNING the dep set, pushes
  ``window.__snImproveResult(field, {prompt, ok, reason})`` (shared with the prompt editor)
* ``preview`` ``{note_type, base_field, field, type, prompt, provider, model, voice}`` → a
  generated sample for a random note (pushed)
* ``open_ai_settings`` ``{tab}`` → opens Omnia's AI settings window (providers, keys, usage,
  native runtimes — see :mod:`omnia.gui.ai_settings`) on that subtab; when it closes, the
  rebuilt catalog is pushed via ``window.__snCatalogRefreshed``
* ``user_tools`` → ``{tools, builtins, directory}`` for the global Tools tab (the user's own
  Python tools in ``user_files/tools`` + the read-only builtin cards)
* ``user_tool_generate`` ``{slug, label, prompt, all_fields}`` → the LLM writes a complete
  ``Tool`` subclass off-thread; pushed via ``window.__snUserToolSource``
* ``user_tool_test`` ``{slug, source, sample, params}`` → compiles and runs that exact source
  once, off-thread; pushed via ``window.__snUserToolTested`` (and only this arms Save)
* ``user_tool_save`` ``{slug, label, prompt, source}`` → ``{ok, name}``; REFUSED unless the
  posted source has been through ``user_tool_test`` in this session
* ``user_tool_delete`` ``{slug, confirm}`` → ``{usages}`` first, then ``{ok}`` once confirmed
* ``save`` ``{note_type, base_field, rows, decks, options}`` → ``{ok: true}`` once persisted

The Provider/Model/Voice dropdowns are driven by a catalog baked into ``window.__SN_CATALOG``
(see :func:`~omnia.core.providers.views.catalog.catalog_payload`); the ``load`` response's
``providers`` list is kept for back-compat but the page no longer needs it. The per-row Tools
picker is baked the same way, into ``window.__SN_TOOLS`` (see
:func:`~omnia.plugins.smart_notes.engine.tools.registry.tools_catalog`).

This module imports only pure data (the config models, the provider catalog, the tool registry);
nothing from ``aqt``/``anki``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from omnia.core.i18n import message_of, t
from omnia.core.providers.tts import TTS_PROVIDERS
from omnia.core.providers.views.catalog import catalog_payload
from omnia.gui.assets import (
    feature_models,
    model_source,
    read_asset,
    read_assets,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.settings.categories import feature_style
from omnia.gui.settings.page.markup import icon_svg
from omnia.plugins.smart_notes.config import (
    DEFAULT_TOOL_NAME,
    CompiledToolSpec,
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.smart_notes.engine.tools.registry import chain_reads_prompt
from omnia.plugins.smart_notes.engine.voice.voice_pick import random_voice_catalog

_FIELD_TYPES = ("text", "tts", "image")
_DEP_KINDS = ("hard", "soft")

# The page script is split into cohesive pieces under ``web/``; they are concatenated in this
# exact order (a single IIFE opened by 01 and closed by 07).
_PAGE_JS_PARTS = [
    "01-bridge.js",
    "02-catalog.js",
    "03-render.js",
    "04-modal.js",
    "05-handlers.js",
    "06-graph.js",
    "08-genpreview.js",
    "09-tools.js",
    "10-usertools.js",
    "11-transfer.js",
    "12-window.js",
    "07-init.js",
]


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


def resolve_base_field(
    config: SmartNotesNoteTypeConfig | None, all_fields: list[str]
) -> str:
    """Return the base field to show: the saved one (if still present) else the first field."""
    if config is not None and config.base_field in all_fields:
        return config.base_field
    return all_fields[0] if all_fields else ""


def field_configs_from_payload(
    rows: list[dict[str, object]],
    stored: list[SmartNotesFieldConfig] | None = None,
) -> list[SmartNotesFieldConfig]:
    """Build :class:`SmartNotesFieldConfig`s from the JS-posted row dicts (one per non-base field).

    Each dict carries the row's editable state (``field``, ``enabled``, ``type``, ``prompt``,
    ``prompt_locked``, ``provider``, ``model``, ``voice``, ``language``, ``speed``,
    ``overwrite``, ``depends_on``, ``tools``). A row with no ``field`` name is skipped; an invalid ``type``
    falls back to ``"text"`` so a malformed payload can't raise during validation.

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
        if field_type not in _FIELD_TYPES:
            field_type = "text"
        previous = saved.get(name)
        # `tools` is passed only when there is something to say. Passing it ALWAYS would put it
        # in `__fields_set__` on every row, and `dict()` keys the ADR-010 pruning on exactly
        # that — so merely opening the dialog and saving would write the key into the synced
        # blob for every field of every note type. None means "leave it unset".
        chain = _tools_for_row(row, previous)
        extra: dict[str, object] = {} if chain is None else {"tools": chain}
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
                speed=_speed_for_row(row, previous),
                overwrite=bool(row.get("overwrite", False)),
                depends_on=_deps_from_payload(row.get("depends_on", [])),
                **extra,
            )
        )
    return configs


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
    return [{"tool": entry.tool, "params": dict(entry.params)} for entry in row.tools]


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
        return list(previous.tools) if _was_set(previous) else None
    chain = _tools_from_payload(posted)
    if _is_default_chain(chain) and not _was_set(previous):
        # The page is HANDED the default explicitly (see row_to_payload), so a row nobody
        # touched posts it straight back. Persisting that would write a `tools` key into the
        # synced blob for every user who merely opens the dialog and saves — and a pre-ADR-010
        # device validates with extra="forbid" and no try/except, so an unknown key there is a
        # crash on every note-add hook rather than an ignored setting. Leaving it unset keeps
        # the blob byte-identical while meaning exactly the same thing.
        return None
    return chain


#: What ``row_to_payload`` shows for a row with no stored chain: the legacy ``ai`` default,
#: written out so the page can display and edit it like any other chain.
_DEFAULT_CHAIN_PAYLOAD: list[dict[str, object]] = [
    {"tool": DEFAULT_TOOL_NAME, "params": {}}
]


def _is_default_chain(chain: list[FieldToolConfig]) -> bool:
    """Whether ``chain`` is exactly the implicit legacy default — one bare ``ai``, no params."""
    return (
        len(chain) == 1 and chain[0].tool == DEFAULT_TOOL_NAME and not chain[0].params
    )


def _was_set(previous: SmartNotesFieldConfig | None) -> bool:
    """Whether the stored row actually carries a ``tools`` key.

    ``__fields_set__`` rather than truthiness, because an EMPTY stored chain is a real choice
    ("no tool") and must not be confused with never having chosen.
    """
    return previous is not None and "tools" in previous.__fields_set__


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


def chain_reads_prompt_payload(tools: object) -> bool:
    """Whether a row's chain, as the page holds it, reads the field's prompt.

    The Prompt cell fades for a chain that never reads it. That answer is the engine's own
    (:func:`~omnia.plugins.smart_notes.engine.tools.registry.chain_reads_prompt`), asked here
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
        for entry in _tools_from_payload(tools)
    )


def _deps_from_payload(deps: object) -> list[FieldDep]:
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
            FieldDep(field=field, kind=kind, auto=bool(dep.get("auto", False)))
        )
    return result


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
        fields=field_configs_from_payload(
            rows, stored.fields if stored is not None else None
        ),
        decks=[int(d) for d in (decks or [])],
        node_positions={
            str(name): [float(value[0]), float(value[1])]
            for name, value in (positions or {}).items()
            if isinstance(value, (list, tuple)) and len(value) == 2
        },
    )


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
        "overwrite": row.overwrite,
        "depends_on": [
            {"field": dep.field, "kind": dep.kind, "auto": dep.auto}
            for dep in row.depends_on
        ],
        # The ordered tool chain the Tools picker edits, with the LEGACY DEFAULT MADE
        # EXPLICIT: a row whose stored chain is unset generates with `ai`, so that is what the
        # page is shown. Sending the bare [] instead makes the Tools column read "none" and the
        # preview refuse, for a field that generates perfectly well — the old lie ("AI" when
        # nothing was ticked) inverted rather than corrected. It is also what makes an empty
        # chain UNAMBIGUOUS coming back: the page only ever posts [] because somebody emptied
        # it. Params are copied so the page can never alias (and mutate) the loaded config.
        "tools": _chain_payload(row),
        # Display only, derived from `tools` (never posted back): whether the Prompt cell
        # applies to this chain. The page re-asks through the `chain_reads_prompt` op whenever
        # the chain is edited.
        "reads_prompt": chain_reads_prompt_payload(_chain_payload(row)),
    }


def cycle_error_for_config(config: SmartNotesNoteTypeConfig) -> str:
    """Return a user-facing message if ``config``'s HARD dependencies form a cycle, else ``""``.

    The persistence backstop for the graph→prompt sync (Feature 2): the client-side
    ``would_create_cycle`` precheck on Apply is complete given a fresh graph, but a cyclic
    prompt+deps could still land in a row via any bug / stale graph. The save path calls this so a
    deadlocking config is never persisted. Pure: builds the effective :class:`FieldGraph` and runs
    its :meth:`~omnia.plugins.smart_notes.engine.dependencies.graph.FieldGraph.validate_acyclic`
    guard, which considers only HARD edges — a soft cycle (two fields that optionally reference
    each other) is generatable and must NOT block saving. Unit-tests headless.

    Args:
        config: The note type's smart-notes config (with each field's ``depends_on``).

    Returns:
        A ready-to-show error string when the HARD edges form a cycle, or ``""`` otherwise.
    """
    from omnia.plugins.smart_notes.engine.dependencies.graph import FieldGraph
    from omnia.plugins.smart_notes.engine.dependencies.ordering import (
        SmartNotesCycleError,
    )

    try:
        FieldGraph.from_config(config).validate_acyclic()
    except SmartNotesCycleError as exc:
        return t(
            "Can't save — the field dependencies form a cycle: {cycle}.",
            "Không lưu được — các phụ thuộc giữa field tạo thành vòng: {cycle}.",
            cycle=message_of(exc),
        )
    return ""


def graph_payload(config: SmartNotesNoteTypeConfig) -> dict[str, object]:
    """Build the field dependency graph payload (nodes + edges + geometry) the canvas renders.

    Computes the effective graph for ``config`` (:meth:`FieldGraph.from_config`), the
    deterministic layered layout (:meth:`FieldGraph.laid_out`, for the integer ``column``/``row``
    kept for back-compat), and the balanced grid-wrapped pixel geometry
    (:meth:`FieldGraph.flow_layout`), then serializes them for the page. Layout is the single
    source of truth — always computed in Python so the JS never re-implements longest-path; the
    page prefers each node's pixel ``x``/``y`` and frames the canvas from ``bounds``.

    Args:
        config: The note type's smart-notes config (with each field's ``depends_on``).

    A field the user has moved (:attr:`config.node_positions`) overrides its flow ``x``/``y``
    (case-insensitive on the field name); ``bounds`` is then re-grown to include every override
    and ``node_positions`` echoes the (original-case) pinned map so the canvas can seed which
    nodes are user-pinned. Each node also carries ``locked`` (its field's ``prompt_locked``) and
    ``enabled`` (its Generate toggle) — the base node and any unknown field are ``False`` — so the
    canvas can badge/guard locked fields and highlight/toggle the ones that will be generated.

    Returns:
        ``{"nodes": [{name, is_base, generatable, locked, enabled, column, row, x, y, w, h, lane}, ...],
        "edges": [{src, dst, kind, derived, from_tool, cycle}, ...], "bounds": {width, height},
        "node_positions": {name: [x, y]}, "has_cycle": bool}``. ``cycle`` flags an edge that lies
        on a dependency loop and ``has_cycle`` is True when any do — the canvas highlights them and
        warns, but the graph still lays out (generation/save reject cycles separately).
    """
    from omnia.plugins.smart_notes.engine.dependencies.graph import _PAD, FieldGraph

    graph = FieldGraph.from_config(config)
    laid = graph.laid_out()
    flow = graph.flow_layout()
    geometry = {layout.name: layout for layout in flow.nodes}
    cycle_keys = graph.cycle_edge_keys()
    # Case-insensitive user-pinned position overrides ({name_lower: (x, y)}), plus the
    # original-case echo the page seeds from.
    overrides: dict[str, tuple[float, float]] = {}
    pinned: dict[str, list[float]] = {}
    for name, value in config.node_positions.items():
        if isinstance(value, (list, tuple)) and len(value) == 2:
            overrides[name.strip().lower()] = (float(value[0]), float(value[1]))
            pinned[name] = [float(value[0]), float(value[1])]

    nodes: list[dict[str, object]] = []
    locked_by_field = {
        field.field.strip().lower(): field.prompt_locked for field in config.fields
    }
    enabled_by_field = {
        field.field.strip().lower(): field.enabled for field in config.fields
    }
    max_right = 0.0
    max_bottom = 0.0
    for node in laid.nodes:
        layout = geometry[node.name]
        override = overrides.get(node.name.strip().lower())
        x = override[0] if override else layout.x
        y = override[1] if override else layout.y
        max_right = max(max_right, x + layout.w)
        max_bottom = max(max_bottom, y + layout.h)
        nodes.append(
            {
                "name": node.name,
                "is_base": node.is_base,
                "generatable": node.generatable,
                "locked": locked_by_field.get(node.name.strip().lower(), False),
                "enabled": enabled_by_field.get(node.name.strip().lower(), False),
                "column": node.column,
                "row": node.row,
                "x": x,
                "y": y,
                "w": layout.w,
                "h": layout.h,
                "lane": layout.lane,
            }
        )

    return {
        "nodes": nodes,
        "edges": [
            {
                "src": edge.src,
                "dst": edge.dst,
                "kind": edge.kind,
                "derived": edge.derived,
                # Whether this edge would actually hold generation back. Narrower than
                # `kind == "hard"`, and the gen-order preview must use THIS — see GraphEdge.
                "blocks": edge.blocks,
                "from_tool": edge.from_tool,
                "cycle": (edge.src.strip().lower(), edge.dst.strip().lower())
                in cycle_keys,
            }
            for edge in laid.edges
        ],
        "bounds": {
            "width": max(1.0, max(flow.width, max_right + _PAD)),
            "height": max(1.0, max(flow.height, max_bottom + _PAD)),
        },
        "node_positions": pinned,
        "has_cycle": bool(cycle_keys),
    }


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
    base_field = resolve_base_field(config, all_fields)
    rows = rows_for_note_type(config, all_fields, base_field)
    return {
        "note_type": note_type,
        "base_field": base_field,
        "all_fields": all_fields,
        "rows": [row_to_payload(row) for row in rows],
        "providers": providers,
        "decks": list(config.decks) if config else [],
        "all_decks": all_decks or [],
        "graph": graph_payload(
            note_type_config_from_payload(
                note_type,
                base_field,
                [row_to_payload(row) for row in rows],
                positions=config.node_positions if config else {},
            )
        ),
    }


def smart_notes_catalog(catalog: dict[str, object]) -> dict[str, object]:
    """``catalog`` (the provider catalog) plus each TTS provider's "Random voice" options.

    Added here, not in the provider catalog, because what a random choice means belongs to
    Smart Notes, and the provider catalog is shared with the AI settings window, which must not
    depend on a feature. Built from the curated seed only, never the fetched voices: generation
    picks among the curated voices, so the picker must list exactly those.
    """
    return {**catalog, "random_voices": random_voice_catalog(TTS_PROVIDERS)}


def build_smart_notes_html(
    *,
    dark: bool,
    init: dict[str, object] | None = None,
    catalog: dict[str, object] | None = None,
    tools: list[dict[str, object]] | None = None,
) -> str:
    """Build the full Smart Notes config page HTML, with the initial data baked in.

    The selectors + first note type's rows are seeded from ``init`` (``window.__SN_INIT``) so
    the page renders fully populated on load WITHOUT an init ``pycmd`` callback — Anki's bridge
    callback channel isn't ready the instant the page's inline script runs, so an init
    ``list_note_types``/``load`` round-trip is dropped and the dialog comes up blank. User
    actions (change note type, set base, create field, auto-smart, save) happen later, when the
    bridge is ready, so they keep using ``pycmd``. The provider/model/voice catalog is baked
    into ``window.__SN_CATALOG`` so the kind-aware dropdowns work without a callback too.

    Args:
        dark: Render the dark palette (Anki night mode) when True, else the light palette.
        init: ``{note_types, note_type, base_field, all_fields, rows, providers}`` for the
            initially-selected note type. None/empty falls back to a JS ``list_note_types``.
        catalog: The provider/model/voice catalog (``window.__SN_CATALOG``). Defaults to the
            real :func:`~omnia.core.providers.views.catalog.catalog_payload`.
        tools: The generation-tools catalog (``window.__SN_TOOLS``), from
            :func:`~omnia.plugins.smart_notes.engine.tools.registry.tools_catalog`, so the row
            Tools picker paints without a ``pycmd`` round-trip. Unlike ``catalog`` it has no
            default: building it needs a live ``ToolContext`` (a provider hub + the language
            detector), which a pure HTML builder must not construct — the dialog passes it in.
            Absent, the picker renders its "no tools available" state.

    Returns:
        A complete, self-contained HTML document string.
    """
    # The window wears the icon and hue Smart Notes has in the settings sidebar.
    style = feature_style("smart_notes", "AI")
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=style.hue,
        icon=icon_svg(style.icon),
        css=with_tokens(
            "\n".join(
                [
                    model_source()[0],
                    feature_models()[0],
                    read_asset(__file__, "web", "page.css"),
                ]
            )
        ),
        types_json=json.dumps(_FIELD_TYPES),
        init_json=script_safe(json.dumps(init)) if init else "null",
        catalog_json=script_safe(
            json.dumps(catalog if catalog is not None else catalog_payload())
        ),
        tools_json=script_safe(json.dumps(tools or [])),
        js=with_i18n(page_script()),
    )


def page_script() -> str:
    """The page's script, without the language (``with_i18n`` adds it): the shared sender, the
    shared model picker and the Model section drawn with it in the hero (Smart Notes' own text
    and image model, ``CATALOG.ai_models``), then the page's IIFE."""
    return with_sender(
        "\n".join(
            [
                model_source()[1],
                feature_models()[1],
                read_assets(__file__, "web", names=_PAGE_JS_PARTS),
            ]
        )
    )


# Re-exported for the dialog so it doesn't duplicate the literal anywhere.
FIELD_TYPES = _FIELD_TYPES

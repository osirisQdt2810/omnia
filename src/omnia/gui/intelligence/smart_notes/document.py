"""Pure HTML/CSS/JS builder for the Smart Notes config page.

The Smart Notes dialog (``dialog.py``) is thin Qt/webview glue; this module assembles the
page from asset files under the sibling ``web/`` folder (``web/page.html`` / ``web/page.css``
and the ordered ``web/0N-*.js`` script pieces); the pure mapping between the note-type config
model and the table rows is :mod:`~omnia.gui.intelligence.smart_notes.payload`'s, so both unit-test headless.
Everything is inlined into one document (no external <link>/<script src>) because the host
:class:`~omnia.gui.shell.kit.web_dialog.WebDialog` applies a strict CSP.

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
  native runtimes — see :mod:`omnia.gui.intelligence.settings`) on that subtab; when it closes, the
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
(see :func:`~omnia.core.intelligence.providers.hub.views.catalog.catalog_payload`); the ``load`` response's
``providers`` list is kept for back-compat but the page no longer needs it. The per-row Tools
picker is baked the same way, into ``window.__SN_TOOLS`` (see
:func:`~omnia.plugins.intelligence.smart_notes.engine.tools.registry.tools_catalog`).

This module imports only pure data (the config models, the provider catalog, the tool registry);
nothing from ``aqt``/``anki``.
"""

from __future__ import annotations

import json

from omnia.core.intelligence.providers.hub.views.catalog import catalog_payload
from omnia.gui.intelligence.smart_notes.payload import FIELD_TYPES
from omnia.gui.shell.kit.assets import (
    feature_models,
    flow_graph,
    info_marker,
    model_source,
    read_asset,
    read_assets,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.page.markup import icon_svg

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
            real :func:`~omnia.core.intelligence.providers.hub.views.catalog.catalog_payload`.
        tools: The generation-tools catalog (``window.__SN_TOOLS``), from
            :func:`~omnia.plugins.intelligence.smart_notes.engine.tools.registry.tools_catalog`, so the row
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
                    info_marker()[0],
                    read_asset(__file__, "web", "page.css"),
                ]
            )
        ),
        types_json=json.dumps(FIELD_TYPES),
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
    and image model, ``CATALOG.ai_models``), the ⓘ its options' names carry, the kit's flow
    geometry its field graph draws edges with, then the page's IIFE."""
    return with_sender(
        "\n".join(
            [
                model_source()[1],
                feature_models()[1],
                info_marker()[1],
                flow_graph()[1],
                read_assets(__file__, "web", names=_PAGE_JS_PARTS),
            ]
        )
    )

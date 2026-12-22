"""Tiny loader for GUI asset files that ship next to a module.

The settings page and every per-plugin GUI keep their markup (HTML/CSS/JS) in a sibling
``web/`` folder rather than as Python string literals. :func:`read_asset` resolves a file
relative to the *calling* module's directory via :class:`pathlib.Path`, so it works both
in the symlinked ``src/omnia`` dev install AND inside the packaged ``.ankiaddon`` zip
(module-relative paths, never web-export). :func:`read_assets` reads several pieces of one
split blob (a large CSS/JS file cut into cohesive parts) and concatenates them in an
explicit, deterministic order. :func:`script_safe` makes baked JSON safe inside an inline
``<script>``. :func:`with_i18n` gives a page's script Omnia's interface language, and
:func:`with_tokens` gives its stylesheet Omnia's design tokens, and :func:`with_sender` gives its
script the one way to send an op to Python.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from omnia.core.language import i18n


def read_asset(module_file: str, *parts: str) -> str:
    """Read a UTF-8 asset that ships next to ``module_file``.

    Args:
        module_file: The caller's ``__file__``; the asset is resolved relative to its
            containing directory.
        *parts: Path components of the asset (e.g. ``"web", "page.css"``).

    Returns:
        The asset's text content.
    """
    return (
        Path(module_file).resolve().parent.joinpath(*parts).read_text(encoding="utf-8")
    )


def read_assets(module_file: str, *parts: str, names: list[str]) -> str:
    """Read several assets from one directory and join them with ``"\\n"`` in order.

    A large CSS/JS blob is split into cohesive pieces on disk; the page builder reads them
    back in the EXPLICIT order given by ``names`` and concatenates with a single newline.
    Joining the pieces this way reproduces the original single file byte-for-byte (each piece
    is the text between the original newlines, with the join re-inserting one ``"\\n"``).

    Args:
        module_file: The caller's ``__file__``; the directory is resolved relative to it.
        *parts: Path components of the directory holding the pieces (e.g. ``"web"``).
        names: The piece filenames in load order (deterministic, reviewable — not globbed).

    Returns:
        The pieces' text content joined by ``"\\n"``.
    """
    directory = Path(module_file).resolve().parent.joinpath(*parts)
    return "\n".join((directory / name).read_text(encoding="utf-8") for name in names)


class ScriptSections:
    """The ``// ===NAME===`` sections of one script asset, each a snippet Python injects alone.

    A reviewer script keeps its snippets in one file (render, hide, remove…), each under a
    ``// ===NAME===`` marker line, and Python sends one at a time. One parser for every such file:
    a section's body is the text up to the next marker, trimmed.

    Args:
        module_file: The caller's ``__file__``; the asset is resolved relative to it.
        *parts: Path components of the asset (e.g. ``"web", "overlay.js"``).
    """

    def __init__(self, module_file: str, *parts: str) -> None:
        self._name = parts[-1] if parts else Path(module_file).name
        self._sections: dict[str, str] = {}
        for block in read_asset(module_file, *parts).split("// ===")[1:]:
            header, _, body = block.partition("\n")
            self._sections.setdefault(header.strip().rstrip("="), body.strip())

    def __getitem__(self, name: str) -> str:
        """The body of section ``name``.

        Raises:
            KeyError: The file has no such section.
        """
        try:
            return self._sections[name]
        except KeyError:
            raise KeyError(f"{self._name} section not found: {name}") from None


def script_safe(s: str) -> str:
    """Make a ``json.dumps`` result safe to embed inside an inline ``<script>`` block.

    ``json.dumps`` does not escape ``/`` or the U+2028/U+2029 line separators, so a baked
    string containing ``</script>`` (from a prompt, model, etc.) would terminate the inline
    script early and break the dialog. Escape the sequences that can end/confuse the script
    context; the result is still valid JS (``<\\/`` etc. parse back to the originals). Shared by
    every page builder that bakes JSON into its page.
    """
    return (
        s.replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def note_type_list() -> tuple[str, str]:
    """The shared note type list (``web/note-type-list.*``): its sheet, and its script.

    A page that keeps settings per note type (Memory Stages, Note Maintenance) puts both before
    its own: the list of the chosen note types, each with its icon buttons (✕, and On/Off and
    Copy to where the page offers them), and the box that adds another. Each carries the row
    buttons it is drawn with (:func:`row_actions`) in front of its own.
    """
    actions_css, actions_js = row_actions()
    return (
        actions_css + "\n" + read_asset(__file__, "web", "note-type-list.css"),
        actions_js + "\n" + read_asset(__file__, "web", "note-type-list.js"),
    )


def row_actions() -> tuple[str, str]:
    """A note type row's icon buttons (``web/row-action.*``): sheet, script.

    ``omniaRowAction(kind, icon, name, act)`` and its icons (``OMNIA_ROW_ICONS``): Edit, On/Off,
    Copy to and ✕, each named by Omnia's own tooltip. The settings window's Note types popover
    draws its rows' buttons with it, and so does :func:`note_type_list` (which carries it).
    """
    return (
        read_asset(__file__, "web", "row-action.css"),
        read_asset(__file__, "web", "row-action.js"),
    )


def copy_picker() -> tuple[str, str]:
    """The "Copy to…" popover (``web/copy-picker.*``): sheet, script.

    ``new OmniaCopyPicker(anchor, options)``: a popover of where a note type's settings can be
    copied, a "Replace …?" asked of one with its own, worded by the page, which sends the copy.
    The sheet also draws the settings window's Note types popover, whose rows share its
    classes. The page puts the popup layer before the script (:func:`model_source` carries it,
    else :func:`popup_layer`).
    """
    return (
        read_asset(__file__, "web", "copy-picker.css"),
        read_asset(__file__, "web", "copy-picker.js"),
    )


def auto_save() -> str:
    """The saving as it changes of a page drawn in a pane's frame (``web/auto-save.js``).

    A page that keeps its settings in a page of its own (Memory Stages, Note Maintenance) puts
    it before its own script: it sends the page's whole edit as it changes, and has the
    settings window around it say how that went, as it does for every other pane.
    """
    return read_asset(__file__, "web", "auto-save.js")


def info_marker() -> tuple[str, str]:
    """The ⓘ after a setting's name (``web/info-marker.*``): its sheet, and its script.

    Every page that names settings puts both before its own (the settings window's forms, Note
    Maintenance's options, the AI settings rows, Smart Notes' options): hover, focus or click
    shows what the setting means, in a tooltip laid over the page.
    """
    return (
        read_asset(__file__, "web", "info-marker.css"),
        read_asset(__file__, "web", "info-marker.js"),
    )


def speech_words() -> tuple[str, str]:
    """The shared drawing of a speech model's words (``web/speech-words.*``): sheet, script.

    The speech-recognition playground and Voice Answer's Pronunciation check put both before
    their own, so a word, its confidence and a differing word look the same in both.
    """
    return (
        read_asset(__file__, "web", "speech-words.css"),
        read_asset(__file__, "web", "speech-words.js"),
    )


def model_source() -> tuple[str, str]:
    """The shared two-source model picker (``web/model-source.*``, ``web/model-menu.*``).

    A builtin engine's model or a remote endpoint's, as the selects (Provider, Model, Mode, and
    Voice for sound) or as the cascading menu of a feature's row; what it offers is
    :class:`~omnia.core.intelligence.providers.hub.views.ModelSources`' payload. Sheet and
    script, each its files in order: the popup layer (``web/popup-layer.js``) the menu draws its
    levels in, then the picker, then the menu that draws the choice the picker defines.
    """
    return (
        read_asset(__file__, "web", "model-source.css")
        + "\n"
        + read_asset(__file__, "web", "model-menu.css"),
        read_asset(__file__, "web", "popup-layer.js")
        + "\n"
        + read_asset(__file__, "web", "model-source.js")
        + "\n"
        + read_asset(__file__, "web", "model-menu.js"),
    )


def choice_menu() -> tuple[str, str]:
    """The choice menu (``web/choice-menu.*``): a styled dropdown, sheet and script.

    For a page drawn in a pane's frame that offers one choice of several (Grading Status'
    "Order for"): it looks like the model picker's button, in both themes, where a native
    ``<select>`` is drawn by the OS. The sheet is the model menu's plus its own; the script is
    the popup layer (``web/popup-layer.js``) it draws its level in, then the menu.
    """
    return (
        read_asset(__file__, "web", "model-menu.css")
        + "\n"
        + read_asset(__file__, "web", "choice-menu.css"),
        read_asset(__file__, "web", "popup-layer.js")
        + "\n"
        + read_asset(__file__, "web", "choice-menu.js"),
    )


def flow_graph() -> tuple[str, str]:
    """The dependency flow (``web/flow-graph.*``): sheet and script.

    ``omniaFlow``, the geometry every flow drawing shares (edge paths, arrowheads, framing, zoom
    about the pointer), which Smart Notes' field graph edits with, and ``OmniaFlowView``, a
    read-only flow of Python-laid-out boxes and arrows (Study Path's topic flow). A page that
    only needs the geometry takes the script alone.
    """
    return (
        read_asset(__file__, "web", "flow-graph.css"),
        read_asset(__file__, "web", "flow-graph.js"),
    )


def popup_layer() -> str:
    """The layer a menu draws its levels in (``web/popup-layer.js``), for a page whose other
    kit scripts do not carry it already (:func:`model_source`, :func:`choice_menu` do).
    """
    return read_asset(__file__, "web", "popup-layer.js")


def deck_picker() -> tuple[str, str]:
    """The deck picker (``web/deck-picker.*``): a deck setting picked, never typed.

    The collection's decks (or a sub-deck's own names) in a choice menu, and **Add deck…**,
    which asks for a new name and hands it to the page to create. Sheet and script, each with
    the choice menu's it is drawn with; the page puts the popup layer before the script
    (:func:`model_source` carries it, else :func:`popup_layer`).
    """
    return (
        read_asset(__file__, "web", "model-menu.css")
        + "\n"
        + read_asset(__file__, "web", "choice-menu.css")
        + "\n"
        + read_asset(__file__, "web", "deck-picker.css"),
        read_asset(__file__, "web", "choice-menu.js")
        + "\n"
        + read_asset(__file__, "web", "deck-picker.js"),
    )


def model_list() -> tuple[str, str]:
    """The model list (``web/model-list.*``): sheet and script.

    An endpoint card's model row in 🔑 Keys: one button that opens the endpoint's models as a
    list (a WAI-ARIA grid), each row its model and what it is ("Installed · 1.5 GB", "⬇
    Download · 1.5 GB"), an installed one with its own 🗑. Its script needs
    :func:`model_source`'s before it (the popup layer).
    """
    return (
        read_asset(__file__, "web", "model-list.css"),
        read_asset(__file__, "web", "model-list.js"),
    )


def pronunciation_panel() -> tuple[str, str]:
    """The Pronunciation check's panel (``web/pronunciation-panel.*``): sheet, script.

    Voice Answer's check in the reviewer and the Speech recognition playground draw the same
    panel from :class:`~omnia.core.intelligence.speech.pronunciation.check.CheckReport`'s payload. Its script needs
    :func:`speech_words`' and, for a re-check picker, :func:`model_source`'s before it.
    """
    return (
        read_asset(__file__, "web", "pronunciation-panel.css"),
        read_asset(__file__, "web", "pronunciation-panel.js"),
    )


def side_drawer() -> tuple[str, str]:
    """A resizable panel on the right of a page (``web/side-drawer.*``): sheet, script.

    ``omniaSideDrawer(id, options)`` builds it once on ``<body>`` and pushes the page aside by
    its width (it covers the page instead on a window too narrow for both); its left edge
    drags, or takes the arrow keys, to resize it. ES5 and worded by the page (its labels are
    handed in), so the reviewer can evaluate it inside a snippet of its own.
    """
    return (
        read_asset(__file__, "web", "side-drawer.css"),
        read_asset(__file__, "web", "side-drawer.js"),
    )


def feature_models() -> tuple[str, str]:
    """The Model section of an AI feature's pane (``web/feature-models.*``): sheet, script.

    One model choice per kind of AI work the feature declares, each drawn with
    :func:`model_source`'s control, which a page puts before this script; what it draws is
    :class:`~omnia.gui.shell.settings.form.controls.feature_models.FeatureModels`' payload.
    """
    return (
        read_asset(__file__, "web", "feature-models.css"),
        read_asset(__file__, "web", "feature-models.js"),
    )


def item_rule() -> tuple[str, str]:
    """The rule editor of a field's items (``web/item-rule.*``): sheet, script.

    ``omniaItemRule(options)``: [Auto | Custom], then [Regex | Python], a pattern checked as it
    is typed or the learner's Python checked on Check, with what the check found. Memory
    Stages' Level 2 answers and a settings form's ``item_sources`` rows draw it; worded by the
    page (its labels are handed in), which also sends its checks.
    """
    return (
        read_asset(__file__, "web", "item-rule.css"),
        read_asset(__file__, "web", "item-rule.js"),
    )


def with_tokens(css: str) -> str:
    """``css`` with Omnia's design tokens (``web/tokens.css``) in front of it.

    The tokens are the one palette, type scale and spacing of every Omnia page, in both themes;
    a page's own sheet uses them and names no colour of its own. Prepended rather than linked,
    because the host webview's CSP allows no external stylesheet.
    """
    return read_asset(__file__, "web", "tokens.css") + "\n" + css


def scoped_tokens(scope: str, dark: tuple[str, ...]) -> str:
    """Omnia's design tokens (``web/tokens.css``) set on ``scope`` instead of a page's body.

    For a part of a page Omnia does not own (the reviewer's side panel, on a card whose own
    stylesheet styles the body): its type scale, spacing, radii and light palette on ``scope``,
    and the dark palette on each of ``dark`` (the selectors of Anki's night mode around it). The
    one source stays ``tokens.css``: nothing is copied, so a token changed there changes here.
    """
    sheet = re.sub(
        r"/\*.*?\*/", "", read_asset(__file__, "web", "tokens.css"), flags=re.S
    )

    def block(selector: str) -> str:
        found = re.search(rf"(?m)^{re.escape(selector)}\s*\{{([^}}]*)\}}", sheet)
        if found is None:
            raise ValueError(f"tokens.css has no {selector!r} block")
        return found.group(1).strip()

    scale, light, night = (
        block("body"),
        block("body.omnia-light"),
        block("body.omnia-dark"),
    )
    return f"{scope} {{\n{scale}\n{light}\n}}\n" f"{', '.join(dark)} {{\n{night}\n}}\n"


def with_sender(js: str) -> str:
    """``js`` with ``omniaSend(namespace, op, data, cb)`` (``web/bridge.js``) in front of it.

    The one sender every page uses: it waits for Anki's bridge for a bounded time, which every
    page needed and four of them copied (one forgot). A page keeps a one-line ``send`` that names
    its namespace.
    """
    return read_asset(__file__, "web", "bridge.js") + "\n" + js


def with_i18n(js: str, *, page: bool = True) -> str:
    """``js`` with Omnia's interface language in front of it — what every page builder runs.

    Prepends ``window.__OMNIA_LANG`` (the language now), ``web/i18n.js`` (the global ``t()`` and
    ``applyStaticText()``) and one ``applyStaticText(document.body)``, which puts the Vietnamese
    of the static template (``data-vi…`` attributes) in place BEFORE the page's own script runs —
    so a script that reads or clones a static element sees the language it will show.

    ``page=False`` is for a PANEL evaluated into a page Anki owns (the Answer Grading stats
    panel): the language becomes a local of the panel's scope rather than a property of Anki's
    ``window``, and no static-text pass runs over Anki's document — the panel applies it to what
    it mounts. The caller wraps the result in a function of its own.

    The language is read when the page is BUILT: a switch re-renders the page.
    """
    lang = json.dumps(i18n.language())
    translator = read_asset(__file__, "web", "i18n.js")
    if not page:
        local = translator.replace("window.__OMNIA_LANG", "__OMNIA_LANG")
        return f"const __OMNIA_LANG = {lang};\n" + local + "\n" + js
    return (
        f"window.__OMNIA_LANG = {lang};\n"
        + translator
        + "\napplyStaticText(document.body);\n"
        + js
    )

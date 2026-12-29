"""Pure HTML/CSS/JS builder for the Omnia settings page.

The settings dialog (``dialog.py``) is thin Qt/webview glue; the page's markup lives in asset
files under the sibling ``web/`` folder (``web/page.html``, ``web/page.css`` and the
``web/0N-*.js`` pieces of its script) and in the page parts of ``page/``, and is assembled here
by a pure, unit-testable function. Everything is inlined into one document (no external
<link>/<script src>) because the host webview applies a strict CSP.

The page is a sidebar beside one view at a time: the overview (every feature, grouped, with its
status line and switch), one pane — a feature's, a sample's, or a category's settings — or
search results.
Every view is rendered up front and all but one is ``hidden``; switching between them is
client-side, and opening a pane asks Python only for what it draws (``open-pane``): a feature's
form, a settings pane's tabs, a sample's state and features, or the page a pane holds in its
frame. The ops the page
sends are the ones ``SettingsDialog.HANDLERS`` answers.

Everything on the page is in Omnia's current language (``core/language/i18n``): plugin text and the
tables are ``Text`` pairs resolved with ``tr()``, the page's own words are ``t()`` pairs, and
the sidebar's foot carries the EN | VI switch (``set-language``), which re-renders the page on
the view it was on.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
import json
from collections.abc import Mapping, Sequence
from typing import Optional

from omnia.core.components.config.fields import ConfigField
from omnia.core.language import i18n
from omnia.gui.shell.guides.tabs import GuideTabs
from omnia.gui.shell.kit.assets import (
    copy_picker,
    deck_picker,
    info_marker,
    item_rule,
    model_source,
    read_asset,
    read_assets,
    row_actions,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.settings.categories import category_order
from omnia.gui.shell.settings.form.previews import Previews
from omnia.gui.shell.settings.page import (
    OMNIA_PANES,
    SAMPLES_PANE,
    FeatureModel,
    Overview,
    Panes,
    SampleModel,
    SearchIndex,
    SectionTab,
    Sidebar,
    category_models,
)

#: The settings FORM's script: the controls and the rows they sit in, drawn from a feature's
#: declared fields (with its view switches and their sub-tabs), the saving of a form as it
#: changes (with its toast and Undo), and the live preview above it. Shared by every page that
#: shows such settings, inside that page's IIFE, followed there by every feature's preview
#: script (:class:`Previews`).
FORM_JS_PARTS = [
    "03-controls.js",
    "04-bands.js",
    "04-leads.js",
    "04-map.js",
    "04-item-sources.js",
    "04-template-marks.js",
    "04-hide-with.js",
    "05-form.js",
    "05-views.js",
    "05-apply.js",
    "05-preview.js",
]

#: What a window showing the settings FORM runs before it closes (``WebDialog``'s
#: ``save_before_close``): the form saves what is still waiting, then sends ``close``
#: (05-apply.js). Without it, a change made in the half second before the window was closed by
#: its title bar was lost.
SAVE_BEFORE_CLOSE = "window.omniaBeforeClose && window.omniaBeforeClose();"

#: The page script's pieces, in load order: one IIFE, opened by the first and closed by the
#: last (see each file's header).
_PAGE_JS_PARTS = [
    "01-page.js",
    "02-tips.js",
    *FORM_JS_PARTS,
    "06-search.js",
    "06-sections.js",
    "06-embed.js",
    "06-guide.js",
    "06-samples.js",
    "06-sample-features.js",
    "06-note-types.js",
    "06-named-settings.js",
    "07-panel.js",
]


def build_settings_html(
    groups: list[tuple[str, list[FeatureModel]]],
    *,
    dark: bool,
    view: str = "",
    settings_tabs: Optional[Mapping[str, Sequence[SectionTab]]] = None,
    fields: Optional[Mapping[str, Sequence[ConfigField]]] = None,
    samples: Sequence[SampleModel] = (),
    sample_features: Sequence[SectionTab] = (),
    open_sample: str = "",
    place: Optional[Mapping[str, object]] = None,
) -> str:
    """Build the full settings page HTML, in Omnia's current language.

    Args:
        groups: Features as ``[(group_name, [FeatureModel])]`` in display order.
        dark: Render the dark palette (Anki night mode) when True, else the light palette.
        view: The pane to open on (a plugin id, or a settings pane's id), or ``""`` for the
            overview — so the window reopens where it was, and switching the language keeps
            the reader there. An id the page does not list opens the overview.
        settings_tabs: Each category's settings sections, in tab order (ADR-041).
        fields: Each feature's and settings section's declared settings by plugin id, for
            search.
        samples: The samples, each with a pane of its own, listed by the Samples pane.
        sample_features: The features samples share, one tab each of the Features pane.
        open_sample: The sample nested under Samples in the sidebar (its pane id) when
            ``view`` is not a sample: the one last opened before the page was drawn again.
        place: Where the reader was in ``view`` when the language was switched, as the page
            handed it over (``placeHere``, ``web/07-panel.js``): the tab, the scroll, a guide
            read there with its way back, and the place in the page the pane draws in its
            frame (its inner tab). The page opens there again; None: at the top.

    Returns:
        A complete, self-contained HTML document string.
    """
    categories = category_models(
        groups,
        order=category_order(),
        settings_tabs=settings_tabs,
        samples=samples,
        sample_features=sample_features,
    )
    listed = {feature.id for category in categories for feature in category.features}
    listed |= {sample.pane_id for category in categories for sample in category.samples}
    listed |= {c.settings.id for c in categories if c.settings is not None}
    listed |= {pane.id for pane in OMNIA_PANES}
    for category in categories:
        if category.listed_samples:
            listed.add(SAMPLES_PANE.id)
        if category.features_pane is not None:
            listed.add(category.features_pane.id)
    shown = view if view in listed else ""
    index = SearchIndex.build(categories, fields or {})
    script = (
        f"window.__OMNIA_SEARCH = {script_safe(json.dumps(index.payload()))};\n"
        f"window.__OMNIA_PLACE = {script_safe(json.dumps(dict(place or {}) or None))};\n"
        + page_script()
    )
    # ``web/page.html`` is consumed by str.format, so it must never contain a literal
    # brace of its own. The CSS, the script and the parts arrive as VALUES.
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        view="pane" if shown else "overview",
        pane=html.escape(shown),
        lang=i18n.language(),
        css=with_tokens(
            read_asset(__file__, "web", "page.css")
            + "\n"
            + GuideTabs.css()
            + "\n"
            + Previews.css()
            + "\n"
            + model_source()[0]
            + "\n"
            + deck_picker()[0]
            + "\n"
            + info_marker()[0]
            + "\n"
            + item_rule()[0]
            + "\n"
            + row_actions()[0]
            + "\n"
            + copy_picker()[0]
            + "\n"
            + read_asset(__file__, "web", "note-types.css")
            + "\n"
            + read_asset(__file__, "web", "leads.css")
        ),
        sidebar=Sidebar(categories, current=shown, open_sample=open_sample).html(),
        overview=Overview(categories).html(hidden=bool(shown)),
        panes=Panes(categories).html(shown=shown),
        js=with_i18n(script),
    )


def page_script() -> str:
    """The page's script, one IIFE: its own pieces in load order, each feature's preview inside.

    The previews follow the form they draw above (``FORM_JS_PARTS``), whose helpers they use,
    and come before the pieces that open a pane and attach its preview. Before the IIFE: the
    shared sender (``with_sender``), the guide tabs renderer a guide is read with, the shared
    two-source model picker a model field (and an AI feature's model row) is drawn with, the
    deck picker a deck field is drawn with (after the model picker's popup layer), the ⓘ a
    setting's name carries when its help says more than its row's line, the rule editor of
    an ``item_sources`` field's rules, and the Note types popover's row buttons and its Copy to…
    (after the popup layer too).
    """
    cut = _PAGE_JS_PARTS.index("06-search.js")
    return with_sender(
        "\n".join(
            [
                GuideTabs.script(),
                model_source()[1],
                deck_picker()[1],
                info_marker()[1],
                item_rule()[1],
                row_actions()[1],
                copy_picker()[1],
                read_assets(__file__, "web", names=_PAGE_JS_PARTS[:cut]),
                Previews.js(),
                read_assets(__file__, "web", names=_PAGE_JS_PARTS[cut:]),
            ]
        )
    )

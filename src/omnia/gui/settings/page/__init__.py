"""The parts of the settings page: its sidebar, its overview, its panes, and search.

The settings window is a sidebar beside one view at a time — the Overview, a pane, or search
results — all rendered up front by ``gui/settings/html.build_settings_html`` and switched
client-side. Each part is a class that turns the page's view-models into markup:

* ``entries`` — what the page lists: each feature (``FeatureModel``), each sample
  (``SampleModel``), each category (``CategoryModel``) with its settings pane (``SettingsPane``),
  the panes of the whole add-on and of the Samples category (``OmniaPane``);
* ``sidebar.Sidebar`` — the brand with Sync, search, every category's features (its settings on
  a button at its heading), Samples with the open sample nested under it and Features on its
  heading, EN | VI;
* ``overview.Overview`` — every feature as a row with its status line and switch, every sample
  with its status;
* ``panes.Panes`` — one pane per feature (header, master switch, where its settings are), one
  per sample, and one per category's settings (its tabs, or the page that holds them);
* ``search.SearchIndex`` — what search looks through: feature names and setting labels;
* ``status_lines.StatusLines`` — each feature's one-line summary of how it is set up;
* ``markup`` — the small shared pieces (icons, switches, the (i) popover).

Pure: nothing here imports ``aqt``/``anki``, so the whole page tests headless.

Also in this package:

- ``overview``: The overview: every feature in one list, grouped, with how it is set up and its
  switch.
- ``panes``: The panes of the settings page: one per feature, per sample, and per category with
  settings.
- ``search``: What the settings page's search looks through: every feature, sample, pane and
  setting by name.
- ``sidebar``: The settings window's sidebar: every feature one click away, always showing where
  you are.
- ``status_lines``: Each feature's status line on the overview: how it is set up now, in one
  line.
"""

from omnia.gui.settings.page.entries import (
    AI_SETTINGS,
    ASSISTANT,
    EMBEDDED_SETTINGS,
    FEATURES_BUTTON,
    OMNIA_PANES,
    SAMPLE_FEATURES_PANE,
    SAMPLE_LOOK,
    SAMPLE_PANE_PREFIX,
    SAMPLES_CATEGORY,
    SAMPLES_PANE,
    SECTIONS,
    SETTINGS_PANE_PREFIX,
    SYNC,
    CategoryModel,
    FeatureModel,
    OmniaPane,
    PaneLook,
    SampleAction,
    SampleModel,
    SectionTab,
    SettingsPane,
    category_models,
    status_text,
)
from omnia.gui.settings.page.markup import render_tip
from omnia.gui.settings.page.overview import Overview
from omnia.gui.settings.page.panes import Panes
from omnia.gui.settings.page.search import SearchIndex
from omnia.gui.settings.page.sidebar import Sidebar
from omnia.gui.settings.page.status_lines import StatusLines

__all__ = [
    "AI_SETTINGS",
    "ASSISTANT",
    "EMBEDDED_SETTINGS",
    "FEATURES_BUTTON",
    "OMNIA_PANES",
    "SAMPLES_CATEGORY",
    "SAMPLES_PANE",
    "SAMPLE_FEATURES_PANE",
    "SAMPLE_LOOK",
    "SAMPLE_PANE_PREFIX",
    "SECTIONS",
    "SETTINGS_PANE_PREFIX",
    "SYNC",
    "CategoryModel",
    "FeatureModel",
    "OmniaPane",
    "Overview",
    "PaneLook",
    "Panes",
    "SampleAction",
    "SampleModel",
    "SearchIndex",
    "SectionTab",
    "SettingsPane",
    "Sidebar",
    "StatusLines",
    "category_models",
    "render_tip",
    "status_text",
]

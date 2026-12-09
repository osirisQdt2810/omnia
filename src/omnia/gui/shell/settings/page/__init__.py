"""The parts of the settings page: its sidebar, its overview, its panes, and search.

The settings window is a sidebar beside one view at a time — the Overview, a pane, or search
results — all rendered up front by ``gui/shell/settings/document.build_settings_html`` and switched
client-side. Each part is a class that turns the page's view-models into markup:

* ``entries`` — what the page lists: each feature (``FeatureModel``), each sample
  (``SampleModel``), each category (``CategoryModel``) with its settings pane (``SettingsPane``),
  the panes of the whole add-on and of the Samples and AI categories (``OmniaPane``), and the
  pages of the AI category's Features (``FeaturePage``: ``CLIPPERS``);
* ``sidebar.Sidebar`` — the brand with Sync, search, every category's features (its settings on
  a button at its heading), Samples with the open sample nested under it, Features on the
  Samples and AI headings, EN | VI;
* ``overview.Overview`` — the Overview: every feature as a row with its status line and switch,
  every sample with its status;
* ``status_lines.StatusLines`` — each feature's one-line summary of how it is set up;
* ``panes.Panes`` — one pane per feature (header, master switch, where its settings are), one
  per sample, and one per category's settings (its tabs, or the page that holds them);
* ``search.SearchIndex`` — what search looks through: feature names and setting labels;
* ``markup`` — the small shared pieces (icons, switches, the (i) popover).

Pure: nothing here imports ``aqt``/``anki``, so the whole page tests headless.
"""

from omnia.gui.shell.settings.page.entries import (
    AI_FEATURES_PANE,
    AI_SETTINGS,
    ASSISTANT,
    CLIPPERS,
    EMBEDDED_SETTINGS,
    FEATURE_PAGES,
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
    FeaturePage,
    OmniaPane,
    PaneLook,
    SampleAction,
    SampleModel,
    SectionTab,
    SettingsPane,
    category_models,
    pane_guide,
    status_text,
)
from omnia.gui.shell.settings.page.markup import render_tip
from omnia.gui.shell.settings.page.overview import Overview
from omnia.gui.shell.settings.page.panes import Panes
from omnia.gui.shell.settings.page.search import SearchIndex
from omnia.gui.shell.settings.page.sidebar import Sidebar
from omnia.gui.shell.settings.page.status_lines import StatusLines

__all__ = [
    "AI_FEATURES_PANE",
    "AI_SETTINGS",
    "ASSISTANT",
    "CLIPPERS",
    "EMBEDDED_SETTINGS",
    "FEATURES_BUTTON",
    "FEATURE_PAGES",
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
    "FeaturePage",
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
    "pane_guide",
    "render_tip",
    "status_text",
]

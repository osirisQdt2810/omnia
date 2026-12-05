"""The parts of the settings page: its sidebar, its overview, its panes, and search.

The settings window is a sidebar beside one view at a time — the Overview, a pane, or search
results — all rendered up front by ``gui/settings/html.build_settings_html`` and switched
client-side. Each part is a class that turns the page's view-models into markup:

* ``entries`` — what the page lists: each feature (``FeatureModel``), each sample
  (``SampleModel``), each category (``CategoryModel``) with its settings pane (``SettingsPane``),
  and the panes of the whole add-on (``OmniaPane``);
* ``sidebar.Sidebar`` — the brand with Sync, search, every category's features and samples (its
  settings on a button at its heading), EN | VI;
* ``overview.Overview`` — every feature as a row with its status line and switch, every sample
  with its status;
* ``panes.Panes`` — one pane per feature (header, master switch, where its settings are), one
  per sample, and one per category's settings (its tabs, or the page that holds them);
* ``search.SearchIndex`` — what search looks through: feature names and setting labels;
* ``status_lines.StatusLines`` — each feature's one-line summary of how it is set up;
* ``markup`` — the small shared pieces (icons, switches, the (i) popover).

Pure: nothing here imports ``aqt``/``anki``, so the whole page tests headless.
"""

from omnia.gui.settings.page.entries import (
    AI_SETTINGS,
    ASSISTANT,
    EMBEDDED_SETTINGS,
    OMNIA_PANES,
    SAMPLE_LOOK,
    SAMPLE_PANE_PREFIX,
    SAMPLES_CATEGORY,
    SECTIONS,
    SETTINGS_PANE_PREFIX,
    SYNC,
    CategoryModel,
    FeatureModel,
    OmniaPane,
    PaneLook,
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
    "OMNIA_PANES",
    "SAMPLES_CATEGORY",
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

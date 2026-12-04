"""The parts of the settings page: its sidebar, its overview, one pane per feature, and search.

The settings window is a sidebar beside one view at a time — the Overview, a feature's pane, or
search results — all rendered up front by ``gui/settings/html.build_settings_html`` and switched
client-side. Each part is a class that turns the page's view-models into markup:

* ``entries`` — what the page lists: each feature (``FeatureModel``), each category
  (``CategoryModel``), and the entries that open one of Omnia's own windows (``WindowAction``);
* ``sidebar.Sidebar`` — the brand, search box, every category's features and windows, EN | VI;
* ``overview.Overview`` — every feature as a row with its status line and switch;
* ``panes.FeaturePanes`` — one pane per feature: header, master switch, where its settings are;
* ``search.SearchIndex`` — what search looks through: feature names and setting labels;
* ``status_lines.StatusLines`` — each feature's one-line summary of how it is set up;
* ``markup`` — the small shared pieces (icons, switches, the (i) popover).

Pure: nothing here imports ``aqt``/``anki``, so the whole page tests headless.
"""

from omnia.gui.settings.page.entries import (
    CATEGORY_ACTIONS,
    CATEGORY_SETTINGS,
    OMNIA_ACTIONS,
    SAMPLES,
    CategoryModel,
    FeatureModel,
    WindowAction,
    category_models,
    status_text,
)
from omnia.gui.settings.page.markup import render_tip
from omnia.gui.settings.page.overview import Overview
from omnia.gui.settings.page.panes import FeaturePanes
from omnia.gui.settings.page.search import SearchIndex
from omnia.gui.settings.page.sidebar import Sidebar
from omnia.gui.settings.page.status_lines import StatusLines

__all__ = [
    "CATEGORY_ACTIONS",
    "CATEGORY_SETTINGS",
    "OMNIA_ACTIONS",
    "SAMPLES",
    "CategoryModel",
    "FeatureModel",
    "FeaturePanes",
    "Overview",
    "SearchIndex",
    "Sidebar",
    "StatusLines",
    "WindowAction",
    "category_models",
    "render_tip",
    "status_text",
]

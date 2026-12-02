"""Sample Library: ready-made note types, installed in one click, with a study guide each.

A learner who built a rich note type on one machine — fields, card templates, styling, Smart
Notes rules, user tools, card roles — had no way to get it onto another machine or hand it to
someone new except rebuilding it by hand. The library ships such note types as SAMPLES (data
under ``samples/<id>/`` beside the package) and installs one into the open collection, never
deleting a field, a template or a note on the way.

The moving parts, everything but the dialog unit-testable headless:

* :mod:`.catalog` — reading and validating ``samples/<id>/``;
* :mod:`.note_type` — a note type's shape (fields, templates, CSS, sort field);
* :mod:`.installer` — the collection half: plan, then apply as ONE undo step;
* :mod:`.smart_notes_entry` — merging the Smart Notes rules into ``omnia:smart_notes``;
* :mod:`.tools` — copying user tools without clobbering an edited one;
* :mod:`.ledger` — the install record, and the roles handed to Word Mastery, via config;
* :mod:`.library` — the facade the dialog drives;
* :mod:`.exporter` — the developer aid that refreshes a sample from a real collection.

It reads nothing and writes nothing on its own: enabling it only adds a Tools menu entry, which
is why it is on by default.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core import anki_compat
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.sample_library.config import SampleLibrarySettings

_MENU_LABEL = "Omnia · Samples && study guides…"


@register("sample_library")
class SampleLibraryPlugin(FeaturePlugin):
    """Lists the built-in samples, installs them, and shows their study guides."""

    name = "Sample Library"
    description = "Install ready-made note types and read how to study with them."
    group = "Editing"
    tooltip = (
        "A library of ready-made note types — fields, card templates, styling and the Smart "
        "Notes setup that fills them — installed into your collection in one click.\n"
        "\n"
        "• Each sample comes with a study guide: what each card is for and the order to "
        "review them in.\n"
        "• Installing never deletes a field, a card type or a note. If a note type with the "
        "same name exists you choose: update it in place or install a copy beside it.\n"
        "• Open it from Tools → Omnia · Samples & study guides…, or Configure here."
    )
    order = 70
    enabled_by_default = True
    config_model = SampleLibrarySettings

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._menu_action: Any = None

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        self._menu_action = anki_compat.add_tools_menu_action(
            _MENU_LABEL, lambda _checked: self._open_from_menu()
        )

    def on_disable(self, ctx: PluginContext) -> None:
        anki_compat.remove_tools_menu_action(self._menu_action)
        self._menu_action = None
        self._ctx = None

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """The library itself: the flat form has nothing to show for this plugin."""
        from omnia.gui.sample_library.dialog import SampleLibraryDialog

        return SampleLibraryDialog(repo, parent)

    def _open_from_menu(self) -> None:
        if self._ctx is None:
            return
        dialog = self.custom_config_dialog(self._ctx.config, anki_compat.main_window())
        if dialog is not None:
            dialog.exec()

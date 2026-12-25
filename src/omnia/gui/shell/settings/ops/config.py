"""One feature's settings pane: what it draws, what Save writes and Undo takes back (:class:`ConfigOps`)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import OVERRIDES_KEY, RUN_UNLISTED_KEY
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.gui.shell.settings.form import panel_payload, stored_values
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels
from omnia.gui.shell.settings.form.controls.note_type_map import NoteTypeMap
from omnia.gui.shell.settings.form.controls.shortcut_capture import (
    ShortcutCaptureDialog,
    describe_shortcut,
)
from omnia.gui.shell.settings.form.previews import Previews

if TYPE_CHECKING:
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()


class ConfigOps:
    """The ops of one feature's pane: configure, save, undo, its model rows, preview and shortcuts.

    A part of the settings window, holding no state of its own: everything it reads and pushes
    goes through the window it serves.
    """

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def form_values(self, plugin: Component) -> dict[str, Any]:
        """What ``plugin``'s form starts from: its stored values, as it translates them."""
        values = stored_values(self._window._manager.config, plugin.id)
        return plugin.form_values(
            values, self._window._manager.provider_view(plugin.id)
        )

    def on_configure(self, data: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Answer a Configure press.

        Two different things wear one op. A plugin whose settings are declared
        :class:`~omnia.core.components.config.fields.ConfigField` values is answered with the payload its pane
        draws, as ``open-pane`` answers it (this op is kept as its alias).

        A plugin that owns a BESPOKE dialog (Smart Notes, Note Maintenance) still opens one, and
        that half must be DEFERRED off this pycmd/bridge callback: opening a webview dialog
        synchronously from inside the settings webview's bridge callback leaves the nested
        AnkiWebView loaded but never composited — the "blank Smart Notes dialog". A 0ms timer
        lets this callback return so the child opens on a clean event-loop turn and paints.

        Returns:
            The panel payload, or ``None`` when a bespoke dialog is opening instead.
        """
        plugin = self._window._plugin(str(data.get("id", "")))
        if plugin is None:
            return None
        if plugin.has_custom_config_dialog():
            from aqt.qt import QTimer

            QTimer.singleShot(0, lambda p=plugin: self._window._open_custom_dialog(p))
            return None
        return self.panel_payload(plugin)

    def panel_payload(self, plugin: Component) -> dict[str, Any]:
        """What the page needs to draw this plugin's settings.

        A feature that does AI work also gets one model row per kind it declares, placed
        beside the setting that uses it (``FeatureModels.place``) and saved apart from its form
        (``save-ai-choice``).
        """
        repo = self._window._manager.config
        models = ModelChoices.read(repo)
        # Read once per panel, on the main thread (it is cheap), for the pickers.
        choices = CollectionChoices.read()
        payload = panel_payload(
            plugin_id=plugin.id,
            name=plugin.name or plugin.id,
            # The repo, so a plugin whose options depend on current settings answers the same
            # whether or not the feature is switched on. See FeaturePlugin.config_schema.
            fields=plugin.config_schema(self._window._manager.config),
            # Shown raw when the section will not parse (see stored_values), so this opens.
            values=self.form_values(plugin),
            describe_shortcut=describe_shortcut,
            choices=choices,
            models=models,
            # A field setting here is every note type's until one has its own.
            note_fields=choices.all_fields() if choices else (),
        )
        section = FeatureModels.of(plugin.id)
        if section is not None:
            payload["fields"] = section.place(payload["fields"], repo, models)
        return payload

    def on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models for a model picker on the page (pushed back)."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        return ModelListRequest(
            self._window._manager.config.llm_settings, self._window.eval_js
        )(data)

    def on_save_ai_choice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one model choice from a feature's model row (``[ai_presets]``, ADR-034).

        Nothing is re-applied: a feature reads its choice afresh on every call it makes.

        Returns:
            ``{"models": …}`` — the feature's choices as stored now — plus ``"error"`` when
            nothing was.
        """
        section = FeatureModels.of(str(data.get("id", "")))
        if section is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        return section.save(self._window._manager.config, data)

    def on_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """What a feature's rules say about the values on its pane, for its live preview."""
        plugin = self._window._plugin(str(data.get("id", "")))
        return Previews.answer(plugin, data) if plugin is not None else {}

    def on_field_action(self, data: dict[str, Any]) -> None:
        """The button under a field of the open pane: its feature acts on the value on screen.

        Deferred like every window opened from this page, so a window the feature opens
        composites; nothing is saved here.
        """
        key = str(data.get("key", ""))
        plugin = self._window._plugin(self._window._pane)
        if not key or plugin is None:
            return
        value = data.get("value")
        from aqt.qt import QTimer

        repo = self._window._manager.config
        QTimer.singleShot(
            0, lambda: plugin.field_action(key, value, self._window, repo)
        )

    def on_capture_shortcut(self, data: dict[str, Any]) -> None:
        """Record a new key combination for one shortcut field of the open panel.

        The page cannot record one itself (see ``controls/shortcut_capture``), so it asks for the
        native dialog. Deferred like every window opened from this page; by the time it closes
        this callback has long returned, so the answer goes back through
        ``window.omniaSettings.setShortcut``. Nothing is saved here: the page saves the change, as
        it saves any other.
        """
        key = str(data.get("key", ""))
        if not key:
            return
        current = str(data.get("value", ""))
        label = str(data.get("label", ""))
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: self._capture_shortcut(key, current, label))

    def _capture_shortcut(self, key: str, current: str, label: str) -> None:
        dialog = ShortcutCaptureDialog(current, label, self._window)
        if not dialog.exec():
            return
        self._window.eval_js(
            "window.omniaSettings.setShortcut("
            + json.dumps(key)
            + ", "
            + json.dumps(dialog.captured().payload())
            + ");"
        )

    def on_save_config(self, data: dict[str, Any]) -> dict[str, Any]:
        """Persist one plugin's settings from the page, and re-apply them.

        The page sends this as the learner changes a setting (half a second after the last
        change), so what the save replaces is remembered first: the toast's Undo
        (``undo-config``) takes it back.

        Returns:
            ``{}`` on success, or ``{"error": ...}`` — a save that could not be re-applied is
            still a save, and the pane says so rather than carrying on as though all was well.
        """
        plugin = self._window._plugin(str(data.get("id", "")))
        if plugin is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        values = data.get("values")
        if not isinstance(values, dict):
            return {"error": t("Nothing to save.", "Không có gì để lưu.")}
        # A per-note-type map arrives as an EDIT of the stored table (the entries the page
        # drew, and the ones removed). Merged onto what is stored, so an entry or a key this
        # build does not draw survives, and checked as the table that will be written.
        repo = self._window._manager.config
        values = NoteTypeMap.merge_posted(
            plugin.config_schema(repo), repo.raw_section(plugin.id), values
        )
        # BEFORE the write, not after: `update_section` does not validate, and a rejected
        # value persisted here deactivates the plugin AND makes this panel unopenable — so the
        # one place that can still report the problem is this one, while it is still on screen.
        rejected = self._window._manager.config.section_rejects(plugin.id, values)
        if rejected:
            # The reason is pydantic's own text, which stays English (CONVENTIONS, "i18n").
            return {
                "error": t(
                    "Not saved — {reason}.", "Chưa lưu — {reason}.", reason=rejected
                )
            }
        self._window._undo.remember(repo, {plugin.id: values})
        return self.write(plugin, values)

    def on_undo_config(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Take the last save back: write what its keys held before it, and re-apply.

        The last save may have been made by a page drawn in a feature's pane (Memory Stages,
        Note Maintenance), which remembered what it replaced in the same place: its page is
        drawn anew by the window, so no form payload is sent for it.

        Returns:
            ``{"id": …, "payload": …}`` — the feature's settings as stored now, so the page
            redraws its form; ``{"id": …}`` for a feature whose pane draws a page of its own;
            or ``{"error": ...}``.
        """
        before = self._window._undo.take()
        if not before:
            return {"error": t("Nothing to undo.", "Không có gì để hoàn tác.")}
        plugin_id, values = next(iter(before.items()))
        plugin = self._window._plugin(plugin_id)
        if plugin is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        rejected = self._window._manager.config.section_rejects(plugin.id, values)
        if rejected:
            return {
                "error": t(
                    "Not undone — {reason}.",
                    "Chưa hoàn tác — {reason}.",
                    reason=rejected,
                )
            }
        if isinstance(values, dict) and (
            OVERRIDES_KEY in values or RUN_UNLISTED_KEY in values
        ):
            from omnia.gui.shell.settings.note_types import NoteTypeOps

            stored = self._window._manager.config.raw_section(plugin.id)
            taken = NoteTypeOps(self._window).refuses(
                plugin, stored, {**stored, **values}
            )
            if taken:
                return {
                    "error": t(
                        "Not undone — {reason}",
                        "Chưa hoàn tác — {reason}",
                        reason=taken,
                    )
                }
        problem = self.write(plugin, values)
        if problem:
            return problem
        # A page under its form (Phrase Check) has its form redrawn too; a page instead of a
        # form draws itself anew (06-embed's frameRestored).
        pages = self._window._pane_pages
        if self._window._frames.has(plugin.id) and plugin.id not in pages.under_forms():
            return {"id": plugin.id}
        return {"id": plugin.id, "payload": self.panel_payload(plugin)}

    def write(self, plugin: Component, values: dict[str, Any]) -> dict[str, Any]:
        """Write ``values`` into ``plugin``'s section and re-apply it; ``{}`` or the error."""
        try:
            self._window._manager.config.update_section(plugin.id, values)
        except Exception:
            logger.exception("settings: saving %s failed", plugin.id)
            return {
                "error": t(
                    "Those settings could not be saved — see the Omnia log.",
                    "Không lưu được các cài đặt này — xem log của Omnia.",
                )
            }
        try:
            self._window._manager.reload(plugin.id)
        except Exception:
            logger.exception("settings: re-applying %s failed", plugin.id)
            self._window._push_card_state(plugin.id)
            return {
                "error": t(
                    "Saved, but the feature could not be re-applied. See the log.",
                    "Đã lưu, nhưng không áp dụng lại được tính năng. Xem log.",
                )
            }
        self._window._push_card_state(plugin.id)
        return {}

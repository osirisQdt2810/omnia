"""The ``note-type`` op: a feature's Note types button and the form it edits for a note type.

One op, several actions (``data["action"]``):

- ``list``: the popover's rows and the note types it can add (:class:`NoteTypeListing`);
- ``open``: the feature's whole form for one note type (:class:`NoteTypePanel`), with its
  model rows as its default page draws them, from what is stored;
- ``render``: the same form from the values on screen (after one row was reset);
- ``save``: keep the values that differ from the feature's for that note type;
- ``remove``: drop the note type's own settings.

A save writes the feature's whole override map, merged onto what is stored, through the same
write, reload and Undo as a form save (``ConfigOps.write``, ``SettingsUndo``). Nothing here is
saved as it changes: note-type mode saves on Save (ADR-090).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    NoteTypeSettings,
)
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels
from omnia.gui.shell.settings.note_types.listing import NoteTypeListing
from omnia.gui.shell.settings.note_types.panel import NoteTypePanel

if TYPE_CHECKING:
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()


class NoteTypeOps:
    """Answers the ``note-type`` op for the settings window, holding no state of its own."""

    def __init__(self, window: SettingsDialog) -> None:
        self._window = window

    def answer(self, data: dict[str, Any]) -> dict[str, Any]:
        """Answer one ``note-type`` message (see the module docstring for its actions)."""
        plugin = self._window._plugin(str(data.get("id", "")))
        if plugin is None or plugin.config_model is None:
            return {
                "error": t(
                    "That feature is no longer available.",
                    "Tính năng này không còn nữa.",
                )
            }
        action = str(data.get("action", ""))
        if action == "list":
            return self._list(plugin)
        note_type_id = str(data.get("noteType", "")).strip()
        values = data.get("values")
        if not note_type_id.lstrip("-").isdigit():
            return {"error": t("No note type chosen.", "Chưa chọn note type.")}
        if action == "open":
            return self._open(plugin, note_type_id)
        if action == "render" and isinstance(values, dict):
            return self._open(plugin, note_type_id, values)
        if action == "save" and isinstance(values, dict):
            return self._save(plugin, note_type_id, values)
        if action == "remove":
            return self._remove(plugin, note_type_id)
        return {"error": t("Nothing to save.", "Không có gì để lưu.")}

    def _list(self, plugin: Component) -> dict[str, Any]:
        """The popover: the note types with settings of their own, and the ones to add."""
        return self._listing(plugin).payload()

    def _open(
        self,
        plugin: Component,
        note_type_id: str,
        working: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """The form for ``note_type_id``: from what is stored, or from ``working`` (on screen)."""
        # Qt: imported here, so the package's pure modules load headless.
        from omnia.gui.shell.settings.form.controls.shortcut_capture import (
            describe_shortcut,
        )

        overrides = self._overrides(plugin)
        own = overrides.values_for(note_type_id) if working is None else working
        panel = self._panel(plugin, own)
        repo = self._window._manager.config
        models = ModelChoices.read(repo)
        payload = panel.payload(
            plugin_id=plugin.id,
            name=plugin.name or plugin.id,
            note_type={
                "id": note_type_id,
                "name": self._listing(plugin, overrides).name_of(note_type_id),
            },
            stored=overrides.has(note_type_id),
            describe_shortcut=describe_shortcut,
            # Read once per form, on the main thread (it is cheap), for the pickers.
            choices=CollectionChoices.read(),
            models=models,
        )
        # The model rows of the default page, where it draws them: shared by every note type.
        section = FeatureModels.of(plugin.id)
        if section is not None:
            payload["fields"] = panel.flagged(
                section.place(payload["fields"], repo, models)
            )
        return payload

    def _save(
        self, plugin: Component, note_type_id: str, values: dict[str, Any]
    ) -> dict[str, Any]:
        """Keep the posted values that differ from the feature's, for ``note_type_id``.

        Checked as the feature's model would read the note type (the section with them), and
        refused with the reason, writing nothing. None differing removes the entry.
        """
        repo = self._window._manager.config
        diff = self._panel(plugin, {}).diff(values)
        rejected = repo.section_rejects(plugin.id, diff)
        if rejected:
            # The reason is pydantic's own text, which stays English (CONVENTIONS, "i18n").
            return {
                "error": t(
                    "Not saved — {reason}.", "Chưa lưu — {reason}.", reason=rejected
                )
            }
        overrides = self._overrides(plugin)
        name = self._listing(plugin, overrides).name_of(note_type_id)
        known = NoteTypeSettings.overridable_keys(plugin.config_model)  # type: ignore[arg-type]
        stored = overrides.with_entry(note_type_id, name, diff, known=known)
        if not stored[note_type_id]["values"]:
            stored = overrides.without(note_type_id)
        problem = self._write(plugin, overrides, stored)
        if problem:
            return problem
        return {
            "count": self._listing(plugin).payload()["count"],
            "stored": note_type_id in stored,
            "saved": name,
        }

    def _remove(self, plugin: Component, note_type_id: str) -> dict[str, Any]:
        """Drop ``note_type_id``'s own settings (it reads the feature's again)."""
        overrides = self._overrides(plugin)
        name = self._listing(plugin, overrides).name_of(note_type_id)
        if overrides.has(note_type_id):
            problem = self._write(plugin, overrides, overrides.without(note_type_id))
            if problem:
                return problem
        return {**self._listing(plugin).payload(), "removed": name}

    def _write(
        self,
        plugin: Component,
        before: NoteTypeOverrides,
        stored: dict[str, Any],
    ) -> dict[str, Any]:
        """Write the whole map, remembering the one it replaces for the toast's Undo."""
        self._window._undo.remember_before({plugin.id: {OVERRIDES_KEY: before.raw()}})
        return self._window._config_ops.write(plugin, {OVERRIDES_KEY: stored})

    def _panel(self, plugin: Component, own: dict[str, Any]) -> NoteTypePanel:
        repo = self._window._manager.config
        return NoteTypePanel(
            plugin.config_schema(repo),
            self._window._config_ops.form_values(plugin),
            own,
        )

    def _overrides(self, plugin: Component) -> NoteTypeOverrides:
        repo = self._window._manager.config
        return NoteTypeOverrides.of_section(repo.raw_section(plugin.id))

    def _listing(
        self, plugin: Component, overrides: Optional[NoteTypeOverrides] = None
    ) -> NoteTypeListing:
        return NoteTypeListing(
            overrides if overrides is not None else self._overrides(plugin),
            self._collection(),
        )

    @staticmethod
    def _collection() -> list[tuple[int, str]]:
        """The collection's note types, or none when it cannot be read (the stored ones show)."""
        try:
            return anki_compat.note_type_id_names()
        # Broad at this boundary: no collection open, or a profile closing under the window.
        except Exception:
            logger.exception("settings: could not read the collection's note types")
            return []

"""The ``note-type`` op: a feature's Note types button and the form it edits for a scope.

A scope is a note type, or one card (template) of it (``data["card"]``, ADR-098). One op,
several actions (``data["action"]``):

- ``list``: the popover's rows and the note types and cards it can add
  (:class:`NoteTypeListing`);
- ``open``: the feature's whole form for one scope (:class:`NoteTypePanel`), with its model
  rows as its default page draws them, from what is stored (a card not stored yet starts from
  its note type's copy);
- ``render``: the same form from the values on screen (after one row was reset);
- ``save``: keep a full copy of the values on screen for that scope, always;
- ``remove``: drop the scope's own settings (a note type's: its cards' too);
- ``targets``: where the scope's settings can be copied (every other note type and card);
- ``copy``: copy the scope's stored settings onto ``data["to"]`` (``{noteType, card}``). A
  target with settings of its own already answers ``{"exists": label}`` and is replaced only
  when asked again with ``data["replace"]`` (the page asks the learner first);
- ``named-…``: the scope's named settings, one of them in use (:class:`NamedSettingsOps`);
- ``enable``: switch a stored scope on or off (``data["on"]``, a bool): a switched-off scope
  keeps its settings, but the feature does not run on its cards (``NoteTypeOverrides.enabled``);
- ``unlisted``: whether the feature runs on the note types it stores nothing for
  (``data["on"]``, a bool; the section's ``run_unlisted``); answers the listing like ``list``;
- ``item-rule``: one rule of an ``item_sources`` setting (``data["key"]``) checked on the note
  type's notes, a Python one stored once it passes (:meth:`ItemSourceOps.check`);
- ``item-preview``: the items each of that setting's sources on screen (``data["sources"]``)
  reads from one note (:meth:`ItemSourceOps.preview`);
- ``item-marks``: which of ``data["fields"]`` cannot be hidden on the scope's cards by that
  setting's "Hide" (:meth:`TemplateMarkOps.missing`);
- ``item-blocks``: the blocks of those cards' templates that each of ``data["fields"]`` can take
  with it (:meth:`TemplateMarkOps.blocks`).

A card another component asks itself (``TakenCards``: AnkiVocabulary's wordweb while it is
answered by voice) is not opened, rendered, saved or switched on: the page is told why
(ADR-124); switching it off is allowed (it frees nothing). Nor is it
turned back on by a switch, by running on the note types not listed, by a removal of its note
type's (or its own) settings, nor by an Undo (:meth:`NoteTypeOps.refuses`).

A save writes the feature's whole override map, merged onto what is stored, through the same
write, reload and Undo as a form save (``ConfigOps.write``, ``SettingsUndo``). Nothing here is
saved as it changes: note-type mode saves on Save (ADR-090).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    RUN_UNLISTED_KEY,
    NoteTypeOverrides,
    NoteTypeSettings,
    Scope,
    ScopeCopy,
)
from omnia.core.components.logs import get_logger
from omnia.core.components.services import TakenCards
from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.items import ItemSource
from omnia.core.system import anki_compat
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels
from omnia.gui.shell.settings.note_types.item_sources import ItemSourceOps
from omnia.gui.shell.settings.note_types.listing import NoteTypeCards, NoteTypeListing
from omnia.gui.shell.settings.note_types.named import PREFIX, NamedSettingsOps
from omnia.gui.shell.settings.note_types.panel import NoteTypePanel
from omnia.gui.shell.settings.note_types.template_marks import TemplateMarkOps

if TYPE_CHECKING:
    from omnia.core.components.config.fields import ConfigField
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.dialog import SettingsDialog

logger = get_logger()

#: The longest card template name a message may carry.
_MAX_CARD = 200


class NoteTypeOps:
    """Answers the ``note-type`` op for the settings window, holding no state of its own.

    Args:
        window: The settings window (its manager, config writes and Undo).
        item_sources: What ``item_sources`` rows need (the add-on's ``user_files`` by default).
    """

    def __init__(
        self, window: SettingsDialog, item_sources: Optional[ItemSourceOps] = None
    ) -> None:
        self._window = window
        self._items = item_sources or ItemSourceOps(_user_files)
        self._marks = TemplateMarkOps()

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
        if action == "unlisted":
            return self._unlisted(plugin, data.get("on"))
        note_type_id = str(data.get("noteType", "")).strip()
        card = data.get("card", "") or ""
        values = data.get("values")
        if not note_type_id.lstrip("-").isdigit():
            return {"error": t("No note type chosen.", "Chưa chọn note type.")}
        if not isinstance(card, str) or len(card) > _MAX_CARD:
            return {"error": t("No card chosen.", "Chưa chọn thẻ.")}
        if action == "remove":
            return self._remove(plugin, note_type_id, card)
        if card and not self._listing(plugin).has_card(note_type_id, card):
            return {
                "error": t(
                    "That card is not in this note type.",
                    "Thẻ này không có trong note type này.",
                )
            }
        if action == "enable" and data.get("on") is False:
            # Switching a taken card off frees nothing: only turning it on is refused.
            return self._enable(plugin, note_type_id, card, False)
        taken = self._taken(plugin, note_type_id, card)
        if taken:
            return {"error": taken}
        if action in ("item-rule", "item-preview", "item-marks", "item-blocks"):
            return self._item_source(plugin, action, Scope(note_type_id, card), data)
        if action == "targets":
            return {"targets": self._listing(plugin).targets(note_type_id, card)}
        if action == "copy":
            return self._copy(
                plugin, Scope(note_type_id, card), data.get("to"), data.get("replace")
            )
        if action.startswith(PREFIX):
            return self._named(plugin, Scope(note_type_id, card), action, data)
        if action == "open":
            return self._open(plugin, note_type_id, card)
        if action == "render" and isinstance(values, dict):
            return self._open(plugin, note_type_id, card, values)
        if action == "save" and isinstance(values, dict):
            return self._save(plugin, note_type_id, card, values)
        if action == "enable":
            return self._enable(plugin, note_type_id, card, data.get("on"))
        return {"error": t("Nothing to save.", "Không có gì để lưu.")}

    def _taken(self, plugin: Component, note_type_id: str, card: str) -> str:
        """Why ``plugin`` may not have settings of its own for ``card`` now (another component
        asks that card itself, ``TakenCards``, ADR-124), or ``""``."""
        if not card:
            return ""
        name = self._listing(plugin).name_of(note_type_id)
        reason = TakenCards.now().reason_for(plugin.id, name, card)
        return tr(reason) if reason else ""

    def refuses(
        self, plugin: Component, before: Mapping[str, Any], after: Mapping[str, Any]
    ) -> str:
        """Why replacing the stored section ``before`` with ``after`` (each read for its
        override map and ``run_unlisted``) is refused: it turns on a card another component
        takes (``TakenCards``, ADR-124), or ``""``.

        For a write that does not come through this op (Undo puts remembered keys back).
        """
        then = NoteTypeOverrides.of_section(before)
        now = NoteTypeOverrides.of_section(after)
        return self._frees_any(plugin, then, now)

    def _frees_any(
        self, plugin: Component, before: NoteTypeOverrides, after: NoteTypeOverrides
    ) -> str:
        """Why going from ``before`` to ``after`` is refused, over every note type either
        stores and every note type of the collection (``run_unlisted`` reaches those).
        """
        listing = self._listing(plugin, before)
        ids = (*before.raw(), *after.raw(), *listing.note_type_ids())
        for note_type_id in dict.fromkeys(str(key) for key in ids):
            reason = self._frees_taken(plugin, listing, before, after, note_type_id)
            if reason:
                return reason
        return ""

    def _frees_taken(
        self,
        plugin: Component,
        listing: NoteTypeListing,
        before: NoteTypeOverrides,
        now: NoteTypeOverrides,
        note_type_id: str,
    ) -> str:
        """Why storing ``now`` is refused: it turns on a card of the note type that another
        component takes (``TakenCards``, ADR-124), or ``""``."""
        name = listing.name_of(note_type_id)
        taken = TakenCards.now()
        cards = dict.fromkeys(
            (*listing.templates_of(note_type_id), *before.cards_of(note_type_id))
        )
        for card in cards:
            if before.enabled(note_type_id, card) or not now.enabled(
                note_type_id, card
            ):
                continue
            reason = taken.reason_for(plugin.id, name, card)
            if reason:
                return tr(reason)
        return ""

    def _item_source(
        self, plugin: Component, action: str, scope: Scope, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Check one rule of the ``item_sources`` setting ``data["key"]``, preview it, or read
        what its "Hide" can reach in the card templates."""
        field = self._item_fields(plugin).get(str(data.get("key", "")))
        if field is None:
            return {
                "error": t(
                    "That setting is no longer available.",
                    "Cài đặt này không còn nữa.",
                )
            }
        name = self._listing(plugin).name_of(scope.note_type_id)
        if action == "item-rule":
            return self._items.check(field, name, data)
        if action == "item-preview":
            return self._items.preview(field, name, data)
        read = self._marks.missing if action == "item-marks" else self._marks.blocks
        return read(name, self._covered(plugin, scope), _texts(data.get("fields")))

    def _covered(self, plugin: Component, scope: Scope) -> list[str]:
        """The card templates ``scope``'s settings run on: its card; for a note type, those with
        no settings of their own that no other feature asks itself."""
        if scope.card:
            return [scope.card]
        overrides = self._overrides(plugin)
        return [
            card
            for card in self._listing(plugin).templates_of(scope.note_type_id)
            if not overrides.has(scope.note_type_id, card)
            and not self._taken(plugin, scope.note_type_id, card)
        ]

    def _item_fields(self, plugin: Component) -> dict[str, ConfigField]:
        """The feature's ``item_sources`` fields, by key."""
        fields = plugin.config_schema(self._window._manager.config)
        return {f.key: f for f in fields if f.kind == "item_sources"}

    def _list(self, plugin: Component) -> dict[str, Any]:
        """The popover: the note types with settings of their own, and the ones to add."""
        return self._listing(plugin).payload()

    def _open(
        self,
        plugin: Component,
        note_type_id: str,
        card: str = "",
        working: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """The form for one scope: from what is stored, or from ``working`` (on screen)."""
        # Qt: imported here, so the package's pure modules load headless.
        from omnia.gui.shell.settings.form.controls.shortcut_capture import (
            describe_shortcut,
        )

        overrides = self._overrides(plugin)
        own = (
            self._stored_values(overrides, note_type_id, card)
            if working is None
            else working
        )
        panel = self._panel(plugin, own)
        repo = self._window._manager.config
        models = ModelChoices.read(repo)
        listing = self._listing(plugin, overrides)
        stored = overrides.has(note_type_id, card)
        # Read once per form, on the main thread (it is cheap), for the pickers.
        choices = CollectionChoices.read()
        payload = panel.payload(
            plugin_id=plugin.id,
            name=plugin.name or plugin.id,
            note_type={
                "id": note_type_id,
                "card": card,
                "name": listing.name_of(note_type_id),
                "label": listing.label_of(note_type_id, card),
                "parent": bool(card) and not stored and overrides.has(note_type_id),
                "enabled": overrides.enabled(note_type_id, card),
            },
            stored=stored,
            describe_shortcut=describe_shortcut,
            choices=choices,
            models=models,
            # A field setting picks among this note type's own fields.
            note_fields=(
                choices.fields_of(listing.name_of(note_type_id)) if choices else ()
            ),
        )
        # The model rows of the default page, where it draws them: shared by every note type,
        # unless a row of the note type's own stands in for one.
        rows = payload["fields"]
        section = FeatureModels.of(plugin.id)
        if section is not None:
            rows = section.place(rows, repo, models)
        payload["fields"] = panel.flagged(panel.stand_in(rows))
        items = self._item_fields(plugin)
        scope = {"id": plugin.id, "noteType": note_type_id, "card": card}
        for row in payload["fields"]:
            if row.get("kind") == "item_sources" and row.get("key") in items:
                self._items.decorate(row, items[row["key"]], scope)
        return payload

    def _save(
        self, plugin: Component, note_type_id: str, card: str, values: dict[str, Any]
    ) -> dict[str, Any]:
        """Keep a full copy of the posted values for one scope (ADR-098), always.

        Checked as the feature's model would read the scope (the section with them), and
        refused with the reason, writing nothing. Saving with no change pins the values shown:
        the defaults, for a scope not stored yet.
        """
        repo = self._window._manager.config
        overrides = self._overrides(plugin)
        own = self._stored_values(overrides, note_type_id, card)
        full = self._panel(plugin, own).full(values)
        rejected = repo.section_rejects(plugin.id, full)
        if rejected:
            # The reason is pydantic's own text, which stays English (CONVENTIONS, "i18n").
            return {
                "error": t(
                    "Not saved — {reason}.", "Chưa lưu — {reason}.", reason=rejected
                )
            }
        listing = self._listing(plugin, overrides)
        name = listing.name_of(note_type_id)
        known = NoteTypeSettings.overridable_keys(plugin.config_model)  # type: ignore[arg-type]
        try:
            stored = overrides.with_entry(
                note_type_id, name, full, known=known, card=card
            )
        except ValueError:
            # An unreadable ``cards`` value is kept as stored (ADR-010), never replaced.
            return {
                "error": t(
                    "Not saved — this note type's stored card settings are unreadable.",
                    "Chưa lưu — cài đặt thẻ đã lưu của note type này không đọc được.",
                )
            }
        problem = self._write(plugin, overrides, stored)
        if problem:
            return problem
        return {
            "count": self._listing(plugin).payload()["count"],
            "stored": True,
            "saved": listing.label_of(note_type_id, card),
        }

    def _copy(
        self, plugin: Component, source: Scope, to: Any, replace: Any
    ) -> dict[str, Any]:
        """Copy ``source``'s stored settings onto the scope ``to`` names (full copy, Undo).

        A target with settings of its own is replaced only when ``replace`` is true; until then
        the answer is ``{"exists": label}``. A copy also says which field settings name a field
        the target note type lacks (``missingFields``): kept as copied, to be picked there.
        """
        target = self._target(to)
        if isinstance(target, dict):
            return target
        overrides = self._overrides(plugin)
        listing = self._listing(plugin, overrides)
        if target.card and not listing.has_card(target.note_type_id, target.card):
            return {
                "error": t(
                    "That card is not in this note type.",
                    "Thẻ này không có trong note type này.",
                )
            }
        taken = self._taken(plugin, target.note_type_id, target.card)
        if taken:
            return {"error": taken}
        label = listing.label_of(target.note_type_id, target.card)
        known = NoteTypeSettings.overridable_keys(plugin.config_model)  # type: ignore[arg-type]
        copier = ScopeCopy(overrides, known)
        if not overrides.has(source.note_type_id, source.card):
            return {
                "error": t(
                    "Save {name} first: it has no settings of its own to copy.",
                    "Hãy lưu {name} trước: nó chưa có cài đặt riêng để sao chép.",
                    name=listing.label_of(source.note_type_id, source.card),
                )
            }
        if source == target:
            return {
                "error": t(
                    "Pick another note type or card.",
                    "Hãy chọn note type hoặc thẻ khác.",
                )
            }
        if copier.replaces(target) and replace is not True:
            return {"exists": label}
        try:
            stored = copier.copy(source, target, listing.name_of(target.note_type_id))
        except ValueError:
            # An unreadable ``cards`` value is kept as stored (ADR-010), never replaced.
            return {
                "error": t(
                    "Not copied — that note type's stored card settings are unreadable.",
                    "Chưa sao chép — cài đặt thẻ đã lưu của note type đó không đọc được.",
                )
            }
        problem = self._write(plugin, overrides, stored)
        if problem:
            return problem
        return {
            "count": self._listing(plugin).payload()["count"],
            "copied": label,
            "missingFields": self._missing_fields(
                plugin, copier.values_of(source), listing.name_of(target.note_type_id)
            ),
        }

    def _named(
        self, plugin: Component, scope: Scope, action: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """The List button of ``scope``'s row: its named settings, or one change to them."""
        overrides = self._overrides(plugin)
        fields = plugin.config_schema(self._window._manager.config)
        defaults = self._window._config_ops.form_values(plugin)
        return NamedSettingsOps(
            overrides,
            scope,
            self._listing(plugin, overrides).label_of(scope.note_type_id, scope.card),
            lambda values: len(NoteTypePanel(fields, defaults, values).changed_rows()),
            lambda stored: self._write(plugin, overrides, stored),
        ).answer(action, data)

    @staticmethod
    def _target(to: Any) -> Scope | dict[str, Any]:
        """The scope a copy goes to, or the error that says why there is none."""
        if not isinstance(to, dict):
            return {"error": t("No note type chosen.", "Chưa chọn note type.")}
        note_type_id = str(to.get("noteType", "")).strip()
        card = to.get("card", "") or ""
        if not note_type_id.lstrip("-").isdigit():
            return {"error": t("No note type chosen.", "Chưa chọn note type.")}
        if not isinstance(card, str) or len(card) > _MAX_CARD:
            return {"error": t("No card chosen.", "Chưa chọn thẻ.")}
        return Scope(note_type_id, card)

    def _missing_fields(
        self, plugin: Component, values: dict[str, Any], note_type: str
    ) -> list[str]:
        """The labels of the copied field settings naming a field ``note_type`` lacks.

        A field picker's value names its fields, never its fixed entries (Voice Answer's "None"
        key phrases); an ``item_sources`` value names each source's, and the blocks chosen for
        one are named by it already.
        """
        choices = CollectionChoices.read()
        fields = plugin.config_schema(self._window._manager.config)
        target = choices.fields_of(note_type) if choices else ()
        fixed = {
            f.key: set(f.choice_labels or {})
            for f in fields
            if f.kind in ("note_field", "note_fields")
        }
        named = {
            key: ",".join(
                name
                for name in str(values.get(key) or "").split(",")
                if name.strip() not in entries
            )
            for key, entries in fixed.items()
        }
        missing = set(ScopeCopy.missing_fields(named, list(fixed), target))
        # Like ``ScopeCopy.missing_fields``: an unknown target flags nothing. Exactly, though:
        # a note's items are read by the field's exact name, so "synonyms" reads nothing.
        have = {str(name) for name in target}
        missing |= {
            f.key
            for f in fields
            if f.kind == "item_sources"
            and have
            and any(
                source.field not in have
                for source in ItemSource.all_of(values.get(f.key))
            )
        }
        return [tr(f.label) for f in fields if f.key in missing]

    def _remove(
        self, plugin: Component, note_type_id: str, card: str = ""
    ) -> dict[str, Any]:
        """Drop one scope's own settings: a note type's with its cards, or one card's.

        Refused, writing nothing, when that turns on a card another component takes.
        """
        overrides = self._overrides(plugin)
        listing = self._listing(plugin, overrides)
        label = listing.label_of(note_type_id, card)
        present = (
            overrides.has(note_type_id, card)
            if card
            else bool(overrides.has(note_type_id) or overrides.cards_of(note_type_id))
        )
        if present:
            stored = overrides.without(note_type_id, card)
            after = NoteTypeOverrides(stored, run_unlisted=overrides.run_unlisted)
            taken = self._frees_taken(plugin, listing, overrides, after, note_type_id)
            if taken:
                return {"error": taken}
            problem = self._write(plugin, overrides, stored)
            if problem:
                return problem
        return {**self._listing(plugin).payload(), "removed": label}

    def _enable(
        self, plugin: Component, note_type_id: str, card: str, on: Any
    ) -> dict[str, Any]:
        """Switch one stored scope ``on`` or off: its settings are kept either way (Undo).

        Refused, writing nothing, for a scope not stored (it has no switch), and for a switch
        that turns on a card another component takes (a note type's switch reaches each card
        without a switch of its own).
        """
        if not isinstance(on, bool):
            return {"error": t("No switch chosen.", "Chưa chọn bật hay tắt.")}
        overrides = self._overrides(plugin)
        listing = self._listing(plugin, overrides)
        label = listing.label_of(note_type_id, card)
        if not overrides.has(note_type_id, card):
            return {
                "error": t(
                    "Save {name} first: it has no settings of its own to switch.",
                    "Hãy lưu {name} trước: nó chưa có cài đặt riêng để bật hay tắt.",
                    name=label,
                )
            }
        stored = overrides.with_enabled(note_type_id, on, card=card)
        after = NoteTypeOverrides(stored, run_unlisted=overrides.run_unlisted)
        taken = self._frees_taken(plugin, listing, overrides, after, note_type_id)
        if taken:
            return {"error": taken}
        problem = self._write(plugin, overrides, stored)
        if problem:
            return problem
        feature = plugin.name or plugin.id
        return {
            **self._listing(plugin).payload(),
            "switched": (
                t(
                    "{feature} is on for {name}",
                    "{feature} đã bật cho {name}",
                    feature=feature,
                    name=label,
                )
                if on
                else t(
                    "{feature} is off for {name}",
                    "{feature} đã tắt cho {name}",
                    feature=feature,
                    name=label,
                )
            ),
        }

    def _unlisted(self, plugin: Component, on: Any) -> dict[str, Any]:
        """Run the feature on the note types it stores nothing for, or not (Undo).

        Refused, writing nothing, when turning it on reaches a card another component takes.
        A switch already as asked writes nothing and answers the list with no ``switched``:
        nothing was done for an Undo to take back (it would take back the change before).
        """
        if not isinstance(on, bool):
            return {"error": t("No switch chosen.", "Chưa chọn bật hay tắt.")}
        overrides = self._overrides(plugin)
        if on == overrides.run_unlisted:
            return self._listing(plugin).payload()
        after = NoteTypeOverrides(overrides.raw(), run_unlisted=on)
        taken = self._frees_any(plugin, overrides, after)
        if taken:
            return {"error": taken}
        undo = self._window._undo
        undo.remember_before({plugin.id: {RUN_UNLISTED_KEY: overrides.run_unlisted}})
        problem = self._window._config_ops.write(plugin, {RUN_UNLISTED_KEY: on})
        if problem:
            return problem
        feature = plugin.name or plugin.id
        return {
            **self._listing(plugin).payload(),
            "switched": (
                t(
                    "{feature} runs on note types not listed",
                    "{feature} chạy trên note type chưa có trong danh sách",
                    feature=feature,
                )
                if on
                else t(
                    "{feature} runs only on the note types listed",
                    "{feature} chỉ chạy trên các note type trong danh sách",
                    feature=feature,
                )
            ),
        }

    @staticmethod
    def _stored_values(
        overrides: NoteTypeOverrides, note_type_id: str, card: str
    ) -> dict[str, Any]:
        """What a scope's form starts from: its copy; a card's over its note type's copy."""
        own = overrides.values_for(note_type_id)
        if card:
            own.update(overrides.values_for(note_type_id, card))
        return own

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
            # The scope's rows: an option may follow its own values (its own model).
            plugin.scope_schema(repo, own),
            self._window._config_ops.form_values(plugin),
            own,
        )

    def _overrides(self, plugin: Component) -> NoteTypeOverrides:
        repo = self._window._manager.config
        return NoteTypeOverrides.of_section(repo.raw_section(plugin.id))

    def _listing(
        self, plugin: Component, overrides: Optional[NoteTypeOverrides] = None
    ) -> NoteTypeListing:
        repo = self._window._manager.config
        fields = plugin.config_schema(repo)
        defaults = self._window._config_ops.form_values(plugin)
        return NoteTypeListing(
            overrides if overrides is not None else self._overrides(plugin),
            self._collection(),
            differs=lambda values: len(
                NoteTypePanel(fields, defaults, values).changed_rows()
            ),
        )

    @staticmethod
    def _collection() -> list[NoteTypeCards]:
        """The collection's note types with their card templates, or none when unreadable."""
        try:
            pairs = anki_compat.note_type_id_names()
        # Broad at this boundary: no collection open, or a profile closing under the window.
        except Exception:
            logger.exception("settings: could not read the collection's note types")
            return []
        choices = CollectionChoices.read()
        return [
            (note_type_id, name, choices.templates_of(name))
            for note_type_id, name in pairs
        ]


def _texts(posted: Any) -> list[str]:
    """The strings of a posted list."""
    return [x for x in posted if isinstance(x, str)] if isinstance(posted, list) else []


def _user_files() -> Path:
    """The add-on's ``user_files`` folder, resolved when a rule is used."""
    from omnia import addon_user_files_dir

    return addon_user_files_dir()

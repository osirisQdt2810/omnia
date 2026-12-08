"""Memory Stages' settings as its page edits them: what the page draws, checks and saves (pure).

The page (:mod:`.page`) shows the note types Memory Stages manages, each with its card templates'
roles, the question formats they can show and its answer overlay, the thresholds grouped into
titled sections, and an explanation for every setting (its terms are entries of Memory Stages'
terms page and the shared glossary, which the page opens in the guide viewer). This module decides
all of it:

* what the page draws (:meth:`MemoryStagesForm.payload`, :meth:`MemoryStagesForm.note_type`),
  in the learner's units (85 %, 12 s) and Omnia's language;
* what a note type's setup check finds on the page's current edit (:meth:`~MemoryStagesForm.checks`);
* what a save writes (:meth:`MemoryStagesForm.save`; the page saves each change as it is made),
  after the same check: a note type the learner added or changed whose setup cannot work is not
  saved, and one that only looks wrong is saved with the warning said.

What it must never do (CONVENTIONS Part 2): rebuild the stored map from what this build knows. It
reads the RAW section and merges each edit onto the stored entry
(:class:`~omnia.plugins.reviewing.word_mastery.config.NoteTypeMap`), so a note type this collection lacks,
a key a newer Omnia added and a template that was renamed all survive a save; a stored entry the
learner did not touch is not rewritten, and a threshold they did not change is written back
exactly as it was read (:class:`~.fields.ShownValue`).

The page reports what the learner DID (each opened note type's roles, its overlay switches and
which of them were clicked, its formats and overlay pickers); whether that is a change is decided
here, against what is stored, never in the page.

No ``aqt``/``anki``: the collection is read through :class:`~.inspector.NoteTypeInspector`.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional

from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t
from omnia.gui.reviewing.word_mastery.fields import (
    SECTIONS,
    SettingRow,
    ShownValue,
    Unit,
)
from omnia.gui.reviewing.word_mastery.help import (
    FORMATS_TERM,
    SETTING_SCHEME,
    TERMS_PAGE,
    HelpBook,
    HelpText,
)
from omnia.gui.reviewing.word_mastery.inspector import NoteTypeInspector
from omnia.gui.reviewing.word_mastery.note_type_edit import PICKERS, NoteTypeEdit
from omnia.gui.shell.guides.markdown import GuideMarkdown
from omnia.gui.shell.settings.form.choices.field import FieldChoices
from omnia.plugins.reviewing.word_mastery.config import (
    NoteTypeMap,
    OverlayEdit,
    TemplateRole,
    WordMasterySettings,
)
from omnia.plugins.reviewing.word_mastery.overlay.spec import (
    ANSWER_MODE,
    MODE_SAY,
    MODE_TYPE,
    OVERLAY,
    OVERLAY_TEMPLATES,
    OverlaySpec,
)
from omnia.plugins.reviewing.word_mastery.stages.formats import SupportedFormats
from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import SetupWarning

logger = get_logger("word_mastery")


PLUGIN_ID = "word_mastery"


#: The sections drawn in each of the two columns, by id (reading order: down, then across).
COLUMNS = (("stages", "format"), ("relations", "grading", "templates"))


#: The answer modes the overlay offers, each with the ui key of its words.
MODES = ((MODE_TYPE, "mode_type"), (MODE_SAY, "mode_say"))


class MemoryStagesForm:
    """Memory Stages' settings as one page edits them, read from what is stored now.

    Args:
        repo: The ``ConfigRepository`` (read now; written by :meth:`save`).
        inspector: Reads the collection, and runs a note type's setup check.
        book: The explanations; the shipped ones by default.
    """

    def __init__(
        self,
        repo: Any,
        inspector: NoteTypeInspector,
        book: Optional[HelpBook] = None,
    ) -> None:
        self._repo = repo
        self._inspector = inspector
        self._book = book or HelpBook.shipped()
        self._section = repo.raw_section(PLUGIN_ID)
        self._map = NoteTypeMap(self._section.get("note_types"))
        self._in_collection = inspector.note_types()
        self._names = self._in_collection + [
            n for n in self._map.names() if n not in self._in_collection
        ]
        self._fields = {f.key: f for f in schema_from_model(WordMasterySettings)}
        self._rows = {row.key: row for section in SECTIONS for row in section.rows}

    # --- what the page draws -------------------------------------------------------------
    def payload(self, language: str) -> dict[str, Any]:
        """Everything the page draws when it opens, in ``language``.

        Returns:
            ``{"language", "ui", "roles", "rolesHtml", "formats", "modes", "noteTypes",
            "sections", "columns", "overlayLabels", "terms"}``: the page's words; each role
            (its key, words and whether a card type with it gets the overlay unless switched);
            the roles' explanation; every question format; the answer modes; the note types
            (the collection's, the chosen ones, those it lacks); the thresholds' sections, each
            row in the learner's units; the overlay rows' names; and the term links of the
            Terms button and the formats row (``page``, ``formats``).
        """
        text = self._book.text(language)
        ui = text.ui
        return {
            "language": text.code,
            "ui": dict(ui),
            "roles": [
                {
                    "key": role.key,
                    "label": ui[f"role_{role.key}"],
                    "overlay": role.overlay_default,
                }
                for role in TemplateRole
            ],
            "rolesHtml": GuideMarkdown().html(ui["roles"]),
            "formats": SupportedFormats().values(),
            "modes": [{"value": value, "label": ui[key]} for value, key in MODES],
            "noteTypes": {
                "collection": list(self._in_collection),
                "chosen": self.chosen_on_open(),
                "missing": [n for n in self._names if n not in self._in_collection],
            },
            "sections": [
                self._section_payload(text, section.id) for section in SECTIONS
            ],
            "columns": [list(ids) for ids in COLUMNS],
            "overlayLabels": {
                key: text.settings[key].label
                for key in (OVERLAY, ANSWER_MODE, OVERLAY_TEMPLATES)
            },
            "terms": {"page": TERMS_PAGE, "formats": FORMATS_TERM},
        }

    def chosen_on_open(self) -> list[str]:
        """The note types listed when the page opens: every enabled stored entry."""
        return [name for name in self._names if self._map.is_enabled(name)]

    def note_type(self, name: str, language: str) -> dict[str, Any]:
        """One note type's editor, as stored: its templates' roles, formats and overlay.

        Returns:
            ``{"name", "missing", "templates": [{"name", "role", "stale", "overlay", "own"}],
            "formats", "overlay": {"switch", "mode", "pickers": [{"key", "label", "value",
            "options": [{"value", "label", "stale"}]}]}, "checks"}``. ``own`` marks a card type
            whose overlay switch is stored: it keeps it whatever its role; the others follow
            their role until the learner clicks theirs.
        """
        text = self._book.text(language)
        templates = self._inspector.templates(name)
        assigned = self.assigned(name, templates)
        spec = self._map.overlay(name)
        fields = self._inspector.fields(name)
        return {
            "name": name,
            "missing": name not in self._in_collection,
            "templates": [
                {
                    "name": template,
                    "role": role.key,
                    "stale": template not in templates,
                    "overlay": spec.templates.get(template, role.overlay_default),
                    "own": template in spec.templates,
                }
                for template, role in assigned.items()
            ],
            "formats": self._map.formats(name).values(),
            "overlay": {
                "switch": spec.switched_on is not False,
                "mode": spec.answer_mode,
                "pickers": [
                    {
                        "key": key,
                        "label": text.settings[key].label,
                        "value": getattr(spec, key),
                        "options": [
                            {
                                "value": entry.value,
                                "label": entry.label,
                                "stale": entry.is_stale,
                            }
                            for entry in FieldChoices(
                                fields, blank_label=text.ui[blank]
                            ).entries(getattr(spec, key))
                        ],
                    }
                    for key, blank in PICKERS
                ],
            },
            "checks": self._warnings(name, None, text),
        }

    def assigned(self, name: str, templates: Sequence[str]) -> dict[str, TemplateRole]:
        """Every template's role as stored; a note type never configured gets the offer.

        The offer: a template that asks to type the answer is Truth, every other one Core.
        """
        configured = name in self._map.names()
        typed = [] if configured else self._inspector.typed_templates(name)
        return TemplateRole.assign(
            templates, self._map.stored_roles(name), typed=typed, configured=configured
        )

    def _edit(self, name: str, state: Mapping[str, Any]) -> NoteTypeEdit:
        """The page's edit of ``name``, read against what is stored."""
        return NoteTypeEdit(
            state,
            initial=self.assigned(name, self._inspector.templates(name)),
            spec=self._map.overlay(name),
            formats=self._map.formats(name).values(),
        )

    # --- the setup check -----------------------------------------------------------------
    def checks(
        self, name: str, state: Optional[Mapping[str, Any]], language: str
    ) -> list[str]:
        """What ``name``'s setup check finds on the page's edit of it (as stored without one)."""
        if name not in self._names:
            return []
        edit = self._edit(name, state) if state is not None else None
        return self._warnings(name, edit, self._book.text(language))

    def _warnings(
        self, name: str, edit: Optional[NoteTypeEdit], text: HelpText
    ) -> list[str]:
        return [w.text(text.ui) for w in self._found(name, edit)]

    def _found(self, name: str, edit: Optional[NoteTypeEdit]) -> list[SetupWarning]:
        """``name``'s setup check: on its edit when the page opened it, else as stored."""
        if edit is not None:
            return self._inspector.check(name, edit.roles(), edit.spec())
        if name in self._map.names():
            return self._inspector.check(
                name, self._map.stored_roles(name), self._map.overlay(name)
            )
        lists = TemplateRole.to_lists(
            self.assigned(name, self._inspector.templates(name))
        )
        roles = NoteTypeRoles.of(lists["core"], lists["relation"], lists["truth"])
        return self._inspector.check(name, roles, OverlaySpec())

    # --- the explanations ----------------------------------------------------------------
    def help(
        self, kind: str, target: str, language: str, shown: Any = None
    ) -> dict[str, Any]:
        """A setting's page, as HTML, or ``{}`` for none.

        A term is not explained here: its link opens its guide page (``guide-link``).

        Args:
            kind: ``setting`` (the link scheme the page read off the setting's name).
            target: The setting key.
            language: The language to read it in.
            shown: The setting's value on the page now (its learner's units), for the line
                under the title: now, default, and how it is stored.
        """
        text = self._book.text(language)
        if kind != SETTING_SCHEME or target not in text.settings:
            return {}
        markdown = self._book.setting_markdown(
            target, language, self._facts(target, text, shown)
        )
        return {"kind": kind, "target": target, "html": GuideMarkdown().html(markdown)}

    def _facts(self, key: str, text: HelpText, shown: Any) -> str:
        """The line under a threshold's page title; "" for a setting that is not one."""
        row = self._rows.get(key)
        if row is None:
            return ""
        field = self._fields[key]
        value = self._stored_value(row, shown)
        suffix = text.units[row.unit.value]
        if row.unit is Unit.SWITCH:
            marks = {True: "✓", False: "✗"}
            current, default = marks[bool(value)], marks[bool(field.default)]
        else:
            current = row.unit.text(row.unit.shown(value), suffix)
            default = row.unit.text(row.unit.shown(field.default), suffix)
        return text.ui["facts"].format(
            current=current, default=default, key=key, stored=json.dumps(value)
        )

    # --- what a save writes -------------------------------------------------------------
    def save(
        self,
        posted: Mapping[str, Any],
        language: str,
        *,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> dict[str, Any]:
        """Check the edit, then write the thresholds and the note-type map back.

        The page sends its whole edit with each change, so the values that belong together (a
        note type's roles, formats and overlay) are judged and written as one.

        Args:
            posted: The page's edit: ``{"chosen": [note type], "thresholds": {key: shown
                value}, "noteTypes": {note type: its editor's state}}``, the latter only for
                the note types the page opened.
            language: The language anything said back is in.
            before_write: Called with the values about to be written, just before they are
                (the settings window remembers what they replace, for its Undo).

        Returns:
            ``{"saved": True, "warning": str}`` (``warning`` says what looks wrong in a note
            type added or changed here, "" for nothing); or ``{"error": message}`` when
            nothing was written: a note type added or changed here cannot work as set up, the
            settings model refused a value, or the write failed.
        """
        text = self._book.text(language)
        chosen = self._chosen(posted.get("chosen"))
        states = posted.get("noteTypes")
        edits = {
            name: self._edit(name, state)
            for name, state in (states.items() if isinstance(states, Mapping) else ())
            if name in self._names and isinstance(state, Mapping)
        }
        found = self._edited_findings(chosen, edits, text)
        blocking = [line for line, warning in found if warning.blocks]
        if blocking:
            return {
                "error": t(
                    "Not saved — {problems}",
                    "Chưa lưu — {problems}",
                    problems=" ".join(blocking),
                )
            }
        values = self._thresholds(posted.get("thresholds"))
        values["note_types"] = self._note_types(chosen, edits)
        rejected = self._repo.section_rejects(PLUGIN_ID, values)
        if rejected:
            return {
                "error": t(
                    "Memory Stages settings not saved — {reason}.",
                    "Chưa lưu cài đặt Memory Stages — {reason}.",
                    reason=rejected,
                )
            }
        if before_write is not None:
            before_write(values)
        try:
            self._repo.update_section(PLUGIN_ID, values)
        # Broad at the UI boundary: what a failed write raises depends on the storage backend,
        # and narrowing it would report a failed save as a successful one.
        except Exception as exc:
            logger.exception("word_mastery: could not save settings")
            return {
                "error": t(
                    "Could not save the Memory Stages settings: {error}",
                    "Không lưu được cài đặt Memory Stages: {error}",
                    error=message_of(exc),
                )
            }
        lines = [line for line, _warning in found]
        warning = (
            t(
                "Saved, but it looks wrong — {problems}",
                "Đã lưu, nhưng có vẻ chưa ổn — {problems}",
                problems=" ".join(lines),
            )
            if lines
            else ""
        )
        return {"saved": True, "warning": warning}

    def _chosen(self, posted: Any) -> list[str]:
        """The note types the page lists now: names it may list, once each."""
        names = posted if isinstance(posted, list) else []
        return list(dict.fromkeys(n for n in names if n in self._names))

    def _thresholds(self, posted: Any) -> dict[str, Any]:
        """Every threshold to write: what the page shows, stored exactly when untouched."""
        shown = posted if isinstance(posted, Mapping) else {}
        return {
            key: self._stored_value(row, shown.get(key))
            for key, row in self._rows.items()
        }

    def _stored_value(self, row: SettingRow, shown: Any) -> Any:
        """The value to store for ``row`` showing ``shown`` (as stored when it is not usable)."""
        field = self._fields[row.key]
        value = ShownValue.of(
            row.unit, self._section.get(row.key, field.default), field.default
        )
        if row.unit is Unit.SWITCH:
            return shown if isinstance(shown, bool) else value.original
        if isinstance(shown, bool) or not isinstance(shown, (int, float)):
            return value.original
        if not math.isfinite(float(shown)):
            return value.original
        return value.to_store(float(shown))

    def _note_types(
        self, chosen: Sequence[str], edits: Mapping[str, NoteTypeEdit]
    ) -> dict[str, Any]:
        """The whole map: what was stored, with only what the learner changed written over it.

        An untouched stored entry is not rewritten at all, and adding or removing it alone flips
        only ``enabled`` — so an entry for a note type this collection lacks, or one holding keys
        a newer Omnia added, comes back exactly as it was stored.
        """
        current = NoteTypeMap(self._section.get("note_types"))
        stored = set(current.names())
        ticked_names = set(chosen)
        for name in self._names:
            ticked = name in ticked_names
            edit = edits.get(name)
            formats: Optional[list[str]] = None
            if edit is not None and edit.touched:
                lists = TemplateRole.to_lists(edit.assigned())
                formats = edit.formats_to_store()
            elif name in stored:
                if ticked != current.is_enabled(name):
                    current = NoteTypeMap(current.with_enabled(name, ticked))
                continue
            elif ticked:
                lists = TemplateRole.to_lists(
                    self.assigned(name, self._inspector.templates(name))
                )
            else:
                continue
            current = NoteTypeMap(
                current.with_edit(
                    name,
                    enabled=ticked,
                    core=lists["core"],
                    relation=lists["relation"],
                    truth=lists["truth"],
                    formats=formats,
                )
            )
        for name in self._names:
            edit = edits.get(name)
            overlay = edit.overlay_edit() if edit is not None else OverlayEdit()
            current = overlay.merge_onto(current, name, enabled=name in ticked_names)
        return current.raw()

    def _edited_findings(
        self,
        chosen: Sequence[str],
        edits: Mapping[str, NoteTypeEdit],
        text: HelpText,
    ) -> list[tuple[str, SetupWarning]]:
        """What the check finds in the note types added or changed since the last save.

        Each finding with its line (``"<note type>: <sentence>"``). The note types the learner
        left as they were stored are not judged here: their problems are the stored ones, shown
        in their own check, and never stop a save of something else.
        """
        present = set(self._in_collection)
        opened = set(self.chosen_on_open())
        edited = [
            name
            for name in self._names
            if name in chosen
            and name in present
            and (name not in opened or (name in edits and not edits[name].is_untouched))
        ]
        return [
            (f"{name}: {warning.text(text.ui)}", warning)
            for name in edited
            for warning in self._found(name, edits.get(name))
        ]

    def _section_payload(self, text: HelpText, section_id: str) -> dict[str, Any]:
        """One titled section of thresholds, each row as the page draws it."""
        section = next(s for s in SECTIONS if s.id == section_id)
        title, blurb = text.sections[section_id]
        rows = []
        for row in section.rows:
            field = self._fields[row.key]
            value = ShownValue.of(
                row.unit, self._section.get(row.key, field.default), field.default
            )
            entry: dict[str, Any] = {
                "key": row.key,
                "label": text.settings[row.key].label,
                "unit": row.unit.value,
            }
            if row.unit is Unit.SWITCH:
                entry["value"] = bool(value.original)
            else:
                low = 0.0 if field.minimum is None else float(field.minimum)
                high = 1_000_000.0 if field.maximum is None else float(field.maximum)
                entry.update(
                    value=value.shown,
                    min=row.unit.shown(low),
                    max=row.unit.shown(high),
                    decimals=row.unit.decimals,
                    suffix=text.units[row.unit.value],
                )
            rows.append(entry)
        return {"id": section_id, "title": title, "blurb": blurb, "rows": rows}

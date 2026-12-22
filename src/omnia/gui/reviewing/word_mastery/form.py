"""Memory Stages' settings as its page edits them: what the page draws, checks and saves (pure).

The page (:mod:`.page`) shows the note types Memory Stages manages, each as one block: its shared
thresholds (when a card is asked as a choice or typed, the cue score penalties; then, under
Unlocking, when it is secure, its daily unlock cap and its card order, beside the unlock settings
every note type shares) and one tab per card template, in three peer sections: Answer (its answer
field and, once one is set, its two levels: Level 1's form ticks with their options, Level 2's
entry, own ticks, labelled answers and how each is read, its ladder), Swaps (when the card swaps,
linked to the Type line until set, its share, its front and back swap lists) and Advanced (its
options' grouping). Below them, the settings that apply everywhere else. This module decides all
of it:

* what the page draws (:meth:`MemoryStagesForm.payload`, :meth:`MemoryStagesForm.note_type`),
  in the learner's units (85 %, 12 s) and Omnia's language;
* what a note type's setup check finds on the page's current edit (:meth:`~MemoryStagesForm.checks`),
  each finding about one swap pair marked with it, so the page shows it beside that pair;
* the setup the journey preview of a card template simulates, on the page's edit
  (:meth:`~MemoryStagesForm.preview_setup`);
* what a save writes (:meth:`MemoryStagesForm.save`; the page saves each change as it is made),
  after the same check: a note type the learner added or changed whose setup cannot work is not
  saved, and one that only looks wrong is saved with the warning said; a listed note type
  switched off or on (its row's On/Off) writes only its ``running`` switch;
* what a copy writes (:meth:`MemoryStagesForm.copy`): one note type's whole setup onto another
  of the collection, after the same check on the target; one managed already is replaced only
  when asked. The switch is not copied: the target keeps its own.

What it must never do (CONVENTIONS Part 2): rebuild the stored map from what this build knows. It
reads the RAW section and merges each edit onto the stored entry — top level, then per template,
then per key (:meth:`~omnia.plugins.reviewing.word_mastery.config.NoteTypeMap.with_note_type`) —
so a note type this collection lacks, a key a newer Omnia added and a template that was renamed
all survive a save; a value the learner did not change is not written.

No ``aqt``/``anki``: the collection is read through :class:`~.inspector.NoteTypeInspector`.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t
from omnia.core.language.notes.field_kind import FieldKind
from omnia.gui.reviewing.word_mastery.fields import (
    GLOBAL_ROWS,
    NOTE_TYPE_ROWS,
    THRESHOLD_LINES,
    SettingRow,
    ShownValue,
    Unit,
)
from omnia.gui.reviewing.word_mastery.help import (
    SETTING_SCHEME,
    TERMS_PAGE,
    HelpBook,
    HelpText,
)
from omnia.gui.reviewing.word_mastery.inspector import NoteTypeInspector
from omnia.gui.reviewing.word_mastery.level_two import LevelTwoEdit
from omnia.gui.reviewing.word_mastery.note_type_edit import NoteTypeEdit
from omnia.gui.shell.guides.markdown import GuideMarkdown
from omnia.gui.shell.settings.form.controls.item_rules import SKELETONS, RuleCheck
from omnia.plugins.reviewing.word_mastery.config import (
    RUNNING_KEY,
    NoteTypeMap,
    WordMasterySettings,
)
from omnia.plugins.reviewing.word_mastery.quiz import (
    RANDOM,
    CuePenalties,
    HintStyle,
)
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import FieldSwap
from omnia.plugins.reviewing.word_mastery.sound import NO_CLIP_CHOICES
from omnia.plugins.reviewing.word_mastery.stages.legacy_entry import LegacyEntry
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    MAX_STREAK,
    MAX_TARGETS,
)
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import SetupWarning
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    IMPLIED_AUDIO,
    NoteTypeSetup,
    SwapLink,
    SwapPair,
    TemplateSpec,
)

logger = get_logger("word_mastery")


PLUGIN_ID = "word_mastery"


#: The cue styles a template offers (Random first), each with the ui key of its words.
STYLES = (
    (RANDOM, "style_random"),
    *((style.value, f"style_{style.value}") for style in HintStyle),
)


class MemoryStagesForm:
    """Memory Stages' settings as one page edits them, read from what is stored now.

    Args:
        repo: The ``ConfigRepository`` (read now; written by :meth:`save`).
        inspector: Reads the collection, and runs a note type's setup check.
        book: The explanations; the shipped ones by default.
        rules: Reads a stored Python rule's code for its editor (None: no code is shown).
    """

    def __init__(
        self,
        repo: Any,
        inspector: NoteTypeInspector,
        book: Optional[HelpBook] = None,
        rules: Optional[RuleCheck] = None,
    ) -> None:
        self._repo = repo
        self._inspector = inspector
        self._book = book or HelpBook.shipped()
        self._rules = rules
        self._section = repo.raw_section(PLUGIN_ID)
        self._map = NoteTypeMap(self._section.get("note_types"))
        self._in_collection = inspector.note_types()
        self._names = self._in_collection + [
            n for n in self._map.names() if n not in self._in_collection
        ]
        self._fields = {f.key: f for f in schema_from_model(WordMasterySettings)}
        self._global = {row.key: row for row in GLOBAL_ROWS}
        self._rows = {row.key: row for row in (*NOTE_TYPE_ROWS, *GLOBAL_ROWS)}

    # --- what the page draws -------------------------------------------------------------
    def payload(self, language: str) -> dict[str, Any]:
        """Everything the page draws when it opens, in ``language``.

        Returns:
            ``{"language", "ui", "styles", "noteTypes", "global", "lines", "terms"}``: the
            page's words; the cue styles offered; the note
            types (the collection's, the chosen ones, those it lacks, the chosen ones switched
            off, and every one with a setup stored, which a copy onto replaces); the settings
            that apply everywhere, in the learner's units, each with its ``group``; how a note
            type's thresholds are laid out, one line per kind; and the Terms button's link.
        """
        text = self._book.text(language)
        ui = text.ui
        return {
            "language": text.code,
            "ui": dict(ui),
            "styles": [{"value": value, "label": ui[key]} for value, key in STYLES],
            "noteTypes": {
                "collection": list(self._in_collection),
                "chosen": self.chosen_on_open(),
                "missing": [n for n in self._names if n not in self._in_collection],
                "off": [
                    n for n in self.chosen_on_open() if not self._map.is_running(n)
                ],
                "stored": self._map.names(),
            },
            "global": [
                self._row(text, row, self._section.get(row.key)) for row in GLOBAL_ROWS
            ],
            "lines": [
                {
                    "label": ui[line.label],
                    "hint": ui[line.hint] if line.hint else "",
                    "group": line.group,
                    "parts": [
                        {"prefix": ui[prefix] if prefix else "", "key": key}
                        for prefix, key in line.parts
                    ],
                }
                for line in THRESHOLD_LINES
            ],
            "terms": {"page": TERMS_PAGE},
            "units": dict(text.units),
            "levelTwo": {
                "skeletons": dict(SKELETONS),
                "noClip": list(NO_CLIP_CHOICES),
                "maxTargets": MAX_TARGETS,
                "maxStreak": MAX_STREAK,
            },
        }

    def style_names(self, language: str) -> dict[str, str]:
        """Each hint style's name in ``language``, by its stored value."""
        ui = self._book.text(language).ui
        return {style.value: ui[f"style_{style.value}"] for style in HintStyle}

    def chosen_on_open(self) -> list[str]:
        """The note types listed when the page opens: every enabled stored entry."""
        return [name for name in self._names if self._map.is_enabled(name)]

    def note_type(self, name: str, language: str) -> dict[str, Any]:
        """One note type's block, as stored.

        Returns:
            ``{"name", "missing", "fields", "thresholds", "penalties", "templates": [{"name",
            "stale", "values", "swaps", "cards"}], "checks"}``: its fields (for the pickers),
            its shared thresholds in the learner's units, its cue penalties in %, each
            template's values as the page edits them, the pairs its swap lists may hold
            (``{"front": {from: [to]}, "back": {from: [to]}}``) and how many of its cards are
            open now (``[open, all]``), and its setup check.
        """
        text = self._book.text(language)
        entry = self._map.entry(name)
        setup = self._setup(name)
        templates = self._inspector.templates(name)
        choices = self._inspector.swap_choices(name)
        cards = self._inspector.open_cards(name)
        written = _WrittenOut.of(
            self._inspector.fields(name), self._inspector.sample_notes(name)
        )
        penalties = CuePenalties.of(entry.get("cue_penalties"))
        return {
            "name": name,
            "missing": name not in self._in_collection,
            "fields": self._inspector.fields(name),
            "thresholds": [
                self._row(text, row, entry.get(row.key)) for row in NOTE_TYPE_ROWS
            ],
            "penalties": [
                {
                    "key": style.value,
                    "label": text.ui[f"style_{style.value}"],
                    "value": Unit.PERCENT.shown(penalties.for_style(style)),
                }
                for style in HintStyle
            ],
            "templates": [
                {
                    "name": spec.name,
                    "stale": spec.name not in templates,
                    "values": self._values(spec, written),
                    "swaps": choices.get(spec.name, {"front": {}, "back": {}}),
                    "cards": list(cards.get(spec.name, (0, 0))),
                    "sources": self._sources(spec),
                }
                for spec in setup.templates.values()
            ],
            "checks": self._checked(name, None, text),
        }

    def preview_setup(
        self, name: str, state: Optional[Mapping[str, Any]]
    ) -> Optional[NoteTypeSetup]:
        """``name``'s setup on the page's edit of it, for the journey preview of a template.

        Returns:
            The setup (as stored when the page sent no edit), or None for a note type the page
            does not list.
        """
        if name not in self._names:
            return None
        edit = self._edit(name, state) if state is not None else None
        return self._setup_of(name, edit)

    @staticmethod
    def _values(
        spec: TemplateSpec, written: Optional[_WrittenOut] = None
    ) -> dict[str, Any]:
        """One template's values as the page edits them: a swap group stored before linked
        pairs has the pairs it swaps with it written out (``written``), so the page shows them.
        """
        out = written or _WrittenOut((), {})
        return {
            "answer_field": spec.answer_field,
            "choices_field": spec.choices_field,
            "cue_style": spec.cue_style,
            "group_field": spec.group_field,
            "distinct_field": spec.distinct_field,
            "front_swaps": [out.group(pair).stored() for pair in spec.front_swaps],
            "back_swaps": [out.group(pair).stored() for pair in spec.back_swaps],
            "swap_share": Unit.PERCENT.shown(spec.swap_share),
            "swap_mask": spec.swap_mask,
            "swap_by_type": spec.swap_by_type,
            "swap_stability_days": Unit.DAYS.shown(spec.swap_stability_days),
            "swap_retrievability": Unit.PERCENT.shown(spec.swap_retrievability),
            "unlocks_after": spec.unlocks_after,
            "forms": spec.forms.stored(),
            "level_two": LevelTwoEdit.shown(spec.level_two, spec.forms),
        }

    def _sources(self, spec: TemplateSpec) -> dict[str, dict[str, Any]]:
        """Each target's Python rules' code, for their editors: ``{target id: {kind: {source,
        missing}}}`` (``missing``: the code is not on this computer)."""
        if self._rules is None:
            return {}
        out: dict[str, dict[str, Any]] = {}
        for target in spec.level_two.targets:
            for kind, rule in (
                ("items", target.items),
                ("answer_part", target.answer_part),
            ):
                if rule.mode != "python":
                    continue
                code, here = self._rules.source(rule)
                out.setdefault(target.id, {})[kind] = {
                    "source": code,
                    "missing": not here,
                }
        return out

    def _setup(self, name: str) -> NoteTypeSetup:
        """``name``'s setup as stored, over its card templates (stale ones kept at the end)."""
        templates = self._inspector.templates(name)
        tables = self._map.entry(name).get("templates")
        stale = [
            t
            for t in (tables if isinstance(tables, dict) else {})
            if t not in templates
        ]
        return self._map.setup(
            name, [*templates, *stale], self._inspector.typed_templates(name)
        )

    def _setup_of(self, name: str, edit: Optional[NoteTypeEdit]) -> NoteTypeSetup:
        """``name``'s setup on the page's edit of it, as stored without one."""
        entry = self._map.entry(name)
        if edit is not None:
            entry = NoteTypeMap(self._map.raw()).with_note_type(
                name, edit.values(), edit.templates()
            )[name]
        return NoteTypeSetup.of(
            name,
            entry,
            self._inspector.templates(name),
            self._inspector.typed_templates(name),
        )

    def _edit(self, name: str, state: Mapping[str, Any]) -> NoteTypeEdit:
        """The page's edit of ``name``, read against what is stored."""
        entry = self._map.entry(name)
        return NoteTypeEdit(
            state,
            entry=entry,
            specs=self._setup(name).templates,
            legacy=LegacyEntry.is_legacy(entry),
        )

    # --- the setup check -----------------------------------------------------------------
    def checks(
        self, name: str, state: Optional[Mapping[str, Any]], language: str
    ) -> list[dict[str, Any]]:
        """What ``name``'s setup check finds on the page's edit of it (as stored without one)."""
        if name not in self._names:
            return []
        edit = self._edit(name, state) if state is not None else None
        return self._checked(name, edit, self._book.text(language))

    def _checked(
        self, name: str, edit: Optional[NoteTypeEdit], text: HelpText
    ) -> list[dict[str, Any]]:
        """The check's lines: each ``{"text", "blocks", "pair", "row", "template"}``.

        ``pair`` names the swap pair a finding is about (``{"template", "side", "from",
        "to"}``; None for one about no single pair): the page shows it beside that pair.
        ``row`` names the setting a finding sits under instead, as a line of small text
        (``answer_field``; "" for none). ``template`` is the card template it is about ("" for
        the note type): its tab is marked when it blocks.
        """
        setup = self._setup_of(name, edit)
        return [
            {
                "text": w.text(text.ui),
                "blocks": w.blocks,
                "pair": w.pair(setup),
                "row": w.row,
                "template": str(dict(w.params).get("template", "")),
            }
            for w in self._inspector.check(name, setup)
        ]

    def _found(self, name: str, edit: Optional[NoteTypeEdit]) -> list[SetupWarning]:
        """``name``'s setup check: on its edit when the page sent one, else as stored."""
        return self._inspector.check(name, self._setup_of(name, edit))

    # --- the explanations ----------------------------------------------------------------
    def help(
        self, kind: str, target: str, language: str, shown: Any = None
    ) -> dict[str, Any]:
        """A setting's page, as HTML, or ``{}`` for none.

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
        """The line under a number's page title; "" for a setting that is not one."""
        row = self._rows.get(key)
        if row is None:
            return ""
        default = self._default(row)
        value = self._to_store(row, default, default, shown)
        suffix = text.units[row.unit.value]
        if row.unit is Unit.SWITCH:
            marks = {True: "✓", False: "✗"}
            current, shown_default = marks[bool(value)], marks[bool(default)]
        else:
            current = row.unit.text(row.unit.shown(value), suffix)
            shown_default = row.unit.text(row.unit.shown(default), suffix)
        return text.ui["facts"].format(
            current=current, default=shown_default, key=key, stored=json.dumps(value)
        )

    # --- what a save writes -------------------------------------------------------------
    def save(
        self,
        posted: Mapping[str, Any],
        language: str,
        *,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> dict[str, Any]:
        """Check the edit, then write the global settings and the note-type map back.

        Args:
            posted: The page's edit: ``{"chosen": [note type], "off": [note type], "global":
                {key: shown value}, "noteTypes": {note type: its block's state}}``: the listed
                ones, those of them switched off (none sent: each keeps its switch), and the
                blocks of the note types the page opened.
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
        blocking = [line for _name, line, warning in found if warning.blocks]
        if blocking:
            return {
                "error": t(
                    "Not saved — {problems}",
                    "Chưa lưu — {problems}",
                    problems=" ".join(blocking),
                )
            }
        values = self._globals(posted.get("global"))
        values["note_types"] = self._switched(
            self._note_types(chosen, edits), chosen, posted.get("off")
        )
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
        # A finding about one swap pair, or one under its setting, is already shown there (the
        # page's check), so the callout says only the rest.
        lines = [
            line
            for name, line, warning in found
            if not warning.shown_in_place(self._setup_of(name, edits.get(name)))
        ]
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

    def copy(
        self,
        source: str,
        target: str,
        language: str,
        *,
        replace: bool = False,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> dict[str, Any]:
        """Copy ``source``'s stored setup onto ``target`` (managed from then on).

        Returns:
            ``{"copied": target, "warning": str}``; ``{"exists": target}`` when ``target`` is
            managed already and ``replace`` is not set (nothing written); or ``{"error":
            message}`` when nothing was written: no setup to copy, no such target, the target
            cannot work with it (the setup check blocks), or the write failed.
        """
        text = self._book.text(language)
        if source not in self._map.names() or not self._map.entry(source):
            return {
                "error": t(
                    "{name} has no Memory Stages setup to copy.",
                    "{name} chưa có thiết lập Memory Stages để sao chép.",
                    name=source,
                )
            }
        if target == source or target not in self._in_collection:
            return {
                "error": t(
                    "Pick another note type of this collection.",
                    "Hãy chọn note type khác trong bộ sưu tập này.",
                )
            }
        # A note type with a setup stored, managed or not, even an empty one: replacing it is
        # asked first.
        if target in self._map.names() and not replace:
            return {"exists": target}
        entry = json.loads(json.dumps(self._map.entry(source)))
        entry["enabled"] = True
        # The switch is the target's own (ADR-126: Copy to does not copy it).
        entry.pop(RUNNING_KEY, None)
        if self._map.entry(target).get(RUNNING_KEY) is False:
            entry[RUNNING_KEY] = False
        setup = NoteTypeSetup.of(
            target,
            entry,
            self._inspector.templates(target),
            self._inspector.typed_templates(target),
        )
        found = self._inspector.check(target, setup)
        blocking = [w.text(text.ui) for w in found if w.blocks]
        if blocking:
            return {
                "error": t(
                    "Not copied — {name}: {problems}",
                    "Chưa sao chép — {name}: {problems}",
                    name=target,
                    problems=" ".join(blocking),
                )
            }
        values = {"note_types": {**self._map.raw(), target: entry}}
        if before_write is not None:
            before_write(values)
        try:
            self._repo.update_section(PLUGIN_ID, values)
        # Broad at the UI boundary, as for a save: a failed write must never read as done.
        except Exception as exc:
            logger.exception("word_mastery: could not copy a note type's setup")
            return {
                "error": t(
                    "Could not save the Memory Stages settings: {error}",
                    "Không lưu được cài đặt Memory Stages: {error}",
                    error=message_of(exc),
                )
            }
        # A finding about one swap pair, or one under its setting, is shown there on the
        # redrawn page.
        lines = [w.text(text.ui) for w in found if not w.shown_in_place(setup)]
        warning = (
            t(
                "Copied, but it looks wrong — {problems}",
                "Đã sao chép, nhưng có vẻ chưa ổn — {problems}",
                problems=" ".join(lines),
            )
            if lines
            else ""
        )
        return {"copied": target, "warning": warning}

    @staticmethod
    def _switched(
        stored: Mapping[str, Any], chosen: Sequence[str], posted: Any
    ) -> dict[str, Any]:
        """``stored`` with each listed note type switched as the page shows it.

        Only a switch the page changed is written (on drops ``running``, off stores ``false``);
        a page that sent no list (``posted`` not a list) leaves every switch as stored.
        """
        current = NoteTypeMap(stored)
        if not isinstance(posted, list):
            return current.raw()
        off = {str(name) for name in posted}
        for name in chosen:
            running = name not in off
            if current.is_enabled(name) and current.is_running(name) != running:
                current = NoteTypeMap(current.with_running(name, running))
        return current.raw()

    def _chosen(self, posted: Any) -> list[str]:
        """The note types the page lists now: names it may list, once each."""
        names = posted if isinstance(posted, list) else []
        return list(dict.fromkeys(n for n in names if n in self._names))

    def _globals(self, posted: Any) -> dict[str, Any]:
        """Every global setting to write: what the page shows, stored exactly when untouched."""
        shown = posted if isinstance(posted, Mapping) else {}
        out = {}
        for key, row in self._global.items():
            default = self._default(row)
            out[key] = self._to_store(
                row, self._section.get(key), default, shown.get(key)
            )
        return out

    def _default(self, row: SettingRow) -> Any:
        """A row's default: its own, else the settings model's."""
        if row.default is not None:
            return row.default
        return self._fields[row.key].default

    @staticmethod
    def _to_store(row: SettingRow, stored: Any, default: Any, shown: Any) -> Any:
        """The value to store for ``row`` showing ``shown`` (as stored when it is not usable)."""
        value = ShownValue.of(
            row.unit, stored if stored is not None else default, default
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
            if edit is not None and not edit.is_untouched:
                values = edit.values()
                if name not in stored or ticked != current.is_enabled(name):
                    values["enabled"] = ticked
                current = NoteTypeMap(
                    current.with_note_type(name, values, edit.templates())
                )
            elif name in stored:
                if ticked != current.is_enabled(name):
                    current = NoteTypeMap(current.with_enabled(name, ticked))
            elif ticked:
                current = NoteTypeMap(current.with_enabled(name, True))
        return current.raw()

    def _edited_findings(
        self,
        chosen: Sequence[str],
        edits: Mapping[str, NoteTypeEdit],
        text: HelpText,
    ) -> list[tuple[str, str, SetupWarning]]:
        """What the check finds in the note types added or changed since the last save.

        Each finding with its note type and its line (``"<note type>: <sentence>"``). The note types the learner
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
            (name, f"{name}: {warning.text(text.ui)}", warning)
            for name in edited
            for warning in self._found(name, edits.get(name))
        ]

    def _row(self, text: HelpText, row: SettingRow, stored: Any) -> dict[str, Any]:
        """One number or switch, as the page draws it."""
        default = self._default(row)
        value = ShownValue.of(
            row.unit, stored if stored is not None else default, default
        )
        entry: dict[str, Any] = {
            "key": row.key,
            "label": text.settings[row.key].label,
            "unit": row.unit.value,
            "group": row.group,
        }
        if row.unit is Unit.SWITCH:
            entry["value"] = bool(value.original)
            return entry
        field = self._fields.get(row.key)
        high = row.maximum
        if field is not None and field.maximum is not None:
            high = float(field.maximum)
        entry.update(
            value=value.shown,
            min=0.0,
            max=row.unit.shown(high),
            decimals=row.unit.decimals,
            suffix=text.units[row.unit.value],
        )
        return entry


@dataclass(frozen=True)
class _WrittenOut:
    """Writes out the pairs a swap group stored before linked pairs swaps with it.

    Such a group swaps the fields named after its own (``Definition (audio)`` with
    ``Definition``, :meth:`FieldSwap.companions`); the page shows them as the group's linked
    pairs, and saving the group stores them so.

    Attributes:
        fields: The note type's fields, in order.
        kinds: Each field's kind in the sample of notes (None: no note fills it).
    """

    fields: tuple[str, ...]
    kinds: Mapping[str, Optional[str]]

    @classmethod
    def of(
        cls, fields: Sequence[str], notes: Sequence[Mapping[str, str]]
    ) -> _WrittenOut:
        kinds = {
            name: FieldKind.dominant(str(note.get(name, "") or "") for note in notes)
            for name in fields
        }
        return cls(tuple(fields), kinds)

    def group(self, pair: SwapPair) -> SwapPair:
        """``pair`` with what it swaps written out as linked pairs (as it is when it has them)."""
        if not pair.implied or not self.fields:
            return pair
        swap = FieldSwap.companions(
            self.fields,
            pair.source,
            pair.target,
            kinds=self.kinds,
            audio_only=pair.implied == IMPLIED_AUDIO,
        )
        links = [
            SwapLink(a, b, pair.both)
            for a, b in swap.pairs
            if (a, b) != (pair.source, pair.target)
        ]
        return pair.with_links(links)

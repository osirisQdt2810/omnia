"""Pure checks of one note type's Memory Stages setup, run when the settings are saved.

No ``aqt``/``anki`` imports: the dialog reads the note type (its fields and card fronts), a
sample of its notes and which card types Auto Flip grades, and :class:`SetupChecks` says what
looks wrong. Each check is its own method returning its warnings, so each is tested alone.

A warning is a code plus the values its sentence quotes; the sentence itself is in the dialog's
language files (``ui["warn_<code>"]``), so a check never carries display text. Most findings only
look wrong and are saved with the warning said; a few make the setup unusable as written
(:data:`BLOCKING`), and a change that brings one about is not saved.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from omnia.core.language.notes.card_template import asks_typing
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.overlay.spec import OverlaySpec
from omnia.plugins.reviewing.word_mastery.quiz import (
    AnswerText,
    ChoiceList,
    PhraseCue,
)
from omnia.plugins.reviewing.word_mastery.stages.grading import TemplateScore
from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles

#: A field problem is reported once it affects more than this share of the notes checked.
PROBLEM_SHARE = 0.20

#: The findings that make a setup unusable as written, so a change that brings one about is not
#: saved: nothing to read a note's strength from, a field the note type does not have, or one
#: field asked to be two things that exclude each other. The others only look wrong (a card
#: Auto Flip grades, notes with an empty answer, a quiz of the template's own) and are saved,
#: with the warning said.
BLOCKING = frozenset(
    {
        "no_main",
        "answer_missing",
        "cue_missing",
        "cue_phrases_missing",
        "choices_missing",
        "group_missing",
        "distinct_missing",
        "group_is_distinct",
    }
)

# One template tag: ``{{Field}}``, ``{{type:Field}}``, ``{{edit:hint:Field}}``, ``{{#Field}}``.
_TAG = re.compile(r"\{\{([^{}]+?)\}\}")
_SECTION_MARKS = "#^/"
#: How a front uses a field: ``type`` asks to type it, ``hint`` hides it behind a click,
#: ``show`` puts it on screen.
TYPE, HINT, SHOW = "type", "hint", "show"


@dataclass(frozen=True)
class SetupWarning:
    """One problem found.

    Attributes:
        code: Which check found it; the dialog's sentence is ``ui["warn_<code>"]``.
        params: The values the sentence quotes (field and card type names, counts).
    """

    code: str
    params: tuple[tuple[str, Any], ...] = ()

    @classmethod
    def of(cls, code: str, **params: Any) -> SetupWarning:
        """A warning quoting ``params``."""
        return cls(code, tuple(sorted(params.items())))

    def text(self, sentences: Mapping[str, str]) -> str:
        """The warning in the language of ``sentences`` (a ``HelpText.ui`` mapping)."""
        return sentences[f"warn_{self.code}"].format(**dict(self.params))

    @property
    def blocks(self) -> bool:
        """The setup cannot work as written: a change that brings this about is not saved."""
        return self.code in BLOCKING


@dataclass(frozen=True)
class TemplateFront:
    """One card type's templates as written in the card editor: the front, and its back.

    Attributes:
        name: The card type.
        source: The front template.
        back: The back template (``""`` when not read).
    """

    name: str
    source: str
    back: str = ""

    def uses(self) -> dict[str, frozenset[str]]:
        """Every field the front puts on the card, with how (:data:`TYPE`/:data:`HINT`/:data:`SHOW`).

        Conditional sections (``{{#Field}}``, ``{{^Field}}``, ``{{/Field}}``) only test a
        field, so they are not uses.
        """
        found: dict[str, set[str]] = {}
        for tag in _TAG.findall(self.source):
            tag = tag.strip()
            if not tag or tag[0] in _SECTION_MARKS:
                continue
            *modifiers, name = tag.split(":")
            mods = {m.strip() for m in modifiers}
            kind = TYPE if TYPE in mods else HINT if HINT in mods else SHOW
            found.setdefault(name.strip(), set()).add(kind)
        return {name: frozenset(kinds) for name, kinds in found.items()}

    def revealed(self) -> frozenset[str]:
        """The fields the back puts on the card beyond the front (``{{FrontSide}}`` aside)."""
        back = TemplateFront(self.name, self.back).uses()
        return frozenset(back) - {"FrontSide"}

    @property
    def asks_typing(self) -> bool:
        """The front has Anki's ``{{type:...}}`` box."""
        return asks_typing(self.source)

    @property
    def reports_score(self) -> bool:
        """The card type's template runs its own quiz and reports its score."""
        return TemplateScore.reported_by(self.source + self.back)


@dataclass(frozen=True)
class NoteTypeModel:
    """What the checks need to know about a note type."""

    name: str
    fields: tuple[str, ...]
    fronts: tuple[TemplateFront, ...]
    is_cloze: bool = False


@dataclass(frozen=True)
class AutoFlipDecks:
    """Which decks Auto Flip grades by timer, read from its stored section as raw JSON.

    Restates Auto Flip's deck gate (``plugins/reviewing/auto_flip/timing/delays.effective_delays``) instead of
    importing it (ADR-019/027); a test pins the two together. With the plugin on, a deck is
    graded unless its override row switches it off (``use_global`` false and ``enabled``
    false).
    """

    enabled: bool = False
    per_deck: Mapping[str, Any] = field(default_factory=dict)
    #: The question side is turned over by timer too (every mode but ``semi_auto``, as
    #: ``AutoFlipSettings.flips_question`` reads it).
    flips_question: bool = True

    @classmethod
    def from_section(cls, enabled: bool, section: Mapping[str, Any]) -> AutoFlipDecks:
        """Read Auto Flip's enable flag and its raw section."""
        per_deck = section.get("per_deck")
        return cls(
            enabled,
            per_deck if isinstance(per_deck, Mapping) else {},
            flips_question=section.get("mode") != "semi_auto",
        )

    def flips(self, deck_id: int) -> bool:
        """Auto Flip grades the cards of ``deck_id``."""
        if not self.enabled:
            return False
        row = self.per_deck.get(str(deck_id))
        if not isinstance(row, Mapping) or row.get("use_global") is True:
            return True
        return row.get("enabled", True) is not False

    def templates(self, decks: Mapping[str, Iterable[int]]) -> frozenset[str]:
        """The card types (of ``{card type: its cards' decks}``) with a card Auto Flip grades."""
        return frozenset(
            name for name, ids in decks.items() if any(self.flips(d) for d in ids)
        )


@dataclass(frozen=True)
class SetupChecks:
    """Everything that looks wrong in one note type's setup.

    Attributes:
        model: The note type.
        roles: Its card types' roles, with the default truth applied.
        spec: Its overlay settings.
        notes: A sample of its notes: field name -> stored value.
        auto_flipped: Its card types with cards in a deck Auto Flip grades.
        auto_flips_question: Auto Flip turns those cards' questions over too (Auto mode);
            False in Semi-auto, where the learner flips the question.
    """

    model: NoteTypeModel
    roles: NoteTypeRoles
    spec: OverlaySpec
    notes: Sequence[Mapping[str, str]] = ()
    auto_flipped: frozenset[str] = frozenset()
    auto_flips_question: bool = True

    def run(self) -> list[SetupWarning]:
        """Every warning, card types first, then fields."""
        return [
            *self.main_card_types(),
            *self.truth_typing(),
            *self.relation_cards(),
            *self.overlay_card_types(),
            *self.spoken_auto_flip(),
            *self.answer_field(),
            *self.cue_field(),
            *self.cue_phrases_field(),
            *self.choices_field(),
            *self.scope_fields(),
        ]

    # --- card types -----------------------------------------------------------------------
    def main_card_types(self) -> list[SetupWarning]:
        """No card type is Truth or Core: the note's strength has nothing to read."""
        if any(self._is_main(front.name) for front in self.model.fronts):
            return []
        return [SetupWarning.of("no_main")]

    def truth_typing(self) -> list[SetupWarning]:
        """A Truth card type without a typing box, in a deck Auto Flip grades Good by timer.

        Not when the answer overlay is drawn on it: the overlay's choice and typing box measure
        the answer, and hold Auto Flip's question timer while they wait.
        """
        return [
            SetupWarning.of("truth_untyped", template=front.name)
            for front in self.model.fronts
            if self.roles.is_truth(front.name)
            and not front.asks_typing
            and front.name in self.auto_flipped
            and not self.spec.applies_to(front.name, self.roles)
        ]

    def overlay_card_types(self) -> list[SetupWarning]:
        """The overlay is on where it cannot be drawn: a cloze note type, a quizzing template.

        A card type whose template reports its own score never gets the panel (two quizzes
        would ask twice and race for the grade); a cloze note type's answer is a different
        deletion on every card, which one answer field cannot hold.
        """
        if not self.spec.active:
            return []
        found = []
        if self.model.is_cloze:
            found.append(SetupWarning.of("overlay_cloze"))
        found += [
            SetupWarning.of("template_reports", template=front.name)
            for front in self.model.fronts
            if front.reports_score and self.spec.applies_to(front.name, self.roles)
        ]
        return found

    def spoken_auto_flip(self) -> list[SetupWarning]:
        """Spoken answers on a card type whose questions Auto Flip turns over by timer.

        Not wrong, but worth knowing: while Auto Flip turns a card's question over, a cued
        card is asked hands-free (the hint, a pause, the answer) and nothing measures it. In
        Semi-auto mode the learner flips the question, so they are asked to mark it: no
        warning then.
        """
        if not self.spec.spoken or not self.auto_flips_question:
            return []
        return [
            SetupWarning.of("spoken_auto_flip", template=front.name)
            for front in self.model.fronts
            if front.name in self.auto_flipped
            and self.spec.applies_to(front.name, self.roles)
        ]

    def relation_cards(self) -> list[SetupWarning]:
        """A Relation card type that asks for the answer exactly as a main card type does.

        "Exactly as" means: its front uses the answer field the same way (typed, shown or
        behind a hint) as a Truth/Core front, puts no field on the card that front does not,
        and its back reveals no field that card type's back does not. Such a card asks the
        main question again, so it is a main card, and locking it until the note is secure
        would hide the very card that makes it secure. A back that reveals another field
        (``{{Word}}`` asking for its synonym) asks something else, however alike the fronts.
        """
        answer = self.spec.answer_field
        if not answer:
            return []
        mains = [f for f in self.model.fronts if self._is_main(f.name)]
        found = []
        for front in self.model.fronts:
            if not self.roles.is_relation(front.name):
                continue
            uses = front.uses()
            if answer not in uses:
                continue
            twin = next(
                (
                    main
                    for main in mains
                    if main.uses().get(answer) == uses[answer]
                    and set(uses) <= set(main.uses())
                    and front.revealed() <= main.revealed()
                ),
                None,
            )
            if twin is not None:
                found.append(
                    SetupWarning.of(
                        "relation_main", template=front.name, main=twin.name
                    )
                )
        return found

    # --- fields ---------------------------------------------------------------------------
    def answer_field(self) -> list[SetupWarning]:
        """The answer field is not in the note type, or is empty in too many notes."""
        name = self.spec.answer_field
        if not name:
            return []
        if name not in self.model.fields:
            return [SetupWarning.of("answer_missing", field=name)]
        values = [self._plain(note, name) for note in self.notes]
        empty = sum(1 for value in values if not value)
        return self._share("answer_empty", name, empty, len(values))

    def cue_field(self) -> list[SetupWarning]:
        """The cue field is the answer field, or not in the note type."""
        name = self.spec.cue_field
        if not name:
            return []
        if name == self.spec.answer_field:
            return [SetupWarning.of("cue_is_answer", field=name)]
        if name not in self.model.fields:
            return [SetupWarning.of("cue_missing", field=name)]
        return []

    def cue_phrases_field(self) -> list[SetupWarning]:
        """The cue phrases field is not in the note type, or its phrases miss the answer.

        Counted among the notes that fill it (and have an answer): a note none of whose listed
        phrases is found in its answer gets the cue field or the first letters instead.
        """
        name = self.spec.cue_phrases_field
        if not name:
            return []
        if name not in self.model.fields:
            return [SetupWarning.of("cue_phrases_missing", field=name)]
        answer_field = self.spec.answer_field
        cue = PhraseCue()
        filled = [
            (self._plain(note, answer_field), self._plain(note, name))
            for note in self.notes
        ]
        filled = [(answer, phrases) for answer, phrases in filled if answer and phrases]
        bad = sum(
            1
            for answer, phrases in filled
            if not cue.mask(
                AnswerText(answer, split_long=not self.spec.spoken),
                ChoiceList.parse(phrases) or [],
            )[1]
        )
        return self._share("cue_phrases_unmatched", name, bad, len(filled))

    def scope_fields(self) -> list[SetupWarning]:
        """The group or distinct field is not in the note type, or they are the same field.

        The same field cannot be both: wrong options would have to come from the group they
        are kept out of, so the group would never be used.
        """
        group, distinct = self.spec.group_field, self.spec.distinct_field
        found = []
        if group and group not in self.model.fields:
            found.append(SetupWarning.of("group_missing", field=group))
        if distinct and distinct not in self.model.fields:
            found.append(SetupWarning.of("distinct_missing", field=distinct))
        if group and group == distinct:
            found.append(SetupWarning.of("group_is_distinct", field=group))
        return found

    def choices_field(self) -> list[SetupWarning]:
        """The choices field is not in the note type, or unreadable in too many notes.

        Counted among the notes that fill it: an empty choices field is fine (other notes'
        answers stand in).
        """
        name = self.spec.choices_field
        if not name:
            return []
        if name not in self.model.fields:
            return [SetupWarning.of("choices_missing", field=name)]
        filled = [v for v in (self._plain(n, name) for n in self.notes) if v]
        bad = sum(1 for value in filled if ChoiceList.parse(value) is None)
        return self._share("choices_unreadable", name, bad, len(filled))

    # --- helpers --------------------------------------------------------------------------
    def _is_main(self, template: str) -> bool:
        return self.roles.is_core(template) or self.roles.is_truth(template)

    @staticmethod
    def _plain(note: Mapping[str, str], name: str) -> str:
        return strip_markup(str(note.get(name, "") or "")).strip()

    @staticmethod
    def _share(code: str, name: str, bad: int, total: int) -> list[SetupWarning]:
        if not total or bad / total <= PROBLEM_SHARE:
            return []
        percent = round(100 * bad / total)
        return [
            SetupWarning.of(code, field=name, count=bad, total=total, percent=percent)
        ]

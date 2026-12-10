"""Pure checks of one note type's Memory Stages setup, run as the settings are changed.

No ``aqt``/``anki`` imports: the page reads the note type (its fields and card templates), a
sample of its notes and which card types Auto Flip grades, and :class:`SetupChecks` says what
looks wrong. Each check is its own method returning its findings, so each is tested alone.

A finding is a code plus the values its sentence quotes; the sentence itself is in the page's
language files (``ui["warn_<code>"]``), so a check never carries display text. Most findings
only look wrong and are saved with the warning said; some make the setup unusable as written
(:data:`BLOCKING`), and a change that brings one about is not saved.

The rules for the swaps (ADR-093): a pair's ``from`` is a field its side of the card template
shows; its ``to`` is never the answer field, holds the same kind of content (text, audio, image;
audio on the back) and has data in the notes (a note that leaves it empty keeps the original
field); on the front the answer is hidden in it, and a note where it cannot be found is counted;
the back always still shows the answer.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from omnia.core.language.notes.card_template import asks_typing
from omnia.core.language.notes.field_kind import KIND_AUDIO, KIND_TEXT, FieldKind
from omnia.core.language.notes.text import strip_markup
from omnia.core.reviewer.answer_events import reports_quiz
from omnia.plugins.reviewing.word_mastery.quiz import (
    AnswerText,
    ChoiceList,
    PhraseCue,
)
from omnia.plugins.reviewing.word_mastery.relations.chain import UnlockChain
from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import TemplateRewriter
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    SwapPair,
    TemplateSpec,
)

#: A share problem is reported once it affects more than this share of the notes checked.
PROBLEM_SHARE = 0.20

#: The findings that make a setup unusable as written: a change that brings one about is not
#: saved.
BLOCKING = frozenset(
    {
        "field_missing",
        "template_missing",
        "swap_to_answer",
        "back_without_answer",
        "kind_mismatch",
        "not_audio",
        "field_empty_all",
        "unlock_cycle",
    }
)

#: The findings about one swap pair, by the lists they look in: the page shows each beside
#: its pair. A field empty or missing is a pair's only when it is not the answer field.
_FRONT_PAIR = frozenset({"swap_not_on_front", "kind_mismatch", "mask_unmatched"})
_BACK_PAIR = frozenset({"audio_not_on_back", "not_audio"})
_EITHER_PAIR = frozenset({"field_empty_all", "field_empty_some", "field_missing"})
_SWAP_LISTS = ("front_swaps", "back_audio_swaps")

# One template tag: ``{{Field}}``, ``{{type:Field}}``, ``{{edit:hint:Field}}``, ``{{#Field}}``.
_TAG = re.compile(r"\{\{([^{}]+?)\}\}")
_SECTION_MARKS = "#^/"


@dataclass(frozen=True)
class SetupWarning:
    """One problem found.

    Attributes:
        code: Which check found it; the page's sentence is ``ui["warn_<code>"]``.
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

    def pair(self, setup: NoteTypeSetup) -> dict[str, str] | None:
        """The swap pair this finding is about, or None for a finding about no one pair.

        Returns:
            ``{"template", "side", "from", "to"}``: the card template, its list
            (``front_swaps`` or ``back_audio_swaps``) and the first pair there naming the
            field the finding quotes, on either side of the arrow.
        """
        params = dict(self.params)
        spec = setup.spec(str(params.get("template", "")))
        name = params.get("field")
        if spec is None or not name:
            return None
        if self.code in _FRONT_PAIR:
            sides: tuple[str, ...] = _SWAP_LISTS[:1]
        elif self.code in _BACK_PAIR:
            sides = _SWAP_LISTS[1:]
        elif self.code == "swap_to_answer" or (
            self.code in _EITHER_PAIR and name != spec.answer_field
        ):
            sides = _SWAP_LISTS
        else:
            return None
        for side in sides:
            for pair in getattr(spec, side):
                if name in (pair.source, pair.target):
                    return {"template": spec.name, "side": side, **pair.stored()}
        return None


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

    @staticmethod
    def fields_in(source: str) -> frozenset[str]:
        """Every field a template puts on the card (sections only test a field)."""
        found = set()
        for tag in _TAG.findall(source):
            tag = tag.strip()
            if tag and tag[0] not in _SECTION_MARKS:
                found.add(tag.split(":")[-1].strip())
        return frozenset(found)

    @property
    def asks_typing(self) -> bool:
        """The front has Anki's ``{{type:...}}`` box."""
        return asks_typing(self.source)

    @property
    def reports_score(self) -> bool:
        """The card type's template runs its own quiz and reports it (core's quiz op)."""
        return reports_quiz(self.source + self.back)


@dataclass(frozen=True)
class NoteTypeModel:
    """What the checks need to know about a note type."""

    name: str
    fields: tuple[str, ...]
    fronts: tuple[TemplateFront, ...]
    is_cloze: bool = False

    def front(self, template: str) -> TemplateFront | None:
        """``template``'s front and back, or None when the note type has no such template."""
        return next((f for f in self.fronts if f.name == template), None)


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
        setup: Its setup as the page shows it.
        notes: A sample of its notes: field name -> stored value.
        auto_flipped: Its card types with cards in a deck Auto Flip grades.
        auto_flips_question: Auto Flip turns those cards' questions over too (Auto mode);
            False in Semi-auto, where the learner flips the question.
        answers_graded: Something grades typed and chosen answers (a grader measuring typed
            answers is on, ADR-094); False: a choice clicked or an answer typed changes
            nothing.
    """

    model: NoteTypeModel
    setup: NoteTypeSetup
    notes: Sequence[Mapping[str, str]] = ()
    auto_flipped: frozenset[str] = frozenset()
    auto_flips_question: bool = True
    answers_graded: bool = True

    def run(self) -> list[SetupWarning]:
        """Every finding: the chain, then each template's, then the note type's."""
        found = [*self.chain()]
        for spec in self._specs():
            found += [
                *self.missing_fields(spec),
                *self.swap(spec),
                *self.back_audio(spec),
                *self.back_answer(spec),
                *self.kinds(spec),
                *self.empty_fields(spec),
                *self.choices(spec),
                *self.cue_phrases(spec),
                *self.template_reports(spec),
                *self.spoken_auto_flip(spec),
                *self.answer_grader(spec),
            ]
        found += self.cloze()
        return found

    # --- the chain ------------------------------------------------------------------------
    def chain(self) -> list[SetupWarning]:
        """A template opens after one the note type lacks, or the chain loops."""
        names = {front.name for front in self.model.fronts}
        found = [
            SetupWarning.of(
                "template_missing", template=spec.name, after=spec.unlocks_after
            )
            for spec in self._specs()
            if spec.unlocks_after and spec.unlocks_after not in names
        ]
        loop = UnlockChain.of(self.setup.templates).cycle()
        if loop:
            found.append(
                SetupWarning.of("unlock_cycle", templates=" → ".join([*loop, loop[0]]))
            )
        return found

    # --- one template -----------------------------------------------------------------------
    def missing_fields(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A field the template's setup names is not in the note type."""
        named = [*spec.fields(), *spec.swap_fields()]
        return [
            SetupWarning.of("field_missing", template=spec.name, field=name)
            for name in dict.fromkeys(n for n in named if n)
            if name not in self.model.fields
        ]

    def swap(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The front pairs: never to the answer, shown on the front, the answer hidden."""
        found = []
        front = self.model.front(spec.name)
        shown = TemplateRewriter.shown_fields(front.source) if front else None
        for pair in spec.front_swaps:
            if self._to_answer(spec, pair):
                found.append(
                    SetupWarning.of(
                        "swap_to_answer", template=spec.name, field=pair.target
                    )
                )
                continue
            if shown is not None and pair.source not in shown:
                found.append(
                    SetupWarning.of(
                        "swap_not_on_front", template=spec.name, field=pair.source
                    )
                )
            if spec.asks and spec.swap_mask and self._kind(pair.target) == KIND_TEXT:
                found += self._unmasked(spec, pair.target)
        return found

    def back_audio(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The back pairs: audio both sides, shown on the back, never to the answer."""
        found = []
        front = self.model.front(spec.name)
        shown = (
            TemplateRewriter.shown_fields(front.back) if front and front.back else None
        )
        for pair in spec.back_audio_swaps:
            if self._to_answer(spec, pair):
                found.append(
                    SetupWarning.of(
                        "swap_to_answer", template=spec.name, field=pair.target
                    )
                )
                continue
            if shown is not None and pair.source not in shown:
                found.append(
                    SetupWarning.of(
                        "audio_not_on_back", template=spec.name, field=pair.source
                    )
                )
            for name in (pair.source, pair.target):
                kind = self._kind(name)
                if kind and kind != KIND_AUDIO:
                    found.append(
                        SetupWarning.of("not_audio", template=spec.name, field=name)
                    )
        return found

    def back_answer(self, spec: TemplateSpec) -> list[SetupWarning]:
        """Rule 3: a spoken answer's back must show the answer field.

        A typed answer's back always does: the comparison under the typing box shows it.
        """
        front = self.model.front(spec.name)
        if not spec.asks or not spec.spoken or front is None or not front.back:
            return []
        back = TemplateFront.fields_in(front.back)
        if spec.answer_field in back:
            return []
        if "FrontSide" in back and spec.answer_field in TemplateFront.fields_in(
            front.source
        ):
            return []
        return [
            SetupWarning.of(
                "back_without_answer", template=spec.name, field=spec.answer_field
            )
        ]

    def kinds(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A field swapped in on the front holds another kind of content than its source."""
        found = []
        for pair in spec.front_swaps:
            a, b = self._kind(pair.source), self._kind(pair.target)
            if a and b and a != b:
                found.append(
                    SetupWarning.of(
                        "kind_mismatch",
                        template=spec.name,
                        field=pair.target,
                        source=pair.source,
                    )
                )
        return found

    def empty_fields(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A field asked for (or swapped in) is empty in every note checked, or in some."""
        names = [spec.answer_field]
        names += [p.target for p in (*spec.front_swaps, *spec.back_audio_swaps)]
        found = []
        for name in dict.fromkeys(n for n in names if n):
            if name not in self.model.fields or not self.notes:
                continue
            empty = sum(1 for note in self.notes if not self._filled(note, name))
            if empty == len(self.notes):
                found.append(
                    SetupWarning.of("field_empty_all", template=spec.name, field=name)
                )
            else:
                found += self._share(
                    "field_empty_some", spec, name, empty, len(self.notes), 0.0
                )
        return found

    def choices(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The choices field is unreadable in too many of the notes that fill it."""
        name = spec.choices_field
        if not spec.asks or not name or name not in self.model.fields:
            return []
        filled = [v for v in (self._plain(n, name) for n in self.notes) if v]
        bad = sum(1 for value in filled if ChoiceList.parse(value) is None)
        return self._share(
            "choices_unreadable", spec, name, bad, len(filled), PROBLEM_SHARE
        )

    def cue_phrases(self, spec: TemplateSpec) -> list[SetupWarning]:
        """None of a note's key phrases is found in its answer, in too many notes."""
        name = spec.cue_phrases_field
        if not spec.asks or not name or name not in self.model.fields:
            return []
        cue = PhraseCue()
        filled = [
            (self._plain(note, spec.answer_field), self._plain(note, name))
            for note in self.notes
        ]
        filled = [(answer, phrases) for answer, phrases in filled if answer and phrases]
        bad = sum(
            1
            for answer, phrases in filled
            if not cue.mask(
                AnswerText(answer, split_long=not spec.spoken),
                ChoiceList.parse(phrases) or [],
            )[1]
        )
        return self._share(
            "cue_phrases_unmatched", spec, name, bad, len(filled), PROBLEM_SHARE
        )

    def template_reports(self, spec: TemplateSpec) -> list[SetupWarning]:
        """An asking template that runs its own quiz: the panel is not drawn on it."""
        front = self.model.front(spec.name)
        if not spec.asks or front is None or not front.reports_score:
            return []
        return [SetupWarning.of("template_reports", template=spec.name)]

    def spoken_auto_flip(self, spec: TemplateSpec) -> list[SetupWarning]:
        """Spoken answers on a card type whose questions Auto Flip turns over by timer."""
        if (
            not spec.asks
            or not spec.spoken
            or not self.auto_flips_question
            or spec.name not in self.auto_flipped
        ):
            return []
        return [SetupWarning.of("spoken_auto_flip", template=spec.name)]

    def answer_grader(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A typed or chosen answer on a card type nothing grades (Answer Grading is off)."""
        if not spec.asks or spec.spoken or self.answers_graded:
            return []
        return [SetupWarning.of("answers_not_graded", template=spec.name)]

    # --- the note type ------------------------------------------------------------------------
    def cloze(self) -> list[SetupWarning]:
        """A cloze note type with a template asking: each card hides another deletion."""
        if self.model.is_cloze and any(s.asks for s in self._specs()):
            return [SetupWarning.of("overlay_cloze")]
        return []

    # --- helpers ------------------------------------------------------------------------------
    @staticmethod
    def _to_answer(spec: TemplateSpec, pair: SwapPair) -> bool:
        return spec.asks and pair.target == spec.answer_field

    def _unmasked(self, spec: TemplateSpec, target: str) -> list[SetupWarning]:
        """The notes where the answer cannot be found in ``target``, when too many."""
        pairs = [
            (self._plain(note, spec.answer_field), str(note.get(target, "")))
            for note in self.notes
        ]
        pairs = [(a, html) for a, html in pairs if a and html.strip()]
        mask = AnswerMask()
        bad = sum(1 for a, html in pairs if not mask.finds(html, AnswerText(a)))
        return self._share(
            "mask_unmatched", spec, target, bad, len(pairs), PROBLEM_SHARE
        )

    def _specs(self) -> list[TemplateSpec]:
        return list(self.setup.templates.values())

    def _kind(self, name: str) -> str | None:
        return FieldKind.dominant(str(note.get(name, "") or "") for note in self.notes)

    @staticmethod
    def _filled(note: Mapping[str, str], name: str) -> bool:
        return bool(str(note.get(name, "") or "").strip())

    @staticmethod
    def _plain(note: Mapping[str, str], name: str) -> str:
        return strip_markup(str(note.get(name, "") or "")).strip() if name else ""

    @staticmethod
    def _share(
        code: str, spec: TemplateSpec, name: str, bad: int, total: int, limit: float
    ) -> list[SetupWarning]:
        if not total or not bad or bad / total <= limit:
            return []
        percent = round(100 * bad / total)
        return [
            SetupWarning.of(
                code,
                template=spec.name,
                field=name,
                count=bad,
                total=total,
                percent=percent,
            )
        ]

"""Pure checks of one note type's Memory Stages setup, run as the settings are changed.

No ``aqt``/``anki`` imports: the page reads the note type (its fields and card templates) and
a sample of its notes, and :class:`SetupChecks` says what looks wrong. Each check is its own method returning its findings, so each is tested alone.

A finding is a code plus the values its sentence quotes; the sentence itself is in the page's
language files (``ui["warn_<code>"]``), so a check never carries display text. Most findings
only look wrong and are saved with the warning said; some make the setup unusable as written
(:data:`BLOCKING`), and a change that brings one about is not saved.

The rules for the swaps (ADR-093), for each pair of a group (its own and each linked one): its
``from`` is a field its side of the card template shows (else it changes nothing, said); on the
front the answer field never takes another's place, nor goes where it was (both ways), and the
answer is hidden in a text ``to`` (a note where it cannot be found is counted); on the back the
answer field may only change places (both ways), so the back still shows the answer. Any kind of
content may stand in for any other: a pair whose two fields hold different kinds is said
(``kind_differs``), and blocks where the side uses the field inside markup, an HTML tag's
attribute or a ``<script>`` (``kind_in_markup``: ``<audio src="{{Clip}}">`` fed text). A target
must have data in the notes (a note that leaves it empty keeps the original field). The page
also renders each group on a few notes (:class:`~.render_trial.RenderTrial`): a group that
breaks the card or blanks its front blocks.

The answer field's own emptiness has codes of its own (``answer_empty_all``, which blocks, and
``answer_empty_some``): a card whose note leaves it empty is not asked, and the page says so in
small text under the answer field (:attr:`SetupWarning.row`), not with the swaps' wording.

Level 2 (ADR-110): a target's field must be a field of the note type (``field_missing``, which
blocks), a Regex rule must compile (``regex_invalid``, which blocks), and a target that lists no
item in any note checked is said (``level_two_no_items``).

An answer field whose values look like ids (``06-2883``, ``CL01``: each one different, short
codes of digits and separators) is said (``answer_looks_like_id``): its "answers" would be offered
as choices, a field picked by mistake.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.language.notes.card_template import asks_typing
from omnia.core.language.notes.field_kind import KIND_TEXT, FieldKind
from omnia.core.language.notes.items import REGEX, ItemReader
from omnia.core.language.notes.text import strip_markup
from omnia.core.reviewer.answer_events import reports_quiz
from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
    NoteTypeSetup,
    SwapLink,
    SwapPair,
    TemplateSpec,
)
from omnia.plugins.reviewing.memory_stage.quiz import (
    AnswerText,
    ChoiceList,
)
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
from omnia.plugins.reviewing.memory_stage.rendering.masking import AnswerMask
from omnia.plugins.reviewing.memory_stage.rendering.rewrite import TemplateRewriter

#: A share problem is reported once it affects more than this share of the notes checked.
PROBLEM_SHARE = 0.20
#: An answer field is read as ids from this many filled notes on, when this share of them
#: hold a code (:meth:`SetupChecks.identifier_answer`).
ID_MIN_NOTES = 3
ID_SHARE = 0.8
#: A code: no space, at least one digit, and at least half of it digits or separators.
_CODE_CHARS = frozenset("0123456789-_.:/#")

#: The findings that make a setup unusable as written: a change that brings one about is not
#: saved.
BLOCKING = frozenset(
    {
        "field_missing",
        "template_missing",
        "swap_to_answer",
        "kind_in_markup",
        "field_empty_all",
        "answer_empty_all",
        "unlock_cycle",
        "render_failed",
        "front_empty",
        "back_render_failed",
        "regex_invalid",
    }
)

#: The findings about one swap pair, by the lists they look in: the page shows each beside
#: its pair. A field empty or missing is a pair's only when it is not the answer field.
_FRONT_PAIR = frozenset(
    {
        "swap_not_on_front",
        "mask_unmatched",
        "render_failed",
        "front_empty",
        "front_unmasked",
    }
)
_BACK_PAIR = frozenset({"swap_not_on_back", "back_render_failed"})
_EITHER_PAIR = frozenset({"field_empty_all", "field_empty_some", "field_missing"})
#: The findings the page shows under the answer field, as a line of small text.
_UNDER_ANSWER = frozenset({"answer_empty_all", "answer_empty_some"})
#: Findings that say on which side they were found (``side``).
_SIDED = frozenset({"kind_differs", "kind_in_markup"})
_SWAP_LISTS = ("front_swaps", "back_swaps")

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

    @property
    def row(self) -> str:
        """The setting the page shows this finding under, as small text (``answer_field``), or
        "" for one shown with a swap pair or at the top of the block."""
        return "answer_field" if self.code in _UNDER_ANSWER else ""

    def shown_in_place(self, setup: NoteTypeSetup) -> bool:
        """The page shows this finding where it applies (under its pair or its setting), so a
        callout over the page need not say it again."""
        return bool(self.row) or self.pair(setup) is not None

    def pair(self, setup: NoteTypeSetup) -> dict[str, str] | None:
        """The swap pair this finding is about, or None for a finding about no one pair.

        Returns:
            ``{"template", "side", "from", "to"}``: the card template, its list
            (``front_swaps`` or ``back_swaps``) and the first pair there (a group's own, or one
            linked to it) naming the field the finding quotes, on either side of the arrow.
        """
        params = dict(self.params)
        spec = setup.spec(str(params.get("template", "")))
        name = params.get("field")
        if spec is None or not name:
            return None
        if self.code in _SIDED and params.get("side") in _SWAP_LISTS:
            sides: tuple[str, ...] = (str(params["side"]),)
        elif self.code in _FRONT_PAIR:
            sides = _SWAP_LISTS[:1]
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
                for row in pair.rows():
                    if name in (row.source, row.target):
                        return {
                            "template": spec.name,
                            "side": side,
                            "from": row.source,
                            "to": row.target,
                        }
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
class SetupChecks:
    """Everything that looks wrong in one note type's setup.

    Attributes:
        model: The note type.
        setup: Its setup as the page shows it.
        notes: A sample of its notes: field name -> stored value.
        answers_graded: Something grades typed and chosen answers (a grader measuring typed
            answers is on, ADR-094); False: a choice clicked or an answer typed changes
            nothing.
    """

    model: NoteTypeModel
    setup: NoteTypeSetup
    notes: Sequence[Mapping[str, str]] = ()
    answers_graded: bool = True

    def run(self) -> list[SetupWarning]:
        """Every finding: the chain, then each template's, then the note type's."""
        found = [*self.chain()]
        for spec in self._specs():
            found += [
                *self.missing_fields(spec),
                *self.swap(spec),
                *self.back(spec),
                *self.kinds(spec),
                *self.empty_fields(spec),
                *self.choices(spec),
                *self.template_reports(spec),
                *self.answer_grader(spec),
                *self.identifier_answer(spec),
                *self.level_two(spec),
            ]
        found += self.cloze()
        return found

    # --- the chain ------------------------------------------------------------------------
    def chain(self) -> list[SetupWarning]:
        """A template opens after one the note type lacks, or the chain loops."""
        names = {front.name for front in self.model.fronts}
        chain = UnlockChain.of(self.setup.templates)
        found = [
            SetupWarning.of(
                "template_missing", template=spec.name, after=spec.unlocks_after
            )
            for spec in self._specs()
            if spec.unlocks_after
            and not any(chain.covers(spec.unlocks_after, name) for name in names)
        ]
        loop = chain.cycle()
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
        """The front's pairs: never moving the answer, shown on the front, the answer hidden."""
        found = []
        front = self.model.front(spec.name)
        shown = TemplateRewriter.shown_fields(front.source) if front else None
        for row in self._rows(spec.front_swaps):
            moved = self._moves_answer(spec, row)
            if moved:
                found.append(
                    SetupWarning.of("swap_to_answer", template=spec.name, field=moved)
                )
                continue
            if shown is not None and not self._applies(row, shown):
                found.append(
                    SetupWarning.of(
                        "swap_not_on_front", template=spec.name, field=row.source
                    )
                )
            if spec.asks and spec.swap_mask:
                for _source, target in row.mapping():
                    if self._kind(target) == KIND_TEXT:
                        found += self._unmasked(spec, target)
        return found

    def back(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The back's pairs: shown on the back; the answer only ever changes places."""
        found = []
        front = self.model.front(spec.name)
        shown = (
            TemplateRewriter.shown_fields(front.back) if front and front.back else None
        )
        answer = spec.answer_field
        for row in self._rows(spec.back_swaps):
            # One way, either side: from it, another field takes its place and the back loses
            # the answer; to it, it goes where that field was.
            if spec.asks and answer in (row.source, row.target) and not row.both:
                found.append(
                    SetupWarning.of("swap_to_answer", template=spec.name, field=answer)
                )
                continue
            if shown is not None and not self._applies(row, shown):
                found.append(
                    SetupWarning.of(
                        "swap_not_on_back", template=spec.name, field=row.source
                    )
                )
        return found

    def kinds(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A pair whose two fields hold different kinds of content (text, audio, image): said,
        and blocking where its side uses a field it replaces inside markup."""
        found = []
        front = self.model.front(spec.name)
        sides = (
            ("front_swaps", spec.front_swaps, front.source if front else ""),
            ("back_swaps", spec.back_swaps, front.back if front else ""),
        )
        for side, pairs, source in sides:
            in_markup = TemplateRewriter.markup_fields(source or "")
            for row in self._rows(pairs):
                a, b = self._kind(row.source), self._kind(row.target)
                if not (a and b and a != b):
                    continue
                code = (
                    "kind_in_markup"
                    if {s for s, _t in row.mapping()} & in_markup
                    else "kind_differs"
                )
                found.append(
                    SetupWarning.of(
                        code,
                        template=spec.name,
                        field=row.target,
                        source=row.source,
                        side=side,
                    )
                )
        return found

    def empty_fields(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The answer field, or a field swapped in, is empty in every note checked, or in some.

        The answer field's are its own codes (``answer_empty_*``): a note that leaves it empty
        is not asked. A swapped-in field's (``field_empty_*``): such a note keeps the original
        field. The answer field swapped in too (both ways, on the back) is said once, as the
        answer.
        """
        swapped = [
            name
            for row in self._rows((*spec.front_swaps, *spec.back_swaps))
            for _source, name in row.mapping()
            if name != spec.answer_field
        ]
        found = self._empty(spec, spec.answer_field, "answer_empty")
        for name in dict.fromkeys(n for n in swapped if n):
            found += self._empty(spec, name, "field_empty")
        return found

    def _empty(self, spec: TemplateSpec, name: str, code: str) -> list[SetupWarning]:
        """``name`` empty in every note checked (``<code>_all``) or in some (``_some``)."""
        if not name or name not in self.model.fields or not self.notes:
            return []
        empty = sum(1 for note in self.notes if not self._filled(note, name))
        if empty == len(self.notes):
            return [SetupWarning.of(f"{code}_all", template=spec.name, field=name)]
        return self._share(f"{code}_some", spec, name, empty, len(self.notes), 0.0)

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

    def template_reports(self, spec: TemplateSpec) -> list[SetupWarning]:
        """An asking template that runs its own quiz: the panel is not drawn on it."""
        front = self.model.front(spec.name)
        if not spec.asks or front is None or not front.reports_score:
            return []
        return [SetupWarning.of("template_reports", template=spec.name)]

    def answer_grader(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A typed or chosen answer on a card type nothing grades (Answer Grading is off)."""
        if not spec.asks or self.answers_graded:
            return []
        return [SetupWarning.of("answers_not_graded", template=spec.name)]

    def identifier_answer(self, spec: TemplateSpec) -> list[SetupWarning]:
        """The answer field holds ids, not answers: every value different, nearly all codes."""
        name = spec.answer_field
        if not spec.asks or name not in self.model.fields:
            return []
        values = [v for v in (self._plain(n, name) for n in self.notes) if v]
        if len(values) < ID_MIN_NOTES or len(set(values)) != len(values):
            return []
        codes = [value for value in values if _is_code(value)]
        if len(codes) / len(values) < ID_SHARE:
            return []
        return [
            SetupWarning.of(
                "answer_looks_like_id", template=spec.name, field=name, example=codes[0]
            )
        ]

    def level_two(self, spec: TemplateSpec) -> list[SetupWarning]:
        """A target's Regex rule that does not compile, or a target no note checked fills."""
        found = []
        reader = ItemReader()
        for target in spec.level_two.targets:
            bad = [
                rule.pattern
                for rule in (target.items, target.answer_part)
                if rule.mode == REGEX and not _compiles(rule.pattern)
            ]
            if bad:
                found.append(
                    SetupWarning.of(
                        "regex_invalid", template=spec.name, field=target.field
                    )
                )
                continue
            if target.field not in self.model.fields or not self.notes:
                continue
            if not any(
                reader.of_note(note, target.field, target.items, target.answer_part)
                for note in self.notes
            ):
                found.append(
                    SetupWarning.of(
                        "level_two_no_items", template=spec.name, field=target.field
                    )
                )
        return found

    # --- the note type ------------------------------------------------------------------------
    def cloze(self) -> list[SetupWarning]:
        """A cloze note type with a template asking: each card hides another deletion."""
        if self.model.is_cloze and any(s.asks for s in self._specs()):
            return [SetupWarning.of("overlay_cloze")]
        return []

    # --- helpers ------------------------------------------------------------------------------
    @staticmethod
    def _rows(pairs: Sequence[SwapPair]) -> list[SwapLink]:
        """Every pair of ``pairs``' groups: each group's own, then its linked ones."""
        return [row for pair in pairs for row in pair.rows()]

    @staticmethod
    def _moves_answer(spec: TemplateSpec, row: SwapLink) -> str:
        """The answer field, when the front's ``row`` puts another in its place or moves it."""
        if not spec.asks:
            return ""
        if row.target == spec.answer_field or (
            row.both and row.source == spec.answer_field
        ):
            return spec.answer_field
        return ""

    @staticmethod
    def _applies(row: SwapLink, shown: Sequence[str]) -> bool:
        """The side shows a field ``row`` replaces (either one, both ways)."""
        return any(source in shown for source, _target in row.mapping())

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


def _is_code(value: str) -> bool:
    """``value`` reads as an id: no space, a digit, and half of it digits or separators."""
    if any(ch.isspace() for ch in value) or not any(ch.isdigit() for ch in value):
        return False
    return sum(ch in _CODE_CHARS for ch in value) * 2 >= len(value)


def _compiles(pattern: str) -> bool:
    try:
        re.compile(pattern)
    except re.error:
        return False
    return True

"""A Level-2 target's items in one note, read by its rules (:class:`ItemReader`).

Pure: no ``aqt``/``anki`` imports. A target names a field, how its items are split
(:mod:`.items`), how each item's answer part is picked (:mod:`.answer_part`) and a Sound field
whose clips are matched to the items by their words (:mod:`.sound`). Items whose answer part is
empty, or repeats another's, are dropped.

A custom rule that cannot run here (its file is not on this computer, it raises, it returns the
wrong thing) never costs a review: that field is read the Auto way instead, and the failure is
logged once per rule while the plugin runs (the settings say so beside the rule). Each field's reading is kept by its value, so a
note is read once however often its cards are shown.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Optional, TypeVar, Union

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.extraction.answer_part import (
    AnswerPicker,
    AutoPicker,
    PythonPicker,
    RegexPicker,
)
from omnia.plugins.reviewing.word_mastery.extraction.item import Item
from omnia.plugins.reviewing.word_mastery.extraction.items import (
    AutoSplitter,
    ItemSplitter,
    PythonSplitter,
    RegexSplitter,
)
from omnia.plugins.reviewing.word_mastery.extraction.rule import (
    PYTHON,
    REGEX,
    ExtractionRule,
)
from omnia.plugins.reviewing.word_mastery.extraction.sound import ClipMatcher
from omnia.plugins.reviewing.word_mastery.extraction.user_code import CodeLoader
from omnia.plugins.reviewing.word_mastery.extraction.user_code.deadline import Deadline
from omnia.plugins.reviewing.word_mastery.quiz import normalize

logger = get_logger("word_mastery")

#: How many fields' readings are kept before they are all forgotten.
_CACHE_SIZE = 4096
#: How long a custom rule may take on one field at review (a card is being drawn).
RULE_TIME_LIMIT_S = 0.5
_SPACES = re.compile(r"\s+")
_T = TypeVar("_T")


class _Failed:
    """What a custom rule that raised gives back (so a legitimate None stays one)."""


_FAILED = _Failed()


class ItemReader:
    """Reads a target's items, keeping each reading (see the module docstring).

    Args:
        loader: Compiles the learner's Python rules (None: a Python rule reads as Auto).
    """

    def __init__(self, loader: Optional[CodeLoader] = None) -> None:
        self._loader = loader
        self._matcher = ClipMatcher()
        self._cache: dict[tuple[object, ...], tuple[Item, ...]] = {}
        self._failed: set[ExtractionRule] = set()

    def items(
        self,
        field: str,
        items_rule: ExtractionRule,
        answer_rule: ExtractionRule,
        sound: str = "",
    ) -> tuple[Item, ...]:
        """The items of the field value ``field``, each with its clip from ``sound``.

        Args:
            field: The target field's stored value.
            items_rule: How it is split.
            answer_rule: How each item's answer part is picked.
            sound: The Sound field's stored value (``""``: no clips).
        """
        if not strip_markup(field or "").strip():
            return ()
        key = (field, sound, items_rule, answer_rule)
        if key not in self._cache:
            if len(self._cache) >= _CACHE_SIZE:
                self._cache.clear()
            self._cache[key] = self._read(field, items_rule, answer_rule, sound)
        return self._cache[key]

    def of_note(
        self,
        fields: Mapping[str, str],
        target_field: str,
        items_rule: ExtractionRule,
        answer_rule: ExtractionRule,
        sound_field: str = "",
    ) -> tuple[Item, ...]:
        """The items a note's ``target_field`` holds (see :meth:`items`)."""
        return self.items(
            fields.get(target_field, "") or "",
            items_rule,
            answer_rule,
            fields.get(sound_field, "") or "" if sound_field else "",
        )

    def _read(
        self,
        field: str,
        items_rule: ExtractionRule,
        answer_rule: ExtractionRule,
        sound: str,
    ) -> tuple[Item, ...]:
        split = self._guarded(
            items_rule, lambda: self.splitter(items_rule).split(field)
        )
        texts = AutoSplitter().split(field) if isinstance(split, _Failed) else split
        found: list[Item] = []
        seen: set[str] = set()
        built = self._guarded(answer_rule, lambda: self.picker(answer_rule))
        picker = AutoPicker() if isinstance(built, _Failed) else built
        for text in texts:
            shown = _SPACES.sub(" ", strip_markup(text, keep_line_breaks=False)).strip()
            answer = self._answer_of(text, answer_rule, picker)
            key = normalize(answer)
            if not key or key in seen:
                continue
            seen.add(key)
            found.append(Item(shown, answer, self._matcher.match(answer, sound)))
        return tuple(found)

    def _answer_of(self, text: str, rule: ExtractionRule, picker: AnswerPicker) -> str:
        """``text``'s answer part by ``picker``; the Auto way when it fails (``""``: none)."""
        picked = self._guarded(rule, lambda: picker.pick(text))
        answer = AutoPicker().pick(text) if isinstance(picked, _Failed) else picked
        return answer or ""

    def splitter(self, rule: ExtractionRule) -> ItemSplitter:
        """The splitter ``rule`` names (the learner's class for a Python rule).

        Raises:
            Exception: A pattern that does not compile, a Python rule that cannot load.
        """
        if rule.mode == REGEX:
            return RegexSplitter(rule.pattern)
        if rule.mode == PYTHON and self._loader is not None:
            learner: ItemSplitter = self._loader.load(rule.code, ItemSplitter)()  # type: ignore[abstract]
            return PythonSplitter(learner)
        return AutoSplitter()

    def picker(self, rule: ExtractionRule) -> AnswerPicker:
        """The picker ``rule`` names (the learner's class for a Python rule).

        Raises:
            Exception: A pattern that does not compile, a Python rule that cannot load.
        """
        if rule.mode == REGEX:
            return RegexPicker(rule.pattern)
        if rule.mode == PYTHON and self._loader is not None:
            chosen: AnswerPicker = self._loader.load(rule.code, AnswerPicker)()  # type: ignore[abstract]
            return PythonPicker(chosen)
        return AutoPicker()

    def _guarded(
        self, rule: ExtractionRule, run: Callable[[], _T]
    ) -> Union[_T, _Failed]:
        """``run()``, or :data:`_FAILED` when it raises (logged once per rule).

        Tried again on the next field: a rule that fails on one note may read the others. A
        custom rule runs within :data:`RULE_TIME_LIMIT_S` (:class:`~.user_code.deadline.Deadline`).
        """
        try:
            if not rule.is_custom:
                return run()
            with Deadline(RULE_TIME_LIMIT_S):
                return run()
        # Broad on purpose: this is the learner's code (or pattern), and whatever it raises
        # must cost the custom reading of one field, never the review.
        except Exception:
            if rule not in self._failed:
                logger.exception(
                    "word_mastery: a custom %s rule failed; reading the Auto way",
                    rule.mode,
                )
            self._failed.add(rule)
            return _FAILED

    def failed(self, rule: ExtractionRule) -> bool:
        """A custom ``rule`` failed while the plugin runs (the settings warn of it)."""
        return rule in self._failed

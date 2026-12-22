"""Checking a field's custom item rule on real notes before it is used (:class:`RuleCheck`).

Pure (no Qt; the notes are handed in). A Regex rule must compile; a Python rule goes through the
full check (:class:`~omnia.core.language.notes.items.custom_rules.CodeValidator`:
compile, one subclass, the exact signature, a timed dry run) and, once it passes, is stored on
this computer (:class:`~omnia.core.language.notes.items.custom_rules.CodeStore`), the page then keeping only the name it is stored
under. Either way the check answers with what the rule made of the first notes, so the learner
sees it work before a save.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from typing import Any

from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.items import (
    PYTHON,
    REGEX,
    ExtractionRule,
    ItemReader,
)
from omnia.core.language.notes.items.answer_part import AnswerPicker
from omnia.core.language.notes.items.custom_rules import (
    ANSWER,
    ITEMS,
    CodeStore,
    CodeValidator,
)
from omnia.core.language.notes.items.splitting import ItemSplitter

logger = logging.getLogger(__name__)

#: How many notes a check runs on, and shows.
NOTES = 20
SHOWN = 5
#: What a Python rule's editor starts with: the class to write, with its exact signature.
SKELETONS = {
    "items": (
        "from omnia.core.language.notes.items.splitting import ItemSplitter\n\n\n"
        "class MyItems(ItemSplitter):\n"
        "    def split(self, field: str) -> list[str]:\n"
        '        return [part.strip() for part in field.split(",")]\n'
    ),
    "answer_part": (
        "from omnia.core.language.notes.items.answer_part import AnswerPicker\n\n\n"
        "class MyAnswer(AnswerPicker):\n"
        "    def pick(self, item: str) -> str | None:\n"
        '        return item.split("(")[0].strip() or None\n'
    ),
}
_KINDS = {"items": (ITEMS, ItemSplitter), "answer_part": (ANSWER, AnswerPicker)}


class RuleCheck:
    """Checks a target's Items or Answer part rule (see the module docstring).

    Args:
        store: Where a Python rule that passes is kept.
        validator: The Python check (injected in tests).
    """

    def __init__(
        self, store: CodeStore, validator: CodeValidator | None = None
    ) -> None:
        self._store = store
        self._validator = validator or CodeValidator()
        self._reader = ItemReader()

    def check(
        self,
        kind: str,
        posted: Mapping[str, Any],
        fields: Sequence[str],
        items_rule: ExtractionRule,
    ) -> dict[str, Any]:
        """Check one rule.

        Args:
            kind: ``items`` or ``answer_part``.
            posted: ``{mode, pattern}`` or ``{mode, source}`` (the Python code).
            fields: The target field's value in the first notes that fill it.
            items_rule: The target's Items rule (an Answer part runs on its items).

        Returns:
            ``{"ok", "problems": [line], "rule": stored rule or None, "results": [line]}``.
        """
        if kind not in _KINDS:
            return self._refused(t("Unknown rule.", "Quy tắc không rõ."))
        mode = posted.get("mode")
        samples = self._samples(kind, list(fields)[:NOTES], items_rule)
        if mode == REGEX:
            return self._regex(kind, str(posted.get("pattern", "")), samples)
        if mode == PYTHON:
            return self._python(kind, str(posted.get("source", "")), samples)
        return {"ok": True, "problems": [], "rule": {"mode": "auto"}, "results": []}

    def _samples(
        self, kind: str, fields: list[str], items_rule: ExtractionRule
    ) -> list[str]:
        if kind == "items":
            return fields
        try:
            return self._items(items_rule, fields)
        # Boundary: the target's own Items rule no longer works (a pattern that does not
        # compile, a Python rule that cannot load or raises): the answer part being checked is
        # tried on the items Auto reads, rather than the check failing on another rule.
        except Exception:
            logger.warning(
                "settings: a target's Items rule failed; its items read as Auto"
            )
            return self._items(ExtractionRule(), fields)

    def _items(self, rule: ExtractionRule, fields: list[str]) -> list[str]:
        """The items ``rule`` reads from ``fields``, the first :data:`NOTES` of them."""
        splitter = self._reader.splitter(rule)
        return [item for field in fields for item in splitter.split(field)][:NOTES]

    def _regex(self, kind: str, pattern: str, samples: list[str]) -> dict[str, Any]:
        try:
            rule = ExtractionRule(REGEX, pattern=pattern)
            reader = self._reader
            made: list[Any]
            if kind == "items":
                made = [reader.splitter(rule).split(s) for s in samples]
            else:
                made = [reader.picker(rule).pick(s) for s in samples]
        except re.error as exc:
            return self._refused(
                t(
                    "Not a valid regular expression: {error}",
                    "Không phải biểu thức chính quy hợp lệ: {error}",
                    error=str(exc),
                )
            )
        return {
            "ok": True,
            "problems": [],
            "rule": rule.stored(),
            "results": _lines(samples, made),
        }

    def _python(self, kind: str, source: str, samples: list[str]) -> dict[str, Any]:
        stored_as, base = _KINDS[kind]
        report = self._validator.check(source, base, samples)
        if not report.ok:
            return {
                "ok": False,
                "problems": [tr(p) for p in report.problems],
                "rule": None,
                "results": [],
            }
        slug = self._store.write(stored_as, source)
        return {
            "ok": True,
            "problems": [],
            "rule": ExtractionRule(PYTHON, code=slug).stored(),
            "results": _lines(samples, list(report.results)),
        }

    @staticmethod
    def _refused(problem: str) -> dict[str, Any]:
        return {"ok": False, "problems": [problem], "rule": None, "results": []}

    def source(self, rule: ExtractionRule) -> tuple[str, bool]:
        """A stored Python rule's code for the editor, and whether this computer has it."""
        if rule.mode != PYTHON:
            return "", True
        code = self._store.read(rule.code)
        return (code or "", code is not None)


def _lines(samples: Sequence[str], made: Sequence[Any]) -> list[str]:
    """``sample → result`` for the first notes, as the check shows them."""
    lines = []
    for sample, value in list(zip(samples, made, strict=False))[:SHOWN]:
        shown = " · ".join(value) if isinstance(value, list) else str(value or "—")
        lines.append(
            f"{_short(sample)} → {shown}"
        )  # i18n: keep (a sample and its result)
    return lines


def _short(text: str) -> str:
    plain = " ".join(re.sub(r"<[^>]*>", " ", text or "").split())
    return plain if len(plain) <= 60 else plain[:59] + "…"

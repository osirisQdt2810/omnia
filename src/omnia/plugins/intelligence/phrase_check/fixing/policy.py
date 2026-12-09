"""What one rule writes into one note: decided before the model is asked, and after it answers.

The order matters for the learner's money. Everything that can be known from the note alone is
decided first (:meth:`FixPolicy.before_check`): a dest field that already holds something under
"Skip", an empty source, a field the note does not have. Only a note that gets past that costs a
model call; the answer then decides what is written (:meth:`FixPolicy.after_check`).

What is written (:meth:`FixPolicy.written`):

* a sentence with no mistakes writes the SOURCE field into dest as it is, formatting and all —
  "the sentence was right" should look like the sentence, not like a plain-text copy of it;
* otherwise the corrected sentence, escaped as field text, or with the words that changed
  marked: the same runs the clippers bold (:meth:`~..wording.correction.Correction.highlighted`),
  each in a ``<span>`` that carries its own inline style. A field belongs to whatever note type
  the learner made, so the mark cannot lean on a stylesheet: one translucent green wash reads on
  a light and a dark card alike, in Anki's editor as in the reviewer, and its class lets a card
  template restyle it.

Pure: no ``aqt``/``anki``; a note is its ``{field: HTML}`` map.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.core.language.notes.text import as_field_html, strip_markup
from omnia.plugins.intelligence.phrase_check.fixing.rules import FixRule
from omnia.plugins.intelligence.phrase_check.wording.correction import Correction

#: The class every mark carries, for a card template that wants its own look.
MARK_CLASS = "omnia-fix"
#: Its look: a wash under the word, so the text keeps the card's own colour in either theme. No
#: weight and no colour of its own: a field is read in templates nobody here has seen, and a
#: wash is the one mark that cannot fight them.
MARK_STYLE = "background-color: rgba(31, 157, 99, 0.25); border-radius: 3px;"

#: Whitespace at the end of a run, kept OUTSIDE the mark: a marked trailing space reads as a
#: stray block after the word.
_TRAILING_SPACE = re.compile(r"\s+$")
#: Media a field can hold with no words around it: still content, which "Skip" protects.
_MEDIA = re.compile(r"<img\b|\[sound:", re.IGNORECASE)


@dataclass(frozen=True)
class FieldFix:
    """What one rule did to one note.

    Attributes:
        status: :data:`CHANGED`, :data:`SKIPPED` or :data:`FAILED`.
        value: The dest field's new HTML (``CHANGED`` only).
        reason: Why it was skipped or failed, as a pair (``""`` for a change).
    """

    CHANGED = "changed"
    SKIPPED = "skipped"
    FAILED = "failed"

    status: str
    value: str = ""
    reason: str = ""


class FixPolicy:
    """Decides what ``rule`` writes into a note.

    Args:
        rule: The rule being run.
    """

    def __init__(self, rule: FixRule) -> None:
        self._rule = rule

    def before_check(self, fields: Mapping[str, str]) -> Optional[FieldFix]:
        """What happens to a note without asking the model, or None when it has to be asked.

        Args:
            fields: The note's ``{field: HTML}``.
        """
        rule = self._rule
        for name in (rule.source_field, rule.dest_field):
            if field_key(fields, name) is None:
                return FieldFix(
                    FieldFix.FAILED,
                    reason=Text(
                        "the note has no field {field}",
                        "note không có field {field}",
                    ).format(field=name),
                )
        if not rule.overwrites and has_content(self.dest(fields)):
            return FieldFix(
                FieldFix.SKIPPED,
                reason=Text(
                    "{field} already has content", "{field} đã có nội dung"
                ).format(field=rule.dest_field),
            )
        if not self.sentence(fields):
            return FieldFix(
                FieldFix.SKIPPED,
                reason=Text("{field} is empty", "{field} đang trống").format(
                    field=rule.source_field
                ),
            )
        return None

    def sentence(self, fields: Mapping[str, str]) -> str:
        """The source field as the plain text the model is asked about."""
        return strip_markup(self.source(fields)).strip()

    def source(self, fields: Mapping[str, str]) -> str:
        """The source field's HTML, as stored (``""`` when the note lacks it)."""
        key = field_key(fields, self._rule.source_field)
        return str(fields[key]) if key is not None else ""

    def dest(self, fields: Mapping[str, str]) -> str:
        """The dest field's HTML, as stored (``""`` when the note lacks it)."""
        key = field_key(fields, self._rule.dest_field)
        return str(fields[key]) if key is not None else ""

    def after_check(
        self, fields: Mapping[str, str], correction: Correction
    ) -> FieldFix:
        """What the answer writes into the note: a change, or a skip when dest already says it."""
        value = self.written(
            correction, self.source(fields), marked=self._rule.marks_changes
        )
        if value == self.dest(fields):
            return FieldFix(
                FieldFix.SKIPPED,
                reason=Text(
                    "{field} already holds the fix", "{field} đã có câu sửa"
                ).format(field=self._rule.dest_field),
            )
        return FieldFix(FieldFix.CHANGED, value=value)

    @staticmethod
    def written(correction: Correction, source_html: str, *, marked: bool) -> str:
        """The dest field's HTML for ``correction`` of a source field holding ``source_html``.

        A sentence with no mistakes is the source as it is; a corrected one is the corrected
        text, plain or with its changes marked (see the module docstring).
        """
        if not correction.changed:
            return source_html
        if marked:
            return marked_html(correction.highlighted())
        return as_field_html(correction.rewritten)


def marked_html(runs: Iterable[tuple[str, bool]]) -> str:
    """Highlight runs as field HTML, each new run in a :data:`MARK_CLASS` mark."""
    parts: list[str] = []
    for text, is_new in runs:
        if not is_new or not text.strip():
            parts.append(as_field_html(text))
            continue
        trailing = _TRAILING_SPACE.search(text)
        word = text[: trailing.start()] if trailing else text
        parts.append(
            f'<span class="{MARK_CLASS}" style="{MARK_STYLE}">'
            f"{as_field_html(word)}</span>"
            + (as_field_html(trailing.group()) if trailing else "")
        )
    return "".join(parts)


def has_content(html: str) -> bool:
    """Whether a field holds anything a learner put there: words, a picture or a sound."""
    return bool(strip_markup(html).strip() or _MEDIA.search(html))


def field_key(fields: Mapping[str, str], name: str) -> Optional[str]:
    """The key of ``fields`` that names field ``name``, or None.

    Exact first, then case-insensitively: Anki refuses two fields of one note type whose names
    differ only in case, so a rule saying "sentence" can only mean the note's "Sentence".
    """
    if name in fields:
        return name
    wanted = name.strip().lower()
    return next((key for key in fields if key.strip().lower() == wanted), None)

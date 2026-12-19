"""Refill a plain example sentence from its clozed twin when the two have drifted apart.

Two fields hold the same sentence — one plain, one with the target word clozed. Editing only
the clozed one (the usual direction: that is the field being reviewed) leaves the plain field
stale. This task copies the clozed field over when the two no longer say the same thing.

Both the comparison and the copy go through :func:`~omnia.core.language.notes.text.strip_markup` (which
unwraps a cloze deletion to its answer):

* "the same thing" is measured on the WORDS, not the markup — Jaccard similarity over the
  stripped text, so ``<b>`` tags, ``{{c1::…}}`` wrappers and whitespace never count as a
  difference;
* the refill writes the STRIPPED sentence, because the target is the plain twin — a field
  holding ``{{c1::…}}`` markup no cloze template renders is not a refill, it is a mess.

Stripped text is then re-encoded as field HTML before it is written (see
:func:`~omnia.core.language.notes.text.as_field_html`): the target is a STORED-HTML field, not a plain-text one.

Pure module: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.core.language.notes.text import as_field_html, strip_markup
from omnia.plugins.editing.note_maintenance.tasks.registry import register_task
from omnia.plugins.editing.note_maintenance.tasks.task import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)

_WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*|\d+", re.UNICODE)


class FillFirstExampleConfig(TaskConfigBase):
    """Which fields hold the two copies of the sentence, and how different is too different."""

    order: int = Field(
        40,
        title="Run order",
        description="Independent of the other bundled tasks; runs after them by convention.",
    )
    source_field: str = Field(
        "Clozed First Example",
        title=Text("Field that is kept current", "Field luôn được cập nhật"),
        description=Help(
            what=Text(
                "The field that is kept up to date (usually the clozed sentence).",
                "Field luôn được cập nhật (thường là câu có cloze).",
            ),
            why=Text(
                "The target field is refilled from it when the two drift apart.",
                "Field đích được điền lại từ nó khi hai câu lệch nhau.",
            ),
        ),
        renders_as=OptionKind.NOTE_FIELD,
    )
    target_field: str = Field(
        "First Example",
        title=Text("Field refilled from it", "Field được điền lại từ nó"),
        description=Help(
            what=Text(
                "The field refilled when the two have drifted apart.",
                "Field được điền lại khi hai câu đã lệch nhau.",
            ),
            why=Text(
                "A plain copy of the sentence stays in step with the clozed one.",
                "Bản chữ thuần của câu luôn khớp với câu có cloze.",
            ),
            details=Text(
                "It receives the source as PLAIN text — markup stripped and cloze "
                "deletions unwrapped to their answer, with the author's line breaks "
                "kept as <br>.",
                "Nó nhận câu nguồn dạng chữ THUẦN — bỏ định dạng, cloze được mở ra "
                "thành đáp án, xuống dòng của tác giả giữ dạng <br>.",
            ),
        ),
        renders_as=OptionKind.NOTE_FIELD,
    )
    threshold: float = Field(
        0.75,
        ge=0.0,
        le=1.0,
        title=Text("Alike enough to leave alone", "Đủ giống để giữ nguyên"),
        description=Help(
            what=Text(
                "How alike the two sentences must be (0–1, on their words) to be left "
                "alone.",
                "Hai câu phải giống nhau tới mức nào (0–1, tính theo từ) thì được để "
                "nguyên.",
            ),
            why=Text(
                "A small edit you made to the target is kept; a different sentence is "
                "replaced.",
                "Chỉnh sửa nhỏ bạn làm ở field đích được giữ; câu khác hẳn thì bị "
                "thay.",
            ),
            example=(
                Text(
                    "1.0 = refill unless they are word-for-word identical.",
                    "1.0 = điền lại trừ khi giống hệt từng từ.",
                ),
                Text(
                    "0.0 = never refill.",
                    "0.0 = không bao giờ điền lại.",
                ),
            ),
        ),
    )


@register_task("fill_first_example")
class FillFirstExampleTask(MaintenanceTask):
    """Copies the source sentence into the target field when the two have drifted apart."""

    name = Text("Fill first example", "Điền câu ví dụ đầu")
    description = Text(
        "Refill the plain example sentence from its clozed twin when they differ.",
        "Điền lại câu ví dụ thường từ bản có cloze của nó khi hai bản khác nhau.",
    )
    config_model = FillFirstExampleConfig

    def process(self, note: NoteView) -> dict[str, str]:
        source = note.field(self.config.source_field)
        if not source.strip():
            return {}
        target = note.field(self.config.target_field)
        if target.strip() == source.strip():
            return {}
        if self._similarity(target, source) >= self.config.threshold:
            return {}
        # The target is the PLAIN twin, so it gets the sentence as text: copying the raw source
        # would put "{{c1::plunged}}" on a field no cloze template ever renders. Markup that
        # carried no words at all (a lone [sound:…]) would empty the field — leave it be.
        plain = strip_markup(source)
        return {self.config.target_field: as_field_html(plain)} if plain else {}

    @staticmethod
    def _similarity(left: str, right: str) -> float:
        """Return the Jaccard similarity of two fields' words, ignoring their markup."""
        left_words = _words(left)
        right_words = _words(right)
        if not (left_words or right_words):
            return 1.0
        if not (left_words and right_words):
            return 0.0
        return len(left_words & right_words) / len(left_words | right_words)


def _words(value: str) -> set[str]:
    """Return the lower-cased words of ``value`` with its markup and cloze wrappers removed."""
    return set(_WORD_RE.findall(strip_markup(value).lower()))

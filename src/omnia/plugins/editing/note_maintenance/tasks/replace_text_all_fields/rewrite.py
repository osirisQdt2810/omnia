"""Find and replace a literal string across every field of a note.

The workhorse for cleaning up a shared deck: a promo line, a stray watermark or a broken
entity that was pasted into thousands of notes. The match is LITERAL (no regex, no word
boundaries) — what the user types is what gets replaced, in every field that contains it.

The task ships DISABLED, and an empty ``find`` is a deliberate no-op on top of that: a user
who switches it on before saying what to replace still has nothing touched.

Pure module: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Text
from omnia.plugins.editing.note_maintenance.tasks.contract import (
    MaintenanceTask,
    NoteView,
    TaskConfigBase,
)
from omnia.plugins.editing.note_maintenance.tasks.registry import register_task


class ReplaceTextAllFieldsConfig(TaskConfigBase):
    """The literal text to look for, and what to put in its place."""

    enable: bool = Field(
        False,
        title="Run this task",
        description=(
            "Ships OFF: this task touches EVERY field, so it stays out of a run until the "
            "user has said what to replace."
        ),
    )
    order: int = Field(
        90,
        title="Run order",
        description=(
            "Runs last: a find-and-replace should see the text the other tasks have already "
            "reshaped."
        ),
    )
    find: str = Field(
        "",
        title=Text("Find", "Tìm"),
        description=Text(
            "The exact text to replace, in EVERY field. Matched literally (not a regular "
            "expression) and case-sensitively. Empty = do nothing.",
            "Đoạn chữ chính xác cần thay, trong MỌI field. Khớp nguyên văn (không phải "
            "biểu thức chính quy) và phân biệt hoa thường. Trống = không làm gì.",
        ),
    )
    replace: str = Field(
        "",
        title=Text("Replace with", "Thay bằng"),
        description=Text(
            "What to put in its place. Empty = delete the matched text.",
            "Thứ đặt vào chỗ đó. Trống = xóa phần chữ khớp.",
        ),
    )


@register_task("replace_text_all_fields")
class ReplaceTextAllFieldsTask(MaintenanceTask):
    """Replaces a literal string wherever it appears in a note's fields."""

    name = Text("Replace text in all fields", "Thay chữ trong mọi field")
    description = Text(
        "Replace a literal string across every field of the note.",
        "Thay một đoạn chữ nguyên văn trong mọi field của note.",
    )
    config_model = ReplaceTextAllFieldsConfig

    def process(self, note: NoteView) -> dict[str, str]:
        needle = self.config.find
        if not needle:
            return {}
        updates: dict[str, str] = {}
        for field in note.fields:
            value = note.field(field)
            if needle not in value:
                continue
            updates[field] = value.replace(needle, self.config.replace)
        return updates

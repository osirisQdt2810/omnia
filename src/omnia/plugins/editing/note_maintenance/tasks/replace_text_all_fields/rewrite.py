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

from omnia.core.language.i18n import Help, Text
from omnia.plugins.editing.note_maintenance.tasks.registry import register_task
from omnia.plugins.editing.note_maintenance.tasks.task import (
    MaintenanceTask,
    NoteView,
    TaskConfigBase,
)


class ReplaceTextAllFieldsConfig(TaskConfigBase):
    """The literal text to look for, and what to put in its place."""

    enable: bool = Field(
        False,
        title="Run this task",
        description=(
            "Ships OFF: this task touches EVERY field, so it stays out of a run until "
            "the "
            "user has said what to replace."
        ),
    )
    order: int = Field(
        90,
        title="Run order",
        description=(
            "Runs last: a find-and-replace should see the text the other tasks have "
            "already "
            "reshaped."
        ),
    )
    find: str = Field(
        "",
        title=Text("Text to find", "Đoạn chữ cần tìm"),
        description=Help(
            what=Text(
                "The exact text to replace, in EVERY field.",
                "Đoạn chữ chính xác cần thay, trong MỌI field.",
            ),
            why=Text(
                "Fix a typo or an old label across the whole note at once.",
                "Sửa một lỗi gõ hay một nhãn cũ trên cả note cùng lúc.",
            ),
            details=Text(
                "Matched literally (not a regular expression) and case-sensitively.",
                "Khớp nguyên văn (không phải biểu thức chính quy) và phân biệt hoa "
                "thường.",
            ),
            watch_out=Text(
                "Empty = do nothing.",
                "Trống = không làm gì.",
            ),
        ),
    )
    replace: str = Field(
        "",
        title=Text("Replace it with", "Thay nó bằng"),
        description=Help(
            what=Text(
                "What to put in its place.",
                "Thứ đặt vào chỗ đó.",
            ),
            why=Text(
                "The found text becomes this in every field.",
                "Đoạn chữ tìm được trở thành nội dung này trong mọi field.",
            ),
            watch_out=Text(
                "Empty = delete the matched text.",
                "Trống = xóa phần chữ khớp.",
            ),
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

"""Copy the bare filename out of an Anki ``[sound:…]`` reference into a plain-text field.

``[sound:plunge.mp3]`` → ``plunge.mp3``. Card templates and external tooling often need the
filename as text (to build a link, or to check the media folder) without the tag that makes
Anki play it.

A media reference holds a FILE NAME, not markup — Anki decodes HTML entities when it resolves
one, so ``[sound:rock &amp; roll.mp3]`` plays ``rock & roll.mp3``. The name is therefore decoded
and re-encoded through :func:`~omnia.core.language.notes.text.as_field_html` on its way into the target field:
copying the raw bytes across would leave a hand-written ``&`` sitting in stored HTML as the start
of an entity.

Pure module: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import html
import re

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.core.language.notes.text import as_field_html
from omnia.plugins.editing.note_maintenance.tasks.registry import register_task
from omnia.plugins.editing.note_maintenance.tasks.task import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)

# A field holding EXACTLY one sound reference (nothing else) — anything richer is left alone.
_SOUND_TAG_RE = re.compile(r"^\s*\[sound:([^\]]+)\]\s*$", re.IGNORECASE)


class ExtractAudioFileNameConfig(TaskConfigBase):
    """Which audio fields to read, and where to put their filenames."""

    order: int = Field(
        30,
        title="Run order",
        description="Independent of the synonym tasks; runs after them by convention.",
    )
    fields: dict[str, str] = Field(
        default_factory=lambda: {
            "Dictionary Definition Audio": "Dictionary Definition AudioNoTag",
            "First Example Audio": "First Example AudioNoTag",
        },
        title=Text("Audio fields to read", "Field âm thanh cần đọc"),
        description=Help(
            what=Text(
                "Pairs of an audio field and a filename field; the filename is "
                "written to the target field.",
                "Từng cặp field âm thanh và field tên file; tên file được ghi vào "
                "field đích.",
            ),
            why=Text(
                "A template can play the file by name without the [sound:…] tag.",
                "Template có thể phát file theo tên mà không cần thẻ [sound:…].",
            ),
            watch_out=Text(
                "An EMPTY target replaces the sound tag in the source field itself.",
                "Để TRỐNG field đích thì thay thẻ âm thanh ngay trong field nguồn.",
            ),
        ),
        renders_as=OptionKind.FIELD_MAP,
    )


@register_task("extract_audio_file_name")
class ExtractAudioFileNameTask(MaintenanceTask):
    """Writes the filename of a field's ``[sound:…]`` reference to a plain-text field."""

    name = Text("Extract audio file name", "Lấy tên file âm thanh")
    description = Text(
        "Copy the file name out of a [sound:…] reference into a text field.",
        "Chép tên file từ một tham chiếu [sound:…] sang một field chữ.",
    )
    config_model = ExtractAudioFileNameConfig

    def process(self, note: NoteView) -> dict[str, str]:
        updates: dict[str, str] = {}
        for source, target in self.config.fields.items():
            match = _SOUND_TAG_RE.match(note.field(source).strip())
            filename = (match.group(1) or "").strip() if match else ""
            if not filename:
                continue
            # html.unescape first: the reference is stored HTML, and the file name Anki plays
            # is its DECODED form — re-encoding that is what the target field has to hold.
            written = as_field_html(html.unescape(filename))
            destination = target or source
            if note.field(destination) != written:
                updates[destination] = written
        return updates

"""Strip the IPA transcription out of a comma-separated word list.

``"modest (ˈmɒdɪst), meek (miːk)"`` → ``"modest, meek"``. A segment that does not look like
``word (…)`` is copied through untouched, so a list that is only partly annotated keeps the
parts this task does not understand.

Pure module: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.editing.note_maintenance.tasks.registry import register_task
from omnia.plugins.editing.note_maintenance.tasks.task import (
    MaintenanceTask,
    NoteView,
    OptionKind,
    TaskConfigBase,
)

# One "word (ipa)" segment of a comma-separated list.
_SEGMENT_RE = re.compile(r"^\s*(?P<word>[^()]+?)\s*\((?P<ipa>[^()]*)\)\s*$")


class StripIpaConfig(TaskConfigBase):
    """Which field to read, and where to put the stripped list."""

    order: int = Field(
        20,
        title="Run order",
        description=(
            "Runs AFTER reformat_synonyms (10), which is what turns a collapsed list "
            "into the "
            "paired one this task understands."
        ),
    )
    fields: dict[str, str] = Field(
        default_factory=lambda: {"Synonyms": "SynonymsNoIPA"},
        title=Text("Fields to strip", "Field cần bỏ IPA"),
        description=Help(
            what=Text(
                "Pairs of a source field and a target field; the stripped list is "
                "written to the target field.",
                "Từng cặp field nguồn và field đích; danh sách đã bỏ IPA được ghi vào "
                "field đích.",
            ),
            why=Text(
                "The same list, without its IPA, in a field of its own.",
                "Cùng danh sách đó, không có IPA, trong một field riêng.",
            ),
            watch_out=Text(
                "An EMPTY target strips the source field in place.",
                "Để TRỐNG field đích thì bỏ ngay trong field nguồn.",
            ),
        ),
        renders_as=OptionKind.FIELD_MAP,
    )


@register_task("strip_ipa")
class StripIpaTask(MaintenanceTask):
    """Removes ``(ipa)`` annotations from each segment of a comma-separated list."""

    name = Text("Strip IPA", "Bỏ IPA")
    description = Text(
        "Remove /ˈaɪ.piː.eɪ/ transcriptions from a comma-separated word list.",
        "Bỏ phiên âm /ˈaɪ.piː.eɪ/ khỏi danh sách từ ngăn cách bằng dấu phẩy.",
    )
    config_model = StripIpaConfig

    def process(self, note: NoteView) -> dict[str, str]:
        updates: dict[str, str] = {}
        for source, target in self.config.fields.items():
            stripped = self._strip(note.field(source).strip())
            if stripped is None:
                continue
            destination = target or source
            if note.field(destination) != stripped:
                updates[destination] = stripped
        return updates

    @staticmethod
    def _strip(raw: str) -> str | None:
        """Return the list with every ``(ipa)`` removed, or None if nothing was annotated."""
        segments = [part.strip() for part in raw.split(",") if part.strip()]
        words: list[str] = []
        stripped_any = False
        for segment in segments:
            match = _SEGMENT_RE.match(segment)
            word = (match.group("word") or "").strip() if match else ""
            if not word:
                words.append(segment)  # not "word (ipa)" — keep it exactly as written
                continue
            words.append(word)
            stripped_any = stripped_any or word != segment
        if not (words and stripped_any):
            return None
        cleaned = ", ".join(words)
        return cleaned if cleaned != raw else None

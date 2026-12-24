"""Keeping an answer in one of the note's fields: its HTML (:mod:`.field_html`, pure) and the write
(:mod:`.writer`), one step of Anki's undo."""

from __future__ import annotations

from omnia.plugins.intelligence.assistant_panel.saving.field_html import FieldHtml
from omnia.plugins.intelligence.assistant_panel.saving.writer import AnswerWriter

__all__ = ["AnswerWriter", "FieldHtml"]

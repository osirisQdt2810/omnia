"""The Pronunciation check's reviewer scripts, built from ``gui/voice_answer/web`` (pure).

:class:`PronunciationView` builds them: the button that opens the check on the answer side, the
panel (redrawn whole from a payload each time something arrives), and the snippets that close or
remove it. Every value reaches a script as JSON and every word comes from Python (the reviewer's
scripts hold no English, as :mod:`.view`'s ``LABELS`` pattern requires); the shared word drawing
is ``gui/web/speech-words.js`` and the re-check's picker ``gui/web/model-source.js``.
"""

from __future__ import annotations

import json
from typing import Any

import omnia.gui.voice_answer as _gui
from omnia.core.i18n import Text, tr
from omnia.gui.assets import model_source, read_asset, speech_words
from omnia.plugins.reviewing.voice_answer.ui.view import _sections

#: The panel's fixed words (a sentence with a model's name in it is built per payload).
LABELS = {
    "open": Text("🗣 Pronunciation check", "🗣 Kiểm tra phát âm"),
    "open_title": Text(
        "Hear what you said, see which words the model was unsure of, and find out whether "
        "a mistake was yours or the model's.",
        "Nghe lại câu bạn nói, xem model chưa chắc ở những từ nào, và tìm hiểu lỗi là do bạn "
        "hay do model.",
    ),
    "title": Text("Pronunciation check", "Kiểm tra phát âm"),
    "close": Text("Close", "Đóng"),
    "diagnostic": Text(
        "Diagnostic only: it never changes the card's grade.",
        "Chỉ để chẩn đoán: không bao giờ đổi điểm của thẻ.",
    ),
    "replay": Text("▶ Replay what I said", "▶ Nghe lại câu tôi nói"),
    "hear_expected": Text("🔊 Hear the expected answer", "🔊 Nghe đáp án"),
    "say": Text("Hear it", "Nghe từ này"),
    "expected_title": Text(
        "The expected answer, over what was heard:",
        "Đáp án, bên trên những gì nghe được:",
    ),
    "no_expected": Text(
        "This card has no expected answer to compare with.",
        "Thẻ này không có đáp án để so sánh.",
    ),
    "all_heard": Text(
        "Every expected word was heard as expected.",
        "Mọi từ của đáp án đều được nghe đúng.",
    ),
    "verdicts_title": Text("What it means:", "Ý nghĩa:"),
    "recheck": Text("Re-check with", "Kiểm tra lại bằng"),
    "recheck_go": Text("Re-check", "Kiểm tra lại"),
    "probe": Text("Is it me or the model?", "Do tôi hay do model?"),
    "probe_help": Text(
        "A synthetic voice reads the expected answer, and the same model transcribes it.",
        "Một giọng đọc tổng hợp đọc đáp án, rồi chính model đó chép lời lại.",
    ),
    "probe_heard": Text(
        "The synthetic voice was heard as:", "Giọng đọc tổng hợp được nghe thành:"
    ),
}

_JS = _sections("pronunciation.js")
_WORDS_CSS, _WORDS_JS = speech_words()
_SOURCE_CSS, _SOURCE_JS = model_source()
#: The shared word drawing and model picker, then the panel's own look.
CSS = _WORDS_CSS + _SOURCE_CSS + read_asset(_gui.__file__, "web", "pronunciation.css")


class PronunciationView:
    """Builds the snippets the plugin evaluates in the reviewer for the Pronunciation check."""

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language."""
        return {key: tr(text) for key, text in LABELS.items()}

    @classmethod
    def button_js(cls) -> str:
        """Draw (once) the button that opens the check, and take a stale panel away."""
        return _JS["BUTTON"].replace("__LABELS__", json.dumps(cls.labels()))

    @classmethod
    def render_js(cls, payload: dict[str, Any]) -> str:
        """Draw the panel from ``payload`` (its ``labels`` merged over the fixed ones)."""
        labels = {**cls.labels(), **payload.get("labels", {})}
        return (
            _JS["RENDER"]
            .replace("/*__WORDS__*/", _WORDS_JS + "\n" + _SOURCE_JS)
            .replace("__PAYLOAD__", json.dumps({**payload, "labels": labels}))
        )

    @staticmethod
    def close_js() -> str:
        """Take the panel away, leaving the button."""
        return _JS["CLOSE"]

    @staticmethod
    def remove_js() -> str:
        """Take the button and the panel off the page."""
        return _JS["REMOVE"]

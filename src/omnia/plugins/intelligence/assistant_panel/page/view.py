"""The panel's script, stylesheet and words (:class:`PanelView`, pure).

The script (``gui/intelligence/assistant_panel/web/panel.js``) holds no words: every one is sent
as the panel opens, in the interface language. Its surface is
the kit's side drawer, in Omnia's design tokens for Anki's light and night modes.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Optional

import omnia.gui.intelligence.assistant_panel as _gui
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.kit.assets import read_asset, scoped_tokens, side_drawer

LABELS = {
    "title": Text("Ask about this card", "Hỏi về thẻ này"),
    "resize": Text(
        "Drag, or press ← →, to resize the panel",
        "Kéo, hoặc nhấn ← →, để đổi độ rộng của bảng",
    ),
    "settings": Text("Edit the quick asks", "Sửa các câu hỏi nhanh"),
    "close": Text("Close (Esc)", "Đóng (Esc)"),
    "add": Text("+ Add a quick ask", "+ Thêm câu hỏi nhanh"),
    "empty": Text(
        "Pick a quick ask, or type a question. The note's text fields and what you selected "
        "are sent with it to your model; pictures and sounds are not.",
        "Chọn một câu hỏi nhanh, hoặc nhập câu hỏi. Các field dạng chữ của note và phần bạn "
        "bôi chọn được gửi kèm tới model của bạn; hình ảnh và âm thanh thì không.",
    ),
    "selected": Text("Selected:", "Đang chọn:"),
    "unselect": Text("Leave it out", "Bỏ ra"),
    "select_first": Text(
        "Select a word on the card first.", "Hãy bôi chọn một từ trên thẻ trước."
    ),
    "placeholder": Text("Ask about this card…", "Hỏi về thẻ này…"),
    "hint": Text("Enter sends", "Enter để gửi"),
    "mic": Text("Ask by voice", "Hỏi bằng giọng nói"),
    "send": Text("Send", "Gửi"),
    "stop": Text("Stop", "Dừng"),
    "wait": Text(
        "Wait for the answer, or press Stop.", "Hãy chờ câu trả lời, hoặc bấm Dừng."
    ),
    "thinking": Text("Thinking…", "Đang suy nghĩ…"),
    "writing": Text("Writing…", "Đang viết…"),
    "failed": Text(
        "The question could not be asked — see the Omnia log.",
        "Không gửi được câu hỏi — xem log của Omnia.",
    ),
    "kept": Text("Answered earlier.", "Đã trả lời trước đây."),
    "again": Text("Ask again", "Hỏi lại"),
    "save": Text("Save to a field", "Lưu vào field"),
    "field": Text("Field", "Field"),
    "append": Text("Add", "Thêm"),
    "append_help": Text(
        "Add it after what the field holds", "Thêm vào sau nội dung đang có của field"
    ),
    "replace": Text("Replace", "Thay thế"),
    "replace_help": Text(
        "Put it in place of what the field holds (Undo takes it back)",
        "Thay cho nội dung đang có của field (Undo để lấy lại)",
    ),
    "ai_settings": Text("Open AI settings", "Mở Cài đặt AI"),
}

_DRAWER_CSS, _DRAWER_JS = side_drawer()
_NIGHT = tuple(
    f"{night} #omnia-ask-drawer"
    for night in (".nightMode", ".night_mode", ".night-mode")
)
CSS = (
    scoped_tokens("#omnia-ask-drawer", _NIGHT)
    + _DRAWER_CSS
    + read_asset(_gui.__file__, "web", "panel.css")
)
_JS = read_asset(_gui.__file__, "web", "panel.js").replace("/*__DRAWER__*/", _DRAWER_JS)
#: The panel's narrowest and widest, in pixels (a screen narrower clamps it further).
MIN_WIDTH, MAX_WIDTH = 300, 900


class PanelView:
    """Draws the panel in the card webview.

    Args:
        evaluate: Runs a script in the card webview.
        width: How wide to open it, read each time.
        focus: Gives the card webview the keyboard (the 💬 is in another one).
    """

    def __init__(
        self,
        evaluate: Callable[[str], None],
        width: Callable[[], int],
        focus: Callable[[], None] = lambda: None,
    ) -> None:
        self._eval = evaluate
        self._width = width
        self._focus = focus

    @staticmethod
    def clamp(width: Any) -> int:
        """``width`` inside :data:`MIN_WIDTH` … :data:`MAX_WIDTH` (the narrowest when it is
        no number)."""
        number = isinstance(width, (int, float)) and not isinstance(width, bool)
        return max(MIN_WIDTH, min(MAX_WIDTH, int(width) if number else MIN_WIDTH))

    def open(self, payload: dict[str, Any]) -> None:
        """Draw the panel, open: ``{asks, fields, thread, run}``; a talk's ``{talk, labels}``
        too, its words in place of the panel's."""
        words = {
            **{key: tr(text) for key, text in LABELS.items()},
            **payload.get("labels", {}),
        }
        drawer = {
            "width": self.clamp(self._width()),
            "min": MIN_WIDTH,
            "max": MAX_WIDTH,
            "labels": {"title": words["title"], "resize": words["resize"]},
        }
        self._focus()
        whole = {**payload, "labels": words, "drawer": drawer}
        self._eval(f"{_JS}\nwindow.omniaAssistantPanel.open({json.dumps(whole)});")

    def call(self, method: str, payload: Optional[dict[str, Any]] = None) -> None:
        """Push to the panel, if it is on the page."""
        self._eval(
            "window.omniaAssistantPanel && "
            f"window.omniaAssistantPanel.{method}({json.dumps(payload or {})});"
        )

    def remove(self) -> None:
        """Take it off the page (nothing when it is not there)."""
        self.call("remove")

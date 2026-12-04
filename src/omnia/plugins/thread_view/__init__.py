"""Conversation View: the whole interview thread a card belongs to, one click away.

Some decks are made of interview *threads*: one interviewer's questions asked in order, with a
long answer split over several notes. Reviewing one of them, the learner wants the conversation
so far. Notes form a thread by their tags (:mod:`.logic`); a card whose note is in a thread
gets a small 💬 button in a corner of the card area, and a click opens a panel listing the
thread's turns, the current one highlighted, with what the card should not give away yet
behind "Show the rest".

Drawn through the web injector: the CSS and the script library as static assets, the button as
per-card JS (only a tag check of the note on screen). The conversation itself is read on click,
through the pycmd router (``omnia:thread_view:load:<note id>:<side>``): one search by the
thread tag, then only those notes — never while the card is being drawn.

On by default: the button appears only on thread notes, so it costs nothing elsewhere.
"""

from __future__ import annotations

import json
from typing import Any, Optional, cast

import omnia.gui.thread_view as _tv_gui
from omnia.core import anki_compat
from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.web_injector import WebAsset
from omnia.gui.assets import read_asset
from omnia.plugins.thread_view.config import ThreadViewSettings
from omnia.plugins.thread_view.logic import (
    ANSWER,
    LABELS,
    NOT_IN_THREAD,
    NOTE_GONE,
    QUESTION,
    Conversation,
    LoadRequest,
    ThreadSpec,
    button_payload,
)

CSS = read_asset(_tv_gui.__file__, "web", "thread.css")
#: Defines ``window.omniaThreadView`` once per page; injected on both sides before the per-card JS.
LIB_JS = read_asset(_tv_gui.__file__, "web", "thread.js")
#: The card on screen is not in a thread: no button.
CLEAR_JS = "window.omniaThreadView && window.omniaThreadView.clear();"
#: The feature was switched off: the button, its stylesheet, its listeners and the library go.
REMOVE_JS = "window.omniaThreadView && window.omniaThreadView.remove();"


def render_js(payload: dict[str, Any]) -> str:
    """The statement that draws the button for one card (the library is injected before it)."""
    return (
        "window.omniaThreadView && window.omniaThreadView.render("
        f"{json.dumps(payload)});"
    )


@register("thread_view")
class ThreadViewPlugin(FeaturePlugin):
    """Shows the interview thread of the card on screen, turn by turn."""

    name = "Conversation View"
    description = Text(
        "Open the whole interview thread a card belongs to, turn by turn, from a "
        "button on the card.",
        "Mở toàn bộ cuộc hội thoại phỏng vấn mà thẻ thuộc về, từng lượt một, từ một "
        "nút trên thẻ.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- A small 💬 button in a corner of the card area, on cards whose note is "
        "part of an interview thread (tagged thread::…).\n"
        "\n"
        "**What it does on your cards**\n"
        "- A click opens the conversation: each turn's question, then your answer, "
        "parts in order.\n"
        "- The turn of this card is highlighted; what it should not give away yet "
        "waits behind Show the rest.\n"
        "- Close it with ✕, Esc or a click outside.\n"
        "\n"
        "**Example**\n"
        "- On turn 2 of a three-turn interview: turn 1 is shown in full, turn 2's "
        "question is highlighted, and its answer and turn 3 wait until you show them.\n"
        "\n"
        "**Tips**\n"
        "- Press Configure… on this card to change the tag prefixes or the fields it "
        "reads.\n",
        "**Đây là gì**\n"
        "- Một nút 💬 nhỏ ở góc vùng thẻ, trên các thẻ có note thuộc một cuộc hội thoại "
        "phỏng vấn (gắn tag thread::…).\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Bấm vào để mở cuộc hội thoại: câu hỏi của từng lượt, rồi câu trả lời của "
        "bạn, các phần theo thứ tự.\n"
        "- Lượt của thẻ này được tô sáng; những gì thẻ chưa nên để lộ nằm sau nút Xem "
        "phần còn lại.\n"
        "- Đóng bằng ✕, Esc hoặc bấm ra ngoài.\n"
        "\n"
        "**Ví dụ**\n"
        "- Ở lượt 2 của một buổi phỏng vấn ba lượt: lượt 1 hiện đầy đủ, câu hỏi lượt 2 "
        "được tô sáng, còn câu trả lời của nó và lượt 3 chờ đến khi bạn mở.\n"
        "\n"
        "**Mẹo**\n"
        "- Bấm Thiết lập… trên thẻ này để đổi tiền tố tag hoặc các field được đọc.\n",
    )
    usage = Text(
        "Review a card tagged thread::… and click the 💬 button in its corner.",
        "Ôn một thẻ có tag thread::… rồi bấm nút 💬 ở góc thẻ.",
    )
    guide = "thread-view"
    order = 50
    enabled_by_default = True
    config_model = ThreadViewSettings

    def __init__(self) -> None:
        self._settings = ThreadViewSettings()
        self._spec = ThreadSpec()

    def on_enable(self, ctx: PluginContext) -> None:
        self._settings = cast(ThreadViewSettings, ctx.settings)
        self._spec = ThreadSpec.from_settings(self._settings)
        ctx.web.add_asset(
            self.id, WebAsset(css=CSS, question_js=LIB_JS, answer_js=LIB_JS)
        )
        ctx.web.add_dynamic(
            self.id,
            on_question=lambda card: self._button(card, QUESTION),
            on_answer=lambda card: self._button(card, ANSWER),
        )
        ctx.web.add_handler(self.id, "load", self._on_load)

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
        anki_compat.reviewer_eval(REMOVE_JS)

    # --- drawing ----------------------------------------------------------------------
    def _button(self, card: Any, side: str) -> Optional[str]:
        """The JS drawing ``card``'s button on ``side``, or clearing it off a non-thread card.

        Only the note's tags are read here: the conversation waits for a click.
        """
        if card is None:
            return None
        note = card.note()
        if self._spec.thread_of(note.tags) is None:
            return CLEAR_JS
        return render_js(button_payload(note.id, side, self._settings.position))

    # --- pycmd handler (data, context) -> result ---------------------------------------
    def _on_load(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """The conversation of the note in ``data``, as the panel draws it."""
        request = LoadRequest.parse(data)
        if request is None:
            return self._failed(tr(LABELS["error"]))
        # Broad at this boundary: a click must get an answer the panel can show, never a
        # panel stuck on "Loading…"; the cause is logged.
        try:
            return self._load(request)
        except Exception:
            get_logger().exception("thread_view: could not load the conversation")
            return self._failed(tr(LABELS["error"]))

    def _load(self, request: LoadRequest) -> dict[str, Any]:
        note = anki_compat.get_note_or_none(request.note_id)
        if note is None:
            return self._failed(tr(NOTE_GONE))
        current = self._spec.read(note.id, note.tags, dict(note.items()))
        thread = current.thread
        if thread is None:
            return self._failed(tr(NOT_IN_THREAD))
        notes = []
        for nid in anki_compat.find_note_ids(self._spec.search(thread)):
            other = note if nid == note.id else anki_compat.get_note_or_none(nid)
            if other is not None:
                notes.append(self._spec.read(nid, other.tags, dict(other.items())))
        return Conversation.of(thread, notes).payload(
            current, request.side, show_later=self._settings.show_later_turns
        )

    @staticmethod
    def _failed(message: str) -> dict[str, Any]:
        return {"ok": False, "error": message}

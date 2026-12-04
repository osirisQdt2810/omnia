"""Conversation View: the whole interview thread a card belongs to, one click away.

Some decks are made of interview *threads*: one interviewer's questions asked in order, with a
long answer split over several notes. Reviewing one of them, the learner wants the conversation
so far. A card whose note is in a thread gets a small 💬 button: in the slot its card template
keeps for it (``<span class="omnia-slot" data-omnia="thread_view">``), else in a corner of the
card area,
and a click opens a panel listing the thread's turns, the current one highlighted, with what the
card should not give away yet behind "Show the rest".

Layered: :mod:`.domain` (pure: tags, turns, spoilers, wording), :mod:`.integration` (the reviewer
glue on the web injector), :mod:`.config` (the settings model), ``gui/thread_view/web`` (the
script and stylesheet). This module is the plugin and nothing else.

On by default: the button appears only on thread notes, so it costs nothing elsewhere.
"""

from __future__ import annotations

from typing import cast

from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.thread_view.config import ThreadViewSettings
from omnia.plugins.thread_view.integration import ThreadReviewer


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
        "- A small 💬 button on cards whose note is part of an interview thread "
        "(tagged thread::…): in the place the card template keeps for it, else in "
        "the top right corner.\n"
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
        "- Một nút 💬 nhỏ trên các thẻ có note thuộc một cuộc hội thoại phỏng vấn (gắn "
        "tag thread::…): ở chỗ mà card template dành cho nó, nếu không thì ở góc trên "
        "bên phải.\n"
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
        "Review a card tagged thread::… and click its 💬 button.",
        "Ôn một thẻ có tag thread::… rồi bấm nút 💬 của thẻ.",
    )
    guide = "thread-view"
    order = 50
    enabled_by_default = True
    config_model = ThreadViewSettings

    def on_enable(self, ctx: PluginContext) -> None:
        # The web injector holds the reviewer's handlers; nothing here needs it again.
        ThreadReviewer(cast(ThreadViewSettings, ctx.settings)).attach(ctx.web, self.id)

    def on_disable(self, ctx: PluginContext) -> None:
        ThreadReviewer.detach(ctx.web, self.id)

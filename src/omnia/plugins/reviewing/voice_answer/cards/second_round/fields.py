"""The settings of round 2, declared once (pure).

Round 2 is one more "Say a word to move on", with other fields, once an item of round 1 was said
(or its tries ran out). It has what differs between the rounds: its fields, "Hide" with its
seconds and what hides with them, its tries and whether "done" moves on too. How the back listens,
speaks and is answered (Mode, loudness, Voice | Keyboard, Speak aloud) is one setting for both.

A row that means the same in both rounds is the round 1 row (:mod:`...listening.answer_side.fields`)
with its own key, sub-tab and switch. Every row may differ per note type and per card.

New keys (ADR-010): an older build ignores them and moves on after round 1.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import copy
from typing import Any

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.item_marks.hide_with import HIDE_WITH
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    fields as round_one,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    ON_THE_ANSWER,
    ROUND_2,
)

#: When round 2 follows: after round 1 however it ended, or only when an item of it was said.
ALWAYS = "always"
WHEN_RIGHT = "right"
AFTER = (ALWAYS, WHEN_RIGHT)
_ON = "done2_enabled"


def _again(field: Any, **changes: Any) -> Any:
    """Round 1's ``field`` on round 2's sub-tab, with ``changes`` to what it declares."""
    own = copy.copy(field)
    own.extra = {**field.extra, "subtab": ROUND_2, **changes}
    return own


ENABLED = Field(
    False,
    per_note_type=True,
    title=Text("Round 2: say one more item", "Lượt 2: nói thêm một mục"),
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=ROUND_2,
    requires="done_enabled",
    description=Help(
        what=Text(
            "After an item of Move on by voice, the card stays and the back asks for one more, "
            "from the fields listed here. Then the card moves on.",
            "Sau khi bạn nói một mục ở Qua thẻ bằng giọng nói, thẻ ở lại và mặt sau hỏi thêm "
            "một mục nữa, từ các field liệt kê ở đây. Sau đó mới qua thẻ.",
        ),
        why=Text(
            "Practise two things on one card, one after the other.",
            "Luyện hai thứ trên cùng một thẻ, lần lượt từng thứ.",
        ),
        example=Text(
            "Round 1 lists Synonyms and round 2 Antonyms: you say “courageous”, then “cowardly”, "
            "then the next card.",
            "Lượt 1 liệt kê Synonyms, lượt 2 liệt kê Antonyms: bạn nói “courageous”, rồi "
            "“cowardly”, rồi sang thẻ tiếp theo.",
        ),
        details=(
            Text(
                "It listens and speaks as Move on by voice is set to: Manual or Auto, the "
                "loudness, voice or keyboard, Speak aloud with the items.",
                "Nó nghe và nói theo cài đặt ở Qua thẻ bằng giọng nói: Thủ công hay Tự động, độ "
                "to, giọng nói hay bàn phím, Đọc thành tiếng cùng các mục.",
            ),
            Text(
                "A note with nothing in the fields of one round skips that round.",
                "Note không có gì trong các field của một lượt thì bỏ qua lượt đó.",
            ),
            Text(
                "An item you said in round 1 does not count again in round 2, unless it is the "
                "only one there.",
                "Mục bạn đã nói ở lượt 1 không được tính lại ở lượt 2, trừ khi ở đó chỉ có mỗi "
                "mục đó.",
            ),
        ),
        watch_out=Text(
            "“done” in either round moves the card on at once, and so does a key.",
            "“done” ở lượt nào cũng qua thẻ ngay, nhấn phím cũng vậy.",
        ),
    ),
)
WHEN = Field(
    ALWAYS,
    per_note_type=True,
    title=Text("Go on to round 2", "Sang lượt 2"),
    choices=AFTER,
    choice_labels={
        ALWAYS: Text("Always", "Luôn luôn"),
        WHEN_RIGHT: Text("After a right item", "Khi nói đúng một mục"),
    },
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=ROUND_2,
    requires=_ON,
    description=Help(
        what=Text(
            "What happens when round 1 runs out of tries: the back gives its answer, then round "
            "2 follows (Always), or the card moves on (After a right item).",
            "Khi lượt 1 hết số lần thử: mặt sau đưa ra đáp án, rồi sang lượt 2 (Luôn luôn), hoặc "
            "qua thẻ (Khi nói đúng một mục).",
        ),
        why=Text(
            "Skip round 2 on a card whose first item you could not recall.",
            "Bỏ qua lượt 2 ở thẻ mà bạn không nhớ nổi mục đầu tiên.",
        ),
    ),
)
ITEMS = _again(
    round_one.ITEMS,
    companion="done2_hide_items",
    requires=_ON,
)
ITEMS.title = Text("Fields of round 2", "Field của lượt 2")
ITEMS.description = Help(
    what=Text(
        "Fields of this note type that list items: in round 2, saying any item of any of them "
        "moves on.",
        "Các field của note type này liệt kê các mục: ở lượt 2, nói bất kỳ mục nào của chúng sẽ "
        "qua thẻ.",
    ),
    why=Text(
        "Ask for something else than round 1 did.",
        "Hỏi thứ khác với lượt 1.",
    ),
    example=Text(
        "Antonyms, when round 1 lists Synonyms.", "Antonyms, khi lượt 1 là Synonyms."
    ),
    details=Text(
        "Each field is split into items, and each item checked, as in Fields whose items move on.",
        "Mỗi field được tách thành các mục, và mỗi mục được chấm, như ở Field có mục để qua thẻ.",
    ),
    watch_out=Text(
        "With no items in them, the card moves on after round 1.",
        "Nếu chúng không có mục nào, thẻ qua ngay sau lượt 1.",
    ),
)
HIDE_ITEMS = _again(
    round_one.HIDE_ITEMS,
    inline_with="done2_hide_seconds",
    requires="done2_items",
)
HIDE_ITEMS.description = Help(
    what=Text(
        "The fields of round 2 fold into “Show <field>” buttons as soon as round 1 asks for an "
        "item, and open by themselves the seconds set beside it after round 2 asks for one.",
        "Các field của lượt 2 thu lại thành nút “Hiện <field>” ngay khi lượt 1 hỏi một mục, và tự "
        "mở ra sau số giây đặt bên cạnh, tính từ lúc lượt 2 hỏi.",
    ),
    why=Text(
        "Round 1 must not show the answers of round 2.",
        "Để lượt 1 không làm lộ đáp án của lượt 2.",
    ),
    details=Text(
        "A field listed in both rounds stays hidden until round 2 shows it.",
        "Field có ở cả hai lượt thì vẫn ẩn cho tới khi lượt 2 hiện nó.",
    ),
)
HIDE_SECONDS = _again(round_one.HIDE_SECONDS, requires="done2_hide_items")
HIDE_WITH_ITEMS = _again(
    HIDE_WITH, blocks_of="done2_items", requires="done2_hide_items"
)
TRIES = _again(round_one.TRIES, requires=_ON)
WORD_TOO = _again(round_one.WORD_TOO, requires=_ON)

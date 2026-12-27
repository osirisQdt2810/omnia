"""Scene Player's settings: how a scene opens and plays, and what a click on a word does.

``[scene_player] note_types`` holds one entry per note type. The card reads what concerns it as
``window.omniaMovie.player`` (:meth:`ScenePlayerNoteType.on_page`); its own ``CFG`` holds the same
defaults for a phone.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Help, Text
from omnia.plugins.samples.sample.movie_listening.player.looking import (
    BOTH,
    ENGLISH,
    VIETNAMESE,
)

#: A scene opens where the learner is with it: a new one is listened to first.
AUTO = "auto"
#: The card's modes a scene may always open on, by the name the page knows them by.
_MODES = {
    AUTO: Text("Follow my progress", "Theo tiến độ"),
    "listen": Text("Listen first", "Listen first"),  # i18n: keep (as on the card)
    "subs": Text("Subtitles", "Subtitles"),  # i18n: keep
    "shadow": Text("Shadowing", "Shadowing"),  # i18n: keep
    "dict": Text("Dictation", "Dictation"),  # i18n: keep
    "fill": Text("Fill in", "Fill in"),  # i18n: keep
}
_SPEEDS = ("0.5", "0.75", "0.9", "1", "1.25")
#: Repeat until the button is pressed again.
UNTIL_STOPPED = "-1"
BY_LENGTH, ONE = "length", "one"

PLAYING = Group(Text("The film", "Phim"), requires="enabled")
WORDS = Group(Text("Words", "Từ"), requires="enabled")


class ScenePlayerNoteType(PersistedModel):
    """One entry of ``[scene_player] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Play scenes my way", "Phát cảnh theo ý tôi"),
        description=Help(
            what=Text(
                "The card opens and plays a scene as set below.",
                "Thẻ mở và phát một cảnh theo các cài đặt bên dưới.",
            ),
            why=Text(
                "What you change at every scene is better set once.",
                "Điều bạn phải đổi ở mỗi cảnh thì nên đặt một lần.",
            ),
            watch_out=Text(
                "Off, and on a phone, the card uses its own defaults.",
                "Khi tắt, và trên điện thoại, thẻ dùng mặc định của nó.",
            ),
        ),
    )
    # Plain strings (ADR-010): a value this build does not know reads as the default.
    opens_on: str = Field(
        AUTO,
        section=PLAYING,
        choices=tuple(_MODES),
        choice_labels=_MODES,
        title=Text("A scene opens on", "Cảnh mở ra ở"),
        description=Help(
            what=Text(
                "The mode a scene starts in; you can change it on the card.",
                "Chế độ khi cảnh bắt đầu; bạn đổi được ngay trên thẻ.",
            ),
            why=Text(
                "Following your progress, a new scene is listened to first, and one you have "
                "met opens on the mode you used last.",
                "Theo tiến độ thì cảnh mới được nghe trước, còn cảnh đã gặp mở ra ở chế độ "
                "bạn dùng lần cuối.",
            ),
            example=Text(
                "Dictation, in the weeks you train your ear.",
                "Dictation, trong những tuần bạn luyện tai.",
            ),
        ),
    )
    speed: str = Field(
        "1",
        section=PLAYING,
        choices=_SPEEDS,
        choice_labels={s: Text(f"{s}×", f"{s}×") for s in _SPEEDS},  # i18n: keep
        title=Text("Speed a scene opens with", "Tốc độ khi mở cảnh"),
        description=Help(
            what=Text(
                "How fast the film plays, in every mode. The voices keep their pitch.",
                "Phim phát nhanh hay chậm, ở mọi chế độ. Giọng nói vẫn giữ cao độ.",
            ),
            why=Text(
                "A fast film is easier to follow a little slower.",
                "Phim nói nhanh sẽ dễ theo hơn khi chậm lại một chút.",
            ),
            watch_out=Text(
                "A change on the card lasts for that card. Audio Speed has nothing to do with "
                "it.",
                "Đổi trên thẻ thì chỉ áp dụng cho thẻ đó. Audio Speed không liên quan.",
            ),
        ),
    )
    repeat: str = Field(
        "3",
        section=PLAYING,
        choices=("2", "3", "5", UNTIL_STOPPED),
        choice_labels={
            **{n: Text(f"{n}×", f"{n}×") for n in ("2", "3", "5")},  # i18n: keep
            UNTIL_STOPPED: Text("Until I stop", "Đến khi tôi dừng"),
        },
        title=Text("Repeat plays a line", "Nút lặp phát một câu"),
        description=Help(
            what=Text(
                "How many times the Repeat button plays the line.",
                "Nút lặp phát câu thoại bao nhiêu lần.",
            ),
            why=Text(
                "More for a hard line you want to say along with.",
                "Nhiều hơn khi gặp câu khó mà bạn muốn nói theo.",
            ),
            watch_out=Text(
                "Press the button again to stop earlier.",
                "Bấm nút lần nữa để dừng sớm hơn.",
            ),
        ),
    )
    gaps: str = Field(
        BY_LENGTH,
        section=WORDS,
        choices=(BY_LENGTH, ONE),
        choice_labels={
            BY_LENGTH: Text("By length", "Theo độ dài"),
            ONE: Text("One", "Một từ"),
        },
        title=Text("Missing words in a line", "Số từ bỏ trống mỗi câu"),
        description=Help(
            what=Text(
                "How many words Fill in leaves out of a line.",
                "Fill in bỏ trống bao nhiêu từ trong một câu.",
            ),
            why=Text(
                "One is easier; by length, a long line asks as much as a short one.",
                "Một từ thì dễ hơn; theo độ dài thì câu dài cũng thử thách như câu ngắn.",
            ),
            example=Text(
                "By length: one up to five words, two up to nine, three beyond.",
                "Theo độ dài: đến năm từ thì một, đến chín từ thì hai, dài hơn thì ba.",
            ),
        ),
    )
    tap: bool = Field(
        True,
        section=WORDS,
        title=Text("Click a word for its meaning", "Bấm một từ để xem nghĩa"),
        description=Help(
            what=Text(
                "In Subtitles, a click on a word shows what it means in that line; drag over "
                "several for a phrase.",
                "Trong Subtitles, bấm vào một từ để xem nghĩa của nó trong câu đó; kéo qua vài "
                "từ để xem cả cụm.",
            ),
            why=Text(
                "You stay in the scene instead of opening a dictionary.",
                "Bạn vẫn ở trong cảnh, không phải mở từ điển.",
            ),
            watch_out=Text(
                "Off, a click anywhere on a line plays it.",
                "Khi tắt, bấm chỗ nào trên câu cũng là phát câu đó.",
            ),
        ),
    )
    my_cards_first: bool = Field(
        True,
        section=WORDS,
        requires="tap",
        title=Text("Look in my cards first", "Tìm trong thẻ của tôi trước"),
        description=Help(
            what=Text(
                "A word one of your cards is about shows what that card says.",
                "Từ mà một thẻ của bạn đang dạy thì hiện nghĩa ghi trên thẻ đó.",
            ),
            why=Text(
                "It is at once, costs nothing, and is the meaning you are learning.",
                "Có ngay, không tốn gì, và đúng nghĩa bạn đang học.",
            ),
        ),
    )
    meaning: str = Field(
        VIETNAMESE,
        section=WORDS,
        requires="tap",
        choices=(VIETNAMESE, ENGLISH, BOTH),
        choice_labels={
            VIETNAMESE: Text("Vietnamese", "Tiếng Việt"),
            ENGLISH: Text("English", "Tiếng Anh"),
            BOTH: Text("Both", "Cả hai"),
        },
        title=Text("Language of the meaning", "Ngôn ngữ của nghĩa"),
        description=Help(
            what=Text(
                "The language a meaning is given in.",
                "Ngôn ngữ dùng để giải nghĩa.",
            ),
            why=Text(
                "English keeps you thinking in English; Vietnamese is quicker.",
                "Tiếng Anh giúp bạn nghĩ bằng tiếng Anh; tiếng Việt thì nhanh hơn.",
            ),
        ),
    )
    model: str = Field(
        "",
        section=WORDS,
        requires="tap",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        title=Text("Model for the rest", "Model cho phần còn lại"),
        description=Help(
            what=Text(
                "The text model asked about phrases, and words that are on none of your cards.",
                "Model văn bản được hỏi về cụm từ, và về từ chưa có trên thẻ nào của bạn.",
            ),
            why=Text(
                "A fast one answers while you still remember the line.",
                "Model nhanh sẽ trả lời khi bạn còn nhớ câu thoại.",
            ),
            watch_out=Text(
                "It is sent the line and the ones beside it.",
                "Model nhận câu thoại đó và các câu ngay bên cạnh.",
            ),
        ),
    )
    #: The other two halves of :attr:`model`'s choice, saved with it.
    provider: str = Field("")
    mode: str = Field("")

    def on_page(self) -> dict[str, Any]:
        """What the card's page is told (a template contract); a value this build does not know
        is left out, and the card keeps its own."""
        told: dict[str, Any] = {"tap": self.tap}
        if self.opens_on in _MODES:
            told["opens_on"] = self.opens_on
        if self.speed in _SPEEDS:
            told["speed"] = float(self.speed)
        if self.repeat.lstrip("-").isdigit():
            told["repeat"] = int(self.repeat)
        if self.gaps in (BY_LENGTH, ONE):
            told["gaps"] = self.gaps
        return told


class ScenePlayerSettings(PersistedModel):
    """Scene Player's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=ScenePlayerNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: how its scenes open and play.",
                "Theo từng note type: các cảnh của nó mở ra và phát thế nào.",
            ),
            why=Text(
                "Each note type keeps its own.",
                "Mỗi note type giữ cài đặt riêng của nó.",
            ),
        ),
    )

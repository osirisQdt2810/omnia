"""Tape & Notebook's settings: what is written, how it is checked, how a tape plays and looks.

``[tape_notebook] note_types`` holds one entry per note type. The card reads it as
``window.omniaDictation`` (:meth:`TapeNotebookNoteType.on_page`); its own ``CFG`` holds the same
defaults for a phone.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Help, Text

PHRASES, EVERY = "phrases", "every"
BY_WORD, BY_LINE = "word", "line"
ANY = "99"
_TRIES = ("1", "2", ANY)
LENGTH, FIRST, SAME = "length", "first", "same"
NEVER = "-1"
_HINTS = ("0", "2", "4", NEVER)
WHOLE = "whole"
_SPEEDS = ("0.5", "0.75", "0.9", "1")
_BACK = ("2", "3", "5")
ON_BACK, NONE = "back", "none"
SHOW, ASK = "show", "ask"
EVENING, DAY = "evening", "day"

WRITING = Group(Text("While you write", "Khi chép"), requires="enabled")
TAPE = Group(Text("The tape", "Băng"), requires="enabled")
FINISHED = Group(Text("A finished line", "Câu đã xong"), requires="enabled")
LOOK = Group(Text("Look", "Giao diện"), requires="enabled")


class TapeNotebookNoteType(PersistedModel):
    """One entry of ``[tape_notebook] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Play and check tapes my way", "Phát và chấm băng theo ý tôi"),
        description=Help(
            what=Text(
                "The card plays a tape and checks what you write as set below.",
                "Thẻ phát băng và kiểm tra chữ bạn viết theo các cài đặt bên dưới.",
            ),
            why=Text(
                "A learner who hears well wants fewer words given, and a harder check.",
                "Người nghe tốt muốn ít từ có sẵn hơn, và chấm chặt hơn.",
            ),
            watch_out=Text(
                "Off, and on a phone, the card uses its own defaults.",
                "Khi tắt, và trên điện thoại, thẻ dùng mặc định của nó.",
            ),
        ),
    )
    # Plain strings (ADR-010): a value this build does not know reads as the card's own.
    write: str = Field(
        PHRASES,
        section=WRITING,
        choices=(PHRASES, EVERY),
        choice_labels={
            PHRASES: Text("The key phrases", "Các cụm từ chính"),
            EVERY: Text("Every word", "Mọi từ"),
        },
        title=Text("What you write", "Bạn chép gì"),
        description=Help(
            what=Text(
                "The words that are blank. The rest of the line stands there already.",
                "Những từ để trống. Phần còn lại của câu có sẵn.",
            ),
            why=Text(
                "The key phrases carry the meaning, and a tape is done sooner; every word trains "
                "the little ones too.",
                "Cụm từ chính mang ý nghĩa của câu, và một cuốn băng xong nhanh hơn; chép mọi từ "
                "thì luyện cả các từ nhỏ.",
            ),
            example=Text(
                "“The man is ____ __ ____”: you write “washing a boat”.",
                "“The man is ____ __ ____”: bạn chép “washing a boat”.",
            ),
            watch_out=Text(
                "Only the blank words count for the grade.",
                "Chỉ những từ để trống mới tính điểm.",
            ),
        ),
    )
    more_words: bool = Field(
        True,
        section=WRITING,
        requires=f"write={PHRASES}",
        title=Text("More words as you get better", "Khá hơn thì chép nhiều hơn"),
        description=Help(
            what=Text(
                "After a Good or Easy, the card asks every word the next time.",
                "Sau một lần Good hoặc Easy, lần sau thẻ hỏi mọi từ.",
            ),
            why=Text(
                "A tape you know well stays worth hearing.",
                "Cuốn băng bạn đã thuộc vẫn còn đáng nghe.",
            ),
            example=Text(
                "Good today: every word next time. Again: the key phrases once more.",
                "Hôm nay Good: lần sau mọi từ. Again: quay lại các cụm từ chính.",
            ),
            watch_out=Text(
                "On a phone the card always asks the key phrases.",
                "Trên điện thoại, thẻ luôn hỏi các cụm từ chính.",
            ),
        ),
    )
    check: str = Field(
        BY_WORD,
        section=WRITING,
        choices=(BY_WORD, BY_LINE),
        choice_labels={
            BY_WORD: Text("Word by word", "Từng từ"),
            BY_LINE: Text("The whole line", "Cả câu"),
        },
        title=Text("Check what I write", "Kiểm tra chữ tôi viết"),
        description=Help(
            what=Text(
                "When a word is checked: as you press Space, or with the line at Enter.",
                "Khi nào từ được kiểm tra: lúc bấm Space, hay cả câu lúc bấm Enter.",
            ),
            why=Text(
                "Word by word you hear the line again for the word you missed; the whole line "
                "is nearer to a test.",
                "Từng từ thì bạn nghe lại ngay cho từ vừa sai; cả câu thì giống bài thi hơn.",
            ),
        ),
    )
    tries: str = Field(
        "2",
        section=WRITING,
        choices=_TRIES,
        choice_labels={
            "1": Text("1 try", "1 lần"),
            "2": Text("2 tries", "2 lần"),
            ANY: Text("Any", "Bao nhiêu cũng được"),
        },
        title=Text("A word is mine if right within", "Tính là tự viết nếu đúng trong"),
        description=Help(
            what=Text(
                "How often you may write a word before it no longer counts as yours.",
                "Bạn được viết một từ mấy lần trước khi nó không còn tính là của bạn.",
            ),
            why=Text(
                "Two forgive a slip of the finger, and not a guess.",
                "Hai lần thì tha lỗi gõ nhầm, nhưng không tha đoán mò.",
            ),
            watch_out=Text(
                "A word you asked a hint for never counts.",
                "Từ bạn đã xem gợi ý thì không bao giờ tính.",
            ),
        ),
    )
    blanks: str = Field(
        LENGTH,
        section=WRITING,
        choices=(LENGTH, FIRST, SAME),
        choice_labels={
            LENGTH: Text("How long the word is", "Từ dài hay ngắn"),
            FIRST: Text("And its first letter", "Thêm chữ cái đầu"),
            SAME: Text("Nothing", "Không gì cả"),
        },
        title=Text("A blank shows", "Chỗ trống cho biết"),
        description=Help(
            what=Text(
                "What a blank tells you before you write.",
                "Chỗ trống cho bạn biết gì trước khi viết.",
            ),
            why=Text(
                "The length is a little help; with the first letter a new set is easier.",
                "Độ dài giúp một chút; có chữ cái đầu thì bộ mới dễ hơn.",
            ),
            watch_out=Text(
                "There are four widths, and never the exact number of letters.",
                "Có bốn độ rộng, và không bao giờ cho đúng số chữ cái.",
            ),
        ),
    )
    hint: str = Field(
        "2",
        section=WRITING,
        choices=_HINTS,
        choice_labels={
            "0": Text("At any time", "Lúc nào cũng được"),
            "2": Text("After 2 plays", "Sau 2 lần nghe"),
            "4": Text("After 4 plays", "Sau 4 lần nghe"),
            NEVER: Text("Never", "Không bao giờ"),
        },
        title=Text("Offer a hint", "Cho xem gợi ý"),
        description=Help(
            what=Text(
                "When a word's hint may be asked. The first shows how the word begins, the "
                "second the word.",
                "Khi nào được xem gợi ý của một từ. Lần đầu cho biết từ bắt đầu thế nào, lần hai "
                "là cả từ.",
            ),
            why=Text(
                "Hearing the line once more helps more than a letter.",
                "Nghe lại câu thêm một lần có ích hơn một chữ cái.",
            ),
        ),
    )
    opens: str = Field(
        BY_LINE,
        section=TAPE,
        choices=(BY_LINE, WHOLE),
        choice_labels={
            BY_LINE: Text("Its first line", "Câu đầu tiên"),
            WHOLE: Text("The whole track", "Cả cuốn băng"),
        },
        title=Text("A tape opens with", "Mở băng thì phát"),
        description=Help(
            what=Text(
                "What plays by itself as the card opens.",
                "Phần tự phát khi thẻ mở ra.",
            ),
            why=Text(
                "The whole track first is as in the test; its first line starts at once.",
                "Nghe cả băng trước thì giống bài thi; câu đầu tiên thì bắt đầu ngay.",
            ),
        ),
    )
    next_line: bool = Field(
        True,
        section=TAPE,
        title=Text("Play the next line by itself", "Tự phát câu tiếp theo"),
        description=Help(
            what=Text(
                "A finished line goes on to the next one after a moment.",
                "Chép xong một câu thì một lát sau phát câu tiếp theo.",
            ),
            why=Text(
                "Your hands stay on the keyboard.", "Tay bạn không phải rời bàn phím."
            ),
            watch_out=Text(
                "Off, press Enter to go on. With Auto on, its own time decides.",
                "Khi tắt, bấm Enter để đi tiếp. Khi bật Auto, thời gian của nó quyết định.",
            ),
        ),
    )
    speed: str = Field(
        "1",
        section=TAPE,
        choices=_SPEEDS,
        choice_labels={s: Text(f"{s}×", f"{s}×") for s in _SPEEDS},  # i18n: keep
        title=Text("Speed a tape opens with", "Tốc độ khi mở băng"),
        description=Help(
            what=Text(
                "How fast a tape plays. The voices keep their pitch.",
                "Băng phát nhanh hay chậm. Giọng nói vẫn giữ cao độ.",
            ),
            why=Text(
                "A hard set is easier to begin a little slower.",
                "Bộ khó thì nên bắt đầu chậm hơn một chút.",
            ),
            watch_out=Text(
                "A change on the card lasts for that card. Audio Speed has nothing to do with "
                "it.",
                "Đổi trên thẻ thì chỉ áp dụng cho thẻ đó. Audio Speed không liên quan.",
            ),
        ),
    )
    back_seconds: str = Field(
        "3",
        section=TAPE,
        choices=_BACK,
        choice_labels={s: Text(f"{s} s", f"{s} s") for s in _BACK},  # i18n: keep
        title=Text("The back button goes back", "Nút lùi lùi lại"),
        description=Help(
            what=Text(
                "How far back the player's button goes.",
                "Nút trên máy cassette lùi lại bao xa.",
            ),
            why=Text(
                "A long line needs more than a short one.",
                "Câu dài cần lùi nhiều hơn câu ngắn.",
            ),
        ),
    )
    key_phrase: bool = Field(
        True,
        section=FINISHED,
        title=Text("Mark the key phrase", "Tô cụm từ chính"),
        description=Help(
            what=Text(
                "The phrase worth keeping is marked in a finished line.",
                "Cụm từ đáng nhớ được tô trong câu đã xong.",
            ),
            why=Text(
                "You see at a glance what to say again.",
                "Nhìn qua là biết nên nói lại phần nào.",
            ),
        ),
    )
    vietnamese: str = Field(
        BY_LINE,
        section=FINISHED,
        choices=(BY_LINE, ON_BACK, NONE),
        choice_labels={
            BY_LINE: Text("Under the line", "Ngay dưới câu"),
            ON_BACK: Text("On the back", "Ở mặt sau"),
            NONE: Text("No", "Không"),
        },
        title=Text("Show the Vietnamese", "Hiện tiếng Việt"),
        description=Help(
            what=Text(
                "Where the translation of a line stands.", "Bản dịch của câu nằm ở đâu."
            ),
            why=Text(
                "On the back, you think in English while you write.",
                "Ở mặt sau thì bạn nghĩ bằng tiếng Anh trong lúc chép.",
            ),
        ),
    )
    picture: str = Field(
        SHOW,
        section=FINISHED,
        choices=(SHOW, ASK, NONE),
        choice_labels={
            SHOW: Text("Show it on the back", "Hiện ở mặt sau"),
            ASK: Text("Ask me", "Hỏi tôi"),
            NONE: Text("Do not use it", "Không dùng"),
        },
        title=Text("The line that fits the picture", "Câu đúng với bức ảnh"),
        description=Help(
            what=Text(
                "What happens with the line that describes the picture, where the note says "
                "which it is (the field Answer).",
                "Làm gì với câu tả đúng bức ảnh, khi note có ghi câu nào (field Answer).",
            ),
            why=Text(
                "Asked after the last line, a tape is a whole question of TOEIC Part 1.",
                "Hỏi sau câu cuối thì một cuốn băng là trọn một câu TOEIC Part 1.",
            ),
            watch_out=Text(
                "It never counts for the grade.", "Câu này không bao giờ tính điểm."
            ),
        ),
    )
    dark_look: str = Field(
        EVENING,
        section=LOOK,
        choices=(EVENING, DAY),
        choice_labels={
            EVENING: Text("Evening room", "Căn phòng buổi tối"),
            DAY: Text("Always day", "Luôn ban ngày"),
        },
        title=Text("When Anki is dark", "Khi Anki ở chế độ tối"),
        description=Help(
            what=Text(
                "How the room and the notebook look in the dark mode.",
                "Căn phòng và cuốn vở trông thế nào ở chế độ tối.",
            ),
            why=Text(
                "The evening room is easier on the eyes at night.",
                "Căn phòng buổi tối dịu mắt hơn khi học đêm.",
            ),
        ),
    )

    @property
    def grows(self) -> bool:
        """Whether the card's own history may ask for every word."""
        return self.write != EVERY and self.more_words

    def on_page(self) -> dict[str, Any]:
        """What the card's page is told (a template contract); a value this build does not know
        is left out, and the card keeps its own."""
        choices = {
            "write": (self.write, (PHRASES, EVERY)),
            "check": (self.check, (BY_WORD, BY_LINE)),
            "tries": (self.tries, _TRIES),
            "blanks": (self.blanks, (LENGTH, FIRST, SAME)),
            "hint": (self.hint, _HINTS),
            "opens": (self.opens, (BY_LINE, WHOLE)),
            "speed": (self.speed, _SPEEDS),
            "back": (self.back_seconds, _BACK),
            "vi": (self.vietnamese, (BY_LINE, ON_BACK, NONE)),
            "fit": (self.picture, (SHOW, ASK, NONE)),
            "look": (self.dark_look, (EVENING, DAY)),
        }
        told: dict[str, Any] = {
            name: value for name, (value, known) in choices.items() if value in known
        }
        return {**told, "next": self.next_line, "key": self.key_phrase}


class TapeNotebookSettings(PersistedModel):
    """Tape & Notebook's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=TapeNotebookNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: how its tapes play and are checked.",
                "Theo từng note type: băng của nó phát và được chấm thế nào.",
            ),
            why=Text(
                "Each note type keeps its own.",
                "Mỗi note type giữ cài đặt riêng của nó.",
            ),
        ),
    )

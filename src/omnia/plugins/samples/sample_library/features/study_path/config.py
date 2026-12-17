"""Study Path's settings: the feature-wide ones, and one note type's entry.

Pure: no ``aqt``/``anki`` import.

``[study_path]`` holds the thresholds, the daily caps, the options and the stage deck names,
the same on every note type, and a ``note_types`` map whose entries say, per note type, whether
Study Path is on there and which role its cards play (ADR-040, ADR-107). The bundle that
declares it (Interview Prep) presets the roles of its members; the Sample Library draws both
models.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample_library.study_path.decks import DeckLayout
from omnia.plugins.samples.sample_library.study_path.rules import (
    PathThresholds,
    Role,
    SecureBar,
)

#: The roles a note type's cards can play, as stored.
ROLES = tuple(role.value for role in Role)
ROLE_LABELS = {
    Role.NONE.value: Text("None", "Không"),
    Role.LEARN.value: Text("Learn", "Học"),
    Role.PRACTICE.value: Text("Practice", "Luyện tập"),
    Role.MOCK.value: Text("Mock", "Mock"),
}

_DAYS = Text("days", "ngày")
_NOTES = Text("notes", "note")
_SECURE = Group(Text("When cards are secure", "Khi nào thẻ đã vững"))
_OPENING = Group(Text("What opens, and how much a day", "Mở gì, và bao nhiêu mỗi ngày"))
_DECKS = Group(Text("Topic tags and decks", "Tag chủ đề và deck"), collapsible=True)
_NO_LIMIT = Text("No limit", "Không giới hạn")


class StudyPathNoteType(PersistedModel):
    """One entry of ``[study_path] note_types``: Study Path on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Use on this note type", "Dùng cho note type này"),
        description=Text(
            "Count this note type's cards on the study path.",
            "Tính các thẻ của note type này trên lộ trình học.",
        ),
    )
    role: str = Field(
        Role.NONE.value,
        title=Text("Role", "Vai trò"),
        choices=ROLES,
        choice_labels=ROLE_LABELS,
        description=Text(
            "What this note type's cards are for.\n"
            "• Learn: lessons; they are never held back.\n"
            "• Practice: a note opens once its topics are learned.\n"
            "• Mock: a card opens once its topics are practiced.",
            "Thẻ của note type này dùng để làm gì.\n"
            "• Học: bài học; không bao giờ bị giữ lại.\n"
            "• Luyện tập: một note mở khi các chủ đề của nó đã học xong.\n"
            "• Mock: một thẻ mở khi các chủ đề của nó đã luyện xong.",
        ),
    )
    # Internal: a card template's own role, which wins over the note type's (the bundle presets
    # Interview Speaking's Mock card). Not drawn: a dict has no generic control.
    card_roles: dict[str, Any] = Field(
        default_factory=dict,
        title="Card roles",
        description="Internal: ``{card template: role}`` overriding the note type's role.",
    )


class StudyPathSettings(PersistedModel):
    """Study Path's settings, the same on every note type it is on."""

    learn_stability_days: float = Field(
        3.0,
        ge=0.5,
        le=90.0,
        step=0.5,
        title=Text("A lesson is secure after", "Bài học vững sau"),
        unit=_DAYS,
        section=_SECURE,
        description=Text(
            "A learn card counts as secure once its memory has lasted this long (its FSRS "
            "stability) and it still holds (below).\n"
            "• Without FSRS: its interval.",
            "Thẻ học được tính là vững khi trí nhớ về nó đã bền ngần này (stability của "
            "FSRS) và vẫn còn giữ được (bên dưới).\n"
            "• Không dùng FSRS: dùng interval của thẻ.",
        ),
    )
    learn_retrievability: float = Field(
        0.85,
        ge=0.5,
        le=0.99,
        step=0.01,
        format="percent",
        title=Text("…and still recalled at", "…và vẫn nhớ được ở mức"),
        section=_SECURE,
        description=Text(
            "Its chance of recall now (FSRS retrievability) at least this.",
            "Khả năng nhớ lại lúc này (retrievability của FSRS) ít nhất là mức này.",
        ),
    )
    learned_share: float = Field(
        0.9,
        ge=0.5,
        le=1.0,
        step=0.05,
        format="percent",
        title=Text("A topic is learned at", "Một chủ đề đã học xong khi đạt"),
        section=_SECURE,
        description=Text(
            "The share of a topic's lessons that must be secure before its practice opens.\n"
            "• Example: 90 % of 20 lessons is 18.",
            "Tỉ lệ bài học của một chủ đề phải vững trước khi phần luyện tập mở.\n"
            "• Ví dụ: 90 % của 20 bài là 18.",
        ),
    )
    practice_stability_days: float = Field(
        7.0,
        ge=1.0,
        le=180.0,
        step=0.5,
        title=Text("A practice card is secure after", "Thẻ luyện tập vững sau"),
        unit=_DAYS,
        section=_SECURE,
        description=Text(
            "The same for practice cards: what opens the Mock cards.",
            "Tương tự cho thẻ luyện tập: điều kiện mở các thẻ Mock.",
        ),
    )
    practice_retrievability: float = Field(
        0.85,
        ge=0.5,
        le=0.99,
        step=0.01,
        format="percent",
        title=Text("…and still recalled at", "…và vẫn nhớ được ở mức"),
        section=_SECURE,
        description=Text(
            "A practice card's chance of recall now at least this.",
            "Khả năng nhớ lại của thẻ luyện tập lúc này ít nhất là mức này.",
        ),
    )
    practiced_share: float = Field(
        0.9,
        ge=0.5,
        le=1.0,
        step=0.05,
        format="percent",
        title=Text("A topic is practiced at", "Một chủ đề đã luyện xong khi đạt"),
        section=_SECURE,
        description=Text(
            "The share of a topic's practice cards that must be secure before its Mock "
            "cards open.",
            "Tỉ lệ thẻ luyện tập của một chủ đề phải vững trước khi các thẻ Mock mở.",
        ),
    )
    daily_practice_unlocks: int = Field(
        3,
        ge=0,
        le=100,
        title=Text("Practice notes opened a day", "Số note luyện tập mở mỗi ngày"),
        unit=_NOTES,
        off_label=_NO_LIMIT,
        on_value=3,
        section=_OPENING,
        description=Text(
            "At most this many practice notes open each day, in the order the deck teaches "
            "them; the rest wait for the next day.",
            "Mỗi ngày mở tối đa ngần này note luyện tập, theo thứ tự deck dạy; phần còn lại "
            "chờ tới hôm sau.",
        ),
    )
    daily_mock_unlocks: int = Field(
        1,
        ge=0,
        le=20,
        title=Text("Mock cards opened a day", "Số thẻ Mock mở mỗi ngày"),
        unit=_NOTES,
        off_label=_NO_LIMIT,
        on_value=1,
        section=_OPENING,
        description=Text(
            "At most this many Mock notes open each day.",
            "Mỗi ngày mở tối đa ngần này note Mock.",
        ),
    )
    release_to_front: bool = Field(
        False,
        title=Text("Opened cards come first", "Thẻ vừa mở được học trước"),
        section=_OPENING,
        description=Text(
            "Move cards that open to the front of the new cards, in the order they open.\n"
            "• Off (default): they keep their place in the deck.",
            "Đưa thẻ vừa mở lên đầu hàng thẻ mới, theo thứ tự chúng mở.\n"
            "• Tắt (mặc định): thẻ giữ chỗ của nó trong deck.",
        ),
    )
    lock_started_notes: bool = Field(
        False,
        title=Text("Also hold back notes I started", "Giữ lại cả note tôi đã bắt đầu"),
        section=_OPENING,
        description=Text(
            "Off (default): a note you have already studied is never held back.\n"
            "• On: its cards not studied yet wait too; studied cards keep their history "
            "and show in Browse.",
            "Tắt (mặc định): note bạn đã học không bao giờ bị giữ lại.\n"
            "• Bật: các thẻ chưa học của nó cũng phải chờ; thẻ đã học vẫn giữ lịch sử và "
            "hiện trong Browse.",
        ),
    )
    show_unlock_toasts: bool = Field(
        True,
        title=Text("Say when something opens", "Báo khi có gì mở ra"),
        section=_OPENING,
        description=Text(
            "A short note at the bottom of the window when practice or a Mock card opens.",
            "Một thông báo ngắn ở cuối cửa sổ khi phần luyện tập hoặc thẻ Mock mở ra.",
        ),
    )
    topic_prefix: str = Field(
        "topic",
        title=Text("Topic tag prefix", "Tiền tố tag chủ đề"),
        section=_DECKS,
        description=Text(
            "The start of the tags that name a note's topics.\n"
            "• topic (default): a note tagged topic::rag::basics is about RAG basics, and "
            "topic::rag holds every topic under it.",
            "Phần đầu của các tag gọi tên chủ đề của note.\n"
            "• topic (mặc định): note có tag topic::rag::basics nói về RAG basics, và "
            "topic::rag gồm mọi chủ đề bên dưới nó.",
        ),
    )
    tracks_deck: str = Field(
        "",
        title=Text("Tracks deck", "Deck chứa các nhánh"),
        section=_DECKS,
        description=Text(
            "The deck whose sub-decks are your tracks (Interview, say); a track may hold "
            "sections, and those more levels still. Blank: any deck holding a stage deck "
            "is a group.",
            "Deck có các deck con là các nhánh học của bạn (ví dụ Interview); một nhánh có "
            "thể chứa các phần, và các phần lại chứa thêm cấp nữa. Để trống: deck nào chứa "
            "một deck giai đoạn thì là một nhóm.",
        ),
    )
    learn_deck: str = Field(
        "1 Learn",
        title=Text("Learn stage deck", "Deck giai đoạn học"),
        section=_DECKS,
        description=Text(
            "The name of the sub-deck for lessons, in each section.",
            "Tên deck con dành cho bài học, trong mỗi phần.",
        ),
    )
    practice_deck: str = Field(
        "2 Interview",
        title=Text("Practice stage deck", "Deck giai đoạn luyện tập"),
        section=_DECKS,
        description=Text(
            "The name of the sub-deck for practice, in each section.",
            "Tên deck con dành cho luyện tập, trong mỗi phần.",
        ),
    )
    mock_deck: str = Field(
        "3 Mock",
        title=Text("Mock stage deck", "Deck giai đoạn Mock"),
        section=_DECKS,
        description=Text(
            "The name of the sub-deck for a section's Mock cards.",
            "Tên deck con dành cho thẻ Mock của một phần.",
        ),
    )
    track_mock_deck: str = Field(
        "9 Track Mock",
        title=Text("Track mock deck", "Deck Mock của nhánh"),
        section=_DECKS,
        description=Text(
            "The name of a track's sub-deck for Mock cards about the whole track (tagged "
            "with the track alone). Blank: they go in the track's Mock stage deck.",
            "Tên deck con của một nhánh dành cho thẻ Mock về cả nhánh (chỉ gắn tag của "
            "nhánh). Để trống: chúng vào deck giai đoạn Mock của nhánh.",
        ),
    )
    # Internal: ``{role: {day, count}}``, the notes opened per role on that collection day.
    unlock_counter: dict[str, Any] = Field(
        default_factory=dict,
        title="Opened today",
        description="Internal: ``{role: {day, count}}``, notes opened on that day.",
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=StudyPathNoteType,
        title=Text("Note types", "Note type"),
        description=Text(
            "Per note type: whether Study Path counts it, and the role of its cards.",
            "Theo từng note type: Study Path có tính nó không, và vai trò của thẻ.",
        ),
    )

    # pydantic v1's validator is untyped, so mypy calls the decorated method untyped.
    @validator("topic_prefix")  # type: ignore[misc]
    @classmethod
    def _prefix(cls, value: str) -> str:
        """A prefix is one tag word: no spaces, no ``::`` at its ends."""
        cleaned = str(value).strip().strip(":")
        if not cleaned or " " in cleaned:
            raise ValueError("a topic prefix is one tag word, such as topic")
        return cleaned

    def thresholds(self) -> PathThresholds:
        """The secure bars and the shares."""
        return PathThresholds(
            learn=SecureBar(self.learn_stability_days, self.learn_retrievability),
            practice=SecureBar(
                self.practice_stability_days, self.practice_retrievability
            ),
            learned_share=self.learned_share,
            practiced_share=self.practiced_share,
        )

    def layout(self) -> DeckLayout:
        """The tracks deck, each role's stage deck and the track mock deck."""
        return DeckLayout(
            self.tracks_deck.strip(),
            {
                Role.LEARN: self.learn_deck.strip(),
                Role.PRACTICE: self.practice_deck.strip(),
                Role.MOCK: self.mock_deck.strip(),
            },
            self.track_mock_deck.strip(),
        )

    def caps(self) -> dict[Role, int]:
        """Each gated role's daily cap (0: no limit)."""
        return {
            Role.PRACTICE: self.daily_practice_unlocks,
            Role.MOCK: self.daily_mock_unlocks,
        }

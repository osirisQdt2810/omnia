"""Study Path's settings: the feature-wide ones, and one note type's entry.

Pure: no ``aqt``/``anki`` import.

``[study_path]`` holds the thresholds, the daily caps, the options and the stage deck names,
the same on every note type, and a ``note_types`` map whose entries say, per note type, whether
Study Path is on there and which role its cards play (ADR-040, ADR-107). The bundle that
declares it (Interview Prep) presets the roles of its members; the Sample Library draws both
models. A bundle that declares defaults of its own runs its own path (ADR-128): the same model,
read from its declared defaults under ``bundles.<bundle id>``; that path's day's count is kept
apart, under ``unlock_counters.<bundle id>``.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Help, Text
from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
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
        description=Help(
            what=Text(
                "Count this note type's cards on the study path.",
                "Tính các thẻ của note type này trên lộ trình học.",
            ),
            why=Text(
                "Its cards open and hold back the path's later stages.",
                "Thẻ của nó mở và giữ lại các giai đoạn sau của lộ trình.",
            ),
            example=Text(
                "On for Learning Quiz, its lessons open each topic's practice.",
                "Bật cho Learning Quiz thì bài học của nó mở phần luyện tập của từng "
                "chủ đề.",
            ),
            watch_out=Text(
                "Off: Study Path neither counts nor holds its cards.",
                "Tắt: Study Path không tính cũng không giữ thẻ của nó.",
            ),
        ),
    )
    role: str = Field(
        Role.NONE.value,
        requires="enabled",
        title=Text("Role of its cards", "Vai trò của thẻ"),
        choices=ROLES,
        choice_labels=ROLE_LABELS,
        description=Help(
            what=Text(
                "What this note type's cards are for.",
                "Thẻ của note type này dùng để làm gì.",
            ),
            why=Text(
                "The role decides when a card opens on the path.",
                "Vai trò quyết định khi nào một thẻ mở trên lộ trình.",
            ),
            details=(
                Text(
                    "Learn: lessons; they are never held back.",
                    "Học: bài học; không bao giờ bị giữ lại.",
                ),
                Text(
                    "Practice: a note opens once its topics are learned.",
                    "Luyện tập: một note mở khi các chủ đề của nó đã học xong.",
                ),
                Text(
                    "Mock: a card opens once its topics are practiced.",
                    "Mock: một thẻ mở khi các chủ đề của nó đã luyện xong.",
                ),
            ),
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
        description=Help(
            what=Text(
                "A learn card counts as secure once its memory has lasted this long "
                "(its FSRS stability) and it still holds (below).",
                "Thẻ học được tính là vững khi trí nhớ về nó đã bền ngần này "
                "(stability của FSRS) và vẫn còn giữ được (bên dưới).",
            ),
            why=Text(
                "Practice opens only on lessons you actually remember.",
                "Phần luyện tập chỉ mở trên bài học bạn thật sự nhớ.",
            ),
            watch_out=Text(
                "Without FSRS: its interval.",
                "Không dùng FSRS: dùng interval của thẻ.",
            ),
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
        description=Help(
            what=Text(
                "Its chance of recall now (FSRS retrievability) at least this.",
                "Khả năng nhớ lại lúc này (retrievability của FSRS) ít nhất là mức "
                "này.",
            ),
            why=Text(
                "A lesson you are starting to forget does not count, however long it "
                "lasted.",
                "Bài học bạn bắt đầu quên thì không được tính, dù nó đã bền bao lâu.",
            ),
            example=Text(
                "At 85 %, a lesson you would now recall 80 % of the time is not "
                "secure yet, however long it has lasted.",
                "Ở mức 85 %, một bài học lúc này bạn chỉ nhớ được 80 % số lần thì "
                "chưa vững, dù nó đã bền bao lâu.",
            ),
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
        description=Help(
            what=Text(
                "The share of a topic's lessons that must be secure before its "
                "practice opens.",
                "Tỉ lệ bài học của một chủ đề phải vững trước khi phần luyện tập mở.",
            ),
            why=Text(
                "A topic need not be perfect to move on.",
                "Một chủ đề không cần hoàn hảo mới được đi tiếp.",
            ),
            example=Text(
                "90 % of 20 lessons is 18.",
                "90 % của 20 bài là 18.",
            ),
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
        description=Help(
            what=Text(
                "The same for practice cards: what opens the Mock cards.",
                "Tương tự cho thẻ luyện tập: điều kiện mở các thẻ Mock.",
            ),
            why=Text(
                "A Mock card comes only once its practice holds.",
                "Thẻ Mock chỉ đến khi phần luyện tập đã vững.",
            ),
            example=Text(
                "At 7 days, a question card answered well for a week counts toward its "
                "topic's Mock card.",
                "Với 7 ngày, một thẻ câu hỏi đã trả lời tốt suốt một tuần được tính vào "
                "thẻ Mock của chủ đề.",
            ),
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
        description=Help(
            what=Text(
                "A practice card's chance of recall now at least this.",
                "Khả năng nhớ lại của thẻ luyện tập lúc này ít nhất là mức này.",
            ),
            why=Text(
                "Practice you are starting to forget does not open a Mock card.",
                "Phần luyện tập bạn bắt đầu quên không mở thẻ Mock.",
            ),
            example=Text(
                "At 85 %, a practice card you have started to forget does not count "
                "until you review it again.",
                "Ở mức 85 %, một thẻ luyện tập bạn bắt đầu quên sẽ không được tính "
                "cho tới khi bạn ôn lại.",
            ),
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
        description=Help(
            what=Text(
                "The share of a topic's practice cards that must be secure before its "
                "Mock cards open.",
                "Tỉ lệ thẻ luyện tập của một chủ đề phải vững trước khi các thẻ Mock "
                "mở.",
            ),
            why=Text(
                "A topic's practice need not be perfect for its Mock to open.",
                "Phần luyện tập của chủ đề không cần hoàn hảo để thẻ Mock mở.",
            ),
            example=Text(
                "90 % of 10 practice cards is 9.",
                "90 % của 10 thẻ luyện tập là 9.",
            ),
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
        description=Help(
            what=Text(
                "At most this many practice notes open each day, in the order the "
                "deck teaches them.",
                "Mỗi ngày mở tối đa ngần này note luyện tập, theo thứ tự deck dạy.",
            ),
            why=Text(
                "A topic that unlocks many questions does not flood one day; the rest "
                "wait for the next day.",
                "Một chủ đề mở khóa nhiều câu hỏi không dồn vào một ngày; phần còn "
                "lại chờ tới hôm sau.",
            ),
            example=Text(
                "At 3, a topic that unlocks 8 interview questions brings 3 today, 3 "
                "tomorrow and 2 the day after.",
                "Ở mức 3, một chủ đề mở khóa 8 câu hỏi phỏng vấn sẽ mang tới 3 câu "
                "hôm nay, 3 câu ngày mai và 2 câu ngày kia.",
            ),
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
        description=Help(
            what=Text(
                "At most this many Mock notes open each day.",
                "Mỗi ngày mở tối đa ngần này note Mock.",
            ),
            why=Text(
                "Mock interviews are spread out instead of arriving together.",
                "Các buổi phỏng vấn thử được rải ra thay vì đến cùng lúc.",
            ),
            example=Text(
                "At 1, two sections practiced on the same day bring their Mock cards "
                "one day apart.",
                "Ở mức 1, hai phần luyện xong cùng ngày sẽ mở thẻ Mock của chúng cách "
                "nhau một ngày.",
            ),
        ),
    )
    release_to_front: bool = Field(
        False,
        title=Text("Opened cards come first", "Thẻ vừa mở được học trước"),
        section=_OPENING,
        description=Help(
            what=Text(
                "Move cards that open to the front of the new cards, in the order "
                "they open.",
                "Đưa thẻ vừa mở lên đầu hàng thẻ mới, theo thứ tự chúng mở.",
            ),
            why=Text(
                "What you just unlocked comes up next.",
                "Những gì bạn vừa mở khóa sẽ đến tiếp theo.",
            ),
            watch_out=Text(
                "Off (default): they keep their place in the deck.",
                "Tắt (mặc định): thẻ giữ chỗ của nó trong deck.",
            ),
        ),
    )
    lock_started_notes: bool = Field(
        False,
        title=Text("Also hold back notes I started", "Giữ lại cả note tôi đã bắt đầu"),
        section=_OPENING,
        description=Help(
            what=Text(
                "On: the cards of a note you started that are not studied yet wait "
                "too.",
                "Bật: các thẻ chưa học của note bạn đã bắt đầu cũng phải chờ.",
            ),
            why=Text(
                "The path holds even for notes you began before it.",
                "Lộ trình được giữ cả với note bạn đã bắt đầu trước đó.",
            ),
            details=Text(
                "Studied cards keep their history and show in Browse.",
                "Thẻ đã học vẫn giữ lịch sử và hiện trong Browse.",
            ),
            watch_out=Text(
                "Off (default): a note you have already studied is never held back.",
                "Tắt (mặc định): note bạn đã học không bao giờ bị giữ lại.",
            ),
        ),
    )
    show_unlock_toasts: bool = Field(
        True,
        title=Text("Say when something opens", "Báo khi có gì mở ra"),
        section=_OPENING,
        description=Help(
            what=Text(
                "A short note at the bottom of the window when practice or a Mock "
                "card opens.",
                "Một thông báo ngắn ở cuối cửa sổ khi phần luyện tập hoặc thẻ Mock mở "
                "ra.",
            ),
            why=Text(
                "You know when something new is ready.",
                "Bạn biết khi có gì mới sẵn sàng.",
            ),
            example=Text(
                "“Practice opened: 3 notes of DNS basics”.",
                "“Đã mở luyện tập: 3 note của DNS basics”.",
            ),
            watch_out=Text(
                "Off: the map still shows it.",
                "Tắt: bản đồ vẫn hiện điều đó.",
            ),
        ),
    )
    topic_prefix: str = Field(
        "topic",
        title=Text("Topic tag prefix", "Tiền tố tag chủ đề"),
        section=_DECKS,
        description=Help(
            what=Text(
                "The start of the tags that name a note's topics.",
                "Phần đầu của các tag gọi tên chủ đề của note.",
            ),
            why=Text(
                "Lessons and practice are matched by the topics they share.",
                "Bài học và phần luyện tập được ghép theo chủ đề chung.",
            ),
            example=Text(
                "topic (default): a note tagged topic::rag::basics is about RAG "
                "basics, and topic::rag holds every topic under it.",
                "topic (mặc định): note có tag topic::rag::basics nói về RAG basics, "
                "và topic::rag gồm mọi chủ đề bên dưới nó.",
            ),
        ),
    )
    tracks_deck: str = Field(
        "",
        title=Text("Deck holding your tracks", "Deck chứa các nhánh"),
        renders_as="deck",
        blank_label=Text(
            "(any deck holding a stage deck)", "(deck nào chứa deck giai đoạn)"
        ),
        section=_DECKS,
        description=Help(
            what=Text(
                "The deck whose sub-decks are your tracks; a track may hold sections, "
                "and those more levels still.",
                "Deck có các deck con là các nhánh học của bạn; một nhánh có thể chứa "
                "các phần, và các phần lại chứa thêm cấp nữa.",
            ),
            why=Text(
                "The map is drawn from this deck's tree.",
                "Bản đồ được vẽ từ cây deck này.",
            ),
            example=Text(
                "Interview, whose sub-decks 01 Networking and 02 Storage are your "
                "tracks.",
                "Interview, với các deck con 01 Networking và 02 Storage là các nhánh "
                "của bạn.",
            ),
            watch_out=Text(
                "None: any deck holding a stage deck is a group.",
                "Không chọn: deck nào chứa một deck giai đoạn thì là một nhóm.",
            ),
        ),
    )
    learn_deck: str = Field(
        "1 Learn",
        title=Text("Learn stage deck", "Deck giai đoạn học"),
        renders_as="subdeck",
        section=_DECKS,
        description=Help(
            what=Text(
                "The name of the sub-deck for lessons, in each section.",
                "Tên deck con dành cho bài học, trong mỗi phần.",
            ),
            why=Text(
                "Study Path finds each section's lessons by this name.",
                "Study Path tìm bài học của mỗi phần theo tên này.",
            ),
            example=Text(
                "1 Learn puts a section's lessons in Interview::01 Networking::1 "
                "Learn.",
                "1 Learn đặt bài học của một phần vào Interview::01 Networking::1 "
                "Learn.",
            ),
        ),
    )
    practice_deck: str = Field(
        "2 Interview",
        title=Text("Practice stage deck", "Deck giai đoạn luyện tập"),
        renders_as="subdeck",
        section=_DECKS,
        description=Help(
            what=Text(
                "The name of the sub-deck for practice, in each section.",
                "Tên deck con dành cho luyện tập, trong mỗi phần.",
            ),
            why=Text(
                "Study Path finds each section's practice by this name.",
                "Study Path tìm phần luyện tập của mỗi phần theo tên này.",
            ),
            example=Text(
                "2 Interview holds a section's interview questions, beside its 1 "
                "Learn.",
                "2 Interview chứa các câu hỏi phỏng vấn của một phần, cạnh 1 Learn "
                "của phần đó.",
            ),
        ),
    )
    mock_deck: str = Field(
        "3 Mock",
        title=Text("Mock stage deck", "Deck giai đoạn Mock"),
        renders_as="subdeck",
        section=_DECKS,
        description=Help(
            what=Text(
                "The name of the sub-deck for a section's Mock cards.",
                "Tên deck con dành cho thẻ Mock của một phần.",
            ),
            why=Text(
                "Study Path finds each section's Mock cards by this name.",
                "Study Path tìm thẻ Mock của mỗi phần theo tên này.",
            ),
            example=Text(
                "3 Mock holds the timed scenario that checks the whole section.",
                "3 Mock chứa tình huống có giờ kiểm tra cả phần.",
            ),
        ),
    )
    track_mock_deck: str = Field(
        "9 Track Mock",
        title=Text("Track mock deck", "Deck Mock của nhánh"),
        renders_as="subdeck",
        blank_label=Text(
            "(the track's Mock stage deck)", "(deck giai đoạn Mock của nhánh)"
        ),
        section=_DECKS,
        description=Help(
            what=Text(
                "The name of a track's sub-deck for Mock cards about the whole track "
                "(tagged with the track alone).",
                "Tên deck con của một nhánh dành cho thẻ Mock về cả nhánh (chỉ gắn "
                "tag của nhánh).",
            ),
            why=Text(
                "A mock interview can mix every section of a track.",
                "Một buổi phỏng vấn thử có thể trộn mọi phần của một nhánh.",
            ),
            example=Text(
                "9 Track Mock holds Interview::01 Networking::9 Track Mock, the mock "
                "interview that mixes every section of the track.",
                "9 Track Mock là Interview::01 Networking::9 Track Mock, buổi phỏng "
                "vấn thử trộn mọi phần của nhánh.",
            ),
            watch_out=Text(
                "None: they go in the track's Mock stage deck.",
                "Không chọn: chúng vào deck giai đoạn Mock của nhánh.",
            ),
        ),
    )
    # Internal: ``{role: {day, count}}``, the notes opened per role on that collection day.
    unlock_counter: dict[str, Any] = Field(
        default_factory=dict,
        title="Opened today",
        description="Internal: ``{role: {day, count}}``, notes opened on that day.",
    )
    # Internal: ``{bundle id: {role: {day, count}}}``, each bundle path's own day's count
    # (ADR-128). Apart from ``bundles``: Undo of a bundle form's save writes that map back, and
    # must not take a count a sweep kept since with it.
    unlock_counters: dict[str, Any] = Field(
        default_factory=dict,
        title="Opened today on each bundle's path",
        description="Internal: ``{bundle id: {role: {day, count}}}``.",
    )
    # Internal: ``{bundle id: {setting: value}}``, each bundle path's own settings (ADR-128).
    # Drawn on the bundle's pane, never here: a dict has no generic control. ``Any`` values: a
    # block that is not a table must not fail the section.
    bundles: dict[str, Any] = Field(
        default_factory=dict,
        title="Bundles' own settings",
        description="Internal: ``{bundle id: settings}``, a bundle path's own settings.",
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=StudyPathNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether Study Path counts it, and the role of its "
                "cards.",
                "Theo từng note type: Study Path có tính nó không, và vai trò của thẻ.",
            ),
            why=Text(
                "Each note type plays its own part on the path.",
                "Mỗi note type đóng vai trò riêng trên lộ trình.",
            ),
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

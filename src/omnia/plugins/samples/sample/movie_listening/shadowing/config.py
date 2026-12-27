"""Shadowing's settings: what the card shows of a line said, and which model hears its sounds.

``[scene_shadowing] note_types`` holds one entry per note type. The microphone, the speech model and
what counts as said are Voice Answer's.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: What Pace may count for in the overall number.
FULL, HALF, SHOWN = "full", "half", "shown"
_PACE_COUNTS = {FULL: 1.0, HALF: 0.5, SHOWN: 0.0}


class SceneShadowingNoteType(PersistedModel):
    """One entry of ``[scene_shadowing] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Record my lines in Shadowing", "Thu câu tôi nói trong Shadowing"),
        description=Help(
            what=Text(
                "Shadowing gets a Record button, and plays back what you said.",
                "Shadowing có thêm nút Record, và phát lại câu bạn vừa nói.",
            ),
            why=Text(
                "You hear yourself beside the actor.",
                "Bạn nghe được mình bên cạnh diễn viên.",
            ),
            watch_out=Text(
                "It needs Voice Answer on. The recording is deleted at the next one.",
                "Cần bật Voice Answer. Bản thu bị xoá khi có bản thu mới.",
            ),
        ),
    )
    ipa: bool = Field(
        True,
        requires="enabled",
        title=Text("Show IPA under the line", "Hiện IPA dưới câu"),
        description=Help(
            what=Text(
                "How each word is said, under it, as in an American dictionary.",
                "Cách đọc từng từ, ngay bên dưới, như trong từ điển Mỹ.",
            ),
            why=Text(
                "Turn it off if you do not read IPA; a button on the card shows it again.",
                "Tắt đi nếu bạn không đọc IPA; một nút trên thẻ hiện lại nó.",
            ),
        ),
    )
    measures: bool = Field(
        True,
        requires="enabled",
        title=Text("Show how each line went", "Hiện kết quả của mỗi câu"),
        description=Help(
            what=Text(
                "After a line: the words heard, your pace beside the actor's, and one thing to "
                "improve.",
                "Sau mỗi câu: các từ nghe được, nhịp của bạn so với diễn viên, và một điều nên "
                "sửa.",
            ),
            why=Text(
                "Turn it off if you only want to repeat and listen to yourself.",
                "Tắt đi nếu bạn chỉ muốn nói theo và nghe lại mình.",
            ),
            watch_out=Text(
                "It is not a mark for pronunciation, and never grades the card.",
                "Đây không phải điểm phát âm, và không bao giờ chấm thẻ.",
            ),
        ),
    )
    well_from: float = Field(
        0.85,
        ge=0.4,
        le=1.0,
        step=0.05,
        format="percent",
        requires="measures",
        title=Text("A line is said well from", "Câu được coi là nói tốt từ"),
        description=Help(
            what=Text(
                "Under it the card suggests Record again; from it on, Next.",
                "Dưới mức này thẻ gợi ý thu lại; từ mức này thì gợi ý câu tiếp.",
            ),
            why=Text(
                "Higher keeps you longer on a line.",
                "Cao hơn thì bạn ở lại một câu lâu hơn.",
            ),
            example=Text(
                "One word of eleven missed and one stop too many comes to about 82%.",
                "Thiếu một trong mười một từ và dừng thừa một lần thì được khoảng 82%.",
            ),
            watch_out=Text(
                "You can always do the other. Whether a line counts as right is for Voice Answer "
                "to say, as on every card.",
                "Bạn luôn có thể làm điều kia. Câu có được tính là đúng hay không thì Voice "
                "Answer quyết định, như trên mọi thẻ.",
            ),
        ),
    )
    pace_weight: str = Field(
        FULL,
        requires="measures",
        choices=(FULL, HALF, SHOWN),
        choice_labels={
            FULL: Text("As much as the rest", "Như các phần khác"),
            HALF: Text("Half as much", "Một nửa"),
            SHOWN: Text("Shown, does not count", "Chỉ hiện, không tính"),
        },
        title=Text("How much Pace counts", "Pace được tính bao nhiêu"),
        description=Help(
            what=Text(
                "Pace compares your time and your pauses with the actor's.",
                "Pace so thời gian và các chỗ dừng của bạn với diễn viên.",
            ),
            why=Text(
                "Let it count less while you work on the words and their sounds.",
                "Cho nó tính ít hơn khi bạn đang tập trung vào từ và âm.",
            ),
            watch_out=Text(
                "Its limits were set with computer voices, not yet with learners: if it feels "
                "too strict, choose Half as much.",
                "Các mức của nó được đặt bằng giọng máy, chưa phải giọng người học: nếu thấy "
                "quá gắt, hãy chọn Một nửa.",
            ),
        ),
    )
    sounds: bool = Field(
        True,
        requires="measures",
        title=Text("Check my sounds too", "Kiểm tra cả các âm"),
        description=Help(
            what=Text(
                "Compares the sounds of each word you said with how it should sound.",
                "So các âm của từng từ bạn nói với cách nó nên được đọc.",
            ),
            why=Text(
                "A speech model understands “ship” for “sheep”; this hears the difference.",
                "Model giọng nói vẫn hiểu “ship” khi bạn định nói “sheep”; phần này nghe ra "
                "chỗ khác nhau.",
            ),
            watch_out=Text(
                "A model hears it and can be wrong, so its number is marked ~.",
                "Do model nghe nên có thể sai, vì vậy con số có dấu ~.",
            ),
        ),
    )
    sounds_model: str = Field(
        "",
        requires="sounds",
        renders_as="model_source",
        model_kind="phonemes",
        provider_key="sounds_provider",
        mode_key="sounds_mode",
        title=Text("Model that hears sounds", "Model nghe âm"),
        description=Help(
            what=Text(
                "wav2vec2-phonemes-large on one of your omnia-infer endpoints.",
                "wav2vec2-phonemes-large trên một endpoint omnia-infer của bạn.",
            ),
            why=Text(
                "It hears sounds, not words. With none chosen, the card leaves Sounds out.",
                "Nó nghe âm chứ không nghe từ. Chưa chọn thì thẻ không có mục Sounds.",
            ),
            watch_out=Text(
                "Your recording goes to that endpoint.",
                "Bản thu của bạn được gửi tới endpoint đó.",
            ),
        ),
    )
    #: The other two halves of :attr:`sounds_model`'s choice, saved with it.
    sounds_provider: str = Field("")
    sounds_mode: str = Field("")

    @property
    def pace_counts(self) -> float:
        """:attr:`pace_weight` as a number; one this build does not know counts in full."""
        return _PACE_COUNTS.get(self.pace_weight, 1.0)

    @property
    def hears_sounds(self) -> bool:
        """Whether a sounds model is to hear a take."""
        return self.measures and self.sounds and bool(self.sounds_model)

    def on_page(self, *, records: bool) -> dict[str, Any]:
        """What the card's page is told (a template contract). ``records``: Voice Answer can."""
        return {
            "ipa": self.ipa,
            "records": records,
            "measures": self.measures,
            "well": self.well_from,
        }


class SceneShadowingSettings(PersistedModel):
    """Shadowing's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=SceneShadowingNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its lines are recorded, and what is shown of one.",
                "Theo từng note type: có thu câu nói không, và hiện gì về câu đó.",
            ),
            why=Text(
                "Each note type keeps its own.",
                "Mỗi note type giữ cài đặt riêng của nó.",
            ),
        ),
    )

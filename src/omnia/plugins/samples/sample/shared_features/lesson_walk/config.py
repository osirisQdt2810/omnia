"""Idea by Idea's settings, for each note type: on or off, what grades the card, the opening.

How long an idea waits, whether it is heard, what a wrong answer does and how it is graded are
Auto Flip's, Voice Answer's and Answer Grading's settings for the card, so nothing is set twice.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.language.i18n import Help, Text
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    AVERAGE,
    LOWEST,
    SHARE,
    WORDS,
)

#: When what is said before the first idea is played.
ALWAYS = "always"
FIRST = "first"
NEVER = "never"

ON_THE_CARD = Group(Text("On the card", "Trên thẻ"), requires="enabled")
FINE_TUNING = Group(Text("Fine tuning", "Tinh chỉnh"), requires="enabled")


def _share(default: float, least: float, title: Text, about: Help) -> Any:
    """A share of an answer that decides what the learner is told of it. Drawn only on a note
    type whose sample names it (``where_declared``): only its cards count it."""
    return Field(
        default,
        ge=least,
        le=1.0,
        step=0.05,
        format="percent",
        section=FINE_TUNING,
        where_declared=True,
        title=title,
        description=about,
    )


class LessonWalkNoteType(PersistedModel):
    """One entry of ``[lesson_walk] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Work idea by idea", "Chạy theo từng ý"),
        description=Help(
            what=Text(
                "Auto Flip, Voice Answer and Answer Grading work on each idea in turn.",
                "Auto Flip, Voice Answer và Answer Grading chạy lần lượt cho từng ý.",
            ),
            why=Text(
                "One card asks a whole lesson, and still times, hears and grades every answer.",
                "Một thẻ hỏi cả bài, mà vẫn tính giờ, nghe và chấm từng câu trả lời.",
            ),
            example=Text(
                "Five gaps: each one is timed, heard and graded before the next is asked.",
                "Năm chỗ trống: mỗi chỗ được tính giờ, nghe và chấm rồi mới hỏi chỗ sau.",
            ),
            watch_out=Text(
                "Off: the card still works by hand, and the button you press grades it.",
                "Tắt: thẻ vẫn dùng được bằng tay, và nút bạn nhấn chấm điểm thẻ.",
            ),
        ),
    )
    # Plain strings (ADR-010): a value this build does not know reads as the default.
    grade_by: str = Field(
        LOWEST,
        section=ON_THE_CARD,
        choices=(LOWEST, AVERAGE, SHARE, WORDS),
        choice_labels={
            LOWEST: Text("The lowest idea", "Ý thấp nhất"),
            AVERAGE: Text("The average", "Trung bình"),
            SHARE: Text("The share right", "Tỉ lệ đúng"),
            WORDS: Text("The share of words", "Tỉ lệ từ"),
        },
        choice_help={
            LOWEST: Text(
                "One idea missed brings the card back", "Sai một ý là thẻ quay lại"
            ),
            AVERAGE: Text(
                "A slip among good answers passes",
                "Một lỗi giữa nhiều ý tốt thì bỏ qua",
            ),
            SHARE: Text(
                "4 of 5 right is graded as 80%", "Đúng 4 trên 5 ý được chấm như 80%"
            ),
            WORDS: Text(
                "For lines you write down: 15 of 16 words is 94%",
                "Cho câu bạn chép lại: đúng 15 trên 16 từ là 94%",
            ),
        },
        title=Text("What grades the card", "Thẻ được chấm theo"),
        description=Help(
            what=Text(
                "How its ideas' grades become the card's one grade.",
                "Điểm của các ý thành một điểm của thẻ ra sao.",
            ),
            why=Text(
                "The lowest idea brings a lesson back until all of it is right. The other two "
                "let a small slip pass, so long lessons come back less often.",
                "Ý thấp nhất khiến bài quay lại cho đến khi đúng hết. Hai cách kia bỏ qua một "
                "lỗi nhỏ, nên bài dài quay lại ít hơn.",
            ),
            example=Text(
                "Five gaps, four Good and one Again. Lowest: Again. Average: Good. Share: 80% "
                "right, graded by Answer Grading's marks for a choice.",
                "Năm chỗ trống, bốn Good và một Again. Thấp nhất: Again. Trung bình: Good. Tỉ "
                "lệ: đúng 80%, chấm theo các mốc của Answer Grading cho câu chọn.",
            ),
            watch_out=Text(
                "The two shares need Answer Grading on: without it, the button you press decides.",
                "Hai tỉ lệ cần Answer Grading đang bật: nếu không, nút bạn nhấn quyết định.",
            ),
        ),
    )
    opening: str = Field(
        ALWAYS,
        section=ON_THE_CARD,
        choices=(ALWAYS, FIRST, NEVER),
        choice_labels={
            ALWAYS: Text("Every time", "Mọi lần"),
            FIRST: Text("First time only", "Chỉ lần đầu"),
            NEVER: Text("When I press play", "Khi tôi nhấn phát"),
        },
        choice_help={
            ALWAYS: Text("As in the test", "Như trong bài thi"),
            FIRST: Text(
                "A card seen before goes to its question in 3 s",
                "Thẻ đã gặp vào câu hỏi sau 3 giây",
            ),
            NEVER: Text(
                "The words stay on the card to read", "Lời vẫn có trên thẻ để đọc"
            ),
        },
        title=Text("Play the opening", "Phát lời mở đầu"),
        description=Help(
            what=Text(
                "The words of the teacher, examiner or narrator before the first idea.",
                "Lời của giáo viên, giám khảo hay người dẫn, trước ý đầu tiên.",
            ),
            why=Text(
                "You need them once; on later reviews they are time you wait.",
                "Bạn cần nghe chúng một lần; ở các lần ôn sau, đó là thời gian chờ.",
            ),
            example=Text(
                "Only the first time: a new card opens with the examiner's greeting, and its "
                "next review goes to the first question after three seconds.",
                "Chỉ lần đầu: thẻ mới mở bằng lời chào của giám khảo, còn lần ôn sau thì vào "
                "câu hỏi đầu tiên sau ba giây.",
            ),
            details=Text(
                "Not played, the words still stand on the card, and its play button plays them.",
                "Khi không phát, lời đó vẫn có trên thẻ, và nút phát của thẻ sẽ phát chúng.",
            ),
        ),
    )

    short_share: float = _share(
        0.6,
        0.2,
        Text("Too short under", "Quá ngắn khi dưới"),
        Help(
            what=Text(
                "An answer under this share of its usual length is Hard at most, whatever is "
                "ticked.",
                "Câu trả lời ngắn hơn tỉ lệ này so với độ dài thường có thì cao nhất là Hard, dù "
                "được đánh dấu gì.",
            ),
            why=Text(
                "Lower forgives short answers; higher makes you write, or talk, more.",
                "Thấp hơn thì dễ với câu ngắn; cao hơn thì buộc bạn viết hay nói nhiều hơn.",
            ),
            example=Text(
                "At 60%, a paragraph of about 100 words needs 60; the two-minute talk starts at "
                "50%, one minute.",
                "Ở 60%, một đoạn khoảng 100 từ cần 60 từ; bài nói hai phút đặt sẵn 50%, tức một "
                "phút.",
            ),
        ),
    )
    copied_share: float = _share(
        0.6,
        0.3,
        Text("Counts as copied from", "Tính là chép đề từ"),
        Help(
            what=Text(
                "An introduction with this share of its words copied from the task in one run is "
                "Hard at most.",
                "Mở bài có tỉ lệ từ này chép liền một mạch từ đề thì cao nhất là Hard.",
            ),
            why=Text(
                "Examiners do not count copied words. Lower is stricter; higher forgives more.",
                "Giám khảo không tính phần chép. Thấp hơn thì chặt hơn; cao hơn thì dễ hơn.",
            ),
            example=Text(
                "At 60%, 12 of 20 words copied is told as copied; 10 of 20 is not.",
                "Ở 60%, chép 12 trên 20 từ là bị báo; 10 trên 20 thì không.",
            ),
        ),
    )
    suggest_good_from: float = _share(
        0.9,
        0.3,
        Text("Suggest Good from", "Gợi ý Good từ"),
        Help(
            what=Text(
                "From this share of a scene's words right, the back suggests Good.",
                "Từ tỉ lệ từ đúng này của cảnh, mặt sau gợi ý Good.",
            ),
            why=Text(
                "Lower lets a fast scene go sooner; higher keeps it coming back.",
                "Thấp hơn thì cảnh nói nhanh sớm được qua; cao hơn thì cảnh quay lại nhiều hơn.",
            ),
            example=Text(
                "At 90%, 45 of 50 words right suggests Good.",
                "Ở 90%, đúng 45 trên 50 từ thì gợi ý Good.",
            ),
        ),
    )
    suggest_hard_from: float = _share(
        0.7,
        0.1,
        Text("Suggest Hard from", "Gợi ý Hard từ"),
        Help(
            what=Text(
                "From this share the back suggests Hard; below it, Again.",
                "Từ tỉ lệ này mặt sau gợi ý Hard; dưới đó là Again.",
            ),
            why=Text(
                "It is where a scene counts as forgotten.",
                "Đây là mốc một cảnh bị coi là đã quên.",
            ),
            example=Text(
                "At 70%, 34 of 50 words right suggests Again.",
                "Ở 70%, đúng 34 trên 50 từ thì gợi ý Again.",
            ),
        ),
    )

    def tuning(self) -> dict[str, float]:
        """The shares the card's page counts by, each under the name the page knows it by (a
        template contract). Only those set or declared here: the page has its own otherwise.
        """
        names = {
            "short_share": "short",
            "copied_share": "copied",
            "suggest_good_from": "good",
            "suggest_hard_from": "hard",
        }
        return {
            name: getattr(self, key)
            for key, name in names.items()
            if key in self.__fields_set__
        }

    @property
    def grades_by(self) -> str:
        """:attr:`grade_by`, as this build knows it."""
        return self.grade_by if self.grade_by in (AVERAGE, SHARE, WORDS) else LOWEST

    def opens(self, reps: int) -> bool:
        """Whether the opening plays by itself on a card answered ``reps`` times before."""
        return self.opening != NEVER and not (self.opening == FIRST and reps > 0)


class LessonWalkSettings(PersistedModel):
    """Idea by Idea's section: its note types, each with its own toggle."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=LessonWalkNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its lesson cards are worked through idea by idea.",
                "Theo từng note type: thẻ bài học của nó có chạy theo từng ý không.",
            ),
            why=Text(
                "Each note type keeps its own switch.",
                "Mỗi note type giữ công tắc riêng của nó.",
            ),
        ),
    )

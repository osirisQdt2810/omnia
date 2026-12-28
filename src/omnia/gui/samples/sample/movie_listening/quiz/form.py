"""What older scenes lack and which of it is wanted (:class:`CompletingForm`). Pure."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.language.i18n import t
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
    Completed,
    OlderScene,
)
from omnia.plugins.samples.sample.movie_listening.scene.writing import QuestionWriter

#: What can be ticked.
IPA, QUESTIONS = "ipa", "questions"


class CompletingForm:
    """The two things a scene may get, each ticked when it is missing somewhere.

    Args:
        scenes: The scenes that lack something.
        no_model: Why no questions can be written, or ``""``: they can.
    """

    def __init__(self, scenes: Sequence[OlderScene], no_model: str = "") -> None:
        self.scenes = scenes
        self._no_model = no_model
        self._missing = {
            IPA: [scene for scene in scenes if "IPA" in scene.lacks],
            QUESTIONS: [scene for scene in scenes if scene.asks],
        }
        self._wanted = {what for what, lacking in self._missing.items() if lacking}
        if no_model:
            self._wanted.discard(QUESTIONS)

    def tick(self, what: str, on: bool) -> None:
        """Want ``what``, or not; questions nobody can write stay unticked."""
        if not on:
            self._wanted.discard(what)
        elif self._missing.get(what) and not (what == QUESTIONS and self._no_model):
            self._wanted.add(what)

    def wants(self, what: str) -> bool:
        """Whether ``what`` is ticked."""
        return what in self._wanted

    @staticmethod
    def requests(scenes: Sequence[OlderScene]) -> int:
        """About how many requests the questions of ``scenes`` take: a film's go together."""
        films: dict[tuple[str, str], int] = {}
        for scene in scenes:
            films[scene.note_type, scene.film] = (
                films.get((scene.note_type, scene.film), 0) + 1
            )
        return sum(-(-count // QuestionWriter.BATCH) for count in films.values())

    def payload(self) -> dict[str, Any]:
        """The step's state."""
        ipa, asked = self._missing[IPA], self._missing[QUESTIONS]
        ticks = []
        if ipa:
            ticks.append(
                {
                    "name": IPA,
                    "title": t("IPA under each line", "IPA dưới mỗi câu"),
                    "hint": t(
                        "Scenes: {count}. From a dictionary, at once",
                        "Số cảnh: {count}. Lấy từ từ điển, có ngay",
                        count=len(ipa),
                    ),
                    "on": self.wants(IPA),
                    "off": False,
                }
            )
        if asked:
            ticks.append(
                {
                    "name": QUESTIONS,
                    "title": t(
                        "Questions for Quiz, and one to open Chat with",
                        "Câu hỏi cho Quiz, và câu mở đầu cho Chat",
                    ),
                    "hint": t(
                        "Scenes: {count}. Requests to your text model: about {requests}",
                        "Số cảnh: {count}. Số lượt gọi model văn bản: khoảng {requests}",
                        count=len(asked),
                        requests=self.requests(asked),
                    ),
                    "on": self.wants(QUESTIONS),
                    "off": bool(self._no_model),
                }
            )
        return {
            "head": self._head(),
            "ticks": ticks,
            "problem": self._no_model if asked else "",
            "note": (
                t(
                    "Only empty fields are filled. Your lines, your corrections and your "
                    "reviews stay as they are, and one Undo takes it back.",
                    "Chỉ điền các field còn trống. Lời thoại, chỗ bạn đã sửa và lịch ôn giữ "
                    "nguyên, và một lần Undo là hoàn tác hết.",
                )
                if self.scenes
                else ""
            ),
            "ready": bool(self._wanted),
        }

    def _head(self) -> str:
        if not self.scenes:
            return t(
                "Every scene has what the card can show. There is nothing to do.",
                "Mọi cảnh đã có đủ những gì thẻ cần. Không có gì phải làm.",
            )
        return t(
            "Your older scenes can get what the card shows now",
            "Các cảnh cũ có thể có thêm những gì thẻ hiện nay hiển thị",
        )

    @staticmethod
    def told(done: Completed) -> list[str]:
        """How it went: the outcome first, then what is left and why."""
        parts = [
            t(
                "Scenes completed: {count}.",
                "Số cảnh đã bổ sung: {count}.",
                count=len(done.values),
            )
        ]
        if done.without:
            parts.append(
                t(
                    "{count} got no questions: none the model wrote were good enough. Try "
                    "again, or choose a stronger model in Scene Quiz.",
                    "{count} cảnh chưa có câu hỏi: model chưa viết được câu nào đủ tốt. Hãy "
                    "thử lại, hoặc chọn model mạnh hơn trong Scene Quiz.",
                    count=done.without,
                )
            )
        if done.problem:
            parts.append(
                t(
                    "It ended early: {error}",
                    "Kết thúc sớm: {error}",
                    error=done.problem,
                )
            )
        return parts

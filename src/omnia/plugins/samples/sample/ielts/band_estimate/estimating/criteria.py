"""The criteria an exam answer is estimated on: :class:`CriteriaSet` (pure).

What each criterion asks is in Omnia's own short words, never the test's published descriptors.
A criterion a text cannot show is kept in the set with why (:attr:`Criterion.unjudged`): it is
drawn as not judged, never asked of the model and never counted in the overall band.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

from omnia.core.language.i18n import Text


@dataclass(frozen=True)
class Criterion:
    """One criterion of a skill.

    Attributes:
        key: What the model's reply calls it.
        name: What the learner reads (the test's own name, the same in every language).
        asks: What it looks at, for the request.
        unjudged: Why a text cannot be judged on it (None: it can).
        note: What the learner should know about its band (None: nothing).
    """

    key: str
    name: Text
    asks: str
    unjudged: Optional[Text] = None
    note: Optional[Text] = None


_TASK_RESPONSE = Criterion(
    "task",
    Text("Task Response", "Task Response"),
    "answers every part of the question, holds a clear position, and supports its ideas",
)
_TASK_ACHIEVEMENT = Criterion(
    "task",
    Text("Task Achievement", "Task Achievement"),
    "gives an overview, picks out the key features and reports them accurately, as far as "
    "the reference answer shows what they are",
    note=Text(
        "The figure itself was not seen, only the note's model answer.",
        "AI không nhìn thấy biểu đồ, chỉ đọc bài mẫu của note.",
    ),
)
_COHERENCE = Criterion(
    "cc",
    Text("Coherence and Cohesion", "Coherence and Cohesion"),
    "orders its ideas logically, one main idea a paragraph, with natural linking and clear "
    "reference",
)
_VOCABULARY = Criterion(
    "lr",
    Text("Lexical Resource", "Lexical Resource"),
    "uses a wide and precise range of words, with natural collocations and few wrong words",
)
_GRAMMAR = Criterion(
    "gra",
    Text("Grammatical Range and Accuracy", "Grammatical Range and Accuracy"),
    "uses a range of sentence structures, and how many sentences are free of error",
)
_FLUENCY = Criterion(
    "fc",
    Text("Fluency and Coherence", "Fluency and Coherence"),
    "develops each answer at length, stays on the question and links ideas; judge what is "
    "said, not how fast",
    note=Text(
        "The least certain of these: a transcript shows no pauses and no speed.",
        "Kém chắc chắn nhất: bản chép lời không cho thấy chỗ ngắt và tốc độ nói.",
    ),
)
_PRONUNCIATION = Criterion(
    "pron",
    Text("Pronunciation", "Pronunciation"),
    "",
    unjudged=Text(
        "Not judged: a transcript carries no sound.",
        "Không chấm: bản chép lời không có âm thanh.",
    ),
)


@dataclass(frozen=True)
class CriteriaSet:
    """The criteria of one exam answer, in the order the test lists them.

    Attributes:
        skill: What the request calls the test (``Writing Task 1``, ``Speaking``).
        criteria: All of them, the ones not judged too.
    """

    skill: str
    criteria: tuple[Criterion, ...]

    @classmethod
    def writing(cls, task: int, has_reference: bool) -> CriteriaSet:
        """A Writing task's: Task 1 is judged on its content only beside a model answer,
        since a text model cannot see the figure."""
        first = _TASK_RESPONSE
        if task == 1:
            first = _TASK_ACHIEVEMENT
            if not has_reference:
                first = replace(
                    first,
                    note=None,
                    unjudged=Text(
                        "Not judged: the figure cannot be seen, and this note has no "
                        "model answer.",
                        "Không chấm: AI không nhìn thấy biểu đồ, và note này không có bài "
                        "mẫu.",
                    ),
                )
        return cls(
            f"Writing Task {1 if task == 1 else 2}",
            (first, _COHERENCE, _VOCABULARY, _GRAMMAR),
        )

    @classmethod
    def speaking(cls) -> CriteriaSet:
        """A Speaking test's, from its transcript: all but Pronunciation."""
        return cls("Speaking", (_FLUENCY, _VOCABULARY, _GRAMMAR, _PRONUNCIATION))

    def judged(self) -> tuple[Criterion, ...]:
        """The criteria the model is asked for."""
        return tuple(c for c in self.criteria if c.unjudged is None)

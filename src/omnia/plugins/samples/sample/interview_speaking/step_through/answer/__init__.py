"""What a long answer is made of: the parts it is asked in.

- ``parts``: :class:`AnswerParts` and its :class:`Part`, split from Parts or a long Answer.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.samples.sample.interview_speaking.step_through.answer.parts import (
    CHUNK_WORDS,
    LONG_ANSWER_WORDS,
    WHOLE_FORMATS,
    AnswerParts,
    Part,
)

__all__ = [
    "CHUNK_WORDS",
    "LONG_ANSWER_WORDS",
    "WHOLE_FORMATS",
    "AnswerParts",
    "Part",
]

"""A transcript that repeats its prompt is the prompt, not the answer (:class:`PromptEcho`, pure).

Whisper reads a prompt as the text spoken just before the audio, and on a faint or noisy take it
can write the prompt back: "pounce" said far from a Bluetooth headset's microphone came back as
"The cat was hiding in the bushes, ready to attack someone or something, after waiting to attack
them The cat was… attack him", Light's own context, and was graded as the answer. Such a
transcript is thrown away and the take heard again without the prompt (ADR-117).

A transcript echoes its prompt when it holds :data:`ECHO_RUN` of the prompt's words in a row, or
:data:`ECHO_SHARE` of them in order. The answer's own words are left out of the prompt first: a
prompt that names the answer (Full, Sound-alikes) is said back by a learner who answers right,
which is no echo. A prompt of fewer than :data:`ECHO_RUN` other words is never judged.

Word list's prompt has only four other words, chosen to be unlike the answer, so nobody who
answers says one: there a single one in the transcript is the list written back
(:class:`ListEcho`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

#: This many prompt words in a row in a transcript make it an echo.
ECHO_RUN = 6
#: This share of the prompt's words, in order, in a transcript make it an echo.
ECHO_SHARE = 0.6
_WORD = re.compile(r"\w+(?:['’]\w+)*")


class PromptEcho:
    """Tells whether a transcript repeats a prompt (see the module docstring).

    Args:
        prompt: The prompt the speech model was sent.
        answers: The card's accepted answers, whose words are not the prompt's own.
    """

    def __init__(self, prompt: str, answers: Iterable[str] = ()) -> None:
        own = {word for answer in answers for word in _words(answer)}
        self._words = [word for word in _words(prompt) if word not in own]

    def repeats(self, transcript: str) -> bool:
        """Whether ``transcript`` is an echo of the prompt rather than an answer."""
        prompt = self._words
        if len(prompt) < ECHO_RUN:
            return False
        heard = _words(transcript)
        run, in_order = _overlaps(prompt, heard)
        return run >= ECHO_RUN or in_order >= ECHO_SHARE * len(prompt)


class ListEcho(PromptEcho):
    """Tells whether a transcript repeats a word list: it holds any word of the list that is
    not the answer's own (see the module docstring)."""

    def repeats(self, transcript: str) -> bool:
        return not set(self._words).isdisjoint(_words(transcript))


def _words(text: str) -> list[str]:
    return [word.lower() for word in _WORD.findall(text or "")]


def _overlaps(prompt: list[str], heard: list[str]) -> tuple[int, int]:
    """The longest run of ``prompt`` words found in a row in ``heard``, and how many
    ``prompt`` words ``heard`` holds in order (the longest common subsequence)."""
    longest = 0
    run_row = [0] * (len(heard) + 1)
    lcs_row = [0] * (len(heard) + 1)
    for word in prompt:
        run_next = [0] * (len(heard) + 1)
        lcs_next = [0] * (len(heard) + 1)
        for at, other in enumerate(heard, start=1):
            if word == other:
                run_next[at] = run_row[at - 1] + 1
                longest = max(longest, run_next[at])
                lcs_next[at] = lcs_row[at - 1] + 1
            else:
                lcs_next[at] = max(lcs_row[at], lcs_next[at - 1])
        run_row, lcs_row = run_next, lcs_next
    return longest, lcs_row[-1]

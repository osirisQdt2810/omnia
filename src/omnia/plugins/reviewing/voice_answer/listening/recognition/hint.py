"""The prompt that biases speech recognition toward a card's expected answer (pure).

A word said on its own has no context, so Whisper guesses a more common word: "surf" comes back
as "Stove". Whisper reads a prompt (``initial_prompt``) as the text that came before the audio,
and leans toward the words in it. :class:`RecognitionHint` builds that prompt from the card:
always the expected answer alone, whole, for a word and a sentence alike, in a fixed frame
(:data:`PROMPT_TEMPLATE`)::

    English vocabulary practice. Expected answer: surf.

The prompt stays within :data:`MAX_PROMPT_CHARS`, inside the window Whisper reads (a longer
answer is cut at a word). Grading's transcription sends it while "Bias recognition toward the
expected answer" (``bias_recognition``) is on; a prompt can lead Whisper astray, down to an
empty transcript, so a prompted result that is empty or less sure than
:data:`CONFIDENCE_FLOOR` is heard again without the prompt and the better one is kept
(:meth:`RecognitionHint.transcribe`). The Pronunciation check sends the same prompt while its
own "Hint the expected answer" is ticked, whatever grading does.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.contract import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.cards import LANGUAGE_LABELS

if TYPE_CHECKING:
    # Only the annotation: the settings model imports the Recognition fields.
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

logger = get_logger("voice_answer")

#: The prompt's words: ``{language}`` is the answer's language name (or nothing), ``{answer}``
#: the expected answer.
PROMPT_TEMPLATE = "{language} vocabulary practice. Expected answer: {answer}."
#: A prompted transcript less sure than this (or empty) is heard again without the prompt: a
#: prompt can lead Whisper to write nothing ("surf" came back empty, at 0.03).
CONFIDENCE_FLOOR = 0.15
#: The longest prompt. Whisper reads the last 224 tokens of a prompt and drops the start of a
#: longer one; at two characters a token (a language with diacritics takes more tokens than
#: English's four characters), 450 characters stays inside it, frame included.
MAX_PROMPT_CHARS = 450
#: The most words an answer may have to be logged as itself (a longer one is a sentence).
MAX_WORD_ANSWER_WORDS = 3

_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class RecognitionHint:
    """What the speech model is told before it hears an answer.

    Attributes:
        expected: The expected answer, as one line of plain text (``""``: none).
        language: The answer's language code (``""``: not set).
        biased: Whether grading's transcription sends the prompt ("Bias recognition toward
            the expected answer").
    """

    expected: str = ""
    language: str = ""
    biased: bool = True

    @classmethod
    def for_card(
        cls, settings: VoiceAnswerSettings, expected: str, language: str = ""
    ) -> RecognitionHint:
        """The hint for a card whose answer is ``expected``, in ``language``.

        Args:
            settings: Voice Answer's settings (``bias_recognition``).
            expected: The answer the card expects (the typing box's, or the model answer).
            language: The answer's language code.
        """
        return cls(_one_line(expected), language, bool(settings.bias_recognition))

    @property
    def prompt(self) -> str:
        """The prompt naming the expected answer, or ``""`` when there is none to name."""
        answer = self.expected.rstrip(".!?;:,")
        if not answer:
            return ""
        frame = len(self._render(""))
        if frame + len(answer) > MAX_PROMPT_CHARS:
            answer = _fit(answer, MAX_PROMPT_CHARS - frame)
            if not answer:
                return ""
        return self._render(answer)

    @property
    def summary(self) -> str:
        """What grading's prompt names, for the log: a short answer itself, never a sentence."""
        if not (self.biased and self.prompt):
            return "none"
        words = len(self.expected.split())
        if words > MAX_WORD_ANSWER_WORDS:
            return f"a sentence answer of {words} words"
        return f"expected {self.expected!r}"

    def transcribe(
        self, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> Transcript:
        """``audio`` heard for grading: with the prompt while :attr:`biased`.

        Blocking: off the Qt thread. A prompted transcript that is empty, or less sure than
        :data:`CONFIDENCE_FLOOR`, is heard once more without the prompt, and the transcript
        that scores higher (words first, then confidence; a tie keeps the prompted one) is
        kept. Without a prompt, or unbiased, ``audio`` is heard once, plainly.
        """
        prompt = self.prompt if self.biased else ""
        if not prompt:
            return stt.transcribe(audio, mime="audio/wav", language=language)
        prompted = stt.with_prompt(prompt).transcribe(
            audio, mime="audio/wav", language=language
        )
        if _score(prompted) >= (True, CONFIDENCE_FLOOR):
            return prompted
        plain = stt.transcribe(audio, mime="audio/wav", language=language)
        kept_plain = _score(plain) > _score(prompted)
        logger.info(
            "voice_answer: the prompted transcript was weak (%s); kept the %s one (%s)",
            _strength(prompted),
            "plain" if kept_plain else "prompted",
            _strength(plain),
        )
        return plain if kept_plain else prompted

    def _render(self, answer: str) -> str:
        """:data:`PROMPT_TEMPLATE` with the language and ``answer`` filled in."""
        name = str(LANGUAGE_LABELS.get(self.language, "")) if self.language else ""
        text = _one_line(
            PROMPT_TEMPLATE.replace("{language}", name).replace("{answer}", answer)
        )
        return text[:1].upper() + text[1:]


def _score(transcript: Transcript) -> tuple[bool, float]:
    """How good a transcript is: whether it has words, then its confidence (unknown: 1.0)."""
    confidence = transcript.confidence
    return bool(transcript.text.strip()), 1.0 if confidence is None else confidence


def _strength(transcript: Transcript) -> str:
    """A transcript's strength for the log, never its words."""
    words = "words" if transcript.text.strip() else "empty"
    return f"{words}, confidence {transcript.confidence}"


def _one_line(text: str) -> str:
    """``text`` with every run of white space (line breaks too) made one space."""
    return _SPACES.sub(" ", text or "").strip()


def _fit(text: str, room: int) -> str:
    """``text``, cut at a word to at most ``room`` characters (``""``: no word fits)."""
    if len(text) <= room:
        return text
    if room <= 0:
        return ""
    return text[:room].rsplit(" ", 1)[0].rstrip(" ,;:")

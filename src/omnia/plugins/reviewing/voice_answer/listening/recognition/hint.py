"""The prompt that biases speech recognition toward a card's expected answer (pure).

A word said on its own has no context, so Whisper guesses a more common word: "surf" comes back
as "Stove". Whisper reads a prompt (``initial_prompt``) as the text that came before the audio,
and leans toward the words in it. :class:`RecognitionHint` builds that prompt from the card and
Voice Answer's Recognition settings, which decide everything about it:

* **what to send** (``recognition_content``): the expected answer only; the answer and, for a
  word or a phrase of up to :data:`MAX_WORD_ANSWER_WORDS` words, the card's example sentence
  (the default); or that, plus the whole expected sentence for an answer longer than a phrase
  (otherwise a sentence answer is sent no prompt);
* **the template** (``recognition_template``): the prompt's words, with ``{answer}``,
  ``{example}`` (``Example: …``, or nothing) and ``{language}`` filled in (:data:`DEFAULT_TEMPLATE`)::

      English vocabulary practice. Expected answer: surf. Example: They surf every morning.

  A word's prompt stays within :data:`MAX_WORD_PROMPT_CHARS` (the example is shortened to fit,
  or left out); a sentence's within :data:`MAX_SENTENCE_PROMPT_CHARS`, inside the prompt window
  Whisper reads (the sentence is cut at a word);
* **the retry** (``recognition_retry``, ``recognition_floor``): a prompt can lead Whisper astray,
  down to an empty transcript, so a weak prompted result is heard again without the prompt and
  the better one is kept (:meth:`RecognitionHint.transcribe`);
* **the scope** (``recognition_in_grading``, ``recognition_in_check``): whether grading's
  transcription and the Pronunciation check's are prompted.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.base import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.cards import LANGUAGE_LABELS
from omnia.plugins.reviewing.voice_answer.matching.reference import field_text

if TYPE_CHECKING:
    # Only the annotation: the settings model imports this module's choices.
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

logger = get_logger("voice_answer")

#: What a prompt names (``recognition_content``): the answer; the answer and a word's example;
#: or both, plus the whole expected sentence of a sentence answer.
ANSWER = "answer"
ANSWER_EXAMPLE = "answer_example"
SENTENCE = "sentence"
CONTENTS = (ANSWER, ANSWER_EXAMPLE, SENTENCE)
#: The prompt's words (``recognition_template``) until the learner writes their own.
DEFAULT_TEMPLATE = (
    "{language} vocabulary practice. Expected answer: {answer}. {example}"
)
#: A prompted transcript less sure than this is heard again without the prompt, by default: a
#: prompt can lead Whisper to write nothing ("surf" came back empty, at 0.03).
CONFIDENCE_FLOOR = 0.15
#: The most words an answer may have to be prompted as a word (with the card's example).
MAX_WORD_ANSWER_WORDS = 3
#: The longest prompt for a word: a frame, the word and an example are plenty.
MAX_WORD_PROMPT_CHARS = 200
#: The longest prompt for a sentence. Whisper reads the last 223 tokens of a prompt and drops
#: the start of a longer one; at two characters a token (a language with diacritics takes more
#: tokens than English's four characters), 450 characters stays inside it, frame included.
MAX_SENTENCE_PROMPT_CHARS = 450
#: An example shorter than this, once cut to fit, is left out: a fragment helps nobody.
_MIN_EXAMPLE_CHARS = 12
#: The field names (letters only, lower case) that hold a card's example or context sentence.
EXAMPLE_FIELDS = (
    "example",
    "examples",
    "examplesentence",
    "sentence",
    "context",
    "contextsentence",
    "usage",
)

_NOT_A_LETTER = re.compile(r"[^a-z]+")
_CLOZE = re.compile(r"\{\{c\d+::(.*?)(?:::[^}]*)?\}\}", re.DOTALL)
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True)
class RecognitionHint:
    """What the speech model is told before it hears an answer.

    Attributes:
        expected: The expected answer, as one line of plain text (``""``: none).
        example: The card's example sentence, as one line (``""``: none).
        language: The answer's language code (``""``: not set).
        content: What the prompt names, one of :data:`CONTENTS`.
        template: The prompt's words, with its placeholders (blank: :data:`DEFAULT_TEMPLATE`).
        retry: Whether a weak prompted transcript is heard again without the prompt.
        floor: The confidence under which a prompted transcript is weak.
        in_grading: Whether grading's transcription is prompted.
        in_check: Whether the Pronunciation check's transcriptions are prompted.
    """

    expected: str = ""
    example: str = ""
    language: str = ""
    content: str = ANSWER_EXAMPLE
    template: str = DEFAULT_TEMPLATE
    retry: bool = True
    floor: float = CONFIDENCE_FLOOR
    in_grading: bool = True
    in_check: bool = True

    @classmethod
    def for_card(
        cls,
        settings: VoiceAnswerSettings,
        expected: str,
        fields: Mapping[str, str],
        language: str = "",
    ) -> RecognitionHint:
        """The hint for a card whose answer is ``expected`` and whose note has ``fields``.

        Empty (no prompt anywhere) when "Bias recognition toward the expected answer" is off.
        A ``recognition_content`` this build does not know reads as the default (ADR-010).

        Args:
            settings: Voice Answer's settings (the Recognition section).
            expected: The answer the card expects (the typing box's, or the model answer).
            fields: The note's ``{field name: HTML}``; an example field among them is used.
            language: The answer's language code.
        """
        if not settings.bias_recognition:
            return cls()
        content = settings.recognition_content
        return cls(
            _one_line(expected),
            _example(fields, expected),
            language,
            content=content if content in CONTENTS else ANSWER_EXAMPLE,
            template=settings.recognition_template,
            retry=settings.recognition_retry,
            floor=settings.recognition_floor,
            in_grading=settings.recognition_in_grading,
            in_check=settings.recognition_in_check,
        )

    @property
    def is_sentence(self) -> bool:
        """Whether the answer is prompted as a sentence (longer than a word or short phrase)."""
        return len(self.expected.split()) > MAX_WORD_ANSWER_WORDS

    @property
    def prompt(self) -> str:
        """The prompt, or ``""`` when there is nothing to name (no answer, or a sentence answer
        under a content that sends none)."""
        if not self.expected or (self.is_sentence and self.content != SENTENCE):
            return ""
        limit = MAX_SENTENCE_PROMPT_CHARS if self.is_sentence else MAX_WORD_PROMPT_CHARS
        answer = self.expected.rstrip(".!?;:,")
        bare = self._render(answer, "")
        if len(bare) > limit:
            answer = _fit(answer, limit - (len(bare) - len(answer)), 1)
            bare = self._render(answer, "")
            if not answer or len(bare) > limit:
                return ""
        sends_example = self.content != ANSWER and not self.is_sentence
        if not (sends_example and self.example):
            return bare
        room = limit - len(self._render(answer, "x")) + 1
        example = _fit(self.example, room, _MIN_EXAMPLE_CHARS)
        return self._render(answer, example) if example else bare

    def check_prompt(self, heard_with: str) -> str:
        """The prompt the Pronunciation check sends for a take grading heard ``heard_with``.

        Grading's own when it was prompted (``""`` when its retry kept the plain transcript),
        so the check shows what grading heard; this hint's prompt when grading was not.
        """
        if not (self.in_check and self.prompt):
            return ""
        return heard_with if self.in_grading else self.prompt

    @property
    def summary(self) -> str:
        """What grading's prompt names, for the log: the expected word, never the card's
        sentences."""
        if not (self.in_grading and self.prompt):
            return "none"
        if self.is_sentence:
            return f"a sentence answer of {len(self.expected.split())} words"
        example = ", with an example" if self.example else ""
        return f"expected {self.expected!r}{example}"

    def transcribe(
        self, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> tuple[Transcript, str]:
        """``audio`` heard with the prompt, and the prompt the kept transcript was heard with.

        Blocking: off the Qt thread. With :attr:`retry`, a prompted transcript that is empty,
        or less sure than :attr:`floor`, is heard once more without the prompt, and the
        transcript that scores higher (words first, then confidence; a tie keeps the prompted
        one) is kept. Without a prompt, or out of grading's scope, ``audio`` is heard once,
        plainly.
        """
        prompt = self.prompt if self.in_grading else ""
        if not prompt:
            return stt.transcribe(audio, mime="audio/wav", language=language), ""
        prompted = stt.with_prompt(prompt).transcribe(
            audio, mime="audio/wav", language=language
        )
        if not self.retry or _score(prompted) >= (True, self.floor):
            return prompted, prompt
        plain = stt.transcribe(audio, mime="audio/wav", language=language)
        kept_plain = _score(plain) > _score(prompted)
        logger.info(
            "voice_answer: the prompted transcript was weak (%s); kept the %s one (%s)",
            _strength(prompted),
            "plain" if kept_plain else "prompted",
            _strength(plain),
        )
        return (plain, "") if kept_plain else (prompted, prompt)

    def _render(self, answer: str, example: str) -> str:
        """The template with its placeholders filled; other braces are left as written."""
        name = str(LANGUAGE_LABELS.get(self.language, "")) if self.language else ""
        text = self.template.strip() or DEFAULT_TEMPLATE
        for placeholder, value in (
            ("{language}", name),
            ("{answer}", answer),
            ("{example}", f"Example: {example}" if example else ""),
        ):
            text = text.replace(placeholder, value)
        text = _one_line(text)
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


def _example(fields: Mapping[str, str], expected: str) -> str:
    """The first example sentence among ``fields`` that is not the answer itself."""
    answer = _one_line(expected).casefold()
    for name, value in fields.items():
        if _NOT_A_LETTER.sub("", name.lower()) not in EXAMPLE_FIELDS:
            continue
        lines = field_text(_CLOZE.sub(r"\1", value or "")).splitlines()
        sentence = _one_line(lines[0]) if lines else ""
        if sentence and sentence.casefold() != answer:
            return sentence
    return ""


def _fit(text: str, room: int, least: int) -> str:
    """``text``, cut at a word to at most ``room`` characters; ``""`` if under ``least`` is left."""
    if len(text) <= room:
        return text
    cut = text[: max(room, 0)].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut if len(cut) >= least else ""

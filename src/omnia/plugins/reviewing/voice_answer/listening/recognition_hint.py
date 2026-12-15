"""The prompt that biases speech recognition toward a card's expected answer (pure).

A word said on its own has no context, so Whisper guesses a more common word: "surf" comes back
as "Stove". Whisper reads a prompt (``initial_prompt``) as the text that came before the audio,
and leans toward the words in it. :class:`RecognitionHint` builds that prompt from the card: a
short neutral frame and the expected answer, in one of two shapes:

* **a word** (or a phrase of up to :data:`MAX_WORD_ANSWER_WORDS` words): the card's example
  sentence is added when it has one, and the whole prompt stays within
  :data:`MAX_WORD_PROMPT_CHARS` (the example is shortened to fit, or left out)::

      English vocabulary practice. Expected word: surf. Example: They surf every morning.

* **a sentence**: the sentence itself is the context, cut at a word to
  :data:`MAX_SENTENCE_PROMPT_CHARS`, inside the prompt Whisper reads::

      English vocabulary practice. Expected answer: Training pays off in the long run.

A prompt can also lead Whisper astray, down to an empty transcript: :meth:`RecognitionHint.
transcribe` hears a weak prompted result again without the prompt and keeps the better one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.base import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.cards import LANGUAGE_LABELS
from omnia.plugins.reviewing.voice_answer.matching.reference import field_text

logger = get_logger("voice_answer")

#: A prompted transcript less sure than this is heard again without the prompt: a prompt can
#: lead Whisper to write nothing ("surf" came back empty, at 0.03).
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
    """

    expected: str = ""
    example: str = ""
    language: str = ""

    @classmethod
    def for_card(
        cls, expected: str, fields: Mapping[str, str], language: str = ""
    ) -> RecognitionHint:
        """The hint for a card whose answer is ``expected`` and whose note has ``fields``.

        Args:
            expected: The answer the card expects (the typing box's, or the model answer).
            fields: The note's ``{field name: HTML}``; an example field among them is used.
            language: The answer's language code.
        """
        return cls(_one_line(expected), _example(fields, expected), language)

    @property
    def is_sentence(self) -> bool:
        """Whether the answer is prompted as a sentence (longer than a word or short phrase)."""
        return len(self.expected.split()) > MAX_WORD_ANSWER_WORDS

    @property
    def prompt(self) -> str:
        """The prompt to send, or ``""`` when the card has no expected answer."""
        words = self.expected.split()
        if not words:
            return ""
        if self.is_sentence:
            head = f"{self._frame()} Expected answer: "
            return head + _fit(self.expected, MAX_SENTENCE_PROMPT_CHARS - len(head), 1)
        label = "Expected word" if len(words) == 1 else "Expected answer"
        prompt = f"{self._frame()} {label}: {self.expected.rstrip('.!?;:,')}."
        room = MAX_WORD_PROMPT_CHARS - len(prompt) - len(" Example: ")
        example = _fit(self.example, room, _MIN_EXAMPLE_CHARS)
        return f"{prompt} Example: {example}" if example else prompt

    @property
    def summary(self) -> str:
        """What the prompt names, for the log: the expected word, never the card's sentences."""
        if not self.prompt:
            return "none"
        if self.is_sentence:
            return f"a sentence answer of {len(self.expected.split())} words"
        example = ", with an example" if self.example else ""
        return f"expected {self.expected!r}{example}"

    def transcribe(
        self, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> tuple[Transcript, str]:
        """``audio`` heard with the prompt, and the prompt the kept transcript was heard with.

        Blocking: off the Qt thread. A prompted transcript that is empty, or less sure than
        :data:`CONFIDENCE_FLOOR`, is heard once more without the prompt, and the transcript
        that scores higher (words first, then confidence; a tie keeps the prompted one) is
        kept. Without a prompt, ``audio`` is heard once, plainly.
        """
        prompt = self.prompt
        if not prompt:
            return stt.transcribe(audio, mime="audio/wav", language=language), ""
        prompted = stt.with_prompt(prompt).transcribe(
            audio, mime="audio/wav", language=language
        )
        if _score(prompted) >= (True, CONFIDENCE_FLOOR):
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

    def _frame(self) -> str:
        """The neutral first sentence, naming the answer's language when it is set."""
        name = str(LANGUAGE_LABELS.get(self.language, "")) if self.language else ""
        return f"{name} vocabulary practice." if name else "Vocabulary practice."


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

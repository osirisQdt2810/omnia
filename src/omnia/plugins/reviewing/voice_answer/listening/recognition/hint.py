"""What the speech model is told before it hears an answer: the interface of every Bias recognition
(pure).

A word said on its own has no context, so Whisper guesses a more common word: "pounce" comes
back as "Pounds.". Whisper reads a prompt (``initial_prompt``) as the text spoken just before the
audio, and leans toward the words in it. Each level of "Bias recognition" (:mod:`.strength`) is one
:class:`RecognitionHint`: it builds its prompt as plain preceding text, no frame and no labels,
so it suits a word and a sentence on any note type, or sends none and checks after hearing.

:meth:`RecognitionHint.transcribe` hears one take and says what happened (:class:`Hearing`):
the transcript, the prompt sent, and a line for the panel when the level could not run as
itself on this card (it then runs as Off: no context to give, an answer of several words for
Sound-alikes; Lead-in with no sentence holding the answer runs as Light) or when a check changed
what was heard. A prompted result that is empty or less
sure than :data:`CONFIDENCE_FLOOR` is heard again without the prompt and the better one kept: a
prompt can lead Whisper astray, down to an empty transcript. One that repeats its prompt
(:class:`~.echo.PromptEcho`) is thrown away and the take heard again without it. Every prompt
stays within
:data:`MAX_PROMPT_CHARS`, inside the window Whisper reads, cut at a word.

The Pronunciation check is sent the expected answer as its prompt while its own "Hint the
expected answer" is ticked, whatever the level (:attr:`RecognitionHint.check_prompt`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.aids import HintAids
from omnia.plugins.reviewing.voice_answer.listening.recognition.echo import PromptEcho
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    NEEDS_PROMPT,
    OFF,
    PROMPTED,
    HintStrength,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule

logger = get_logger("voice_answer")

#: A prompted transcript less sure than this (or empty) is heard again without the prompt: a
#: prompt can lead Whisper to write nothing ("surf" came back empty, at 0.03).
CONFIDENCE_FLOOR = 0.15
#: The longest prompt. Whisper reads the last 224 tokens of a prompt and drops the start of a
#: longer one; at two characters a token (a language with diacritics takes more tokens than
#: English's four characters), 450 characters stays inside it.
MAX_PROMPT_CHARS = 450
#: The most words an answer may have to be logged as itself (a longer one is a sentence).
MAX_WORD_ANSWER_WORDS = 3

#: How an answer was accepted over what was heard (:attr:`Acceptance.by`): the Acoustic
#: check's word scores, or its phoneme scores (Scoring method By sounds).
ACOUSTIC_CHECK = "acoustic"
SOUNDS = "sounds"

#: What a level lacks when the card has no expected answer to hint with or weigh.
NO_ANSWER = Text(
    "Missing: this card has no expected answer.",
    "Thiếu: thẻ này không có đáp án.",
)

_SPACES = re.compile(r"\s+")
_END = ".!?;:,…"


@dataclass(frozen=True)
class HintCard:
    """What a hint reads of the card a take answers.

    Attributes:
        expected: The expected answer as written (several accepted answers one per line).
        language: The answer's language code (``""``: not set).
        key_phrases: The card's key phrases, in the note's order.
        context: Light's context: the card's Context fields as plain text (``""``: none).
        lead_ins: Lead-in's candidates: the card's Lead-in fields as plain text, in order.
        neighbours: Sound-alikes: how many words the answer is put among.
        accept_ratio: Acoustic check: how likely the answer must be next to what was heard.
        by_sounds: Acoustic check: the Scoring method is By sounds (a phoneme model's scores,
            under the same :attr:`accept_ratio`).
        sound_rule: Acoustic check: how a long answer's words are lined up with what was heard
            by sound (the card's Word match setting).
    """

    expected: str = ""
    language: str = ""
    key_phrases: tuple[str, ...] = ()
    context: str = ""
    lead_ins: tuple[str, ...] = ()
    neighbours: int = 3
    accept_ratio: float = 0.85
    by_sounds: bool = False
    sound_rule: SoundRule = DEFAULT_RULE

    @property
    def answers(self) -> tuple[str, ...]:
        """Each accepted answer on one line, without its end punctuation."""
        return tuple(
            line
            for line in (
                one_line(part).rstrip(_END) for part in self.expected.split("\n")
            )
            if line
        )

    @property
    def sentence(self) -> bool:
        """Whether an answer is a sentence: longer than :data:`MAX_WORD_ANSWER_WORDS` words."""
        return any(
            len(answer.split()) > MAX_WORD_ANSWER_WORDS for answer in self.answers
        )


@dataclass(frozen=True)
class Acceptance:
    """What a check after hearing changed: the answer accepted over what was heard.

    Attributes:
        heard: The transcript as the speech model wrote it.
        ratio: How likely the accepted text is next to what was heard (1.0: as likely).
        phrases: The key phrases accepted inside a longer answer; empty when the whole answer
            was.
        by: How: :data:`ACOUSTIC_CHECK` (word scores) or :data:`SOUNDS` (phoneme scores).
    """

    heard: str
    ratio: float
    phrases: tuple[str, ...] = ()
    by: str = ACOUSTIC_CHECK

    def payload(self) -> dict[str, object]:
        """``window.omniaVoice.acoustic``: what was heard, how likely, which phrases, and which
        check accepted it."""
        return {
            "heard": self.heard,
            "ratio": round(self.ratio, 3),
            "phrases": list(self.phrases),
            "by": self.by,
        }


@dataclass(frozen=True)
class Hearing:
    """One take as a hint heard it.

    Attributes:
        transcript: What is graded (a check may have accepted the answer over what was heard).
        prompt: The prompt the speech model was sent (``""``: none).
        note: A line for the panel: why the level did not run as itself on this card, or what
            a check accepted. None: nothing to say.
        acceptance: What a check after hearing accepted, when it did.
        told: The transcript was written with the prompt (False: no prompt was sent, or the
            take was heard again without it and that one kept).
    """

    transcript: Transcript
    prompt: str = ""
    note: Optional[Text] = None
    acceptance: Optional[Acceptance] = None
    told: bool = field(default=False, compare=False)


@dataclass(frozen=True)
class HintPrompt:
    """The prompt a level sends on one card, or why it sends none.

    Attributes:
        text: The prompt (``""``: none).
        note: Why the level does not run as itself here (``None``: it does).
    """

    text: str = ""
    note: Optional[Text] = None


class RecognitionHint(ABC):
    """One level of Bias recognition, for one card (see the module docstring).

    Args:
        card: What the hint reads of the card.
        aids: What it may ask beyond the speech model.
    """

    #: The level it implements (:data:`~.strength.STRENGTHS`).
    strength: ClassVar[str] = ""
    #: Its name in a line of the panel.
    label: ClassVar[Text] = Text("", "")  # i18n: keep (a subclass names itself)

    def __init__(self, card: HintCard, aids: Optional[HintAids] = None) -> None:
        self.card = card
        self.aids = aids or HintAids()

    def missing(self, speech_model: str) -> Optional[Text]:
        """What this level lacks to run as itself on the card, with ``speech_model``
        transcribing, named in one line (a model that reads no prompt, no Scoring model, no
        context, an answer of several words…); None: nothing. Never blocks: no server is asked.
        """
        if self.strength != OFF and not self.card.answers:
            return NO_ANSWER
        if self.strength in PROMPTED and not HintStrength.reads_prompt(speech_model):
            return NEEDS_PROMPT.format(model=speech_model)
        return self.lacks()

    def lacks(self) -> Optional[Text]:
        """What the card or the aids lack for this level, beyond an answer and a speech model
        that reads a prompt (None: nothing). A level that needs more says so."""
        return None

    @abstractmethod
    def prompt(self) -> HintPrompt:
        """The prompt this level sends on the card, or why it sends none. May block (it may
        ask for sound-alikes): called off the Qt thread, from :meth:`transcribe`."""

    def transcribe(
        self, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> Hearing:
        """``audio`` heard for grading, with this level's prompt. Blocking: off the Qt thread.

        A prompted transcript that is empty, or less sure than :data:`CONFIDENCE_FLOOR`, is
        heard once more without the prompt, and the one that scores higher (words first, then
        confidence; a tie keeps the prompted one) is kept. One that repeats the prompt is
        heard once more without it, and only that one is kept.
        """
        built = self.prompt()
        if built.note is not None:
            logger.info(
                "voice_answer: %s cannot run as itself on this card", self.strength
            )
        if not built.text:
            plain = stt.transcribe(audio, mime="audio/wav", language=language)
            return Hearing(plain, "", built.note)
        prompted = stt.with_prompt(built.text).transcribe(
            audio, mime="audio/wav", language=language
        )
        if self.echo(built.text).repeats(prompted.text):
            logger.info(
                "voice_answer: the prompted transcript repeated its prompt; heard again "
                "without it"
            )
            plain = stt.transcribe(audio, mime="audio/wav", language=language)
            return Hearing(plain, built.text, built.note)
        if _score(prompted) >= (True, CONFIDENCE_FLOOR):
            return Hearing(prompted, built.text, built.note, told=True)
        plain = stt.transcribe(audio, mime="audio/wav", language=language)
        kept_plain = _score(plain) > _score(prompted)
        logger.info(
            "voice_answer: the prompted transcript was weak (%s); kept the %s one (%s)",
            _strength(prompted),
            "plain" if kept_plain else "prompted",
            _strength(plain),
        )
        return Hearing(
            plain if kept_plain else prompted,
            built.text,
            built.note,
            told=not kept_plain,
        )

    def echo(self, prompt: str) -> PromptEcho:
        """What tells a transcript that repeats ``prompt`` from an answer."""
        return PromptEcho(prompt, self.card.answers)

    def for_items(self, card: HintCard) -> Optional[RecognitionHint]:
        """This level's own way to hear a take on the back, where ``card`` expects the word
        that moves on and the note's items; None: the back's (their list as the prompt).
        """
        return None

    @property
    def check_prompt(self) -> str:
        """What the Pronunciation check sends while its hint is ticked: the expected answer
        as written, whatever this level sends."""
        return answer_prompt(self.card.answers)

    @property
    def summary(self) -> str:
        """The level and what it names, for the log: a short answer itself, never a
        sentence."""
        answers = self.card.answers
        if not answers:
            return f"{self.strength}, no answer"
        words = len(" ".join(answers).split())
        if words > MAX_WORD_ANSWER_WORDS:
            return f"{self.strength}, a sentence answer of {words} words"
        return f"{self.strength}, expected {', '.join(answers)!r}"


def answer_prompt(answers: Sequence[str]) -> str:
    """The accepted answers as plain preceding text, ``"pounce."`` or ``"leap, spring."``, cut
    at a word inside :data:`MAX_PROMPT_CHARS` (``""``: none)."""
    text = fit(", ".join(answer for answer in answers if answer), MAX_PROMPT_CHARS - 1)
    return f"{text}." if text else ""


def one_line(text: str) -> str:
    """``text`` with every run of white space (line breaks too) made one space."""
    return _SPACES.sub(" ", text or "").strip()


def fit(text: str, room: int) -> str:
    """``text``, cut at a word to at most ``room`` characters (``""``: no word fits)."""
    text = one_line(text)
    if len(text) <= room:
        return text
    if room <= 0:
        return ""
    return text[:room].rsplit(" ", 1)[0].rstrip(" ,;:")


def _score(transcript: Transcript) -> tuple[bool, float]:
    """How good a transcript is: whether it has words, then its confidence (unknown: 1.0)."""
    confidence = transcript.confidence
    return bool(transcript.text.strip()), 1.0 if confidence is None else confidence


def _strength(transcript: Transcript) -> str:
    """A transcript's strength for the log, never its words."""
    words = "words" if transcript.text.strip() else "empty"
    return f"{words}, confidence {transcript.confidence}"

"""Fit to the answer's levels: the same take heard at each Bias recognition (no ``aqt`` import).

The take's card in the Pronunciation check has a level picker over its fit, [Off · Acoustic check
· Light · Lead-in · Sound-alikes · Word list · Full], starting on the card's own level. A level
hears the take as grading would at it (its prompt and retry, the Acoustic check's scoring), from the card's
settings as they read now: its Context fields, Lead-in fields, Neighbours, acceptance, speech
and Scoring models. The panel has no settings of its own. Each level is heard once per take, off the Qt thread, and
its transcript is what the picker shows. A level the card cannot use names what it lacks
(:meth:`RecognitionHint.missing`) in one red line under the picker, and is not heard.

Each level shows only its own result (TODO 41): the Acoustic check what it heard and Fit to the
answer's meters (it is the level that weighs the take, as Word list does after its prompt); Off
the plain transcript; a level that
prompts (Light, Lead-in, Sound-alikes, Full) what it heard and its words as chips, the answer's
own words marked, and no meter; while a level is heard, a spinner and nothing older.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t, tr
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    STRENGTHS,
    Hearing,
    HintAids,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.fields import (
    WHICH_MODELS,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    LABELS,
    PROMPTED,
    WEIGHED,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule

logger = get_logger("voice_answer")

#: A word of a transcript, for its chips (punctuation dropped, any script).
_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")

#: Runs ``op`` off the Qt thread: ``(op, on_success, on_failure)``; the callbacks come back on it.
RunAsync = Callable[..., None]

#: The picker's words, and the line under it on every card that has it.
PICKER = Text("Bias recognition", "Nghiêng nhận dạng")
PICKER_HELP = Text(
    "Hear this take again at another level, with this note type's settings as they are now. "
    "Your grade stays.",
    "Nghe lại bản ghi này ở một mức khác, với cài đặt hiện tại của note type này. Điểm của "
    "bạn giữ nguyên.",
)
WARNING = Text(
    "Prompts and scoring work only with some models: Whisper on omnia-infer (scoring: also "
    "the sounds model).",
    "Lời gợi ý và việc chấm điểm chỉ chạy với một số model: Whisper trên omnia-infer (chấm "
    "điểm: cả model nghe âm).",
)


class CardLevels(Protocol):
    """What the check reads of the card's own settings (Voice Answer's ``CardReader``)."""

    def level(self, card: Any) -> str:
        """The card's Bias recognition."""

    def hint(self, card: Any, strength: Optional[str] = None) -> RecognitionHint:
        """The card's hint at ``strength`` (its own level when None)."""

    def speech_pin(self, card: Any) -> dict[str, str]:
        """The card's own speech model as the provider hub's pin (``{}``: the shared one)."""

    def aids(self, card: Any) -> HintAids:
        """What the card's hints may ask: sound-alikes, its Scoring model."""

    def scoring_method(self, card: Any) -> str:
        """The card's Scoring method (``words`` or ``sounds``)."""

    def sound_rule(self, card: Any) -> SoundRule:
        """How the card compares two words' sounds (its Word match settings)."""


@dataclass
class _Heard:
    #: The take as the level heard it (None while on its way, or after a failure).
    hearing: Optional[Hearing] = None
    error: str = ""


class FitLevels:
    """The take of one check heard at each level, once.

    Args:
        selected: The level shown (the card's own, unless the learner picked another).
        missing: What each level lacks on the card, read when the check opened (None: ready).
        run_async: Runs a hearing off the Qt thread.
        audio: The take (read once, on the Qt thread).
        language: The language spoken (``""``: the model detects it).
    """

    def __init__(
        self,
        selected: str,
        missing: Mapping[str, Optional[Text]],
        run_async: RunAsync,
        audio: bytes,
        language: str = "",
    ) -> None:
        self.selected = selected if selected in STRENGTHS else STRENGTHS[-1]
        self._missing = dict(missing)
        self._run_async = run_async
        self._audio = audio
        self._language = language
        self._heard: dict[str, _Heard] = {}

    @classmethod
    def read(
        cls,
        cards: CardLevels,
        card: Any,
        speech_model: str,
        *,
        selected: str = "",
        run_async: RunAsync,
        audio: bytes,
        language: str = "",
    ) -> FitLevels:
        """The levels of ``card`` as its settings read now, with ``speech_model`` hearing it;
        on ``selected`` (``""``: the card's own level)."""
        missing = {
            level: cards.hint(card, level).missing(speech_model) for level in STRENGTHS
        }
        return cls(selected or cards.level(card), missing, run_async, audio, language)

    def pick(self, level: str) -> bool:
        """Show ``level``; False for a level this build does not know."""
        if level not in STRENGTHS:
            return False
        self.selected = level
        return True

    @property
    def weighs(self) -> bool:
        """Whether the selected level is one Fit to the answer weighs (the Acoustic check, and
        Word list, which ends with it): every other level shows what it heard, and no meter.
        """
        return self.selected in WEIGHED

    @property
    def lacking(self) -> Optional[Text]:
        """What the selected level lacks on the card (None: it can be heard)."""
        return self._missing.get(self.selected)

    def heard(self) -> Optional[Hearing]:
        """The take as the selected level heard it (None: not yet, or it failed)."""
        found = self._heard.get(self.selected)
        return found.hearing if found is not None else None

    def text(self) -> str:
        """What the selected level heard, as the speech model wrote it (before an acoustic
        check accepted the answer): what Fit to the answer weighs. ``""``: not heard yet.
        """
        hearing = self.heard()
        if hearing is None:
            return ""
        if hearing.acceptance is not None:
            return hearing.acceptance.heard
        return hearing.transcript.text.strip()

    def hear(
        self,
        hint: Callable[[], RecognitionHint],
        stt: Callable[[], Any],
        on_done: Callable[[], None],
    ) -> None:
        """Hear the take at the selected level, unless it was heard, is on its way, or lacks
        something; ``on_done`` once it came (or failed). ``hint`` and ``stt`` are built here,
        on the Qt thread."""
        level = self.selected
        if level in self._heard or self.lacking is not None:
            return
        heard = self._heard[level] = _Heard()
        try:
            built, provider = hint(), stt()
        # Boundary: a speech model that cannot be built is a line under the picker.
        except Exception as exc:
            logger.warning(
                "voice_answer: could not hear the take at %s: %s", level, exc
            )
            heard.error = message_of(exc) or type(exc).__name__
            on_done()
            return
        audio, language = self._audio, self._language

        def came(hearing: Hearing) -> None:
            heard.hearing = hearing
            on_done()

        def failed(exc: Exception) -> None:
            logger.warning(
                "voice_answer: hearing the take at %s failed: %s", level, exc
            )
            heard.error = message_of(exc) or type(exc).__name__
            on_done()

        logger.info("voice_answer: hearing the take again at %s", level)
        self._run_async(
            lambda: built.transcribe(provider, audio, language=language), came, failed
        )

    def payload(self, expected: str = "") -> dict[str, Any]:
        """The picker as the panel draws it, every word in the interface language.

        ``{label, help, levels: [{id, label, missing}], selected, missing, warning, link,
        heard, words, note, status, error}``: ``missing`` is the selected level's red line (and
        then nothing else is said), ``heard`` what it heard (``""``: nothing yet), ``words`` a
        prompting level's words as chips, unless it has meters (``{text, match}``,
        ``match``: a word of ``expected``),
        ``note`` what it said of the take, ``status`` the line beside the spinner while it is
        heard.
        """
        level = self.selected
        found = self._heard.get(level)
        hearing = found.hearing if found is not None else None
        lacking = self.lacking
        waiting = lacking is None and found is not None and not found.error
        return {
            "label": tr(PICKER),
            "help": tr(PICKER_HELP),
            "levels": [
                {
                    "id": each,
                    "label": tr(LABELS[each]),
                    "missing": (
                        tr(self._missing[each]) if self._missing.get(each) else ""
                    ),
                }
                for each in STRENGTHS
            ],
            "selected": level,
            "missing": tr(lacking) if lacking is not None else "",
            "warning": tr(WARNING),
            "link": tr(WHICH_MODELS),
            "heard": self._heard_line(level, hearing),
            "words": (
                self._chips(expected) if level in PROMPTED and not self.weighs else []
            ),
            "note": tr(hearing.note) if hearing is not None and hearing.note else "",
            "status": (
                t(
                    "Hearing your take at {level}…",
                    "Đang nghe bản ghi của bạn ở mức {level}…",
                    level=tr(LABELS[level]),
                )
                if waiting and hearing is None
                else ""
            ),
            "error": (
                t(
                    "Could not hear the take at {level}: {error}",
                    "Không nghe lại được bản ghi ở mức {level}: {error}",
                    level=tr(LABELS[level]),
                    error=found.error,
                )
                if found is not None and found.error
                else ""
            ),
        }

    def _chips(self, expected: str) -> list[dict[str, Any]]:
        """What the selected level heard, word by word, each word of ``expected`` marked."""
        wanted = {word.casefold() for word in _WORD.findall(expected)}
        return [
            {"text": word, "match": word.casefold() in wanted}
            for word in _WORD.findall(self.text())
        ]

    def _heard_line(self, level: str, hearing: Optional[Hearing]) -> str:
        if hearing is None:
            return ""
        return t(
            "Heard at {level}: “{text}”",
            "Nghe ở mức {level}: “{text}”",
            level=tr(LABELS[level]),
            text=self.text() or hearing.transcript.text.strip(),
        )

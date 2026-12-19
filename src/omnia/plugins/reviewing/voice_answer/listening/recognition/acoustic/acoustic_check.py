"""Acoustic check: no prompt; the take is then scored against the answer (:class:`AcousticCheck`,
pure).

The speech model hears the take untold, so what is written is what it heard. The Scoring model
(one of the learner's endpoints, a Whisper model: omnia-infer's ``score``) then weighs the same
audio against what was heard and against the expected answer (:mod:`.candidates`). When the
answer is at least "Accept when the answer is at least …% as likely" as likely, it is graded
instead, and the panel says "accepted by acoustic check". "pounce" said slightly off and heard
as "Pounds." is accepted when the audio fits "Pounce." well enough; said as "pounds", it is not.

No Scoring model, or one that fails, leaves what was heard, with a line saying why.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.candidates import (
    AcousticCandidates,
    AcousticVerdict,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    Acceptance,
    Hearing,
    HintPrompt,
    RecognitionHint,
    logger,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import ACOUSTIC

NO_SCORER = Text(
    "Acoustic check: no Scoring model is chosen under Hint strength, so what was heard is "
    "graded as it is.",
    "Kiểm tra âm học: chưa chọn Model chấm điểm dưới Mức gợi ý, nên những gì nghe được được "
    "chấm như vậy.",
)
FAILED = Text(
    "Acoustic check could not run ({error}), so what was heard is graded as it is.",
    "Không chạy được Kiểm tra âm học ({error}), nên những gì nghe được được chấm như vậy.",
)
ACCEPTED = Text(
    "Accepted by acoustic check: heard “{heard}”, but your audio fits “{answer}” {percent}% "
    "as well.",
    "Được chấp nhận nhờ kiểm tra âm học: nghe thành “{heard}”, nhưng âm thanh của bạn khớp "
    "với “{answer}” bằng {percent}% mức đó.",
)
ACCEPTED_PHRASES = Text(
    "Accepted by acoustic check: “{phrases}” in “{heard}”, your audio fitting it at least "
    "{percent}% as well as what was heard.",
    "Được chấp nhận nhờ kiểm tra âm học: “{phrases}” trong “{heard}”, âm thanh của bạn khớp "
    "với nó ít nhất bằng {percent}% so với những gì nghe được.",
)


#: What the Acoustic check lacks without a Scoring model.
MISSING_SCORER = Text(
    "Missing: a Scoring model. Choose one under Hint strength → Acoustic check, for every note "
    "type or for this one (Note types / cards).",
    "Thiếu: Model chấm điểm. Hãy chọn trong Mức gợi ý → Kiểm tra âm học, cho mọi note type hoặc "
    "cho note type này (Note type / thẻ).",
)


@register_hint
class AcousticCheck(RecognitionHint):
    """Hears the take untold, then accepts the answer when the audio fits it well enough."""

    strength = ACOUSTIC
    label = Text("Acoustic check", "Kiểm tra âm học")

    def lacks(self) -> Optional[Text]:
        return MISSING_SCORER if self.aids.scorer is None else None

    def prompt(self) -> HintPrompt:
        return HintPrompt()

    def transcribe(
        self, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> Hearing:
        heard = stt.transcribe(audio, mime="audio/wav", language=language)
        candidates = AcousticCandidates(
            heard.text, self.card.answers, self.card.key_phrases
        )
        if not heard.text.strip() or not candidates.needed:
            return Hearing(heard)
        scorer = self.aids.scorer
        if scorer is None:
            return Hearing(heard, note=NO_SCORER)
        spoken = language or self.card.language or heard.language
        try:
            scores = scorer(audio, candidates.texts, spoken)
        except ProviderError as exc:
            logger.warning("voice_answer: the acoustic check failed: %s", exc)
            return Hearing(heard, note=FAILED.format(error=exc))
        verdict = candidates.judge(scores, self.card.accept_ratio)
        logger.info(
            "voice_answer: acoustic check over %d candidates: %s",
            len(candidates.texts),
            "accepted" if verdict is not None else "kept what was heard",
        )
        if verdict is None:
            return Hearing(heard)
        return Hearing(
            replace(heard, text=verdict.text),
            note=self._note(heard.text.strip(), verdict),
            acceptance=Acceptance(heard.text.strip(), verdict.ratio, verdict.phrases),
        )

    @staticmethod
    def _note(heard: str, verdict: AcousticVerdict) -> Text:
        percent = round(min(verdict.ratio, 1.0) * 100)
        if verdict.phrases:
            return ACCEPTED_PHRASES.format(
                phrases="”, “".join(verdict.phrases), heard=heard, percent=percent
            )
        return ACCEPTED.format(heard=heard, answer=verdict.text, percent=percent)

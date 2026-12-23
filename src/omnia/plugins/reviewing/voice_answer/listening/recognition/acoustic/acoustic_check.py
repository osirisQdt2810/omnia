"""Acoustic check: no prompt; the take is then scored against the answer (:class:`AcousticCheck`,
pure).

The speech model hears the take untold, so what is written is what it heard. The Scoring model
(one of the learner's endpoints, a model with omnia-infer's ``score``: a Whisper model, which
weighs words, or from 1.4 the sounds model, which weighs only their phonemes) then weighs the same
audio against what was heard and against the expected answer (:mod:`.candidates`). When the
answer is at least "Accept when the answer is at least …% as likely" as likely, it is graded
instead, and the panel says "accepted by acoustic check". "pounce" said slightly off and heard
as "Pounds." is accepted when the audio fits "Pounce." well enough; said as "pounds", it is not.

With Scoring method By sounds (a phoneme model, omnia-infer 1.4) the scores are the mean
log-likelihood per phoneme instead of Whisper's per token, under the same rule and the same
"Accept when the answer is at least" ratio: it is a recognition step, fixing what was written, and
the graders then grade the result as usual ("heard “Pounds.” → “Pounce.” by sounds"), but only
a candidate whose phonemes are close to the ones the model recognised in the take can be
accepted (:mod:`.sound_gate`).

No Scoring model, or one that fails, leaves what was heard, with a line saying why.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import time
from dataclasses import replace
from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.candidates import (
    AcousticCandidates,
    AcousticVerdict,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.sound_gate import (
    SoundGate,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    SOUNDS,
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
    "Acoustic check: no Scoring model is chosen under Recognition, so what was heard is "
    "graded as it is.",
    "Kiểm tra âm học: chưa chọn Model chấm điểm trong Nhận dạng, nên những gì nghe được được "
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
BY_SOUNDS = Text(
    "Heard “{heard}” → “{answer}” by sounds: your sounds /{sounds}/ fit it {percent}% as "
    "well.",
    "Nghe thành “{heard}” → “{answer}” theo âm: các âm /{sounds}/ của bạn khớp với nó bằng "
    "{percent}% mức đó.",
)
TOO_OLD = Text(
    "Acoustic check by sounds needs omnia-infer 1.4 or newer on the phoneme model's endpoint, "
    "so what was heard is graded as it is.",
    "Kiểm tra âm học theo âm cần omnia-infer 1.4 trở lên trên endpoint của model nghe âm, nên "
    "những gì nghe được được chấm như vậy.",
)
ACCEPTED_PHRASES = Text(
    "Accepted by acoustic check: “{phrases}” in “{heard}”, your audio fitting it at least "
    "{percent}% as well as what was heard.",
    "Được chấp nhận nhờ kiểm tra âm học: “{phrases}” trong “{heard}”, âm thanh của bạn khớp "
    "với nó ít nhất bằng {percent}% so với những gì nghe được.",
)


#: What the Acoustic check lacks without a Scoring model.
MISSING_SCORER = Text(
    "Missing: a Scoring model. Choose one for every note type or for this one (Note types / "
    "cards) under Recognition → Scoring model by words or by sounds.",
    "Thiếu: Model chấm điểm. Hãy chọn cho mọi note type hoặc cho note type này (Note type / "
    "thẻ) trong Nhận dạng → Model chấm điểm theo từ hoặc theo âm.",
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
            heard.text,
            self.card.answers,
            self.card.key_phrases,
            language=self.card.language,
        )
        if not heard.text.strip() or not candidates.needed:
            return Hearing(heard)
        spoken = language or self.card.language or heard.language
        if self.card.by_sounds:
            return self._by_sounds(heard, candidates, audio, spoken)
        scorer = self.aids.scorer
        if scorer is None:
            return Hearing(heard, note=NO_SCORER)
        started = time.monotonic()
        try:
            scores = scorer(audio, candidates.texts, spoken)
        except ProviderError as exc:
            logger.warning("voice_answer: the acoustic check failed: %s", exc)
            return Hearing(heard, note=FAILED.format(error=exc))
        verdict = candidates.judge(scores, self.card.accept_ratio)
        # Its time too: on a slow link the second upload, not the score, is the wait.
        logger.info(
            "voice_answer: acoustic check over %d candidates in %.1f s: %s",
            len(candidates.texts),
            time.monotonic() - started,
            "accepted" if verdict is not None else "kept what was heard",
        )
        if verdict is None:
            return Hearing(heard)
        return Hearing(
            replace(heard, text=verdict.text),
            note=self._note(heard.text.strip(), verdict),
            acceptance=Acceptance(heard.text.strip(), verdict.ratio, verdict.phrases),
        )

    def _by_sounds(
        self,
        heard: Transcript,
        candidates: AcousticCandidates,
        audio: bytes,
        language: str,
    ) -> Hearing:
        """What was heard, or the candidate the phoneme model's scores accept at the card's
        ratio (the same rule as by words)."""
        sheet = self.aids.sheet
        if sheet is None:
            return Hearing(heard, note=NO_SCORER)
        try:
            scored = sheet(audio, candidates.texts, language)
        except ProviderError as exc:
            logger.warning("voice_answer: the acoustic check by sounds failed: %s", exc)
            return Hearing(heard, note=FAILED.format(error=exc))
        if not scored.by_sounds:
            return Hearing(heard, note=TOO_OLD)
        if not (scored.phonemes and scored.phonemes[0]):
            # What was heard has a word the model's G2P cannot read ("D'oh."): its score is the
            # floor, so any ratio against it would be meaningless (it swapped in "Dolphin.").
            logger.info(
                "voice_answer: by sounds, %r has no phonemes: kept", heard.text.strip()
            )
            return Hearing(heard)
        # Only a candidate the phonemes actually recognised can be: the mean per phoneme alone
        # lets a long answer forced onto silence pass for a short word (``SoundGate``).
        scores = SoundGate().screen(scored.scores, scored.phonemes, scored.heard)
        verdict = candidates.judge(scores, self.card.accept_ratio)
        said = heard.text.strip()
        if verdict is None:
            logger.info("voice_answer: by sounds, what was heard is kept")
            return Hearing(heard)
        logger.info("voice_answer: heard %r → %r by sounds", said, verdict.text)
        note = BY_SOUNDS.format(
            heard=said,
            answer=verdict.text,
            sounds=" ".join(scored.heard),
            percent=round(min(verdict.ratio, 1.0) * 100),
        )
        return Hearing(
            replace(heard, text=verdict.text),
            note=note,
            acceptance=Acceptance(said, verdict.ratio, verdict.phrases, by=SOUNDS),
        )

    @staticmethod
    def _note(heard: str, verdict: AcousticVerdict) -> Text:
        percent = round(min(verdict.ratio, 1.0) * 100)
        if verdict.phrases:
            return ACCEPTED_PHRASES.format(
                phrases="”, “".join(verdict.phrases), heard=heard, percent=percent
            )
        return ACCEPTED.format(heard=heard, answer=verdict.text, percent=percent)

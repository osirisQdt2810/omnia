"""Acoustic check: no prompt; the take is then scored against the answer (:class:`AcousticCheck`,
pure).

The speech model hears the take untold, so what is written is what it heard. The Scoring model
(one of the learner's endpoints, a model with omnia-infer's ``score``: a Whisper model, which
weighs words, or from 1.4 the sounds model, which weighs only their phonemes) then weighs the same
audio against what was heard and against the expected answer (:mod:`.candidates`). When the
answer is at least "Accept when the answer is at least …% as likely" as likely, it is graded
instead, and the panel says so ("Heard: … → Acoustic check: … Reason: …"; when what was heard
stays, the line says that too, and how far the answer fell short). "pounce" said slightly off and heard
as "Pounds." is accepted when the audio fits "Pounce." well enough; said as "pounds", it is not.

With Scoring method By sounds (a phoneme model, omnia-infer 1.4) the scores are the mean
log-likelihood per phoneme instead of Whisper's per token, under the same rule and the same
"Accept when the answer is at least" ratio: it is a recognition step, fixing what was written, and
the graders then grade the result as usual ("Heard: “Pounds.” → Acoustic check: “Pounce.”"), but only
a candidate whose phonemes are close to the ones the model recognised in the take can be
accepted (:mod:`.sound_gate`).

A speech model writes words for a take nobody spoke in ("Thank you." for a breath or a chair).
By sounds that shows: when the phoneme model recognised no sound at all, or the transcript is only
such a sign-off and its sounds are not the ones recognised, the take comes back with no words, an
answer that was not given rather than a wrong one.

No Scoring model, or one that fails, leaves what was heard, with a line saying why.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import time
from dataclasses import replace
from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.core.language.i18n import Text
from omnia.core.reviewer.voice_input.spoken.position import is_sign_off
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.candidates import (
    AcousticCandidates,
    AcousticVerdict,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.sound_gate import (
    MIN_SIMILARITY,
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
#: Every line the check says of a take has one shape: what was heard, what the check made of
#: it, and why (``{percent}`` is how well the audio fits the answer next to what was heard).
ACCEPTED = Text(
    "Heard: “{heard}” → Acoustic check: “{answer}” Reason: your audio fits it {percent}%, "
    "as well as what was heard.",
    "Nghe được: “{heard}” → Kiểm tra âm học: “{answer}” Lý do: âm thanh của bạn khớp với nó "
    "{percent}%, ngang với những gì nghe được.",
)
BY_SOUNDS = Text(
    "Heard: “{heard}” → Acoustic check: “{answer}” Reason: your sounds /{sounds}/ fit it "
    "{percent}%, as well as what was heard.",
    "Nghe được: “{heard}” → Kiểm tra âm học: “{answer}” Lý do: âm của bạn /{sounds}/ khớp "
    "với nó {percent}%, ngang với những gì nghe được.",
)
KEPT = Text(
    "Heard: “{heard}” → Acoustic check: kept “{heard}” Reason: your audio fits the answer "
    "only {percent}% as well as what was heard ({needed}% needed).",
    "Nghe được: “{heard}” → Kiểm tra âm học: giữ “{heard}” Lý do: âm thanh của bạn chỉ khớp "
    "với đáp án {percent}% so với những gì nghe được (cần {needed}%).",
)
KEPT_BY_SOUNDS = Text(
    "Heard: “{heard}” → Acoustic check: kept “{heard}” Reason: your sounds /{sounds}/ fit "
    "the answer only {percent}% as well as what was heard ({needed}% needed).",
    "Nghe được: “{heard}” → Kiểm tra âm học: giữ “{heard}” Lý do: âm của bạn /{sounds}/ chỉ "
    "khớp với đáp án {percent}% so với những gì nghe được (cần {needed}%).",
)
#: The gate refused every candidate (:mod:`.sound_gate`): no ratio decided, the sounds did.
TOO_FAR = Text(
    "Heard: “{heard}” → Acoustic check: kept “{heard}” Reason: your sounds /{sounds}/ are too "
    "far from the answer's /{expected}/.",
    "Nghe được: “{heard}” → Kiểm tra âm học: giữ “{heard}” Lý do: âm của bạn /{sounds}/ quá xa "
    "so với âm của đáp án /{expected}/.",
)
NOT_COMPARED = Text(
    "Heard: “{heard}” → Acoustic check: kept “{heard}” Reason: the phoneme model could not read "
    "your sounds or the answer's, so they were not compared.",
    "Nghe được: “{heard}” → Kiểm tra âm học: giữ “{heard}” Lý do: model nghe âm không đọc được "
    "âm của bạn hoặc của đáp án, nên không so được.",
)
TOO_OLD = Text(
    "Acoustic check by sounds needs omnia-infer 1.4 or newer on the phoneme model's endpoint, "
    "so what was heard is graded as it is.",
    "Kiểm tra âm học theo âm cần omnia-infer 1.4 trở lên trên endpoint của model nghe âm, nên "
    "những gì nghe được được chấm như vậy.",
)
ACCEPTED_PHRASES = Text(
    "Heard: “{heard}” → Acoustic check: “{phrases}” Reason: your audio fits it at least "
    "{percent}%, as well as what was heard.",
    "Nghe được: “{heard}” → Kiểm tra âm học: “{phrases}” Lý do: âm thanh của bạn khớp với "
    "nó ít nhất {percent}%, ngang với những gì nghe được.",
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
        hearing = super().transcribe(stt, audio, language=language)
        return self.weighed(hearing, stt, audio, language=language)

    def weighed(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, *, language: str = ""
    ) -> Hearing:
        """``hearing``, the take of ``audio`` as ``stt`` wrote it, once weighed. Blocking: off
        the Qt thread."""
        return self.recheck(hearing.transcript, audio, language=language)

    def recheck(
        self, heard: Transcript, audio: bytes, *, language: str = ""
    ) -> Hearing:
        """``heard``, a take of ``audio`` already written down, weighed against the answer:
        the answer in its place when the audio fits it well enough, else ``heard`` with a line
        saying why it stays. Blocking: off the Qt thread. The back's items reuse it on the one
        item a take was closest to (TODO 88)."""
        candidates = AcousticCandidates(
            heard.text,
            self.card.answers,
            self.card.key_phrases,
            language=self.card.language,
            sound_rule=self.card.sound_rule,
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
            rated = candidates.rated(scores)
            best = max((ratio for ratio, _candidate in rated), default=None)
            return Hearing(heard, note=self._kept(KEPT, heard, best))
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
        gate = SoundGate()
        scores = gate.screen(scored.scores, scored.phonemes, scored.heard)
        verdict = candidates.judge(scores, self.card.accept_ratio)
        said = heard.text.strip()
        if verdict is None and self._nobody_spoke(gate, scored, said):
            logger.info(
                "voice_answer: by sounds, nobody said %r (heard /%s/): no words",
                said,
                " ".join(scored.heard),
            )
            return Hearing(replace(heard, text=""))
        if verdict is None:
            note = self._kept_by_sounds(gate, scored, candidates, heard)
            return Hearing(heard, note=note)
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
    def _nobody_spoke(gate: SoundGate, scored: ScoreSheet, said: str) -> bool:
        """Whether ``said`` was written for a take without speech (see the module docstring)."""
        if not scored.heard:
            return True
        return is_sign_off(said) and not gate.fits(scored.phonemes[0], scored.heard)

    def _kept_by_sounds(
        self,
        gate: SoundGate,
        scored: ScoreSheet,
        candidates: AcousticCandidates,
        heard: Transcript,
    ) -> Optional[Text]:
        """Why what was heard stays, by sounds, said and logged: the likeliest candidate the
        gate let through fell short of the ratio, or, with none, the likeliest one's sounds are
        too far from the take's (None: nothing was rated)."""
        phonemes = dict(enumerate(scored.phonemes))
        rated = [
            (gate.fits(own, scored.heard), ratio, candidate.text, own)
            for at, (ratio, candidate) in enumerate(candidates.rated(scored.scores), 1)
            for own in (phonemes.get(at, ()),)
        ]
        if not rated:
            return None
        fits, ratio, answer, own = max(rated, key=lambda each: each[:2])
        sounds, expected = " ".join(scored.heard), " ".join(own)
        logger.info(
            "voice_answer: by sounds, %r is kept over %r: %s; ratio %.0f%% (%.0f%% needed), "
            "sounds %.2f alike (%.2f needed), heard /%s/, the answer /%s/",
            heard.text.strip(),
            answer,
            "too unlikely" if fits else "its sounds are too far",
            ratio * 100,
            self.card.accept_ratio * 100,
            gate.similarity(own, scored.heard),
            MIN_SIMILARITY,
            sounds,
            expected,
        )
        if fits:
            return self._kept(KEPT_BY_SOUNDS, heard, ratio, sounds=sounds)
        line = TOO_FAR if sounds and expected else NOT_COMPARED
        return line.format(heard=heard.text.strip(), sounds=sounds, expected=expected)

    def _kept(
        self, line: Text, heard: Transcript, best: Optional[float], **words: str
    ) -> Optional[Text]:
        """Why what was heard stays: how well the audio fits the likeliest candidate next to
        it (``best``), against the ratio it needed (None: nothing was rated)."""
        if best is None:
            return None
        return line.format(
            heard=heard.text.strip(),
            percent=round(min(best, 1.0) * 100),
            needed=round(self.card.accept_ratio * 100),
            **words,
        )

    @staticmethod
    def _note(heard: str, verdict: AcousticVerdict) -> Text:
        percent = round(min(verdict.ratio, 1.0) * 100)
        if verdict.phrases:
            return ACCEPTED_PHRASES.format(
                phrases="”, “".join(verdict.phrases), heard=heard, percent=percent
            )
        return ACCEPTED.format(heard=heard, answer=verdict.text, percent=percent)

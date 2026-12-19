"""One take's Pronunciation check, as the panel draws it (pure).

:class:`CheckState` is what is known about a take: what the grading model heard (:class:`Heard`,
with :class:`HeardSounds` in Sounds mode, ADR-101), the synthetic voice's probe and bigger
models' re-checks, and the step under way.
:class:`CheckReport` turns it into the panel's payload, every sentence in the interface language,
for the shared drawing (``gui/shell/kit/web/pronunciation-panel.js``): one result card per
hearing (the take's, then each re-check's, newest first), each with the model and its line of
facts, what was heard, the answer word by word and a summary that says whether every word was
heard right. Nothing here grades anything.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.intelligence.providers.stt.phonemes import PhonemeTranscript
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript
from omnia.core.intelligence.speech.pronunciation.alignment import Alignment
from omnia.core.intelligence.speech.pronunciation.payload import SpeechPayload
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundCheck
from omnia.core.intelligence.speech.pronunciation.verdict import PronunciationJudge
from omnia.core.language.i18n import Text, t, tr

#: The panel's fixed words (a sentence with a model's name in it is built per payload).
PANEL_LABELS = {
    "title": Text("Pronunciation check", "Kiểm tra phát âm"),
    "close": Text("Close", "Đóng"),
    "resize": Text("Drag to resize", "Kéo để đổi kích thước"),
    "diagnostic": Text(
        "Diagnostic only: it never changes the card's grade.",
        "Chỉ để chẩn đoán: không bao giờ đổi điểm của thẻ.",
    ),
    "replay": Text("▶ Replay mine", "▶ Nghe lại giọng tôi"),
    "hear_expected": Text("🔊 Hear the answer", "🔊 Nghe đáp án"),
    "say": Text("Hear it", "Nghe từ này"),
    "expected_title": Text("Each word of the answer", "Từng từ của đáp án"),
    "no_expected": Text(
        "This card has no expected answer to compare with.",
        "Thẻ này không có đáp án để so sánh.",
    ),
    "verdicts_title": Text("What it means", "Ý nghĩa"),
    "recheck": Text("Re-check with", "Kiểm tra lại bằng"),
    "recheck_go": Text("Re-check", "Kiểm tra lại"),
    "probe": Text("Is it me or the model?", "Do tôi hay do model?"),
    "probe_help": Text(
        "A synthetic voice reads the expected answer, and the same model transcribes it.",
        "Một giọng đọc tổng hợp đọc đáp án, rồi chính model đó chép lời lại.",
    ),
    "probe_heard": Text(
        "The synthetic voice was heard as:", "Giọng đọc tổng hợp được nghe thành:"
    ),
    "sounds_expected": Text("should sound", "âm đúng"),
    "sounds_heard": Text("heard", "nghe được"),
    "sounds_unknown": Text("no reference sounds", "không có âm mẫu"),
    "sounds_right": Text("✓ every sound heard right", "✓ mọi âm đều nghe đúng"),
    "sounds_help": Text(
        "IPA: the sounds a sounds model heard, against the sounds the answer should have.",
        "IPA: các âm một model nghe âm nghe được, so với các âm đáp án nên có.",
    ),
}


@dataclass(frozen=True)
class HeardSounds:
    """What a sounds model heard in a take (Sounds mode), compared with the answer's sounds.

    Attributes:
        transcript: The model's answer (None when it could not be asked).
        check: The comparison (None without an expected answer, or without a transcript).
        model: The sounds model.
        error: Why there are no sounds, in words (``""``: there are).
    """

    transcript: Optional[PhonemeTranscript] = None
    check: Optional[SoundCheck] = None
    model: str = ""
    error: str = ""


@dataclass
class Heard:
    """A transcript of something, the expected answer lined up against it, and who heard it.

    The model travels with its result: a page names a transcript by the model that made it,
    never by whatever is picked in a list at the time.
    """

    transcript: DetailedTranscript
    alignment: Optional[Alignment]
    model: str = ""
    #: The sounds, in Sounds mode (None in Words mode).
    sounds: Optional[HeardSounds] = None

    @classmethod
    def listen(
        cls,
        stt: Any,
        audio: bytes,
        mime: str,
        *,
        language: str,
        expected: str,
        model: str = "",
        prompt: str = "",
    ) -> Heard:
        """Transcribe ``audio`` word by word and line ``expected`` up against it.

        Slow: called off the Qt thread.

        Args:
            stt: An ``STTProvider`` (``transcribe_detailed``).
            language: The language spoken (``""``: the model detects it).
            expected: The text meant (``""``: nothing to line up).
            model: The model asked for, named on the result when the reply names none.
            prompt: Sent with the audio (:meth:`STTProvider.with_prompt`); ``""``: none.
        """
        if prompt:
            stt = stt.with_prompt(prompt)
        transcript = stt.transcribe_detailed(audio, mime=mime, language=language)
        return cls(transcript, None, transcript.model or model).against(
            expected, language
        )

    def against(self, expected: str, language: str = "") -> Heard:
        """The same transcript, lined up against ``expected`` (``""``: against nothing). The
        sounds stay as heard: their reference came with them from the server."""
        alignment = (
            SpeechPayload(language or self.transcript.language).align(
                expected, self.transcript
            )
            if expected
            else None
        )
        return Heard(self.transcript, alignment, self.model, self.sounds)


@dataclass
class CheckState:
    """What is known about one take's check.

    Attributes:
        language: The language the take is in (``""``: as the model detected it).
        expected: The text meant (``""``: nothing to compare with).
        prompt: The recognition prompt every transcription of the take is sent (``""``: none).
        model: The model that heard the take (and hears the probe).
        take: The take as that model heard it, once transcribed.
        probe: The expected text read by a synthetic voice, heard by the same model.
        stronger: The take heard again by a bigger model (the latest re-check).
        earlier: The re-checks before it, newest first.
        busy: The step under way (``""``: none); its buttons are off meanwhile.
        status: What that step is doing, in words.
        error: Why the last step failed, in words.
    """

    language: str = ""
    expected: str = ""
    prompt: str = ""
    model: str = ""
    take: Optional[Heard] = None
    probe: Optional[Heard] = None
    stronger: Optional[Heard] = None
    earlier: list[Heard] = field(default_factory=list)
    busy: str = ""
    status: str = ""
    error: str = ""

    def realign(self) -> None:
        """Line every transcript up against :attr:`expected` again (it was edited)."""
        language = self.spoken_language
        for name in ("take", "probe", "stronger"):
            heard = getattr(self, name)
            if heard is not None:
                setattr(self, name, heard.against(self.expected, language))
        self.earlier = [
            heard.against(self.expected, language) for heard in self.earlier
        ]

    def rechecked(self, heard: Heard) -> None:
        """A re-check heard the take: it is the latest, and the one before it stays below."""
        if self.stronger is not None:
            self.earlier.insert(0, self.stronger)
        self.stronger = heard

    @property
    def rechecks(self) -> list[Heard]:
        """Every re-check, newest first."""
        return ([self.stronger] if self.stronger is not None else []) + self.earlier

    @property
    def spoken_language(self) -> str:
        """The language set for the take, else the one the model detected."""
        if self.language or self.take is None:
            return self.language
        return self.take.transcript.language


class CheckReport:
    """Builds the panel's payload from a :class:`CheckState` (``gui/shell/kit/web/pronunciation-panel.js``).

    Args:
        judge: Turns the evidence into a verdict per mismatched word.
    """

    def __init__(self, judge: Optional[PronunciationJudge] = None) -> None:
        self._judge = judge or PronunciationJudge()

    @staticmethod
    def labels() -> dict[str, str]:
        """The shared word drawing's labels and :data:`PANEL_LABELS`, in Omnia's language."""
        return {
            **SpeechPayload.labels(),
            **{key: tr(text) for key, text in PANEL_LABELS.items()},
        }

    def payload(
        self,
        state: CheckState,
        *,
        recheck: Optional[dict[str, Any]] = None,
        show_heard: bool = True,
    ) -> dict[str, Any]:
        """What the panel draws.

        Args:
            recheck: The re-check picker's ``{sources, labels, selected}``; None: no picker
                (a page with a comparison of its own), the bigger model's results still shown.
            show_heard: Whether the panel shows what was heard (a page that already shows the
                transcript leaves it out).

        The take's card is ``heard`` (the model, its line of facts, the words) with ``expected``
        (the answer's ``text``, its ``rows`` word by word, the ``score`` and whether it is
        ``ok``: every word heard right); each re-check's card in ``rechecks`` carries all of
        them itself. ``sounds_first``: the answer is one word and the take has a Sounds section,
        so the card shows the sounds' verdict first (a word model guesses a rare word alone;
        its sounds are the fairer verdict).
        """
        take = state.take
        words = SpeechPayload(state.spoken_language)
        payload: dict[str, Any] = {
            "labels": self.labels(),
            "legend": words.legend(),
            "busy": state.busy,
            "status": state.status,
            "error": state.error,
            "can_probe": bool(state.expected),
            "expected": {"text": state.expected} if state.expected else None,
            "heard": None,
            "verdicts": [],
            "recheck": dict(recheck) if recheck is not None else None,
            "rechecks": [self._card(heard, words) for heard in state.rechecks],
            "probe": None,
            "sounds": None,
            "sounds_first": False,
        }
        if take is None:
            return payload
        if take.sounds is not None:
            payload["sounds"] = self.sounds(take.sounds)
            payload["sounds_first"] = len(state.expected.split()) == 1
        if show_heard:
            payload["heard"] = self._heard(take, words, state.model)
        expected = payload["expected"]
        if take.alignment is not None and expected is not None:
            expected.update(self._compared(take.alignment, words))
            payload["verdicts"] = self._verdicts(state, take.alignment)
        if state.probe is not None:
            payload["probe"] = {"words": words.words(state.probe.transcript)}
        return payload

    @staticmethod
    def sounds(heard: HeardSounds) -> dict[str, Any]:
        """The Sounds section: a row per expected word (its IPA, what was heard there, each
        difference in words), or why there is none; ``ok`` when every sound was heard right.
        """
        section: dict[str, Any] = {
            "title": t(
                "What {model} heard, sound by sound:",
                "Những âm {model} nghe được:",
                model=heard.model or "?",
            ),
            "error": heard.error,
            "heard": " ".join(heard.transcript.heard) if heard.transcript else "",
            "rows": [],
            "score": "",
            "ok": False,
        }
        if heard.check is None:
            return section
        section["rows"] = [
            {
                "word": row.word,
                "expected": " ".join(row.expected),
                "heard": " ".join(row.heard),
                "known": row.known,
                "diffs": [
                    {"op": diff.op, "line": diff.sentence()} for diff in row.diffs
                ],
            }
            for row in heard.check.words
        ]
        alignment = heard.check.alignment
        if alignment.expected_count and not alignment.differences():
            section["score"] = tr(PANEL_LABELS["sounds_right"])
            section["ok"] = True
        elif alignment.expected_count:
            section["score"] = t(
                "✗ {matched} of {total} sounds heard right",
                "✗ Nghe đúng {matched}/{total} âm",
                matched=alignment.matched,
                total=alignment.expected_count,
            )
        return section

    def _verdicts(self, state: CheckState, take: Alignment) -> list[dict[str, str]]:
        stronger = state.stronger
        probe = state.probe.alignment if state.probe else None
        bigger = stronger.model if stronger else ""
        return [
            {
                "kind": verdict.kind,
                "word": verdict.expected,
                "line": verdict.sentence(state.model, bigger),
            }
            for verdict in self._judge.verdicts(
                take, probe, stronger.alignment if stronger else None
            )
        ]

    def _heard(self, heard: Heard, words: SpeechPayload, model: str) -> dict[str, Any]:
        """A card's head: the model that heard, its line of facts, the words heard."""
        return {
            "model": model,
            "words": words.words(heard.transcript),
            "meta": self.confidence_line(heard.transcript),
        }

    def _card(self, heard: Heard, words: SpeechPayload) -> dict[str, Any]:
        """A re-check's card: its head, then the answer word by word when there is one."""
        card = self._heard(heard, words, heard.model)
        card.update(rows=None, score="", ok=False)
        if heard.alignment is not None:
            card.update(self._compared(heard.alignment, words))
        return card

    @staticmethod
    def _compared(alignment: Alignment, words: SpeechPayload) -> dict[str, Any]:
        """The answer word by word against a hearing, and the summary of it."""
        matched, total = alignment.matched, alignment.expected_count
        return {
            "rows": words.alignment(alignment),
            "ok": matched == total,
            "score": (
                t(
                    "✓ All {total} words heard right",
                    "✓ Nghe đúng cả {total} từ",
                    total=total,
                )
                if matched == total
                else t(
                    "✗ {matched} of {total} words heard right",
                    "✗ Nghe đúng {matched}/{total} từ",
                    matched=matched,
                    total=total,
                )
            ),
        }

    @staticmethod
    def confidence_line(transcript: DetailedTranscript) -> str:
        """``"Model confidence 87% · 3.2 s of audio"``, or ``""`` when neither is known."""
        parts = []
        if transcript.confidence is not None:
            parts.append(
                t(
                    "Model confidence {percent}%",
                    "Độ tin cậy của model {percent}%",
                    percent=round(transcript.confidence * 100),
                )
            )
        if transcript.duration is not None:
            parts.append(
                t(
                    "{seconds} s of audio",
                    "{seconds} giây âm thanh",
                    seconds=f"{transcript.duration:.1f}",
                )
            )
        return " · ".join(parts)

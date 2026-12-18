"""Transcripts and alignments as JSON rows a page draws, every word already in words (pure).

Both diagnostic views draw from these rows: the speech-recognition playground in AI settings and
Voice Answer's Pronunciation check in the reviewer. Every sentence is built here, in the
interface language (the reviewer's script holds no wording of its own), so the two pages
describe a word the same way. The shared script that draws them is ``gui/shell/kit/web/speech-words.js``.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MISSING,
    Alignment,
    WordAligner,
)
from omnia.core.intelligence.speech.pronunciation.confidence import ConfidenceBands
from omnia.core.intelligence.speech.pronunciation.words import SpokenWords
from omnia.core.language.i18n import Text, t, tr

#: What the shared script reads as its fixed words (the legend's heading, the empty marks).
LABELS = {
    "legend": Text("How sure the model was:", "Model chắc chắn tới đâu:"),
    "nothing": Text("(nothing heard)", "(không nghe thấy gì)"),
    "missing": Text("not heard", "không nghe thấy"),
    "extra": Text("extra word", "từ thừa"),
    "expected": Text("Expected", "Đáp án"),
    "heard": Text("Heard", "Đã nghe"),
    # Under a word heard as another: what the model heard instead.
    "heard_as": Text("heard “{word}”", "nghe thành “{word}”"),
}


class SpeechPayload:
    """Builds the rows; one instance per language, since numbers read per language.

    Args:
        language: The language spoken (decides how a number said in words compares).
        bands: Where a word's probability falls.
    """

    def __init__(
        self, language: str = "", bands: Optional[ConfidenceBands] = None
    ) -> None:
        self._words = SpokenWords(language)
        self._aligner = WordAligner(self._words)
        self._bands = bands or ConfidenceBands()

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language, for the shared script."""
        return {key: tr(text) for key, text in LABELS.items()}

    def legend(self) -> list[dict[str, str]]:
        """One ``{band, label}`` per band, surest first."""
        return [
            {"band": band, "label": tr(self._bands.label(band))}
            for band in self._bands.bands()
        ]

    def words(
        self, transcript: DetailedTranscript, differs: frozenset[int] = frozenset()
    ) -> list[dict[str, Any]]:
        """A row per word heard: ``{text, band, tip, diff, sure}`` (``sure``: "42% sure").

        Args:
            differs: The indexes of the words to mark as differing (a comparison's).
        """
        return [
            {
                "text": word.text,
                "band": self._bands.band(word.probability),
                "tip": self.tip(word),
                "diff": index in differs,
                "sure": (
                    self._probability_tip(word.probability)
                    if word.probability is not None
                    else ""
                ),
            }
            for index, word in enumerate(transcript.words)
        ]

    def compared(
        self, first: DetailedTranscript, second: DetailedTranscript
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Both transcripts' rows, each word the other heard differently marked ``diff``.

        Only the first :data:`~omnia.core.intelligence.speech.pronunciation.alignment.MAX_WORDS` words are lined
        up: past them every row is drawn, unmarked (far beyond a card's answer).
        """
        alignment = self._aligner.align(
            self._words.of_words(first.words), self._words.of_words(second.words)
        )
        return (
            self.words(first, frozenset(alignment.mismatched())),
            self.words(second, frozenset(alignment.heard_differently())),
        )

    def align(self, expected: str, transcript: DetailedTranscript) -> Alignment:
        """``expected`` (plain text) lined up against what ``transcript`` heard."""
        return self._aligner.align(
            self._words.of_text(expected), self._words.of_words(transcript.words)
        )

    def alignment(self, alignment: Alignment) -> list[dict[str, Any]]:
        """A row per step: ``{op, expected, heard, band, tip, percent}`` (``""`` for an absent
        side; ``percent``: how sure the model was of the word heard there, None when it said
        nothing or none was heard)."""
        rows = []
        for pair in alignment.pairs:
            heard = pair.heard
            probability = heard.probability if heard else None
            if pair.op == MISSING:
                tip = tr(LABELS["missing"])
            elif pair.op == EXTRA:
                tip = tr(LABELS["extra"])
            else:
                tip = self._probability_tip(probability)
            rows.append(
                {
                    "op": pair.op,
                    "expected": pair.expected.text if pair.expected else "",
                    "heard": heard.text if heard else "",
                    "band": self._bands.band(probability),
                    "tip": tip,
                    "percent": (
                        round(probability * 100) if probability is not None else None
                    ),
                }
            )
        return rows

    def tip(self, word: TimedWord) -> str:
        """``"thought · 42% sure · 1.20–1.55 s"``: what a word's tooltip says."""
        parts: list[str] = [word.text]
        if word.probability is not None:
            parts.append(self._probability_tip(word.probability))
        if word.start is not None and word.end is not None:
            parts.append(
                t(
                    "{start}–{end} s",
                    "{start}–{end} giây",
                    start=f"{word.start:.2f}",
                    end=f"{word.end:.2f}",
                )
            )
        return " · ".join(parts)

    def meta(self, transcript: DetailedTranscript, took: float) -> str:
        """The line under a transcript: model, language, length, confidence, time taken."""
        parts: list[str] = []
        if transcript.model:
            parts.append(t("model {model}", "model {model}", model=transcript.model))
        if transcript.language:
            parts.append(
                t("language {code}", "ngôn ngữ {code}", code=transcript.language)
            )
        if transcript.duration is not None:
            parts.append(
                t(
                    "{seconds} s of audio",
                    "{seconds} giây âm thanh",
                    seconds=f"{transcript.duration:.1f}",
                )
            )
        if transcript.confidence is not None:
            parts.append(
                t(
                    "confidence {percent}%",
                    "độ tin cậy {percent}%",
                    percent=round(transcript.confidence * 100),
                )
            )
        parts.append(t("took {seconds} s", "mất {seconds} giây", seconds=f"{took:.1f}"))
        return " · ".join(parts)

    @staticmethod
    def _probability_tip(probability: Optional[float]) -> str:
        if probability is None:
            return t("no confidence reported", "không có độ tin cậy")
        return t(
            "{percent}% sure",
            "chắc {percent}%",
            percent=round(probability * 100),
        )

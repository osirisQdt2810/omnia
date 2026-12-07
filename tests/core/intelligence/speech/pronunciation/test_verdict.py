"""Is it me or the model: the probe decides, the re-check speaks when it has not (pure)."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation import (
    BIGGER_HEARS,
    HARD_FOR_MODEL,
    PRACTISE,
    UNCHECKED,
    PronunciationJudge,
    SpokenWords,
    WordAligner,
)
from omnia.core.language import i18n

EXPECTED = "I thought it was a beautiful day"


def _align(heard: str):
    words = SpokenWords("en")
    return WordAligner(words).align(words.of_text(EXPECTED), words.of_text(heard))


class TestPronunciationJudge:
    def test_a_matched_take_has_no_verdicts(self):
        assert PronunciationJudge().verdicts(_align(EXPECTED)) == []

    def test_without_a_probe_or_recheck_it_only_says_what_was_heard(self):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day")
        )
        assert (verdict.expected, verdict.heard, verdict.kind) == (
            "thought",
            "taught",
            UNCHECKED,
        )

    def test_the_model_mishearing_the_synthetic_voice_too_is_the_models(self):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day"),
            probe=_align("I taught it was a beautiful day"),
        )
        assert verdict.kind == HARD_FOR_MODEL

    def test_the_model_hearing_the_synthetic_voice_right_is_practice(self):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day"), probe=_align(EXPECTED)
        )
        assert verdict.kind == PRACTISE

    def test_a_bigger_model_hearing_it_right_speaks_when_no_probe_ran(self):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day"), stronger=_align(EXPECTED)
        )
        assert verdict.kind == BIGGER_HEARS
        assert verdict.stronger_heard

    def test_the_probe_outranks_the_recheck(self):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day"),
            probe=_align(EXPECTED),
            stronger=_align(EXPECTED),
        )
        assert verdict.kind == PRACTISE and verdict.stronger_heard

    def test_a_missing_word_gets_a_verdict_with_nothing_heard(self):
        (verdict,) = PronunciationJudge().verdicts(_align("I thought it was a day"))
        assert (verdict.expected, verdict.heard) == ("beautiful", "")

    def test_an_extra_word_is_no_verdict(self):
        assert (
            PronunciationJudge().verdicts(_align("so I thought it was a beautiful day"))
            == []
        )


class TestSentences:
    def _verdict(self, **evidence):
        (verdict,) = PronunciationJudge().verdicts(
            _align("I taught it was a beautiful day"), **evidence
        )
        return verdict

    def test_each_kind_names_the_word_and_the_models(self):
        hard = self._verdict(probe=_align("I taught it was a beautiful day"))
        assert "small.en" in hard.sentence("small.en") and "thought" in hard.sentence(
            "small.en"
        )
        practise = self._verdict(probe=_align(EXPECTED), stronger=_align(EXPECTED))
        line = practise.sentence("small.en", "medium.en")
        assert "taught" in line and "Practise" in line and "medium.en" in line
        bigger = self._verdict(stronger=_align(EXPECTED))
        assert "medium.en" in bigger.sentence("small.en", "medium.en")

    def test_the_sentence_follows_the_interface_language(self):
        verdict = self._verdict(probe=_align(EXPECTED))
        try:
            i18n.set_language("vi")
            assert "luyện" in verdict.sentence("small.en")
        finally:
            i18n.set_language("en")

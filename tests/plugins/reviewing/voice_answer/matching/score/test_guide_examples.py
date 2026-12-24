"""The Voice Answer guide's "How the spoken score is worked out", computed with the real code.

Each example the guide shows is worked out here with the real cleaner, scorer, line-up and score
model, and the numbers it prints are looked for in both the English and the Vietnamese guide,
so neither the code nor the guide can drift from the other. The meaning check's similarities
come from a model, not from this code: the guide shows two, and only what the threshold makes
of them is computed here.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    EASE_AGAIN,
    EASE_EASY,
    EASE_GOOD,
    EASE_HARD,
    CoverageGrader,
)
from omnia.plugins.reviewing.voice_answer.matching.judging import (
    CORRECT,
    INCORRECT,
    Judgement,
    PhraseLineUp,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import SpokenAnswer
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    HesitationFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SelfCorrectionFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import SpeedFactor
from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule
from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase.phrase_alignment import (
    DELETION,
    INSERTION,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    SELF_CORRECTED,
    MatchResult,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
)
from tests.conftest import REPO_ROOT

_GUIDE = REPO_ROOT / "docs" / "guidance" / "voice-answer"
#: The guide's worked examples use Word match 0.80 (the default is 0.90; the guide says so).
_SETTINGS = VoiceAnswerSettings(grade_from_coverage=True, word_match=0.8)
_CHECKER = AnswerChecker(_SETTINGS, embedder=lambda: None, llm=lambda: None)
_GRADER = CoverageGrader.from_settings(_SETTINGS)
_SCORER = FuzzyPhoneticScorer("en")

_PICNIC = ("postpone the picnic", "heavy rain")
_PICNIC_SAID = "um, we put off the picnic because it rained a lot"
_ELEVEN = "the meeting was moved to friday at eleven in the morning"
_ELEVEN_SAID = "the meeting was moved to friday eleven in the morning"
_ELEVEN_PHRASES = ("moved to friday", "at eleven", "in the morning")
_TABLE = "book a table for two at seven"
_TABLE_PHRASES = ("book a table", "for two", "at seven")


def _report(said: str, phrases: tuple[str, ...] = (), answer: str = "", meant=()):
    report = _CHECKER.first(said, ModelAnswer(answer, phrases), "en")
    return report.with_paraphrases({phrase: 1.0 for phrase in meant})


def _a(said: str, phrases: tuple[str, ...], answer: str = "", meant=()) -> float:
    """The key-phrase mean (A)."""
    scores = [p.score for p in _report(said, phrases, answer, meant).phrases]
    return sum(scores) / len(scores)


def _b(said: str, answer: str) -> MatchResult:
    """The answer match (B), the strategy's verdict on the whole answer."""
    attempt = _CHECKER.first(said, ModelAnswer(answer, ()), "en").attempt
    assert attempt is not None
    return attempt


def _correct(said: str, phrases: tuple[str, ...], answer: str) -> float:
    return Judgement.of(_report(said, phrases, answer)).correctness or 0.0


def _verdict(said: str, phrases: tuple[str, ...], answer: str) -> str:
    return Judgement.of(_report(said, phrases, answer)).verdict


def _graded(said, phrases, latency, answer=""):
    report = _report(said, phrases, answer)
    return _GRADER.measure(report, spoken=SpokenAnswer(said, "en", True, latency))


def _shown(en: str, vi: str | None = None) -> None:
    """``en`` is in the English guide and ``vi`` (else ``en`` with decimal commas) in the
    Vietnamese one."""
    assert en in (_GUIDE / "README.md").read_text(encoding="utf-8"), en
    vi = vi if vi is not None else en.replace(".", ",")
    assert vi in (_GUIDE / "README.vi.md").read_text(encoding="utf-8"), vi


def _pct(value: float) -> str:
    return f"{round(value * 100)}%"


class TestTheFormula:
    def test_it_is_shown(self):
        _shown(
            "**score = correct × speed × (1 − hesitation) × (1 − self-correction)**",
            "**điểm = đúng × tốc độ × (1 − ngập ngừng) × (1 − tự sửa)**",
        )


class TestWordMatch:
    """The settings' own examples: what a pair scores with each way of comparing sounds."""

    @pytest.mark.parametrize(
        ("answer", "said", "ipa", "metaphone"),
        [
            ("ensue", "in so", "0.61", "0.70"),
            ("adopt", "adapt", "0.80", "0.90"),
            ("cereal", "serial", "0.87", "0.83"),
            ("handstand", "headstand", "0.82", "0.82"),
            ("lobster pot", "losterpot", "0.88", "0.88"),
        ],
    )
    def test_each_pair_scores_what_is_shown(self, answer, said, ipa, metaphone):
        for algorithm, shown in (("ipa", ipa), ("metaphone", metaphone)):
            scorer = FuzzyPhoneticScorer("en", sound=SoundRule(algorithm))
            score = scorer.score_run(answer.split(), said.split())
            assert f"{score:.2f}" == shown

    def test_the_guide_shows_them(self):
        _shown("scores 0.61 with IPA and 0.70 with", "được 0,61 với IPA và 0,70 với")
        _shown("scores 0.90, against 0.80 with IPA", "được 0,90, còn với IPA là 0,80")
        _shown("*handstand* scores 0.82", "*handstand* được 0,82")
        _shown("scores 0.88: counted", "được 0,88: được tính")
        _shown("0.4 × 0.67 = 0.87")

    def test_example_b_and_the_typed_item(self):
        said = "she recomended a quiet restaurant"
        assert _pct(_b(said, _RECOMMENDED).score) == "99%"
        assert _pct(_b("forbidd", "forbid").score) == "93%"
        _shown("(1 + 0.95 + 1 + 1 + 1) ÷ 5 = 99%")
        _shown("(93%)")


class TestCleaning:
    def test_fillers_and_pauses_are_taken_out_and_counted(self):
        assert DisfluencyCleaner("en").clean("um… evoke").tokens == ("evoke",)
        assert HesitationFactor().count("um… evoke") == 2

    def test_a_stretched_sound_is_kept_and_counted(self):
        assert DisfluencyCleaner("en").clean("sooo evoke").tokens == ("sooo", "evoke")
        assert HesitationFactor().count("sooo evoke") == 1

    def test_a_word_said_twice_collapses_uncounted(self):
        cleaned = DisfluencyCleaner("en").clean("I would would like a table").tokens
        assert cleaned.count("would") == 1
        assert HesitationFactor().count("I would would like a table") == 0

    def test_a_phrase_said_again_is_kept_as_a_restart(self):
        assert DisfluencyCleaner("en").clean("the cat… the cat sat").tokens == (
            "the",
            "cat",
            "the",
            "cat",
            "sat",
        )


class TestTheAnswerMatch:
    def test_the_moves_cost_what_the_guide_says(self):
        assert (INSERTION, DELETION) == (0.1, 1.0)
        _shown("inside the answer: −0.1", "bên trong đáp án: −0,1")
        _shown("**skip an answer word**: −1.0", "**bỏ qua một từ của đáp án**: −1,0")

    def test_book_a_tabel_table(self):
        tabel = _SCORER.score("table", "tabel")
        attempt = _b("book a tabel table for 2", "book a table for two")

        assert f"{tabel:.2f}" == "0.80"
        assert f"{tabel - INSERTION:.2f}" == "0.70"
        assert f"{1.0 - INSERTION:.2f}" == "0.90"
        assert (attempt.verdict, attempt.coverage, attempt.score) == (
            SELF_CORRECTED,
            1.0,
            1.0,
        )
        _shown("| 0.80 − 0.1 | 0.70 |")
        _shown("| −0.1 + 1.00 | **0.90** |")
        _shown("= 5 ÷ 5 = **1.00**")

    def test_two_is_the_number_two(self):
        assert _SCORER.score("2", "two") < 0.8
        assert _b("book a table for 2", "book a table for two").score == 1.0

    def test_she_recomended_a_quite_restorant(self):
        pairs = {
            "recomended": ("recommended", "0.95"),
            "quite": ("quiet", "0.72"),
            "restorant": ("restaurant", "0.90"),
        }
        for heard, (word, shown) in pairs.items():
            assert f"{_SCORER.score(word, heard):.2f}" == shown
            _shown(f"{heard} {shown}")
        attempt = _b("she recomended a quite restorant", _RECOMMENDED)

        assert (attempt.verdict, attempt.coverage) == (FAIL, 0.8)
        assert f"{attempt.score:.2f}" == "0.77"
        _shown("X = 4 ÷ 5 = 80%")
        _shown("(1 + 0.95 + 1 + 0 + 0.90) ÷ 5 = 0.77")

    def test_the_cad_sad_on_a_the_matt(self):
        for word, heard, shown in (
            ("cat", "cad", "0.67"),
            ("sat", "sad", "0.67"),
            ("mat", "matt", "0.90"),
        ):
            assert f"{_SCORER.score(word, heard):.2f}" == shown
        attempt = _b("the cad sad on a the matt", "the cat sat on the mat")

        assert (attempt.verdict, _pct(attempt.coverage)) == (FAIL, "67%")
        _shown("X = 4 ÷ 6 = **67%**")

    def test_skip_an_answer_word_or_a_word_you_said(self):
        missed = _b("a quite place", "a quiet place")
        skipped = _b("a quite quiet place", "a quiet place")

        assert f"{_SCORER.score('quiet', 'quite'):.2f}" == "0.72"
        assert (missed.verdict, _pct(missed.coverage)) == (FAIL, "67%")
        assert (skipped.verdict, skipped.coverage) == (SELF_CORRECTED, 1.0)
        _shown("| 67%")
        _shown("| 100%")

    def test_the_verdicts(self):
        assert _b("handstand", "handstand").verdict == FLUENT
        assert _b("cat, dog, bird, fish, handstand", "handstand").verdict == AMBIGUOUS
        assert _b("Headstand… handstand", "handstand").said == "handstand"


_RECOMMENDED = "she recommended a quiet restaurant"


class TestTheKeyPhraseMatch:
    def test_words_alone(self):
        line_up = PhraseLineUp("en", word_match=_SETTINGS.word_match)
        lined = [line_up.score(phrase, _PICNIC_SAID) for phrase in _PICNIC]
        scores = [p.score for p in _report(_PICNIC_SAID, _PICNIC).phrases]

        assert [round(s, 2) for s in lined] == [0.67, 0.45]
        # Under "Share of a key phrase to say" (60%), "heavy rain" scores 0.
        assert _SETTINGS.phrase_threshold == 0.6
        assert [round(s, 2) for s in scores] == [0.67, 0.0]
        assert f"{_SCORER.score('rain', 'rained'):.2f}" == "0.90"
        assert round(_a(_PICNIC_SAID, _PICNIC), 2) == 0.33
        _shown("(0 + 1 + 1) ÷ 3 = 0.67")
        _shown("(0 + 0.90) ÷ 2 = 0.45")
        _shown("(0.67 + 0) ÷ 2 = 0.33")
        _shown("under 60%", "dưới 60%")

    def test_with_the_meaning_check(self):
        threshold = _SETTINGS.semantic_threshold
        # The model's similarities the guide shows: what the threshold makes of them.
        assert 0.63 >= threshold > 0.54
        with_meaning = _a(_PICNIC_SAID, _PICNIC, meant=("postpone the picnic",))

        assert with_meaning == pytest.approx(0.5)
        _shown("0.63 ≥ 0.60 ✓")
        _shown("0.54 < 0.60 ✗")
        _shown("(1.00 + 0) ÷ 2 = **0.50**")


class TestCorrect:
    def test_at_eleven(self):
        a = _a(_ELEVEN_SAID, _ELEVEN_PHRASES, _ELEVEN)
        b = _b(_ELEVEN_SAID, _ELEVEN).score

        # "at eleven" said as "eleven": half of it, under 60%: 0.
        assert (round(a, 2), round(b, 2)) == (0.67, 0.91)
        assert round(_correct(_ELEVEN_SAID, _ELEVEN_PHRASES, _ELEVEN), 2) == 0.91
        assert round(_correct(_ELEVEN_SAID, (), _ELEVEN), 2) == 0.91
        # Neither is right (a key phrase missed; B found other words): Incorrect.
        assert _verdict(_ELEVEN_SAID, _ELEVEN_PHRASES, _ELEVEN) == INCORRECT
        _shown("(1 + 0 + 1) ÷ 3 = 0.67 | 10 ÷ 11 = 0.91 | **0.91** | Incorrect |")
        _shown("| – | 0.91 | **0.91** | Incorrect |")

    @pytest.mark.parametrize(
        ("said", "a", "b", "with_phrases", "without"),
        [
            ("book a table for two at seven", "1.00", "1.00", "1.00", "1.00"),
            ("book a tabel for two at seven", "0.98", "0.97", "0.98", "0.97"),
            ("book a table for two at eleven", "0.67", "0 (X 86%)", "0.67", "0"),
            ("book a table at seven", "0.67", "0 (X 71%)", "0.67", "0"),
        ],
    )
    def test_book_a_table_for_two_at_seven(self, said, a, b, with_phrases, without):
        attempt = _b(said, _TABLE)
        shown_b = (
            f"{attempt.score:.2f}"
            if attempt.accepted
            else f"0 (X {_pct(attempt.coverage)})"
        )
        assert f"{_a(said, _TABLE_PHRASES, _TABLE):.2f}" == a
        assert shown_b == b
        assert f"{_correct(said, _TABLE_PHRASES, _TABLE):.2f}" == with_phrases
        bare = _correct(said, (), _TABLE)
        assert (f"{bare:.2f}" if bare else "0") == without
        _shown(f'*"{said}"* | {a} | {b} | {with_phrases} | {without} |')

    def test_the_verdicts_of_the_table(self):
        assert _verdict("book a tabel for two at seven", _TABLE_PHRASES, _TABLE) == (
            CORRECT
        )
        assert _verdict("book a table at seven", _TABLE_PHRASES, _TABLE) == INCORRECT
        _shown(
            "every key phrase covered: Correct", "mọi cụm từ khóa đều đã nói: Correct"
        )

    def test_a_long_answer_without_key_phrases_is_judged_whole(self):
        long = (
            "we moved the meeting to friday because two of the team were travelling "
            "and needed more time"
        )
        assert _correct(long, (), long) == 1.0
        assert _verdict(long, (), long) == CORRECT


class TestTheFactors:
    def test_speed_after_four_seconds(self):
        assert f"{SpeedFactor().value(4.0, phrases=1):.2f}" == "0.88"
        _shown("1 − 0.25 × 2 ÷ 4 = **0.88**")

    def test_a_self_correction_costs_its_share(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=2)

        assert SelfCorrectionFactor().penalty(attempt, 1) == 0.25
        assert SelfCorrectionFactor().penalty(attempt, 3) == pytest.approx(0.25 / 3)
        _shown("25% ÷ 3")


class TestOneWord:
    @pytest.mark.parametrize(
        ("said", "answer", "latency", "shown", "ease"),
        [
            ("evoke", "evoke", 1.2, "100%", EASE_EASY),
            ("um… evoke", "evoke", 4.0, "83%", EASE_GOOD),
            ("um, uh… evoke", "evoke", 6.0, "68%", EASE_HARD),
            ("invoke… evoke", "evoke", 1.2, "75%", EASE_HARD),
            ("hackstar, hackstar, hackstar", "hacksaw", 1.2, "0%", EASE_AGAIN),
        ],
    )
    def test_the_table(self, said, answer, latency, shown, ease):
        graded = _graded(said, (answer,), latency, answer=answer)

        assert (_pct(graded.score), int(graded)) == (shown, ease)
        _shown(f'*"{said}"*')
        assert f"{shown} |" in (_GUIDE / "README.md").read_text(encoding="utf-8")

    def test_the_parts_it_shows(self):
        assert f"{SpeedFactor().value(6.0):.2f}" == "0.75"
        assert HesitationFactor().count("um, uh… evoke") == 3
        assert f"{_SCORER.score('hacksaw', 'hackstar'):.2f}" == "0.68"
        _shown("0.68 each, under 0.80", "mỗi lần 0,68, dưới 0,80")
        _shown(
            "speed 0.88 × hesitation 0.95 × self-correction 1.00",
            "tốc độ 0,88 × ngập ngừng 0,95 × tự sửa 1,00",
        )
        _shown(
            "speed 0.75 × hesitation 0.90 × self-correction 1.00",
            "tốc độ 0,75 × ngập ngừng 0,90 × tự sửa 1,00",
        )
        _shown(
            "speed 1.00 × hesitation 1.00 × self-correction 0.75",
            "tốc độ 1,00 × ngập ngừng 1,00 × tự sửa 0,75",
        )

"""The Voice Answer guide's "How the spoken score is worked out", computed with the real code.

Each example the guide shows is worked out here with the real scorer, line-up and score model,
and the numbers it prints are looked for in both the English and the Vietnamese guide, so
neither the code nor the guide can drift from the other.
"""

from __future__ import annotations

from dataclasses import replace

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
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import SpokenAnswer
from omnia.plugins.reviewing.voice_answer.matching.score.correctness import Correctness
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    HesitationFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SelfCorrectionFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import SpeedFactor
from omnia.plugins.reviewing.voice_answer.matching.strategies.contract import (
    SELF_CORRECTED,
    MatchResult,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer
from tests.conftest import REPO_ROOT

_GUIDE = REPO_ROOT / "docs" / "guidance" / "voice-answer"
_SETTINGS = VoiceAnswerSettings(grade_from_coverage=True)
_CHECKER = AnswerChecker(_SETTINGS, embedder=lambda: None, llm=lambda: None)
_GRADER = CoverageGrader.from_settings(_SETTINGS)
_SCORER = FuzzyPhoneticScorer("en")

_WEEKEND = ("weather forecast", "postpone the picnic")
_WEEKEND_SAID = (
    "Um, so the whether forcast said it would rain all day, uh, so we decided to "
    "postpone our picnick until next weekend."
)
_PROJECT = ("tight deadline", "split the work", "daily check-ins", "delivered on time")
_WHOLE_SAID = (
    "Um, we deliverd on time — thanks to daily check-ins. I had to split up the work… "
    "under a tight deadline."
)
_WRONG_SAID = (
    "We had a tight timeline, I divided the tasks, we had weekly meetings, and we "
    "shipped on time"
)


def _report(said: str, phrases: tuple[str, ...], answer: str = "", meant=()):
    report = _CHECKER.first(said, ModelAnswer(answer, phrases), "en")
    return replace(
        report,
        phrases=tuple(
            replace(p, meant=True) if p.phrase in meant else p for p in report.phrases
        ),
    )


def _phrases(said: str, phrases: tuple[str, ...] = _PROJECT) -> list[float]:
    scores = Correctness().phrase_scores(
        _report(said, phrases), SpokenAnswer(said, "en")
    )
    return [round(score, 2) for score in scores]


def _graded(said, phrases, latency, answer="", meant=()):
    report = _report(said, phrases, answer, meant)
    return _GRADER.measure(report, spoken=SpokenAnswer(said, "en", True, latency))


def _shown(en: str, vi: str | None = None) -> None:
    """``en`` is in the English guide and ``vi`` (else ``en`` with decimal commas) in the
    Vietnamese one."""
    assert en in (_GUIDE / "README.md").read_text(encoding="utf-8")
    vi = vi if vi is not None else en.replace(".", ",")
    assert vi in (_GUIDE / "README.vi.md").read_text(encoding="utf-8")


def _pct(value: float) -> str:
    return f"{round(value * 100)}%"


class TestTheWorkedExample:
    def test_the_pair_scores(self):
        pairs = {
            ("weather", "whether"): "0.90",
            ("forecast", "forcast"): "0.88",
            ("postpone", "postpone"): "1.00",
            ("the", "our"): "0.00",
            ("picnic", "picnick"): "0.86",
        }
        for (word, heard), shown in pairs.items():
            assert f"{_SCORER.score(word, heard):.2f}" == shown
            _shown(f"| {word} | {heard} | {shown}")

    def test_the_steps(self):
        k1, k2 = _phrases(_WEEKEND_SAID, _WEEKEND)
        speed = SpeedFactor().value(3.5, phrases=2)

        assert HesitationFactor.count(_WEEKEND_SAID) == 2
        assert (k1, k2, round(speed, 2)) == (0.89, 0.62, 0.93)
        _shown("= **0.89**")
        _shown("= **0.62**")
        _shown("= **0.75**")
        _shown("= **0.93**")

    def test_the_grade_and_the_grade_with_meaning(self):
        words = _graded(_WEEKEND_SAID, _WEEKEND, 3.5)
        meaning = _graded(_WEEKEND_SAID, _WEEKEND, 3.5, meant=("postpone the picnic",))

        assert (round(words.raw, 2), int(words)) == (0.75, EASE_HARD)
        assert (round(meaning.raw, 2), int(meaning)) == (0.94, EASE_GOOD)
        _shown(f"**{_pct(words.score)} → Hard**")
        _shown(f"**{_pct(meaning.score)} → Good**")


class TestMatchingAPhrase:
    def test_the_basic_example(self):
        assert _phrases("deliverd on time", ("delivered on time",)) == [0.96]
        _shown("(0.89 + 1 + 1) ÷ 3 = **0.96**")

    def test_the_line_up_table(self):
        rows = {
            "delivered": "0.11 | **1.00** | 0.11 | 0.22",
            "on": "0.00 | 0.00 | 0.50 | 0.00",
            "time": "0.25 | 0.22 | 0.25 | **1.00**",
        }
        for word, shown in rows.items():
            scores = [_SCORER.score(word, heard) for heard in ("we", "delivered", "in")]
            scores.append(_SCORER.score(word, "time"))
            plain = " | ".join(f"{score:.2f}" for score in scores)
            assert plain == shown.replace("**", "")
            _shown(f"| **{word}** | {shown} |")
        assert _phrases("we delivered in time", ("delivered on time",)) == [0.67]
        _shown("2.00 ÷ 3 = **0.67**")

    @pytest.mark.parametrize(
        ("said", "score"),
        [
            ("delivered on time", 1.0),
            ("deliverd on time", 0.96),
            ("delivered in time", 0.67),
            ("delivered late", 0.0),
            ("arrived on schedule", 0.0),
            ("finished the project", 0.0),
        ],
    )
    def test_the_small_table(self, said, score):
        assert _phrases(said, ("delivered on time",)) == [score]
        _shown(f"| {said} | {score:.2f}" if score else f"| {said} | 0")


class TestTheEdgeCases:
    @pytest.mark.parametrize(
        ("said", "fourth"),
        [
            ("on time, we delivered", 0.67),
            ("delivered everything on time", 1.0),
            ("we delivered it", 0.0),
            ("delivered on thyme", 0.97),
            ("delivered late, sorry, delivered on time", 1.0),
            ("shipped on time", 0.67),
        ],
    )
    def test_the_fourth_phrase(self, said, fourth):
        assert _phrases(said)[3] == fourth
        _shown(f'*"{said}"* | ④ {fourth:.2f}' if fourth else f'*"{said}"* | ④ 0')

    def test_the_order_of_the_phrases_does_not_matter(self):
        said = "delivered on time, daily check-ins, split the work, tight deadline"
        assert _phrases(said) == [1.0, 1.0, 1.0, 1.0]

    def test_one_word_serves_two_phrases(self):
        assert _phrases("tight deadline", ("tight deadline", "deadline extension")) == [
            1.0,
            0.5,
        ]
        _shown("1.00 and 0.50", "1,00 và 0,50")

    def test_a_self_correction_costs_its_share(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=2)

        assert SelfCorrectionFactor().penalty(attempt, 4) == 0.0625
        _shown("25% ÷ 4 = −6.25%")


class TestAWholeAnswer:
    def test_it(self):
        graded = _graded(_WHOLE_SAID, _PROJECT, 3.0)

        assert _phrases(_WHOLE_SAID) == [1.0, 1.0, 1.0, 0.96]
        assert SpeedFactor().value(3.0, phrases=4) == 1.0
        assert (round(graded.raw, 2), _pct(graded.score), int(graded)) == (
            0.99,
            "99%",
            EASE_EASY,
        )
        _shown("correct = **0.99**", "đúng = **0,99**")
        _shown("**99% → Easy**")


class TestOneWord:
    @pytest.mark.parametrize(
        ("said", "latency", "shown", "ease"),
        [
            ("evoke", 1.2, "100%", EASE_EASY),
            ("evokes", 1.2, "90%", EASE_GOOD),
            ("um… evoke", 4.0, "83%", EASE_GOOD),
            ("um, uh… evoke", 6.0, "68%", EASE_HARD),
            ("invoke… evoke", 3.0, "70%", EASE_HARD),
            ("provoke", 1.2, "0%", EASE_AGAIN),
        ],
    )
    def test_the_table(self, said, latency, shown, ease):
        graded = _graded(said, ("evoke",), latency, answer="evoke")

        assert (_pct(graded.score), int(graded)) == (shown, ease)
        _shown(f'*"{said}"*')
        assert shown in (_GUIDE / "README.md").read_text(encoding="utf-8")

    def test_the_parts_it_shows(self):
        assert f"{SpeedFactor().value(4.0):.2f}" == "0.88"
        assert f"{SpeedFactor().value(3.0):.2f}" == "0.94"
        assert f"{_SCORER.score('evoke', 'provoke'):.2f}" == "0.57"
        _shown(
            "speed 0.88 × hesitation 0.95 × self-correction 1.00",
            "tốc độ 0,88 × ngập ngừng 0,95 × tự sửa 1,00",
        )
        _shown(
            "speed 0.94 × hesitation 1.00 × self-correction 0.75",
            "tốc độ 0,94 × ngập ngừng 1,00 × tự sửa 0,75",
        )


class TestWrongPhrases:
    def test_words_alone_and_with_meaning(self):
        words = _graded(_WRONG_SAID, _PROJECT, 3.0)
        meaning = _graded(
            _WRONG_SAID,
            _PROJECT,
            3.0,
            meant=("tight deadline", "split the work", "delivered on time"),
        )

        assert _phrases(_WRONG_SAID) == [0.5, 0.0, 0.0, 0.67]
        assert (round(words.score, 2), int(words)) == (0.29, EASE_AGAIN)
        assert (_pct(meaning.score), int(meaning)) == ("75%", EASE_HARD)
        _shown("**0.29 → Again**", "**0,29 →\n  Again**")
        _shown("**75% → Hard**")

"""One given answer graded for a feature that asks its card in steps: the accuracy the answer
script would measure, the card's own bands, one row in the statistics, nothing staged.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.reviewer.ease_pipeline import AdjustedScore, AnswerMarks, GradeSource
from omnia.plugins.grading.answer_grading import AnswerGradingPlugin
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.grading.answer_grading.scoring.given import (
    GivenAnswerMarks,
    TypedMeasure,
)
from omnia.plugins.grading.answer_grading.stats.store import (
    RESULT_BAD,
    RESULT_EMPTY,
    RESULT_GOOD,
    RESULT_MISS,
)
from tests.plugins.grading.answer_grading.test_answer_grading import (
    _choice_rows,
    _context,
    _logged_rows,
    fake_mw,
)

__all__ = ["fake_mw"]

_CARD = types.SimpleNamespace(id=42)


def _ratio(expected: str, typed: str, *, case=True, loose=False) -> float:
    return TypedMeasure.of(expected, typed, case_sensitive=case, loose=loose).ratio


class _Rig:
    def __init__(self, **settings) -> None:
        self.typed_rows: list[int] = []
        self.picks: list = []
        self.sources: list = []
        self.on = True
        read = AnswerGradingSettings(**settings)
        self.marks = GivenAnswerMarks(
            lambda _card: read if self.on else None,
            self._adjust,
            lambda _card, result: self.typed_rows.append(result),
            lambda _card, event: self.picks.append((event.correct, event.total)),
        )

    def _adjust(self, _card, source, score):
        self.sources.append(source)
        return AdjustedScore.unchanged(score)


class TestTheAccuracy:
    def test_as_the_answer_script_counts_the_comparison(self):
        # Anki marks "nec·es·ary": 8 of 9 letters right on both lines, one wrong, one missing.
        assert _ratio("necessary", "neccesary") == pytest.approx(16 / 18)
        assert _ratio("Saturday", "Saturday") == 1.0
        assert _ratio("Saturday", "") == 0.0

    def test_what_only_joins_words_does_not_count(self):
        assert _ratio("pom-pom", "pom pom") == _ratio("the girl's", "the girls") == 1.0

    def test_case_and_punctuation_count_unless_told_otherwise(self):
        assert _ratio("Kent", "kent") < 1.0
        assert _ratio("Kent", "kent", case=False) == 1.0
        assert _ratio("Yes, there is.", "Yes there is") < 1.0
        assert _ratio("Yes, there is.", "Yes there is", loose=True) == 1.0


class TestATypedAnswer:
    def test_the_closest_accepted_form_is_graded_by_the_cards_bands(self):
        rig = _Rig(threshold=0.97, again_threshold=0.9)

        right = rig.marks.typed(_CARD, ["half past seven", "7.30"], "7.30")
        near = rig.marks.typed(_CARD, ["Saturday"], "Saterday")

        assert (int(right), right.score, right.source) == (3, 1.0, GradeSource.TYPED)
        assert int(near) == 1
        assert rig.sources == [GradeSource.TYPED] * 2

    @pytest.mark.parametrize(
        ("typed", "result"),
        [
            ("Saturday", RESULT_GOOD),
            ("Saturdayy", RESULT_BAD),
            ("Satur", RESULT_MISS),
            ("", RESULT_EMPTY),
        ],
    )
    def test_each_is_logged_once(self, typed, result):
        rig = _Rig()

        rig.marks.typed(_CARD, ["Saturday"], typed)

        assert rig.typed_rows == [result]

    def test_a_band_set_to_no_and_a_card_switched_off_grade_nothing(self):
        rig = _Rig(pass_ease="no")
        assert rig.marks.typed(_CARD, ["Saturday"], "Saturday") is None
        rig.on = False
        assert rig.marks.typed(_CARD, ["Saturday"], "") is None
        assert rig.marks.choice(_CARD, True, 0) is None
        assert rig.typed_rows == [RESULT_GOOD] and rig.picks == []

    def test_nothing_to_compare_with_grades_nothing(self):
        assert _Rig().marks.typed(_CARD, ["", " "], "Saturday") is None


class TestAPick:
    def test_by_the_choice_bands_slow_deduction_included(self):
        rig = _Rig()

        assert int(rig.marks.choice(_CARD, True, 2000)) == 3
        slow = rig.marks.choice(_CARD, True, 60_000)
        assert (int(slow), slow.score, slow.raw) == (2, 0.75, 1.0)
        assert int(rig.marks.choice(_CARD, False, 2000)) == 1
        assert rig.picks == [(1, 1), (1, 1), (0, 1)]


class TestAShareOfOneAnswer:
    @pytest.mark.parametrize(
        ("share", "ease"),
        [(1.0, 3), (2 / 3, 2), (0.5, 2), (1 / 3, 1), (0.0, 1), (9, 3)],
    )
    def test_the_cards_choice_bands_grade_it_and_nothing_is_logged(self, share, ease):
        rig = _Rig()

        graded = rig.marks.share(_CARD, share)

        assert int(graded) == ease and graded.source is GradeSource.CHOICE
        assert rig.picks == [] and rig.typed_rows == []

    def test_the_bands_are_the_cards_own(self):
        rig = _Rig(choice_good_from=0.95, choice_hard_from=0.9)

        assert int(rig.marks.share(_CARD, 0.92)) == 2

    def test_nothing_where_the_feature_is_off(self):
        rig = _Rig()
        rig.on = False

        assert rig.marks.share(_CARD, 1.0) is None


class TestPublishedWhileOn:
    def test_graded_logged_and_never_staged_on_the_card(self, fake_mw):
        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        marks = AnswerMarks.lookup()

        assert int(marks.typed(fake_mw.card, ["Saturday"], "Saturday")) == 3
        assert int(marks.choice(fake_mw.card, False, 100)) == 1

        assert _logged_rows(fake_mw.conn) == [(42, 7, 7, RESULT_GOOD)]
        assert len(_choice_rows(fake_mw.conn)) == 1
        assert ctx.ease.compute_ease(fake_mw.card, 2) == 2
        plugin.on_disable(ctx)
        assert AnswerMarks.lookup() is None

    def test_a_card_asked_elsewhere_with_no_box_is_not_described(
        self, fake_mw, monkeypatch
    ):
        from omnia.core.system import anki_compat

        box = {"has": False}
        monkeypatch.setattr(
            anki_compat, "card_has_typing_box", lambda _card: box["has"]
        )
        monkeypatch.setattr(anki_compat, "card_template_sources", lambda _c: ("", ""))
        ctx = _context(AnswerGradingSettings())
        plugin = AnswerGradingPlugin()
        plugin.on_enable(ctx)
        assert not plugin._status(fake_mw.card).applies

        ctx.answers.askers.claim("steps", lambda _card: True)

        assert plugin._status(fake_mw.card) is None
        box["has"] = True  # it still measures a box: said as ever
        assert plugin._status(fake_mw.card) is not None
        plugin.on_disable(ctx)

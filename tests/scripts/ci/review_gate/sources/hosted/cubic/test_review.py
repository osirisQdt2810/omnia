"""Tests for a Cubic review's summary (:class:`CubicReview`), on a real review."""

from __future__ import annotations

from review_gate.sources.hosted.cubic.review import CubicReview

from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import HEAD, RECORDED


class TestCubicReview:
    def test_the_real_summary_is_read(self):
        (review,) = CubicReview.of([RECORDED["review"]])
        assert review.commit == HEAD
        assert review.issues == 7
        assert review.summary == "7 issues found across 95 files"

    def test_its_violations_carry_path_line_and_level(self):
        (review,) = CubicReview.of([RECORDED["review"]])
        first, *_ = review.violations()
        assert (first.path, first.line, first.level) == (
            "tests/test_build_wheels.py",
            47,
            "P2",
        )
        assert first.text.startswith("This checks only `omnia-kernels`")
        assert len(review.violations()) == 3

    def test_other_reviews_are_not_cubics(self):
        other = {
            "user": {"login": "coderabbitai[bot]"},
            "body": RECORDED["review"]["body"],
        }
        assert CubicReview.of([other]) == []

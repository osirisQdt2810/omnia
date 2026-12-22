"""The exam markup's one error: ``MarkupError``."""

from __future__ import annotations

from omnia.plugins.samples.sample.ielts.exam_markup import MarkupError


class TestMarkupError:
    def test_it_keeps_its_line_and_message_and_reads_with_both(self):
        error = MarkupError(4, "question 4 is asked twice")

        assert (error.line, error.message) == (4, "question 4 is asked twice")
        assert str(error) == "line 4: question 4 is asked twice"
        assert isinstance(error, ValueError)

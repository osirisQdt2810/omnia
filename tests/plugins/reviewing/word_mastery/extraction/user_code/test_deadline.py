"""A time limit on the learner's code, enforced from inside the thread that runs it."""

from __future__ import annotations

import sys

import pytest

from omnia.core.system.user_code import UserModule
from omnia.plugins.reviewing.word_mastery.extraction.user_code import (
    Deadline,
    RuleTimeoutError,
)


class TestTheDeadline:
    def test_a_loop_that_never_ends_is_stopped(self):
        def forever() -> None:
            while True:
                pass

        with pytest.raises(RuleTimeoutError), Deadline(0.05):
            forever()

    def test_a_one_line_loop_is_stopped_too(self):
        # Before Python 3.12 a one-line loop emits no line events: instructions are traced.
        forever = UserModule.execute(
            "def forever():\n    while True: pass\n",
            "omnia_test_one_line_loop",
            "<test>",
        ).forever

        with pytest.raises(RuleTimeoutError), Deadline(0.05):
            forever()

    def test_quick_code_runs_and_the_tracer_is_put_back(self):
        before = sys.gettrace()
        with Deadline(1.0):
            total = sum(range(100))
        assert total == 4950 and sys.gettrace() is before

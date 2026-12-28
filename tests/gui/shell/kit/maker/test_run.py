"""One run at a time, each answering for itself."""

from __future__ import annotations

import threading

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.shell.kit.maker import WorkInHand  # isort: skip


def _begin(work: WorkInHand, told: list):
    kept = {}

    def start(heard):
        kept["step"] = heard.meanwhile(lambda *what: told.append(("step", *what)))
        kept["done"] = heard.last(
            lambda *what: told.append(("done", *what)),
            too_late=lambda *what: told.append(("late", *what)),
        )
        kept["stop"] = threading.Event()
        return kept["stop"]

    work.begin(start)
    return kept


class TestWorkInHand:
    def test_it_is_heard_until_its_last_word(self):
        work, told = WorkInHand(), []
        run = _begin(work, told)

        run["step"](1, 5)
        assert work.busy
        run["done"]("draft")
        run["step"](2, 5)

        assert told == [("step", 1, 5), ("done", "draft")] and not work.busy

    def test_a_stopped_run_is_not_listened_to_and_what_it_made_is_dropped(self):
        work, told = WorkInHand(), []
        run = _begin(work, told)

        work.stop()
        run["step"](1, 5)
        run["done"]("draft")

        assert run["stop"].is_set() and told == [("late", "draft")]

    def test_the_run_before_says_nothing_of_the_one_now(self):
        work, told = WorkInHand(), []
        before = _begin(work, told)
        work.stop()
        now = _begin(work, told)

        before["done"]("old")
        assert work.busy
        now["done"]("new")

        assert told == [("late", "old"), ("done", "new")]

    def test_asked_to_stop_it_still_tells_what_is_ready(self):
        work, told = WorkInHand(), []
        run = _begin(work, told)

        work.ask_to_stop()
        run["done"]("half")

        assert run["stop"].is_set() and told == [("done", "half")]

    def test_work_that_answers_before_it_has_started_is_heard(self):
        work, told = WorkInHand(), []

        def start(heard):
            heard.last(told.append)("at once")
            return threading.Event()

        work.begin(start)

        assert told == ["at once"] and not work.busy
        work.stop()  # harmless

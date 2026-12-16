"""The short notices a long background job shows: start, every 100 notes, end."""

from __future__ import annotations

from omnia.core.system.concurrency.notifier import ProgressNotifier


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _notifier(clock: _Clock, shown: list[str]) -> ProgressNotifier:
    return ProgressNotifier("Generate Smart Fields", show=shown.append, clock=clock)


class TestTheStartAndTheEnd:
    def test_the_start_says_it_runs_in_the_background_with_the_count(self):
        shown: list[str] = []
        _notifier(_Clock(), shown).started(4203)

        assert shown == [
            "Omnia · Generate Smart Fields: running in background · 0 / 4,203 notes"
        ]

    def test_a_resumed_job_starts_from_where_it_got_to(self):
        shown: list[str] = []
        _notifier(_Clock(), shown).started(4203, 1200)

        assert shown[-1].endswith("1,200 / 4,203 notes")

    def test_the_end_counts_the_generated_and_the_failed(self):
        shown: list[str] = []
        notifier = _notifier(_Clock(), shown)
        notifier.started(4203)

        notifier.finished(4203, 23)

        assert shown[-1] == (
            "Omnia · Generate Smart Fields: done · 4,180 generated · 23 failed"
        )

    def test_a_stopped_job_says_so(self):
        shown: list[str] = []
        notifier = _notifier(_Clock(), shown)
        notifier.started(10)

        notifier.finished(3, stopped=True)

        assert (
            shown[-1]
            == "Omnia · Generate Smart Fields: stopped · 3 generated · 0 failed"
        )

    def test_skips_and_the_outcome_are_named_when_there_are_some(self):
        shown: list[str] = []
        notifier = _notifier(_Clock(), shown)
        notifier.started(10)

        notifier.finished(10, 1, skipped=2, outcome="7 note(s) updated")

        assert shown[-1] == (
            "Omnia · Generate Smart Fields: done · 7 generated · 1 failed · 2 skipped"
            " · 7 note(s) updated"
        )


class TestThePeriodicNotice:
    def test_every_hundred_notes_with_the_counts_and_the_time_left(self):
        clock, shown = _Clock(), []
        notifier = _notifier(clock, shown)
        notifier.started(4203)

        clock.now += 130
        notifier.progress(99)
        assert len(shown) == 1  # not yet a hundred
        clock.now += 2 * 3600 * 300 / 3903 - 130  # this pace leaves about 2 h
        notifier.progress(300, 4)

        assert shown[-1] == (
            "Omnia · Generate Smart Fields: 300 / 4,203 notes · 296 generated · 4 failed"
            " · about 2 h left"
        )

    def test_never_two_within_two_minutes(self):
        clock, shown = _Clock(), []
        notifier = _notifier(clock, shown)
        notifier.started(1000)

        clock.now += 60
        notifier.progress(100)  # a minute after the start notice
        clock.now += 30
        notifier.progress(200)  # still under two minutes
        clock.now += 60
        notifier.progress(250)  # two minutes passed, but no new hundred yet
        notifier.progress(300)

        assert len(shown) == 2
        assert shown[-1].startswith("Omnia · Generate Smart Fields: 300 / 1,000 notes")

    def test_at_most_one_per_hundred_notes(self):
        clock, shown = _Clock(), []
        notifier = _notifier(clock, shown)
        notifier.started(1000)

        for done in range(100, 200, 10):
            clock.now += 600
            notifier.progress(done)

        assert len(shown) == 2

    def test_the_time_left_in_minutes_and_the_word_of_the_job(self):
        clock, shown = _Clock(), []
        notifier = ProgressNotifier(
            "Refresh derived fields",
            show=shown.append,
            succeeded="checked",
            clock=clock,
        )
        notifier.started(400)

        clock.now += 600  # 100 notes in 10 minutes: 300 left is about 30 minutes
        notifier.progress(100)

        assert shown[-1] == (
            "Omnia · Refresh derived fields: 100 / 400 notes · 100 checked · 0 failed"
            " · about 30 min left"
        )


class TestWritesThatLag:
    def test_says_processed_and_written_and_why_the_writes_wait(self):
        clock, shown = _Clock(), []
        notifier = _notifier(clock, shown)
        notifier.started(4203)

        clock.now += 2400
        notifier.progress(1200, 3, written=880, waiting=True)

        assert shown[-1].startswith(
            "Omnia · Generate Smart Fields: 1,200 / 4,203 processed · 880 written"
            " (writes wait until you leave review) · 3 failed · about "
        )

    def test_writes_caught_up_read_as_usual(self):
        clock, shown = _Clock(), []
        notifier = _notifier(clock, shown)
        notifier.started(400)

        clock.now += 600
        notifier.progress(100, written=100)

        assert shown[-1].startswith("Omnia · Generate Smart Fields: 100 / 400 notes · ")

"""One chunk's progress written into the job's tracker (the Smart Notes card's bar)."""

from __future__ import annotations

from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.generation.browser import JobSlice


class TestAJobSlice:
    def test_counts_are_shifted_by_the_notes_already_done(self):
        tracker = JobTracker("Generating")
        tracker.start(120)

        JobSlice(tracker, 100).publish(7, 20)

        assert tracker.snapshot().summary() == "Generating 107 of 120"

    def test_starting_and_finishing_are_left_to_the_runner(self):
        tracker = JobTracker()
        tracker.start(10)
        part = JobSlice(tracker, 0)

        part.start(5)
        part.finish()

        assert (tracker.snapshot().total, tracker.snapshot().active) == (10, True)

    def test_a_stop_asked_for_by_a_reader_reaches_the_batch(self):
        # The Stop button on the card writes the tracker; the driver reads it between cohorts.
        tracker = JobTracker()
        tracker.start(5)
        part = JobSlice(tracker, 0)

        tracker.cancel()

        assert part.cancelled() is True

    def test_a_hold_is_shown_on_the_bar(self):
        tracker = JobTracker()
        tracker.start(5)

        JobSlice(tracker, 0).hold("waiting")

        assert tracker.snapshot().held == "waiting"

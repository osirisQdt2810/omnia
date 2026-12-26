"""One showing's walk: in lesson order from the first idea, each answered once."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    IdeaMark,
    LessonWalk,
)

_IDEAS = tuple(Idea(name, name.lower()) for name in ("Name", "Day", "Time"))


def _walk() -> LessonWalk:
    walk = LessonWalk(7, 3)
    assert walk.begin(_IDEAS)
    return walk


class TestTheWalk:
    def test_from_the_first_idea_on(self):
        walk = _walk()
        assert walk.next_waiting() == 0

        walk.record(IdeaMark(0, False))
        walk.record(IdeaMark(2, True))

        assert walk.next_waiting() == 1
        assert [mark.index for mark in walk.marks] == [0, 2]
        assert not walk.finished

    def test_an_answered_idea_is_locked(self):
        walk = _walk()
        first = IdeaMark(0, False, "Nam")

        assert walk.record(first)
        assert not walk.record(IdeaMark(0, True, "Name"))
        assert walk.mark_of(0) is first

    def test_an_idea_it_does_not_have_is_no_idea(self):
        assert not _walk().record(IdeaMark(3, True))

    def test_drawn_again_it_goes_on_and_edited_it_starts_over(self):
        walk = _walk()
        walk.record(IdeaMark(0, True))

        assert walk.begin(_IDEAS) and len(walk.marks) == 1
        assert walk.begin(_IDEAS[:2]) and walk.marks == ()

    def test_each_exercise_keeps_what_it_came_to(self):
        walk = LessonWalk(7, 3)
        written = IdeaMark(0, True, "Name")
        walk.begin(_IDEAS, "write")
        walk.record(written)

        # The very same ideas, said instead of written: none of them is answered.
        assert walk.begin(_IDEAS, "say") and walk.marks == ()
        walk.pause()
        assert walk.next_waiting() is None and not walk.ideas

        assert walk.begin(_IDEAS, "write") and walk.marks == (written,)

    def test_turned_over_nothing_more_is_answered(self):
        walk = _walk()
        walk.close()

        assert walk.next_waiting() is None
        assert not walk.record(IdeaMark(0, True)) and not walk.begin(_IDEAS)

    def test_no_ideas_is_no_walk(self):
        assert not LessonWalk(7, 3).begin(())


class TestTold:
    """What the Assistant is told of a lesson."""

    def test_each_idea_what_was_answered_and_what_it_was(self):
        walk = _walk()
        walk.record(IdeaMark(0, True, "Name", spoken=True))
        walk.record(IdeaMark(1, False, "Sunday"))

        assert walk.told(2).splitlines() == [
            "This lesson has 3 parts, asked one after another.",
            '1. Name: the learner said "Name", right',
            '2. Day: the learner answered "Sunday", wrong; the answer is "day"',
            "3. Time (on the screen now): not answered",
        ]

    def test_one_that_ran_out_of_time_and_the_whole_lesson(self):
        walk = _walk()
        walk.record(IdeaMark(0, False))
        told = walk.told(None)

        assert '1. Name: no answer, wrong; the answer is "name"' in told
        assert "on the screen now" not in told

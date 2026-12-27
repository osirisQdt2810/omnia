"""One showing's walk: in lesson order from the first idea, each answered once."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    IdeaMark,
    LessonWalk,
    TeacherNote,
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


class TestAmending:
    def test_a_note_replaces_the_mark_even_after_the_card_was_turned_over(self):
        walk = _walk()
        walk.record(IdeaMark(0, False, "Yes.", checked=True, pending=True))
        walk.close()
        noted = IdeaMark(0, True, "Yes.", checked=True, ticks=(True,))

        assert walk.amend(noted) and walk.mark_of(0) is noted
        assert not walk.amend(IdeaMark(1, True))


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

    def test_a_free_answer_with_its_ticks_and_the_teachers_note(self):
        walk = LessonWalk(7, 3)
        walk.begin(
            (Idea("Music", "", free=True, checks=("Answers first", "A detail")),)
        )
        note = TeacherNote(
            fix="Say when.", better="Yes, on Sundays.", more=("Say why.", "Slower.")
        )
        walk.record(
            IdeaMark(0, False, "Yes.", checked=True, ticks=(True, False), note=note)
        )

        assert walk.told(None).splitlines()[1] == (
            '1. Music: the learner answered "Yes."; the teacher\'s ticks: Answers first: yes; '
            "A detail: no; to fix: Say when.; Say why.; Slower.; better: Yes, on Sundays."
        )

    def test_one_said_aloud_that_nobody_heard(self):
        walk = LessonWalk(7, 3)
        walk.begin((Idea("Music", "", free=True, checks=("Answers first",)),))
        walk.record(IdeaMark(0, False, checked=True, own=True))

        assert walk.told(0).endswith("answered aloud, not heard")

    def test_the_question_on_screen_comes_with_all_it_shows(self):
        """Its code and what its picture shows are in no other words the Assistant gets."""
        walk = LessonWalk(7, 3)
        asks = "What does it print? print(1) Picture: one box."
        walk.begin(
            (Idea("One", "1", question=asks), Idea("Two", "2", question="Else?"))
        )

        assert (
            "1. One (on the screen now): not answered\n   It asks: What" in walk.told(0)
        )
        assert "Else?" not in walk.told(0)
        assert "It asks" not in walk.told(None)

"""Which old Interview Speaking notes fold into which question note."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.merge import (
    MERGED_TAG,
    InterviewMergePlan,
    MergeNote,
)

_PROMPT = "Tell me about a project you are proud of."
_PARTS = "The situation || My task || What I did || The result"


def _ask(nid: int = 1, **fields: str) -> MergeNote:
    base = {
        "ID": "PD-PROUD",
        "Prompt": _PROMPT,
        "Answer": "I cached the product data, and pages loaded faster.",
        "Topic": "A project you are proud of",
        "StoryID": "proud",
        "AskCard": "x",
    }
    return MergeNote(nid, {**base, **fields})


def _old(nid: int, card: str, tags: tuple[str, ...] = (), **fields: str) -> MergeNote:
    return MergeNote(nid, {"Prompt": _PROMPT, f"{card}Card": "x", **fields}, tags)


def _order(nid: int = 2, **fields: str) -> MergeNote:
    return _old(nid, "Order", **{"Options": _PARTS, **fields})


def _shadow(nid: int = 3, **fields: str) -> MergeNote:
    return _old(nid, "Shadow", **{"Answer audio": "[sound:model.wav]", **fields})


def _run(nid: int = 4, **fields: str) -> MergeNote:
    return _old(nid, "Run", **{"RunCues": _PARTS, **fields})


class TestMatching:
    def test_old_notes_fold_into_the_ask_note_with_the_same_prompt(self):
        (merge,) = InterviewMergePlan([_ask(), _order(), _shadow(), _run()]).merges()

        assert merge.target.note_id == 1
        assert [s.note_id for s in merge.sources] == [2, 3, 4]
        assert dict(merge.changes) == {
            "AskCard": "",
            "Parts": _PARTS,
            "Answer audio": "[sound:model.wav]",
            "RunCues": _PARTS,
        }
        assert merge.cards_after() == ("Ask", "Order", "Shadow", "Run")

    def test_the_prompt_matches_without_markup_case_or_spacing(self):
        order = _order(Prompt="<b>tell me about a  project</b> you are proud of.")

        (merge,) = InterviewMergePlan([_ask(), order]).merges()

        assert merge.sources == (order,)

    def test_a_changed_prompt_matches_by_topic_and_story(self):
        order = _order(
            Prompt="Walk me through that project.",
            Topic="A project you are proud of",
            StoryID="proud",
        )
        other = _ask(9, Prompt="Why this role?", Topic="Why this role", StoryID="")

        (merge,) = InterviewMergePlan([_ask(), other, order]).merges()

        assert merge.target.note_id == 1

    def test_two_ask_notes_with_one_prompt_are_told_apart_by_beat(self):
        first, second = _ask(1, Beat="1/2"), _ask(5, Beat="2/2")
        order = _order(Topic="A project you are proud of", Beat="2/2")

        (merge,) = InterviewMergePlan([first, second, order]).merges()

        assert merge.target.note_id == 5

    def test_no_match_is_skipped_with_its_reason(self):
        plan = InterviewMergePlan([_ask(), _order(Prompt="Something else entirely.")])

        assert plan.merges() == []
        (skip,) = plan.skipped()
        assert skip.note.note_id == 2
        assert "no Ask note has its Prompt" in skip.reason

    def test_an_ambiguous_match_is_skipped(self):
        plan = InterviewMergePlan([_ask(1), _ask(5), _order(Topic="", StoryID="")])

        assert plan.merges() == []
        assert "several Ask notes" in plan.skipped()[0].reason


class TestNothingIsLost:
    def test_an_ask_note_without_an_answer_is_never_a_target(self):
        # Without a marker it would need an Answer to keep its Ask card.
        plan = InterviewMergePlan([_ask(Answer=""), _order()])

        assert plan.merges() == []
        assert "no Answer" in plan.skipped()[0].reason

    def test_an_ask_note_without_a_prompt_is_never_a_target(self):
        # Two empty prompts are no match, and a note with no marker needs a Prompt for any card.
        plan = InterviewMergePlan([_ask(Prompt=""), _order(Prompt="")])

        assert plan.merges() == []
        assert "no Ask note has its Prompt" in plan.skipped()[0].reason

    def test_an_ask_note_without_a_prompt_found_by_topic_is_skipped(self):
        order = _order(Prompt="", Topic="A project you are proud of", StoryID="proud")

        plan = InterviewMergePlan([_ask(Prompt=""), order])

        assert plan.merges() == []
        assert "no Prompt" in plan.skipped()[0].reason

    def test_a_different_value_already_there_is_never_overwritten(self):
        ask = _ask(**{"Answer audio": "[sound:mine.wav]"})

        plan = InterviewMergePlan([ask, _shadow()])

        assert plan.merges() == []
        assert "already has another Answer audio" in plan.skipped()[0].reason

    def test_the_same_value_already_there_still_folds_the_old_note(self):
        ask = _ask(**{"Answer audio": "[sound:model.wav]"})

        (merge,) = InterviewMergePlan([ask, _shadow()]).merges()

        assert dict(merge.changes) == {"AskCard": ""}

    def test_a_second_order_note_for_one_question_is_skipped(self):
        plan = InterviewMergePlan([_ask(), _order(2), _order(7, Options="A || B")])

        (merge,) = plan.merges()
        assert [s.note_id for s in merge.sources] == [2]
        assert plan.skipped()[0].note.note_id == 7

    def test_an_old_note_with_nothing_to_carry_is_skipped(self):
        plan = InterviewMergePlan([_ask(), _order(Options="")])

        assert plan.merges() == []
        assert "its Options is empty" in plan.skipped()[0].reason

    def test_notes_merged_before_and_new_notes_are_left_alone(self):
        done = _order(tags=(MERGED_TAG,))
        new = MergeNote(8, {"Prompt": _PROMPT, "Answer": "A.", "Parts": _PARTS})

        plan = InterviewMergePlan([_ask(), done, new])

        assert (plan.merges(), plan.skipped()) == ([], [])


class TestReport:
    def test_the_dry_run_lists_merges_skips_and_a_total(self):
        plan = InterviewMergePlan([_ask(), _order(), _run(5, Prompt="Unknown.")])

        assert plan.report() == [
            "Ask 1 (PD-PROUD) <- Order 2; cards: Ask + Order",
            "skip Run 5: no Ask note has its Prompt, and it has no Topic with a "
            "StoryID or Beat",
            "1 question notes, 1 old notes folded in, 1 skipped",
        ]

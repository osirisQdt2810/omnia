"""Listed follow-ups: the questions a note lists that no note asks, once each."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    ListedFollowUps,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)


def _listing(nid: int, follow_ups: str):
    return ThreadSpec().read(nid, [], {"FollowUps": follow_ups})


class TestListedFollowUps:
    def test_questions_compare_without_case_spacing_or_closing_punctuation(self):
        assert ListedFollowUps.key("  Why  NOT? ") == ListedFollowUps.key("why not")

    def test_only_what_nothing_asked_becomes_a_step_once(self):
        listed = ListedFollowUps(["Why?"])

        found = listed.after([_listing(1, "why || How? || Fine."), _listing(2, "how")])

        assert [s.questions for s in found] == [("How?",), ("Fine.",)]
        assert all(not s.answered for s in found)

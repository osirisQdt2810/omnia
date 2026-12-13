"""Tests for one PR's items as one issue comment (:class:`DebtComment`)."""

from __future__ import annotations

from tech_debt.issue import DebtComment, DebtEntry
from tech_debt.item import DebtItem

from tests.scripts.ci.tech_debt.recorded import recorded


def item(title: str) -> DebtItem:
    return DebtItem(title, "src/app/pool.py", "3", "Minor", "coderabbit", "u", 7)


class TestTheBody:
    def test_a_new_comment_has_the_marker_heading_and_items(self):
        comment = DebtComment(7, "Warm-up\nlanes")
        comment.append(item("First.").render())
        comment.append(item("Second.").render())
        assert comment.render().startswith(
            "<!-- tech-debt-pr=7 -->\n### From #7 (Warm-up lanes): 2 items\n\n- [ ] **First.**"
        )
        assert comment.id is None and comment.changed

    def test_a_recorded_comment_reads_back_unchanged(self):
        recorded_comment = recorded("debt_comments")[0]
        comment = DebtComment.parse(recorded_comment)
        assert comment is not None
        assert (comment.pr, comment.title, comment.id) == (5, "Lane pool", 501)
        assert comment.url.endswith("#issuecomment-501")
        assert not comment.changed
        assert comment.render() == recorded_comment["body"]
        assert [e.done for e in comment.entries()] == [True, True, False]

    def test_a_comment_without_the_marker_is_none(self):
        assert DebtComment.parse({"id": 1, "body": "Thanks!"}) is None


class TestTicking:
    def test_only_an_open_item_is_ticked_and_a_hand_tick_is_kept(self):
        comment = DebtComment.parse(recorded("debt_comments")[0])
        hand_ticked, still_open = comment.entries()[1:]
        assert comment.tick(hand_ticked.id, "(fixed in #8)") is False
        assert comment.tick(still_open.id, "(fixed in #8)") is True
        assert comment.tick(still_open.id, "(fixed in #9)") is False
        after = {e.id: e for e in comment.entries()}
        assert after[hand_ticked.id].closed_by == "ticked by hand"
        assert after[still_open.id].closed_by == "fixed in #8"
        assert comment.changed
        assert "### From #5 (Lane pool): 3 items" in comment.render()


class TestTheLimit:
    def test_a_line_that_would_pass_the_limit_does_not_fit(self):
        comment = DebtComment(7, "Big")
        line = item("x" * 1000).render()
        while comment.fits(line):
            comment.append(line)
        assert len(comment.render()) <= DebtComment.LIMIT < 65_536
        assert len(comment.render()) + len(line) > DebtComment.LIMIT - 1
        assert all(isinstance(e, DebtEntry) for e in comment.entries())

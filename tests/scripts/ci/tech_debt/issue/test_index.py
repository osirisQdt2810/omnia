"""Tests for the issue body as an index of the comments (:class:`DebtIndex`)."""

from __future__ import annotations

from tech_debt.issue import DebtComment, DebtIndex
from tech_debt.item import DebtItem

from tests.scripts.ci.tech_debt.recorded import recorded


class TestTheIndex:
    def test_it_counts_the_open_items_and_links_each_comment(self):
        comments = [DebtComment.parse(c) for c in recorded("debt_comments")]
        body = DebtIndex(comments).render()
        assert body.startswith("<!-- omnia-tech-debt -->\n**4 open** of 6 items.\n")
        assert (
            "`Fixes td:<id>`" in body and "A box ticked by hand stays ticked." in body
        )
        assert (
            "- [#5 (Lane pool)](https://github.com/example/repo/issues/1#issuecomment-501):"
            " 1 open of 3"
        ) in body
        assert body.endswith("#issuecomment-503): 2 open of 2\n")

    def test_a_split_pr_names_its_parts_and_an_unposted_one_has_no_link(self):
        item = DebtItem("A.", "a.py", "1", "Minor", "coderabbit", "u", 8)
        first, second = DebtComment(8, "Big"), DebtComment(8, "Big")
        first.append(item.render())
        body = DebtIndex([first, second]).render()
        assert "- #8 (Big): 1 open of 1\n- #8 (Big), part 2: 0 open of 0\n" in body

    def test_a_fully_closed_comment_is_counted_not_listed(self):
        item = DebtItem("A.", "a.py", "1", "Minor", "coderabbit", "u", 8)
        done = DebtComment(8, "Old")
        done.append(item.render().replace("- [ ]", "- [x]", 1))
        body = DebtIndex([done]).render()
        assert "#8 (Old)" not in body
        assert body.endswith("- 1 comment(s) with every item closed (not listed)\n")

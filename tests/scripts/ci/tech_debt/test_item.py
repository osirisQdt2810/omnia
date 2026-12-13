"""Tests for one finding as one checklist line (:class:`DebtItem`)."""

from __future__ import annotations

from tech_debt.item import DebtItem


def item(**changes) -> DebtItem:
    fields = dict(
        title="Name the magic number.",
        path="src/app/relay.py",
        line="40",
        severity="Trivial",
        source="coderabbit",
        url="https://github.com/example/repo/pull/7#discussion_r302",
        pr=7,
    )
    return DebtItem(**{**fields, **changes})


class TestTheStableId:
    def test_it_ignores_the_line_the_pr_and_the_link(self):
        moved = item(line="52", pr=9, url="https://example.com/other")
        assert moved.id == item().id
        assert len(item().id) == 8

    def test_it_ignores_spacing_and_case_in_the_title(self):
        assert item(title="name  the Magic number.").id == item().id

    def test_it_differs_by_source_path_and_title(self):
        ids = {
            item().id,
            item(source="claude").id,
            item(path="src/app/pool.py").id,
            item(title="Another finding.").id,
        }
        assert len(ids) == 4


class TestTheLine:
    def test_it_renders_the_checklist_format(self):
        assert item().render() == (
            "- [ ] **Name the magic number.** — `src/app/relay.py:40` · Trivial ·"
            " coderabbit · [comment](https://github.com/example/repo/pull/7#discussion_r302)"
            f" · from #7 <!-- td:{item().id} -->"
        )

    def test_a_missing_line_shows_the_path_alone_and_markup_is_stripped(self):
        line = item(line="", title="**Bold** <!-- x").render()
        assert "— `src/app/relay.py` ·" in line
        assert line.startswith("- [ ] **Bold x** —")

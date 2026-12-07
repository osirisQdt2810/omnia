"""A guide page cut into its ``##`` sections, the one splitter the reader and the Assistant share."""

from __future__ import annotations

from omnia.core.language.guides import GuideSections


class TestSplit:
    def test_each_section_is_named_by_its_heading_and_the_lead_opens_the_first(self):
        title, sections = GuideSections.split(
            "# Auto Flip\n\nLead.\n\n## What it does\n\nFlips.\n\n## How to use\n\n1. Go.\n"
        )

        assert title == "Auto Flip"
        assert [section.title for section in sections] == [
            "What it does",
            "How to use",
        ]
        assert sections[0].markdown.startswith("Lead.")
        assert sections[0].markdown.endswith("Flips.")
        assert sections[1].markdown == "1. Go."

    def test_a_heading_inside_code_is_not_a_section(self):
        _title, sections = GuideSections.split(
            "# T\n\n## A\n\n```\n## code\n```\n\n## B\n"
        )

        assert [section.title for section in sections] == ["A", "B"]
        assert "## code" in sections[0].markdown

    def test_a_sub_heading_stays_inside_its_section(self):
        _title, sections = GuideSections.split("# T\n## A\n### Inner\nx\n## B\ny\n")

        assert [section.title for section in sections] == ["A", "B"]
        assert "### Inner" in sections[0].markdown

    def test_a_page_with_no_section_is_one_untitled_section(self):
        title, sections = GuideSections.split("# Plain\n\nJust words.\n")

        assert title == "Plain"
        assert [(s.title, s.markdown) for s in sections] == [("", "Just words.")]

    def test_only_the_first_hash_heading_is_the_title(self):
        title, sections = GuideSections.split("# One\n## A\n# Two\n")

        assert title == "One"
        assert "# Two" in sections[0].markdown


class TestHeadingWords:
    def test_a_heading_loses_its_marks(self):
        assert (
            GuideSections.heading_words("**When** `x` goes [wrong](a.md)")
            == "When x goes wrong"
        )

    def test_plain_words_are_kept(self):
        assert GuideSections.heading_words("  How to use ") == "How to use"

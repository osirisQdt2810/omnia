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


_GLOSSARY = """# Terms

Lead.

## Anki · Notes and cards

### Note type

The kind of note.

### Typing box

`{{type:Back}}`.

```
### not a heading
```

## Omnia · Grading

### Measured grade

From your answer.
"""


class TestAnchors:
    def test_a_slug_is_githubs(self):
        assert GuideSections.slug("Ease / grade buttons") == "ease--grade-buttons"
        assert GuideSections.slug("Omnia's **default**") == "omnias-default"
        assert GuideSections.slug("Anki · Notes and cards") == "anki--notes-and-cards"
        assert GuideSections.slug("Ô gõ") == "ô-gõ"

    def test_a_term_is_found_as_its_section_and_its_heading_in_it(self):
        assert GuideSections.find(_GLOSSARY, "note-type") == (0, 0)
        assert GuideSections.find(_GLOSSARY, "typing-box") == (0, 1)
        assert GuideSections.find(_GLOSSARY, "measured-grade") == (1, 0)

    def test_a_section_heading_is_found_as_the_section_itself(self):
        assert GuideSections.find(_GLOSSARY, "omnia--grading") == (1, -1)

    def test_no_such_heading_and_a_heading_in_code_are_not_found(self):
        assert GuideSections.find(_GLOSSARY, "nowhere") is None
        assert GuideSections.find(_GLOSSARY, "not-a-heading") is None
        assert GuideSections.find(_GLOSSARY, "") is None

    def test_a_place_is_named_back_on_another_version_of_the_page(self):
        vietnamese = _GLOSSARY.replace("### Typing box", "### Ô gõ")

        assert GuideSections.anchor(vietnamese, 0, 1) == "ô-gõ"
        assert GuideSections.heading_at(vietnamese, 0, 1) == "Ô gõ"
        assert GuideSections.heading_at(vietnamese, 1, -1) == "Omnia · Grading"

    def test_a_place_that_is_not_there_has_no_anchor(self):
        assert GuideSections.anchor(_GLOSSARY, 0, -1) == ""
        assert GuideSections.anchor(_GLOSSARY, 0, 7) == ""
        assert GuideSections.anchor(_GLOSSARY, 5, 0) == ""

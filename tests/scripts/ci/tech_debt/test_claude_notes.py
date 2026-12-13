"""Tests for the non-blocking notes of a Claude review comment (:class:`ClaudeNotes`)."""

from __future__ import annotations

from tech_debt.claude_notes import ClaudeNote, ClaudeNotes

from tests.scripts.ci.tech_debt.recorded import recorded


def body(index: int) -> str:
    return recorded("claude_comments")[index]["body"]


class TestTheShard:
    def test_the_title_line_names_the_shard(self):
        assert ClaudeNotes.shard(body(1)) == "core"
        assert ClaudeNotes.shard("## Claude review\n\nVERDICT: APPROVE") == ""

    def test_other_comments_are_not_reviews(self):
        assert ClaudeNotes.shard(body(3)) is None  # the marker comment
        assert ClaudeNotes.shard("Thanks!") is None


class TestTheNotes:
    def test_every_non_blocking_item_naming_a_file_is_a_note(self):
        assert ClaudeNotes(body(1)).notes() == [
            ClaudeNote(
                "`_plugin` catches every `KeyError`, so a plugin's own `KeyError` reads as"
                " an unknown plugin.",
                "src/app/router.py",
                "75",
                "Nit",
            ),
            ClaudeNote(
                "the gate cannot be measured before the milestone exists.",
                "docs/architecture.md",
                "1206",
                "Note",
            ),
            ClaudeNote(
                "`dataclasses.replace(...)` in `src/app/factory.py` overwrites per-launch"
                " gauges.",
                "src/app/factory.py",
                "",
                "Note",
            ),
        ]

    def test_a_singular_heading_and_a_path_without_a_line_count(self):
        assert ClaudeNotes(body(2)).notes() == [
            ClaudeNote(
                "the install section names an old flag.", "README.md", "", "Note"
            )
        ]

    def test_blocking_sections_and_file_less_notes_are_left_out(self):
        text = "## Claude review: x\n\n### Blocking\n\n- `a/b.py:1` — a blocker.\n"
        assert ClaudeNotes(text).notes() == []

    def test_a_long_title_is_shortened(self):
        text = "### Non-blocking notes\n\n- `a/b.py` — " + "word " * 40 + "\n"
        (note,) = ClaudeNotes(text).notes()
        assert len(note.title) == ClaudeNotes.LONGEST and note.title.endswith("…")


class TestTheFilesReviewed:
    def test_the_files_reviewed_section_names_what_the_comment_covered(self):
        assert ClaudeNotes(body(1)).reviewed() == {
            "src/app/pool.py",
            "src/app/router.py",
            "src/app/factory.py",
        }

    def test_a_comment_without_the_section_covered_nothing_it_names(self):
        assert ClaudeNotes(body(2)).reviewed() == set()

    def test_a_delta_review_says_so_in_its_files_reviewed_section(self):
        text = (
            "## Claude review: core\n\nA delta of the notes.\n\n### Files reviewed\n\n"
            "Delta review from abc1234.\n\n- `src/app/pool.py`\n"
        )
        assert ClaudeNotes(text).delta() is True
        assert ClaudeNotes(body(1)).delta() is False

    def test_the_word_delta_elsewhere_is_not_a_delta_review(self):
        text = (
            "## Claude review: core\n\n### Files reviewed\n\n- src/app/delta.py\n"
            "- `src/app/pool.py` (a delta of the cache)\n"
        )
        assert ClaudeNotes(text).delta() is False

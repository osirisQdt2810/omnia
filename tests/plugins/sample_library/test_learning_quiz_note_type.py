"""The Learning Quiz sample as Anki and Omnia read it: its fields, its cards, its score reports,
and the guides that explain them.

The note type's field names and order are a contract with every importer that fills it, the
two markers decide which single card a note makes, and the way each template reports a score
decides what Grading Status announces (it recognises only the compact message in a template's
source). The guides quote the cards' own words, so those are pinned to the templates.
"""

from __future__ import annotations

import re

import pytest

from omnia.core import i18n
from omnia.plugins.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.word_mastery.domain.grading import ScoreGrader, TemplateScore
from tests.plugins.sample_library.learning_quiz_page import (
    SAMPLE_DIR,
    CardTemplate,
    templates,
)

FIELDS = [
    "ID",
    "Track",
    "Module",
    "Seq",
    "Format",
    "Grading",
    "Prompt",
    "Code",
    "Steps",
    "Options",
    "AnswerKey",
    "OptionWhy",
    "Answer",
    "Accept",
    "KeyPoints",
    "Explanation",
    "FigureFront",
    "FigureBack",
    "Prereq",
    "Source",
    "Verified",
    "QuizCard",
    "SelfCard",
]
_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)


@pytest.fixture(scope="module")
def sample():
    return SampleCatalog(SAMPLE_DIR.parent).get("learning-quiz")


def _note(**markers: str) -> dict[str, str]:
    """A note with every field filled except the two markers, which ``markers`` set."""
    note = {name: "x" for name in FIELDS if not name.endswith("Card")}
    return {**note, **markers}


class TestTheNoteType:
    def test_it_is_listed_and_installable(self, sample):
        assert sample is not None
        assert sample.installable
        assert not sample.manifest.hidden
        assert sample.note_type.name == "Learning Quiz"

    def test_the_fields_are_the_contract_in_order(self, sample):
        assert list(sample.note_type.fields) == FIELDS

    def test_the_id_comes_first_and_sorts(self, sample):
        # Anki refuses a note whose first field is empty and checks duplicates on it.
        assert sample.note_type.sort_field == "ID"
        assert sample.note_type.sort_index == 0

    def test_two_card_templates_quiz_then_self(self, sample):
        assert [t.name for t in sample.note_type.templates] == ["Quiz", "Self"]

    def test_memory_stages_needs_no_setup(self, sample):
        # The score reaches Memory Stages through the template-score op, which works for any
        # note type; configuring roles would also draw its answer overlay under the card.
        assert sample.manifest.word_mastery.is_empty

    def test_version_1_1_1_offers_installed_copies_the_update(self, sample):
        # 1.1.0 added the What to do box; 1.1.1 corrects who it says grades the card: an
        # installed 1.0.0 or 1.1.0 is offered Update.
        assert sample.manifest.version == "1.1.1"
        assert sample.manifest.is_newer_than("1.1.0")

    def test_the_recommended_setup_switches_auto_flip_off_and_gathers_by_deck(
        self, sample
    ):
        rows = {r.feature: r.setting for r in sample.manifest.recommended}

        assert set(rows) == {
            "Memory Stages",
            "Auto Flip",
            "Overdue Guard",
            "Grading Status",
            "Deck options",
        }
        assert rows["Auto Flip"].startswith("Off for these decks")
        assert "gathered by Deck" in rows["Deck options"]
        assert "Order gathered" in rows["Deck options"]


class TestOneCardPerNote:
    """Anki makes a card when its front renders a field with content; each front is wrapped
    in its marker's section, so the marker the importer fills decides the one card."""

    @pytest.mark.parametrize(
        ("marker", "card"), [("QuizCard", "Quiz"), ("SelfCard", "Self")]
    )
    def test_a_marker_makes_exactly_its_card(self, marker, card):
        note = _note(**{marker: "y"})

        made = [
            name
            for name, (front, _) in templates().items()
            if CardTemplate(front).makes_card(note)
        ]

        assert made == [card]

    def test_a_note_without_a_marker_makes_no_card(self):
        assert not any(
            CardTemplate(front).makes_card(_note()) for front, _ in templates().values()
        )

    def test_the_renderer_follows_anki_on_negated_sections(self):
        # Pins the helper the tests above rely on: a negated section's field counts.
        assert CardTemplate("{{^A}}{{B}}{{/A}}").makes_card({"A": "", "B": "x"})
        assert not CardTemplate("{{#A}}{{B}}{{/A}}").makes_card({"A": "", "B": "x"})


class TestTheScoreReports:
    def test_the_quiz_reports_the_compact_message_with_the_card_id(self):
        front, _ = templates()["Quiz"]

        assert TemplateScore.reported_by(front)
        assert '"omnia:word_mastery:score:"' in front
        assert '":" + m.card_id' in front

    def test_the_self_card_uses_only_the_json_form(self):
        # Grading Status announces "waiting for a quiz answer" on a template whose SOURCE holds
        # the compact message; a Self card may never report, so it must not hold it.
        front, back = templates()["Self"]

        assert not TemplateScore.reported_by(front + back)
        assert "omnia:word_mastery" not in front + back
        assert (
            '"omnia:" + JSON.stringify({plugin: "word_mastery", op: "score", data: data})'
            in back
        )


class TestTheTemplateSource:
    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{...}} anywhere in a template, comments and scripts included.
        for name, sides in templates().items():
            for side in sides:
                for script in _SCRIPT.findall(side):
                    assert "{{" not in script, name

    def test_every_side_opens_with_the_same_helpers(self):
        # A side can be shown alone (a preview, another app), so each carries the helpers;
        # the copies must not drift apart.
        cores = {
            _SCRIPT.findall(side)[0] for sides in templates().values() for side in sides
        }

        assert len(cores) == 1
        assert "window.LQ = (function () {" in cores.pop()

    @pytest.mark.parametrize("name", ["Quiz", "Self"])
    def test_the_what_to_do_box_sits_under_the_question_on_the_front_only(self, name):
        front, back = templates()[name]
        box = 'id="lq-todo"'
        after = 'id="lq-widget"' if name == "Quiz" else 'class="lq-foot"'

        assert front.count(box) == 1 and box not in back
        assert front.index('class="lq-code"') < front.index(box)
        assert front.index(box) < front.index('id="lq-steps"') < front.index(after)

    def test_the_styling_covers_night_mode_and_highlighted_code(self, sample):
        css = sample.note_type.css

        assert ".card.nightMode" in css and ".card.night_mode" in css
        for token in (".k,", ".s1,", ".mi,", ".c1,", ".nf,"):
            assert token in css
        # the box draws only with the shared colours, so night mode follows on its own
        box = "\n".join(line for line in css.splitlines() if ".lq-todo" in line)
        assert "var(--lq-soft)" in box and "#" not in box.replace(".lq-todo", "")


class TestTheGuides:
    @pytest.fixture(scope="class")
    def guides(self) -> dict[str, str]:
        return {
            language: " ".join(
                (SAMPLE_DIR / name).read_text(encoding="utf-8").split()
            )  # one line: a quoted phrase may wrap
            for language, name in (("en", "guide.md"), ("vi", "guide.vi.md"))
        }

    def test_both_guides_have_the_same_headings(self):
        def levels(name: str) -> list[str]:
            lines = (SAMPLE_DIR / name).read_text(encoding="utf-8").splitlines()
            return [line.split(" ")[0] for line in lines if line.startswith("#")]

        assert levels("guide.md") == levels("guide.vi.md")

    @pytest.mark.parametrize(
        ("name", "first"),
        [
            ("guide.md", ["## How to study", "## Grading tips", "## Install"]),
            (
                "guide.vi.md",
                ["## Cách học mỗi ngày", "## Nên chấm điểm thế nào", "## Cài đặt"],
            ),
        ],
    )
    def test_the_guides_open_with_how_to_study_then_grading_tips(self, name, first):
        lines = (SAMPLE_DIR / name).read_text(encoding="utf-8").splitlines()

        assert [line for line in lines if line.startswith("## ")][:3] == first

    def test_the_grading_tips_name_every_grader_and_match_the_manifest(self, sample):
        guide = (SAMPLE_DIR / "guide.md").read_text(encoding="utf-8")
        tips = guide.split("## Grading tips", 1)[1].split("\n## ", 1)[0]
        rows = dict(re.findall(r"^\| \*\*([^*]+)\*\* \| ([^|]+) \|", tips, re.M))

        assert set(rows) == {
            "Memory Stages",
            "Auto Flip",
            "Overdue Guard",
            "Grading Status",
            "Typing Accuracy",
            "Voice Answer",
        }
        for row in sample.manifest.recommended:
            if row.feature in rows:
                setting = row.setting.split(" (")[0].lower()
                assert rows[row.feature].lower().startswith(setting), row.feature

    def test_every_format_the_cards_name_is_explained(self, guides):
        core = _SCRIPT.findall(templates()["Quiz"][0])[0]
        formats = dict(re.findall(r'\b([A-Z]{2}): "([^"]+)"', core))

        assert len(formats) == 13
        for code, name in formats.items():
            assert f"| {code} | {name} |" in guides["en"], code
            assert f"| {code} | {name} (" in guides["vi"], code

    @pytest.mark.parametrize(
        "words",
        [
            "I don't know",
            "Check",
            "Reset",
            "You picked ",
            " · the answer is ",
            "You typed ",
            "grade yourself",
            "This card needs Options and an AnswerKey",
            "What to do",
        ],
    )
    def test_the_guides_quote_the_cards_own_words(self, guides, words):
        quiz = "".join(templates()["Quiz"])

        assert words in quiz
        assert words in guides["en"]
        assert words in guides["vi"]

    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_the_guides_quote_grading_status_as_it_reads(self, guides, language):
        i18n.set_language(language)
        status = ScoreGrader().status(
            "word_mastery", "Memory Stages", None, reports_scores=True
        )

        assert status is not None
        assert f"**{status.label}**" in guides[language]
        assert f'"{status.state}"' in guides[language]

    def test_the_guides_recommend_auto_flip_off_and_the_deck_preset(self, guides):
        for guide in guides.values():
            for words in (
                "Omnia: Auto-Flip…",
                "| New card gather order | Deck |",
                "| New card sort order | Order gathered |",
                "| Insertion order | Sequential |",
                "desired retention 0.90",
            ):
                assert words in guide, words

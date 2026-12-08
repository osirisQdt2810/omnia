"""Memory Stages' explanations: every setting explained in every language, every term the glossary's (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.guides import GuideCatalog, GuideSections
from omnia.core.language.i18n import DEFAULT_LANGUAGE
from omnia.core.language.i18n import LANGUAGE_CODES as LANGUAGES
from omnia.gui.reviewing.word_mastery.fields import NOTE_TYPE_SETTINGS, SECTIONS, Unit
from omnia.gui.reviewing.word_mastery.help import (
    FORMATS_TERM,
    HELP_PAGE,
    SETTING_SCHEME,
    TERMS_TAB,
    HelpBook,
)

_BOOK = HelpBook.shipped()
_CATALOG = GuideCatalog(GuideCatalog.default_root())
_DRAWN = [key for section in SECTIONS for key in section.keys]
# Every setting with a help page: the flat ones and the per-note-type ones.
_HELPED = [*_DRAWN, *NOTE_TYPE_SETTINGS]


def _all_markdown(language: str) -> dict[str, str]:
    """Every authored text of ``language``, by a name that says where it came from."""
    text = _BOOK.text(language)
    found = {}
    for key, help_ in text.settings.items():
        for part, body in zip(
            ("what", "effect", "example"), help_.sections(), strict=True
        ):
            found[f"setting {key} {part}"] = body
    for key, value in text.ui.items():
        found[f"ui {key}"] = value
    return found


def _place(href: str) -> tuple[int, int]:
    """Where a glossary link from Memory Stages' guide page lands: (tab, heading)."""
    link = _CATALOG.follow(_CATALOG.document(HELP_PAGE), href)
    assert link.document is not None, href
    assert link.document.path == "glossary/README.md", href
    return link.section, link.heading


class TestHelpCoverage:
    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_drawn_setting_has_all_four_sections(self, language):
        text = _BOOK.text(language)
        assert text.code == language
        assert set(text.settings) == set(_HELPED)
        for key in _HELPED:
            help_ = text.settings[key]
            assert help_.label.strip(), key
            assert all(part.strip() for part in help_.sections()), key
            # The fourth section, "Terms used", is read off the text: it must not be empty.
            assert _BOOK.terms_used(key, language), key

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_a_setting_page_has_every_heading_and_its_terms_linked(self, language):
        ui = _BOOK.text(language).ui
        for key in _HELPED:
            page = _BOOK.setting_markdown(key, language, facts="Now: 85 %")
            for heading in ("what", "effect", "example", "terms"):
                assert f"### {ui[heading]}" in page, (key, heading)
            assert "*Now: 85 %*" in page
            for href in _BOOK.terms_used(key, language):
                assert f"]({href})\n" in page + "\n", (key, href)

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_link_is_a_setting_or_a_glossary_term(self, language):
        text = _BOOK.text(language)
        for where, body in _all_markdown(language).items():
            for href in HelpBook.links(body):
                if href.startswith(f"{SETTING_SCHEME}:"):
                    assert href.split(":", 1)[1] in text.settings, (where, href)
                else:
                    assert HelpBook.is_term(href), (where, href)
                    _section, heading = _place(href)
                    assert heading >= 0, (where, href)

    def test_every_language_covers_the_same_strings(self):
        english = _BOOK.text("en")
        for language in LANGUAGES:
            text = _BOOK.text(language)
            assert set(text.ui) == set(english.ui), language
            assert set(text.sections) == {s.id for s in SECTIONS}, language
            assert set(text.units) == {unit.value for unit in Unit}, language

    def test_vietnamese_is_not_a_copy_of_english(self):
        english, vietnamese = _BOOK.text("en"), _BOOK.text("vi")
        for key in _HELPED:
            assert vietnamese.settings[key].what != english.settings[key].what, key

    def test_the_facts_line_takes_every_placeholder(self):
        for language in LANGUAGES:
            line = (
                _BOOK.text(language)
                .ui["facts"]
                .format(current="85 %", default="80 %", key="k", stored="0.85")
            )
            assert "85 %" in line and "0.85" in line

    def test_an_unknown_language_reads_as_english(self):
        assert _BOOK.text("fr") is _BOOK.text(DEFAULT_LANGUAGE)


class TestTermsAreTheSharedGlossarys:
    def test_no_term_page_of_its_own_is_left(self):
        for language in LANGUAGES:
            text = _BOOK.text(language)
            assert not hasattr(text, "glossary")
            for key in ("glossary_title", "glossary_intro", "related", "save_anyway"):
                assert key not in text.ui, (language, key)
            assert "](term:" not in "\n".join(_all_markdown(language).values())

    def test_terms_used_follow_first_mention_without_repeats(self):
        terms = _BOOK.terms_used("transfer_retrievability", "en")

        assert terms == [
            "../glossary/README.md#fsrs-stability-and-retrievability",
            "../glossary/README.md#stage",
            "../glossary/README.md#desired-retention",
        ]

    @pytest.mark.parametrize(
        "language,title",
        [("en", "Stage change margin"), ("vi", "Biên độ đổi giai đoạn")],
    )
    def test_a_term_is_named_as_the_glossary_heads_it_in_the_language(
        self, language, title
    ):
        page = _BOOK.setting_markdown("hysteresis_margin", language)

        assert f"- [{title}](../glossary/README.md#stage-change-margin)" in page

    def test_the_terms_button_opens_memory_stages_tab(self):
        section, heading = _place(TERMS_TAB)
        glossary = _CATALOG.document("glossary/README.md")
        _title, sections = GuideSections.split(glossary.text_in("en"))

        assert heading == -1
        assert sections[section].title == "Omnia · Memory Stages"

    def test_the_formats_row_opens_its_glossary_entry(self):
        _section, heading = _place(FORMATS_TERM)

        assert heading >= 0
        assert _BOOK.term_title(FORMATS_TERM, "en") == "Formats these cards can show"


#: Every term Memory Stages once explained on its own term pages, and where its entry is now in
#: the shared glossary: merged into the entry that already explained it, or added.
MOVED_TERMS = {
    "fsrs": "fsrs-stability-and-retrievability",
    "stability": "fsrs-stability-and-retrievability",
    "retrievability": "fsrs-stability-and-retrievability",
    "forgetting_curve": "forgetting-curve-and-decay",
    "desired_retention": "desired-retention",
    "interval": "interval",
    "lapse": "lapse",
    "card_states": "card-states",
    "grade": "grade-buttons",
    "stage": "stage",
    "hysteresis": "stage-change-margin",
    "question_format": "question-format",
    "supported_formats": "formats-these-cards-can-show",
    "note_type": "note-type",
    "card_template": "card-template",
    "core_card": "core-card",
    "truth_card": "truth-card",
    "relation_card": "relation-card",
    "word_strength": "word-strength",
    "unlock": "lock-and-unlock",
    "hold_back": "hold-back",
    "suspend": "suspended",
    "bury": "buried",
    "check": "relation-check",
    "auto_flip": "auto-flip",
    "template_score": "quiz-score",
    "omnia_mastery": "windowomniamastery",
    "answer_overlay": "answer-overlay",
}
#: The two blocks every glossary entry has, in each language (a picture may sit between them).
_BLOCKS = {"en": ("**What it is**", "**Example**"), "vi": ("**Là gì**", "**Ví dụ**")}


def _entry(text: str, section: int, heading: int) -> str:
    """The Markdown of the ``###`` entry at ``heading`` of tab ``section``, its heading first."""
    _title, sections = GuideSections.split(text)
    entries = ("\n" + sections[section].markdown).split("\n### ")[1:]
    return entries[heading]


class TestEveryMemoryStagesTermIsInTheGlossary:
    @pytest.mark.parametrize("term,anchor", sorted(MOVED_TERMS.items()))
    def test_in_english_and_vietnamese_with_its_blocks(self, term, anchor):
        glossary = _CATALOG.document("glossary/README.md")
        place = GuideSections.find(glossary.text_in("en"), anchor)

        assert place is not None and place[1] >= 0, term
        for language, (what, example) in _BLOCKS.items():
            entry = _entry(glossary.texts[language], *place)
            assert what in entry and example in entry, (term, language)
            assert entry.index(what) < entry.index(example), (term, language)

    def test_its_own_concepts_have_a_tab_of_their_own(self):
        glossary = _CATALOG.document("glossary/README.md")
        own = ["stage", "question_format", "core_card", "answer_overlay"]

        for language in ("en", "vi"):
            _title, sections = GuideSections.split(glossary.texts[language])
            tabs = {
                sections[
                    GuideSections.find(glossary.text_in("en"), MOVED_TERMS[t])[0]
                ].title
                for t in own
            }
            assert tabs == {"Omnia · Memory Stages"}, language

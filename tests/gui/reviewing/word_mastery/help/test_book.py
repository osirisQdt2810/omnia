"""Memory Stages' explanations: every setting explained in every language, every term on a guide page (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.guides import GuideCatalog, GuideSections
from omnia.core.language.i18n import DEFAULT_LANGUAGE
from omnia.core.language.i18n import LANGUAGE_CODES as LANGUAGES
from omnia.gui.reviewing.word_mastery.fields import (
    GLOBAL_ROWS,
    NOTE_TYPE_ROWS,
    PENALTIES_KEY,
    TEMPLATE_SETTINGS,
    Unit,
)
from omnia.gui.reviewing.word_mastery.help import (
    HELP_PAGE,
    SETTING_SCHEME,
    TERMS_PAGE,
    HelpBook,
)

_BOOK = HelpBook.shipped()
_CATALOG = GuideCatalog(GuideCatalog.default_root())
# Every setting with a help page: the note type's numbers, its penalties, the global ones and
# each template's.
_HELPED = [
    *(row.key for row in NOTE_TYPE_ROWS),
    PENALTIES_KEY,
    *(row.key for row in GLOBAL_ROWS),
    *TEMPLATE_SETTINGS,
]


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


#: The pages a term of Memory Stages' may live on: its own terms page, or the shared glossary.
_TERM_PAGES = ("memory-stages/terms.md", "glossary/README.md")


def _place(href: str) -> tuple[str, int, int]:
    """Where a term link from Memory Stages' guide page lands: (page, tab, heading)."""
    link = _CATALOG.follow(_CATALOG.document(HELP_PAGE), href)
    assert link.document is not None, href
    assert link.document.path in _TERM_PAGES, href
    return link.document.path, link.section, link.heading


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
    def test_every_link_is_a_setting_a_term_or_another_guide(self, language):
        text = _BOOK.text(language)
        for where, body in _all_markdown(language).items():
            for href in HelpBook.links(body):
                if href.startswith(f"{SETTING_SCHEME}:"):
                    assert href.split(":", 1)[1] in text.settings, (where, href)
                elif HelpBook.is_term(href):
                    _page, _section, heading = _place(href)
                    assert heading >= 0, (where, href)
                else:
                    # A feature named by its guide (Auto Flip), opened at its top.
                    link = _CATALOG.follow(_CATALOG.document(HELP_PAGE), href)
                    assert link.document is not None, (where, href)

    def test_every_language_covers_the_same_strings(self):
        english = _BOOK.text("en")
        for language in LANGUAGES:
            text = _BOOK.text(language)
            assert set(text.ui) == set(english.ui), language
            assert set(text.sections) == {"thresholds", "templates", "global"}, language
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
        terms = _BOOK.terms_used("unlock_stability_days", "en")

        assert terms == [
            "../glossary/README.md#fsrs-stability-and-retrievability",
            "terms.md#secure",
            "terms.md#back-audio",
            "terms.md#unlock-chain",
        ]

    @pytest.mark.parametrize(
        "language,title",
        [("en", "Cue penalty"), ("vi", "Phạt cue")],
    )
    def test_a_term_is_named_as_its_page_heads_it_in_the_language(
        self, language, title
    ):
        page = _BOOK.setting_markdown("cue_penalties", language)

        assert f"- [{title}](terms.md#cue-penalty)" in page

    def test_the_terms_button_opens_memory_stages_terms_page(self):
        page, section, heading = _place(TERMS_PAGE)

        assert page == "memory-stages/terms.md"
        assert (section, heading) == (0, -1)

    def test_the_new_terms_have_their_entries(self):
        for anchor in (
            "choice",
            "cue",
            "cue-style",
            "type-form",
            "swap",
            "unlock-chain",
        ):
            page, _section, heading = _place(f"{TERMS_PAGE}#{anchor}")
            assert page == "memory-stages/terms.md" and heading >= 0, anchor


#: Every term Memory Stages once explained on its own term pages, and where its entry is now:
#: its own terms page for a word only Memory Stages uses, the shared glossary for one Anki or
#: other features share (merged into the entry that already explained it, or added).
MOVED_TERMS = {
    "fsrs": ("glossary/README.md", "fsrs-stability-and-retrievability"),
    "stability": ("glossary/README.md", "fsrs-stability-and-retrievability"),
    "retrievability": ("glossary/README.md", "fsrs-stability-and-retrievability"),
    "forgetting_curve": ("glossary/README.md", "forgetting-curve-and-decay"),
    "desired_retention": ("glossary/README.md", "desired-retention"),
    "interval": ("glossary/README.md", "interval"),
    "lapse": ("glossary/README.md", "lapse"),
    "card_states": ("glossary/README.md", "card-states"),
    "grade": ("glossary/README.md", "grade-buttons"),
    "note_type": ("glossary/README.md", "note-type"),
    "card_template": ("glossary/README.md", "card-template"),
    "suspend": ("glossary/README.md", "suspended"),
    "bury": ("glossary/README.md", "buried"),
    "stage": ("memory-stages/terms.md", "stage"),
    "hysteresis": ("memory-stages/terms.md", "stage-change-margin"),
    "question_format": ("memory-stages/terms.md", "question-format"),
    "supported_formats": ("memory-stages/terms.md", "formats-these-cards-can-show"),
    "core_card": ("memory-stages/terms.md", "core-card"),
    "truth_card": ("memory-stages/terms.md", "truth-card"),
    "relation_card": ("memory-stages/terms.md", "relation-card"),
    "word_strength": ("memory-stages/terms.md", "word-strength"),
    "unlock": ("memory-stages/terms.md", "lock-and-unlock"),
    "hold_back": ("memory-stages/terms.md", "hold-back"),
    "check": ("memory-stages/terms.md", "relation-check"),
    "template_score": ("memory-stages/terms.md", "quiz-score"),
    "omnia_mastery": ("memory-stages/terms.md", "windowomniamastery"),
    "answer_overlay": ("memory-stages/terms.md", "answer-overlay"),
    "answer_field": ("memory-stages/terms.md", "answer-field"),
    "choice": ("memory-stages/terms.md", "choice"),
    "cue": ("memory-stages/terms.md", "cue"),
    "cue_style": ("memory-stages/terms.md", "cue-style"),
    "cue_penalty": ("memory-stages/terms.md", "cue-penalty"),
    "type_form": ("memory-stages/terms.md", "type-form"),
    "swap": ("memory-stages/terms.md", "swap"),
    "secure": ("memory-stages/terms.md", "secure"),
    "unlock_chain": ("memory-stages/terms.md", "unlock-chain"),
    "back_audio": ("memory-stages/terms.md", "back-audio"),
}
#: The two blocks every term has, in each language (a picture may sit between them).
_BLOCKS = {"en": ("**What it is**", "**Example**"), "vi": ("**Là gì**", "**Ví dụ**")}


def _entry(text: str, section: int, heading: int) -> str:
    """The Markdown of the ``###`` entry at ``heading`` of tab ``section``, its heading first."""
    _title, sections = GuideSections.split(text)
    entries = ("\n" + sections[section].markdown).split("\n### ")[1:]
    return entries[heading]


class TestEveryMemoryStagesTermHasAHome:
    @pytest.mark.parametrize("term,home", sorted(MOVED_TERMS.items()))
    def test_in_english_and_vietnamese_with_its_blocks(self, term, home):
        path, anchor = home
        page = _CATALOG.document(path)
        place = GuideSections.find(page.text_in("en"), anchor)

        assert place is not None and place[1] >= 0, term
        for language, (what, example) in _BLOCKS.items():
            entry = _entry(page.texts[language], *place)
            assert what in entry and example in entry, (term, language)
            assert entry.index(what) < entry.index(example), (term, language)

    def test_its_own_words_are_not_in_the_shared_glossary(self):
        glossary = _CATALOG.document("glossary/README.md")
        own = [a for p, a in MOVED_TERMS.values() if p.startswith("memory-stages/")]

        for language in ("en", "vi"):
            _title, sections = GuideSections.split(glossary.texts[language])
            assert "Omnia · Memory Stages" not in [s.title for s in sections]
        assert not [a for a in own if GuideSections.find(glossary.text_in("en"), a)]

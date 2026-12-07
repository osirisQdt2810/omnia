"""Memory Stages' explanations: every setting and term explained, in every language (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import DEFAULT_LANGUAGE
from omnia.core.language.i18n import LANGUAGE_CODES as LANGUAGES
from omnia.gui.reviewing.word_mastery.fields import NOTE_TYPE_SETTINGS, SECTIONS, Unit
from omnia.gui.reviewing.word_mastery.help import SETTING_SCHEME, TERM_SCHEME, HelpBook

_BOOK = HelpBook.shipped()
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
    for term, entry in text.glossary.items():
        found[f"term {term}"] = entry.definition + "\n" + entry.more
    for key, value in text.ui.items():
        found[f"ui {key}"] = value
    return found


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
    def test_a_setting_page_has_every_heading_and_term(self, language):
        ui = _BOOK.text(language).ui
        for key in _HELPED:
            page = _BOOK.setting_markdown(key, language, facts="Now: 85 %")
            for heading in ("what", "effect", "example", "terms"):
                assert f"### {ui[heading]}" in page, (key, heading)
            assert "*Now: 85 %*" in page
            for term in _BOOK.terms_used(key, language):
                assert f"](term:{term})**" in page

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_linked_term_and_setting_exists(self, language):
        text = _BOOK.text(language)
        for where, body in _all_markdown(language).items():
            for scheme, target in HelpBook.links(body):
                if scheme == TERM_SCHEME:
                    assert target in text.glossary, (where, target)
                else:
                    assert scheme == SETTING_SCHEME
                    assert target in text.settings, (where, target)

    def test_every_language_covers_the_same_terms_and_strings(self):
        english = _BOOK.text("en")
        for language in LANGUAGES:
            text = _BOOK.text(language)
            assert list(text.glossary) == list(english.glossary), language
            assert set(text.ui) == set(english.ui), language
            assert set(text.sections) == {s.id for s in SECTIONS}, language
            assert set(text.units) == {unit.value for unit in Unit}, language
            for term, entry in text.glossary.items():
                assert entry.title.strip() and entry.definition.strip(), term

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_the_formats_row_has_its_label_and_its_glossary_entry(self, language):
        # The dialog links the per-note-type formats row to this term by name.
        text = _BOOK.text(language)
        assert text.ui["formats_label"].strip()
        entry = text.glossary["supported_formats"]
        assert "format_wanted" in entry.more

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

    def test_terms_used_follow_first_mention_without_repeats(self):
        terms = _BOOK.terms_used("transfer_retrievability", "en")
        assert terms == ["retrievability", "stage", "desired_retention"]

    def test_a_term_page_links_related_terms_but_not_itself(self):
        page = _BOOK.term_markdown("retrievability", "en")
        assert "## Retrievability" in page
        assert "(term:stability)" in page
        assert "(term:retrievability)" not in page

    def test_the_glossary_links_every_term(self):
        for language in LANGUAGES:
            page = _BOOK.glossary_markdown(language)
            for term in _BOOK.text(language).glossary:
                assert f"](term:{term})" in page, (language, term)

    def test_an_unknown_language_reads_as_english(self):
        assert _BOOK.text("fr") is _BOOK.text(DEFAULT_LANGUAGE)

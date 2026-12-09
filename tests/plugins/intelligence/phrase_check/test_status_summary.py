"""Phrase Check's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.language.i18n import tr
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin


class TestTheLine:
    def test_it_says_its_languages_not_a_deck(self):
        """Each clipper saves where it is set to now, so no one deck is named here."""
        line = PhraseCheckPlugin().status_summary(
            {
                "target_language": "English",
                "language": "Vietnamese",
                "save_deck": "Fixes",
            }
        )

        assert tr(line) == "Corrects into English, explains in Vietnamese"

    def test_it_reads_in_vietnamese(self):
        line = PhraseCheckPlugin().status_summary({"language": "Vietnamese"})
        i18n.set_language("vi")

        assert tr(line).startswith("Sửa sang English")

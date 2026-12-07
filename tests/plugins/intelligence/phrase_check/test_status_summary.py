"""Phrase Check's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.language.i18n import tr
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin


class TestTheLine:
    def test_it_says_its_languages_and_deck(self):
        line = PhraseCheckPlugin().status_summary(
            {
                "target_language": "English",
                "language": "Vietnamese",
                "save_deck": "Fixes",
            }
        )

        assert (
            tr(line) == "Corrects into English, explains in Vietnamese · saves to Fixes"
        )

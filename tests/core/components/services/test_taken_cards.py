"""Card templates a component asks itself, taken from another feature's own settings: declared
while it runs, read by the settings window, withdrawn when it stops (ADR-124)."""

from __future__ import annotations

from omnia.core.components.services import TakenCard, TakenCards

_WORDWEB = TakenCard(
    "wordweb_voice", "voice_answer", "AnkiVocabulary", "wordweb", "taken by voice"
)


class TestTakenCards:
    def test_a_declared_card_is_refused_to_that_feature_only(self):
        TakenCards.declare("wordweb_voice", [_WORDWEB])
        try:
            now = TakenCards.now()
            assert now.reason_for("voice_answer", "AnkiVocabulary", "wordweb") == (
                "taken by voice"
            )
            assert now.reason_for("auto_flip", "AnkiVocabulary", "wordweb") is None
            assert now.reason_for("voice_answer", "AnkiVocabulary", "mean2word") is None
            assert now.reason_for("voice_answer", "Basic", "wordweb") is None
        finally:
            TakenCards.withdraw("wordweb_voice")

    def test_withdrawn_nothing_is_taken(self):
        TakenCards.declare("wordweb_voice", [_WORDWEB])

        TakenCards.withdraw("wordweb_voice")

        assert (
            TakenCards.now().reason_for("voice_answer", "AnkiVocabulary", "wordweb")
            is None
        )

    def test_withdrawing_what_was_never_declared_is_harmless(self):
        TakenCards.withdraw("nobody")

        assert TakenCards.now().reason_for("voice_answer", "X", "Y") is None

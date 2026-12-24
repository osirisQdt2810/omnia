"""A phrase lined up with a transcript, in order: pairs count at or above Word match, and the
phrase scores its pairs' similarities summed ÷ its words (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.judging import PhraseLineUp
from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule


def _score(phrase: str, said: str, *, word_match: float = 0.8, stem: bool = True):
    return PhraseLineUp("en", stem=stem, word_match=word_match).score(phrase, said)


class TestTheLineUp:
    def test_a_word_said_is_whole(self):
        assert _score("evoke", "um, evoke") == 1.0

    def test_another_form_scores_its_similarity_while_forms_count(self):
        assert _score("invest", "invested") == 0.9
        assert _score("invest", "invested", stem=False) == 0.0

    def test_below_the_word_match_it_is_0(self):
        assert _score("handstand", "headstand", word_match=0.85) == 0.0

    def test_a_longer_phrase_sums_its_words_similarities(self):
        # "deliverd" for "delivered": spelling 1 − 1/9 = 0.89, the same sound: 0.94.
        assert round(_score("delivered on time", "deliverd on time"), 2) == 0.98
        # Over a stricter Word match it does not pair, however alike it sounds.
        assert _score("delivered on time", "deliverd on time", word_match=0.95) == (
            pytest.approx(2 / 3)
        )

    def test_the_way_sounds_are_compared_is_the_cards(self):
        def score(algorithm: str) -> float:
            rule = SoundRule(algorithm)
            line_up = PhraseLineUp("en", word_match=0.9, sound_rule=rule)
            return line_up.score("adopt a child", "adapt a child")

        assert score("ipa") == pytest.approx(2 / 3)
        assert score("metaphone") == pytest.approx(2.9 / 3)

    def test_a_part_said_earns_its_share(self):
        assert _score("bounce back quickly", "bounce back") == pytest.approx(2 / 3)

    def test_in_order_only(self):
        # "on time, we delivered" lines up "on time" only.
        assert _score("delivered on time", "on time, we delivered") == (
            pytest.approx(2 / 3)
        )

    def test_a_heard_word_pairs_once(self):
        assert _score("on and on", "on and") == pytest.approx(2 / 3)

    def test_a_compound_said_joined_pairs_each_word(self):
        assert _score("lobster pot", "lobsterpot") == 1.0

    def test_nothing_said_is_0(self):
        assert _score("evoke", "") == 0.0

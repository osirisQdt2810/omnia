"""A phrase lined up with a transcript, in order: pairs count at or above Word match, and the
phrase scores its pairs' similarities summed ÷ its words (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.judging import PhraseLineUp


def _score(phrase: str, said: str, *, word_match: float = 0.8, stem: bool = True):
    return PhraseLineUp("en", stem=stem, word_match=word_match).score(phrase, said)


class TestTheLineUp:
    def test_a_word_said_is_whole(self):
        assert _score("evoke", "um, evoke") == 1.0

    def test_another_form_scores_its_similarity_while_forms_count(self):
        assert _score("invest", "invested") == 0.9
        assert _score("invest", "invested", stem=False) == 0.0

    def test_below_the_word_match_it_is_0(self):
        assert _score("handstand", "headstand") == 0.0

    def test_a_longer_phrase_sums_its_words_similarities(self):
        # "deliverd" for "delivered": 1 − 1/9 = 0.89; (0.89 + 1 + 1) ÷ 3 = 0.96, at 0.8.
        assert round(_score("delivered on time", "deliverd on time"), 2) == 0.96
        # At 0.9 it still pairs, as a sound-alike, at the Word match: (0.9 + 1 + 1) ÷ 3.
        assert _score("delivered on time", "deliverd on time", word_match=0.9) == (
            pytest.approx(2.9 / 3)
        )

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

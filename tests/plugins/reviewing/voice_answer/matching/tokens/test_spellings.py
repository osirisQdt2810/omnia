"""One word in its British and its American spelling, and never two different words (pure)."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations

import pytest

from omnia.core.intelligence.speech.pronunciation.dictionary import (
    PronouncingDictionary,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    FuzzyPhoneticScorer,
    Spellings,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.spellings import american


class TestOneWord:
    @pytest.mark.parametrize(
        "pair",
        [
            "theatre/theater",
            "centre/center",
            "centred/centered",
            "centring/centering",
            "kilometres/kilometers",
            "litre/liter",
            "plough/plow",
            "aluminium/aluminum",
            "jewellery/jewelry",
            "colour/color",
            "colouring/coloring",
            "savoury/savory",
            "organise/organize",
            "organisation/organization",
            "analyse/analyze",
            "paralysing/paralyzing",
            "catalogue/catalog",
            "catalogued/cataloged",
            "traveller/traveler",
            "councillor/councilor",
            "pencilled/penciled",
            "marvellous/marvelous",
            "fulfil/fulfill",
            "enrolment/enrollment",
            "skilfully/skillfully",
            "moulds/molds",
            "cosy/cozy",
            "practising/practicing",
            "defence/defense",
            "grey/gray",
            "anaemia/anemia",
            "leukaemia/leukemia",
            "manoeuvres/maneuvers",
            "paediatrician/pediatrician",
            "archaeologist/archeologist",
        ],
    )
    def test_both_spellings_are_the_word(self, pair):
        british, other = pair.split("/")

        assert Spellings().same(british, other) and Spellings().same(other, british)
        assert FuzzyPhoneticScorer("en").score(british, other) == 0.9
        assert FuzzyPhoneticScorer("en", accept=0.95).score(other, british) == 0.95

    def test_a_word_is_not_its_own_other_spelling(self):
        assert not Spellings().same("theatre", "theatre")

    def test_another_language_has_none(self):
        assert FuzzyPhoneticScorer("fr").score("theatre", "theater") < 0.9


class TestTwoWords:
    @pytest.mark.parametrize(
        "pair",
        [
            "timbre/timber",
            "acre/acer",
            "pour/por",
            "four/for",
            "tour/tor",
            "amour/amor",
            "devour/devor",
            "analyses/analyzes",
            "prise/prize",
            "miser/mizer",
            "rogue/rog",
            "refilled/refiled",
            "refilling/refiling",
            "untilled/untiled",
            "polling/poling",
            "filling/filing",
            "fell/fel",
            "storey/story",
            "moulton/molton",
            "does/des",
            "canoe/cane",
        ],
    )
    def test_a_pattern_does_not_join_them(self, pair):
        assert not Spellings().same(*pair.split("/"))

    def test_every_pair_of_the_dictionary_sounds_the_same_or_was_reviewed(self):
        dictionary = PronouncingDictionary()
        words = defaultdict(list)
        for line in dictionary._lines.decode("utf-8").splitlines():
            word = line.split(" ")[0]
            words[american(word)].append(word)
        pairs = [
            tuple(sorted(pair))
            for group in words.values()
            for pair in combinations(group, 2)
        ]

        def said(word: str) -> set[str]:
            return set(dictionary.pronunciations(word))

        assert len(pairs) > 150
        assert {"/".join((a, b)) for a, b in pairs if not said(a) & said(b)} == {
            # One word each, that the dictionary happens to say differently.
            "aluminium/aluminum",
            "anaesthesia/anesthesia",
            "anaesthesiologist/anesthesiologist",
            "anaesthesiologists/anesthesiologists",
            "anaesthetist/anesthetist",
            "cataloging/cataloguing",
            "coloring/colouring",
            "odors/odours",
            "organisation/organization",
            "speciality/specialty",
            "tire/tyre",
        }

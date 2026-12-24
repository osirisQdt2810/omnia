"""The sound algorithms by id, and what every one of them answers (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_SOUND, SOUNDS


def _ids(chain) -> list[str]:
    return [algorithm.id for algorithm in chain]


class TestTheRegistry:
    def test_ipa_is_the_default_and_the_first_offered(self):
        assert DEFAULT_SOUND == "ipa"
        assert SOUNDS.ids() == ("ipa", "metaphone")

    def test_metaphone_is_asked_when_ipa_cannot_say(self):
        assert _ids(SOUNDS.chain("ipa")) == ["ipa", "metaphone"]
        assert _ids(SOUNDS.chain("metaphone")) == ["metaphone"]

    def test_an_unknown_id_is_the_default(self):
        assert _ids(SOUNDS.chain("newer")) == ["ipa", "metaphone"]

    def test_an_id_is_registered_once(self):
        with pytest.raises(ValueError, match="already registered"):
            SOUNDS.register(type(SOUNDS.chain("ipa")[0]))


class TestEveryAlgorithm:
    @pytest.fixture(params=SOUNDS.ids())
    def algorithm(self, request):
        return SOUNDS.chain(request.param)[0]

    def test_the_same_word_sounds_the_same(self, algorithm):
        assert algorithm.likeness(("ensue",), ("ensue",)) == 1.0

    def test_a_likeness_is_a_share_and_the_same_both_ways(self, algorithm):
        one = algorithm.likeness(("resilient",), ("robust",))

        assert 0.0 < one < 1.0
        assert algorithm.likeness(("robust",), ("resilient",)) == one

    def test_a_number_has_none(self, algorithm):
        assert algorithm.likeness(("25",), ("26",)) is None

    def test_it_is_named_and_explained_in_both_languages(self, algorithm):
        assert algorithm.label and algorithm.label.vi
        assert algorithm.help and algorithm.help.vi

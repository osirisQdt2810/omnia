"""Two words compared by the sounds a dictionary gives them (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.sounds import IpaLikeness
from omnia.plugins.reviewing.voice_answer.matching.sounds.ipa.phones import _readings


def _alike(expected: str, heard: str) -> float | None:
    return IpaLikeness().likeness(expected.split(), heard.split())


class TestIpaLikeness:
    @pytest.mark.parametrize(
        ("expected", "heard", "likeness"),
        [
            ("adopt", "adapt", 4 / 5),
            ("allege", "elegy", 2 / 5),
            ("cereal", "serial", 1.0),
            ("fill", "fell", 2 / 3),
        ],
    )
    def test_the_share_of_sounds_that_agree(self, expected, heard, likeness):
        assert _alike(expected, heard) == pytest.approx(likeness)

    def test_a_run_is_its_words_sounds_one_after_the_other(self):
        # /ɪnsu/ against /ɪn/ + /soʊ/: one sound of four.
        assert _alike("ensue", "in so") == pytest.approx(3 / 4)

    def test_the_pronunciations_most_alike_count(self):
        # "lead" is said as "led" and as "leed".
        assert _alike("lead", "led") == _alike("lead", "leed") == 1.0

    @pytest.mark.parametrize(
        ("expected", "heard"), [("ensue", "unsaw"), ("lobsterpot", "lobster pot")]
    )
    def test_a_word_the_dictionary_does_not_list_has_no_score(self, expected, heard):
        assert _alike(expected, heard) is None

    def test_a_whole_transcript_does_not_try_every_reading(self):
        # Two or more readings a word, millions together: a long run is read one way.
        said = tuple(["a", "the", "of", "read", "lead", "to", "and"] * 8)

        assert len(_readings(said)) == 1
        assert len(_readings(("read", "lead"))) == 4

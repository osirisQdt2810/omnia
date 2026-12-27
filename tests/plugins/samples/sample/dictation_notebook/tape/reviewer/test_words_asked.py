"""When a card asks every word: after a good answer, until a miss."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.tape.reviewer import (
    WordsAsked,
)


@pytest.mark.parametrize(
    ("answers", "every"),
    [
        ((), False),
        ((3,), True),
        ((4,), True),
        ((2, 2), False),
        ((3, 2), True),
        ((3, 1), False),
        ((3, 1, 2), False),
        ((3, 1, 3), True),
    ],
)
def test_it_climbs_with_good_and_falls_with_again(answers, every):
    assert WordsAsked.every(answers) is every

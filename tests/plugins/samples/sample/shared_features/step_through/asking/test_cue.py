"""A part's cue: how each of its sentences starts (:class:`PartCue`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.step_through.asking import (
    PartCue,
)


def test_each_sentence_opens_with_three_words():
    cue = PartCue.of(
        "Without it, reads hit the database. The catch is staleness. Done."
    )

    assert cue == "Without it, reads … · The catch is … · Done. …"

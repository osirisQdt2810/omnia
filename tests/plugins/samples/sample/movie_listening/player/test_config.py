"""Scene Player's settings, as the card's page is told them."""

from __future__ import annotations

import re

import pytest

from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
)
from tests.conftest import REPO_ROOT


class TestOnThePage:
    def test_the_defaults_are_the_cards_own(self):
        card = (REPO_ROOT / "docs/samples/movie-listening/sample.md").read_text("utf-8")
        cfg = dict(re.findall(r'\b(SPEED|REPEAT|GAPS|TAP): "?([\w.]+)"?,', card))

        assert ScenePlayerNoteType().on_page() == {
            "tap": cfg["TAP"] == "true",
            "opens_on": "auto",
            "speed": float(cfg["SPEED"]),
            "repeat": int(cfg["REPEAT"]),
            "gaps": cfg["GAPS"],
        }

    @pytest.mark.parametrize(
        "stored",
        [{"speed": "9"}, {"repeat": "often"}, {"gaps": "all"}, {"opens_on": "x"}],
    )
    def test_a_value_another_build_wrote_leaves_the_card_its_own(self, stored):
        (key,) = stored

        assert key not in ScenePlayerNoteType(**stored).on_page()

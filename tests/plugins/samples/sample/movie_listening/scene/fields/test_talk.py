"""The Talk field, there and back (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.scene.fields import SceneTalk


class TestTheField:
    @pytest.mark.parametrize(
        "talk",
        [SceneTalk("What happened?", "I think he … because …"), SceneTalk("Why?")],
    )
    def test_an_opening_reads_back(self, talk):
        assert SceneTalk.read(talk.field) == talk

    def test_an_empty_field_opens_nothing(self):
        assert SceneTalk.read("<br>") == SceneTalk("")
        assert SceneTalk("").field == ""

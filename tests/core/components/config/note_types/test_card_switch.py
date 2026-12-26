"""A feature's switch for one card template: stored where its settings page stores it, applied at
once, and found by the feature's id only while it runs."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    CardSwitch,
    NoteTypeSettings,
)


class _Settings(BaseModel):
    delay: float = Field(3.0, per_note_type=True)
    shortcut: str = "Ctrl+J"


class _Card:
    def __init__(self, template: str = "Cue") -> None:
        self._template = template

    def note_type(self) -> dict:
        return {"id": 42, "name": "Dialogues"}

    def template(self) -> dict:
        return {"name": self._template}


class _Config:
    def __init__(self) -> None:
        self.written: list = []

    def update_section(self, owner, values) -> None:
        self.written.append((owner, values))


def _switch(section: dict, **kw):
    settings = NoteTypeSettings(_Settings, section)
    config = _Config()
    return CardSwitch("timer", settings, config, **kw), settings, config


class TestSwitching:
    def test_a_template_with_nothing_stored_gets_a_full_copy_and_its_switch(self):
        switch, settings, config = _switch({"delay": 2.0})

        assert switch.is_on(_Card())
        assert switch.set_on(_Card(), False) is False

        ((owner, values),) = config.written
        assert owner == "timer"
        assert values[OVERRIDES_KEY]["42"] == {
            "name": "Dialogues",
            "cards": {"Cue": {"values": {"delay": 2.0}, "enabled": False}},
        }
        # Read at once by whoever holds the settings, on that template alone.
        assert not settings.enabled_on(_Card()) and settings.enabled_on(_Card("Other"))
        assert settings.for_card(_Card()).delay == 2.0

    def test_what_is_stored_is_kept(self):
        entry = {
            "name": "Dialogues",
            "values": {"delay": 5.0, "newer_key": 1},
            "cards": {"Cue": {"values": {"delay": 9.0}, "enabled": False}},
        }
        switch, settings, config = _switch({OVERRIDES_KEY: {"42": entry}})

        assert switch.set_on(_Card(), True)

        stored = config.written[0][1][OVERRIDES_KEY]["42"]
        assert stored["values"] == {"delay": 5.0, "newer_key": 1}
        assert stored["cards"]["Cue"] == {"values": {"delay": 9.0}}
        assert settings.for_card(_Card()).delay == 9.0

    def test_on_under_a_note_type_that_is_off(self):
        entry = {"name": "Dialogues", "values": {"delay": 5.0}, "enabled": False}
        switch, settings, _config = _switch({OVERRIDES_KEY: {"42": entry}})

        assert switch.set_on(_Card(), True)

        assert not settings.enabled_on(_Card("Other"))

    def test_as_it_is_already_nothing_is_written_but_it_is_told(self):
        told: list = []
        switch, _settings, config = _switch({}, on_set=lambda _c, on: told.append(on))

        assert switch.set_on(_Card(), True)

        assert config.written == [] and told == [True]


class TestTheService:
    def test_found_by_the_features_id_while_offered(self):
        switch, _settings, _config = _switch({})
        assert CardSwitch.of("timer") is None

        switch.publish()
        try:
            assert CardSwitch.of("timer") is switch
        finally:
            CardSwitch.withdraw("timer")

        assert CardSwitch.of("timer") is None

    @pytest.mark.parametrize("acts", [True, False])
    def test_whether_it_acts_now_may_be_more_than_its_switch(self, acts):
        switch, _settings, _config = _switch({}, is_on=lambda _card: acts)

        assert switch.is_on(_Card()) is acts

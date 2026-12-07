"""How Memory Stages' settings page groups its thresholds and shows their values (pure).

Every threshold is drawn exactly once, in a unit that matches how it is stored, and the units the
learner sees convert back to exactly what is stored — untouched values untouched.
"""

from __future__ import annotations

import math

from omnia.core.components.config.schema import schema_from_model
from omnia.gui.reviewing.word_mastery.fields import (
    NOT_IN_SECTIONS,
    SECTIONS,
    ShownValue,
    Unit,
)
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings

_DRAWN = [key for section in SECTIONS for key in section.keys]
_FIELDS = {field.key: field for field in schema_from_model(WordMasterySettings)}


class TestSections:
    def test_every_flat_setting_is_drawn_exactly_once(self):
        # A field added to the model without a row would silently never be editable.
        assert len(_DRAWN) == len(set(_DRAWN))
        assert set(_DRAWN) == set(_FIELDS) - NOT_IN_SECTIONS

    def test_units_match_the_stored_types(self):
        for section in SECTIONS:
            for row in section.rows:
                field = _FIELDS[row.key]
                if row.unit in (Unit.PERCENT, Unit.POINTS):
                    assert field.kind == "float" and field.maximum <= 1.0, row.key
                elif row.unit is Unit.SWITCH:
                    assert field.kind == "bool", row.key
                elif row.unit in (Unit.SECONDS, Unit.WORDS):
                    assert field.kind == "int", row.key
                else:
                    assert field.kind == "float", row.key


class TestUnits:
    def test_percentages_round_trip_every_stored_permille(self):
        for permille in range(1001):
            stored = permille / 1000
            for unit in (Unit.PERCENT, Unit.POINTS):
                assert unit.stored(unit.shown(stored)) == stored, (unit, stored)

    def test_every_shown_percentage_round_trips(self):
        for tenths in range(1001):
            shown = tenths / 10
            assert Unit.PERCENT.shown(Unit.PERCENT.stored(shown)) == shown

    def test_the_shipped_defaults_show_as_learners_read_them(self):
        assert Unit.PERCENT.shown(0.85) == 85.0
        assert Unit.POINTS.shown(0.03) == 3.0
        assert Unit.SECONDS.shown(12000) == 12.0
        assert Unit.DAYS.shown(21.0) == 21.0

    def test_seconds_round_trip_to_whole_milliseconds(self):
        for ms in range(0, 600_001, 100):
            stored = Unit.SECONDS.stored(Unit.SECONDS.shown(ms))
            assert stored == ms and isinstance(stored, int)
        assert Unit.SECONDS.stored(12.5) == 12500

    def test_days_and_words_round_trip(self):
        for tenths in range(0, 5001):
            days = tenths / 10
            assert Unit.DAYS.stored(Unit.DAYS.shown(days)) == days
        assert Unit.WORDS.stored(Unit.WORDS.shown(10)) == 10
        assert isinstance(Unit.WORDS.stored(10.0), int)

    def test_numbers_use_a_dot_and_no_padding(self):
        assert Unit.PERCENT.text(85.0, " %") == "85 %"
        assert Unit.PERCENT.text(85.5, " %") == "85.5 %"
        assert Unit.DAYS.text(4.0, " days") == "4 days"
        assert Unit.WORDS.text(10, " words") == "10 words"
        assert Unit.POINTS.text(0.0) == "0"
        assert Unit.DAYS.text(-0.0) == "0"


class TestShownValue:
    def test_an_untouched_value_is_stored_back_exactly(self):
        # More precision than the box shows: rounding it would rewrite it on every Save.
        value = ShownValue.of(Unit.PERCENT, 0.8555, 0.8)
        assert value.to_store(value.shown) == 0.8555

    def test_a_changed_value_is_converted(self):
        value = ShownValue.of(Unit.PERCENT, 0.85, 0.8)
        assert value.to_store(90.0) == 0.9
        assert ShownValue.of(Unit.SECONDS, 12000, 12000).to_store(15.0) == 15000

    def test_a_value_that_is_not_a_number_shows_the_default(self):
        for junk in ("0.85", None, True, [1], math.nan, math.inf):
            assert ShownValue.of(Unit.PERCENT, junk, 0.8).original == 0.8, junk

    def test_an_int_stored_for_a_float_setting_is_read(self):
        assert ShownValue.of(Unit.DAYS, 4, 4.0).shown == 4.0

    def test_a_switch_keeps_a_bool_and_falls_back_otherwise(self):
        assert ShownValue.of(Unit.SWITCH, False, True).original is False
        assert ShownValue.of(Unit.SWITCH, "no", True).original is True

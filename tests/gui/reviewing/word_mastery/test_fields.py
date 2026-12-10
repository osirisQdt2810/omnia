"""How Memory Stages' settings page groups its thresholds and shows their values (pure).

Every threshold is drawn exactly once, in a unit that matches how it is stored, and the units the
learner sees convert back to exactly what is stored — untouched values untouched.
"""

from __future__ import annotations

import math

from omnia.core.components.config.schema import schema_from_model
from omnia.gui.reviewing.word_mastery.fields import (
    GLOBAL_ROWS,
    NOT_IN_SECTIONS,
    NOTE_TYPE_ROWS,
    THRESHOLD_LINES,
    ShownValue,
    Unit,
)
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings
from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy

_DRAWN = [row.key for row in GLOBAL_ROWS]
_FIELDS = {field.key: field for field in schema_from_model(WordMasterySettings)}


class TestSections:
    def test_every_flat_setting_is_drawn_exactly_once(self):
        # A field added to the model without a row would silently never be editable.
        assert len(_DRAWN) == len(set(_DRAWN))
        assert set(_DRAWN) == set(_FIELDS) - NOT_IN_SECTIONS

    def test_units_match_the_stored_types(self):
        for row in GLOBAL_ROWS:
            field = _FIELDS[row.key]
            if row.unit is Unit.PERCENT:
                assert field.kind == "float" and field.maximum <= 1.0, row.key
            elif row.unit is Unit.SWITCH:
                assert field.kind == "bool", row.key
            else:
                assert field.kind == "int", row.key

    def test_every_threshold_is_on_exactly_one_line(self):
        drawn = [key for line in THRESHOLD_LINES for _prefix, key in line.parts]
        assert sorted(drawn) == sorted(row.key for row in NOTE_TYPE_ROWS)
        assert {line.group for line in THRESHOLD_LINES} == {"forms", "unlocking"}

    def test_the_line_words_are_the_pages(self):
        from omnia.gui.reviewing.word_mastery.help import HelpBook

        for language in ("en", "vi"):
            ui = HelpBook.shipped().text(language).ui
            for line in THRESHOLD_LINES:
                words = [line.label, line.hint, *(p for p, _k in line.parts)]
                assert all(w in ui for w in words if w), (language, line.label)

    def test_the_note_type_rows_default_to_the_policys_values(self):
        defaults = {row.key: row.default for row in NOTE_TYPE_ROWS}
        policy = FormPolicy.of(defaults)
        assert policy == FormPolicy()
        assert defaults["daily_unlock_cap"] == 10


class TestUnits:
    def test_percentages_round_trip_every_stored_permille(self):
        for permille in range(1001):
            stored = permille / 1000
            for unit in (Unit.PERCENT,):
                assert unit.stored(unit.shown(stored)) == stored, (unit, stored)

    def test_every_shown_percentage_round_trips(self):
        for tenths in range(1001):
            shown = tenths / 10
            assert Unit.PERCENT.shown(Unit.PERCENT.stored(shown)) == shown

    def test_the_shipped_defaults_show_as_learners_read_them(self):
        assert Unit.PERCENT.shown(0.85) == 85.0
        assert Unit.SECONDS.shown(12000) == 12.0
        assert Unit.DAYS.shown(21.0) == 21.0

    def test_seconds_round_trip_to_whole_milliseconds(self):
        for ms in range(0, 600_001, 100):
            stored = Unit.SECONDS.stored(Unit.SECONDS.shown(ms))
            assert stored == ms and isinstance(stored, int)
        assert Unit.SECONDS.stored(12.5) == 12500

    def test_days_and_notes_round_trip(self):
        for tenths in range(0, 5001):
            days = tenths / 10
            assert Unit.DAYS.stored(Unit.DAYS.shown(days)) == days
        assert Unit.NOTES.stored(Unit.NOTES.shown(10)) == 10
        assert isinstance(Unit.NOTES.stored(10.0), int)

    def test_numbers_use_a_dot_and_no_padding(self):
        assert Unit.PERCENT.text(85.0, " %") == "85 %"
        assert Unit.PERCENT.text(85.5, " %") == "85.5 %"
        assert Unit.DAYS.text(4.0, " days") == "4 days"
        assert Unit.NOTES.text(10, " notes") == "10 notes"
        assert Unit.PERCENT.text(0.0) == "0"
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

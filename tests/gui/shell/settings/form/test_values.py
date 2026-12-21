"""A stored setting made safe for the page: a list of item sources."""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.gui.shell.settings.form.values import as_json

_SOURCES = ConfigField("k", "K", "item_sources", rules_folder="rules")


class TestItemSources:
    def test_a_list_of_tables_passes_through(self):
        stored = [{"field": "A", "items": {"mode": "auto"}}, {"field": "B"}]

        assert as_json(stored, _SOURCES) == stored

    def test_entries_that_are_not_tables_are_dropped(self):
        assert as_json([{"field": "A"}, "B", 3, None], _SOURCES) == [{"field": "A"}]

    def test_none_or_anything_but_a_list_reads_as_none(self):
        assert as_json(None, _SOURCES) == []
        assert as_json("A", _SOURCES) == []
        assert as_json({"field": "A"}, _SOURCES) == []

"""Where a sample feature runs, and with which entry: ``features/scope`` (ADR-040)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from omnia.plugins.samples.library.catalog import SampleFeatureDecl
from omnia.plugins.samples.sample.scope import (
    FeatureScope,
    FeatureScopeResolver,
    merged_bundles,
)
from tests.plugins.samples.sample.feature_fakes import (
    Echo,
    EchoNoteType,
    EchoSettings,
)

_SAMPLE = "Interview Speaking"
_DECL = SampleFeatureDecl("echo", True, {"field_a": "Answer"})


def _resolver(stored=None, declared=None, legacy=None) -> FeatureScopeResolver:
    return FeatureScopeResolver(
        Echo,
        {_SAMPLE: _DECL} if declared is None else declared,
        stored or {},
        legacy,
    )


def _on(resolver: FeatureScopeResolver) -> dict[str, bool]:
    return {name: entry.enabled for name, entry in resolver.rows().items()}


class TestWhereItIsOn:
    """The table of ADR-040: a stored entry, else the declaration and the old switch."""

    def test_the_samples_note_type_is_on_by_default(self):
        assert _on(_resolver()) == {_SAMPLE: True}

    def test_the_old_switch_stored_off_turns_that_default_off(self):
        assert _on(_resolver(legacy=False)) == {_SAMPLE: False}

    @pytest.mark.parametrize("legacy", [None, True])
    def test_the_old_switch_absent_or_on_keeps_it_on(self, legacy):
        assert _on(_resolver(legacy=legacy)) == {_SAMPLE: True}

    def test_a_declaration_off_by_default_is_off(self):
        declared = {_SAMPLE: SampleFeatureDecl("echo", default_on=False)}
        assert _on(_resolver(declared=declared)) == {_SAMPLE: False}

    def test_a_stored_entry_decides_over_the_declaration_and_the_old_switch(self):
        stored = {"note_types": {_SAMPLE: {"enabled": True}}}
        assert _on(_resolver(stored, legacy=False)) == {_SAMPLE: True}
        stored = {"note_types": {_SAMPLE: {"enabled": False}}}
        assert _on(_resolver(stored)) == {_SAMPLE: False}

    def test_an_entry_without_enabled_leaves_the_default(self):
        stored = {"note_types": {_SAMPLE: {"field_a": "Back"}, "Basic": {"count": 2}}}
        assert _on(_resolver(stored)) == {_SAMPLE: True, "Basic": False}

    def test_a_note_type_the_learner_added_is_on(self):
        stored = {"note_types": {"Basic": {"enabled": True}}}
        assert _on(_resolver(stored)) == {_SAMPLE: True, "Basic": True}

    def test_a_note_type_neither_declared_nor_stored_is_not_listed(self):
        assert _on(_resolver(declared={})) == {}
        assert _resolver(declared={}).scope().is_empty

    def test_two_samples_declaring_it_list_both_note_types(self):
        declared = {_SAMPLE: _DECL, "Other sample": SampleFeatureDecl("echo")}
        assert list(_resolver(declared=declared).rows()) == [_SAMPLE, "Other sample"]


class TestTheEntry:
    def test_values_layer_defaults_flat_keys_declaration_then_entry(self):
        stored = {
            "field_a": "Flat",
            "count": 5,  # a flat key the entry model also has
            "note_types": {"Basic": {"enabled": True, "count": 3}},
        }
        rows = _resolver(stored).rows()

        assert (rows[_SAMPLE].field_a, rows[_SAMPLE].count) == ("Answer", 5)
        assert (rows["Basic"].field_a, rows["Basic"].count) == ("Flat", 3)

    def test_the_model_defaults_apply_where_nothing_is_stored(self):
        declared = {_SAMPLE: SampleFeatureDecl("echo")}
        entry = _resolver(declared=declared).rows()[_SAMPLE]
        assert (entry.field_a, entry.count) == ("A", 1)

    def test_an_entry_that_is_not_a_table_reads_as_none(self):
        stored = {"note_types": {_SAMPLE: "yes", "Basic": ["x"]}}
        assert _on(_resolver(stored)) == {_SAMPLE: True}

    def test_an_entry_that_does_not_parse_reads_as_none(self, caplog):
        stored = {"note_types": {_SAMPLE: {"enabled": False, "count": "many"}}}
        rows = _resolver(stored).rows()
        assert (rows[_SAMPLE].enabled, rows[_SAMPLE].count) == (True, 1)
        assert "does not parse" in caplog.text

    def test_an_enabled_that_is_not_a_switch_decides_nothing(self):
        stored = {"note_types": {"Basic": {"enabled": "yes"}}}
        assert _on(_resolver(stored)) == {_SAMPLE: True, "Basic": False}

    def test_old_flat_keys_that_do_not_parse_read_as_defaults(self, caplog):
        resolver = _resolver({"count": "many", "field_a": "Flat"})
        assert resolver.fallback().count == 1
        assert resolver.scope().applies_to(_SAMPLE)
        assert "do not parse" in caplog.text

    def test_a_key_a_newer_omnia_stored_rides_along(self):
        stored = {"note_types": {_SAMPLE: {"future": [1]}}}
        assert _resolver(stored).rows()[_SAMPLE].dict()["future"] == [1]

    def test_the_fallback_reads_the_stored_flat_keys_only(self):
        assert _resolver({"field_a": "Flat"}).fallback().field_a == "Flat"
        assert _resolver().fallback().field_a == "A"


class TestTheScope:
    def test_it_holds_only_the_note_types_it_is_on_for(self):
        stored = {"prefix": "t::", "note_types": {"Basic": {"enabled": False}}}
        scope = _resolver(stored).scope()

        assert isinstance(scope.settings, EchoSettings)
        assert scope.settings.prefix == "t::"
        assert scope.applies_to(_SAMPLE) and not scope.applies_to("Basic")
        assert not scope.is_empty

    def test_a_note_type_it_is_off_for_reads_the_fallback(self):
        scope = _resolver({"field_a": "Flat"}).scope()
        assert scope.entry_for(_SAMPLE).field_a == "Answer"
        assert scope.entry_for("Basic").field_a == "Flat"

    def test_settings_that_do_not_parse_raise_for_the_host_to_log(self):
        with pytest.raises(ValidationError):
            _resolver({"prefix": {"not": "text"}}).scope()

    def test_a_note_types_map_that_is_not_a_map_does_not_stop_it(self):
        assert _resolver({"note_types": "broken"}).scope().applies_to(_SAMPLE)

    def test_an_empty_scope_applies_nowhere(self):
        scope = FeatureScope(EchoSettings(), {}, EchoNoteType())
        assert scope.is_empty
        assert not scope.applies_to(_SAMPLE)
        assert scope.entry_for(_SAMPLE) == EchoNoteType()


def _bundled(stored=None, bundles=None, bundle_of=None) -> FeatureScopeResolver:
    return FeatureScopeResolver(
        Echo,
        {_SAMPLE: _DECL, "Bundle note": SampleFeatureDecl("echo")},
        stored or {},
        bundles={"prep": {"prefix": "b::"}} if bundles is None else bundles,
        bundle_of={"Bundle note": "prep"} if bundle_of is None else bundle_of,
    )


class TestABundlesOwnSettings:
    """ADR-128: its declared defaults under its stored block, for its note types alone."""

    def test_its_note_types_read_them_the_others_the_sections(self):
        scope = _bundled({"prefix": "flat::"}).scope()

        assert scope.bundle_of == {"Bundle note": "prep"}
        assert scope.bundles["prep"].prefix == "b::"
        assert scope.settings.prefix == "flat::"

    def test_the_stored_block_layers_over_what_it_declares(self):
        stored = {"bundles": {"prep": {"field_a": "Mine", "later": 1}}}

        settings = _bundled(stored).scope().bundles["prep"]

        assert (settings.prefix, settings.field_a) == ("b::", "Mine")
        assert settings.dict()["later"] == 1

    def test_a_block_that_does_not_parse_reads_as_what_it_declares(self, caplog):
        stored = {"bundles": {"prep": {"prefix": {"not": "text"}}}}

        assert _bundled(stored).scope().bundles["prep"].prefix == "b::"
        assert "for the bundle 'prep' do not parse" in caplog.text

    @pytest.mark.parametrize("bundles", ["broken", {"prep": "yes"}])
    def test_a_block_or_map_that_is_not_a_table_reads_as_none(self, bundles):
        scope = _bundled({"bundles": bundles}).scope()

        assert scope.bundles["prep"].prefix == "b::"
        assert scope.applies_to(_SAMPLE)

    def test_what_it_declares_not_parsing_costs_that_bundle_its_defaults_alone(
        self, caplog
    ):
        stored = {"prefix": "flat::", "bundles": {"prep": {"field_a": "Mine"}}}
        resolver = _bundled(
            stored,
            bundles={"prep": {"prefix": {"not": "text"}}, "other": {"prefix": "o::"}},
            bundle_of={"Bundle note": "prep", "Other note": "other"},
        )

        scope = resolver.scope()

        # Its path runs on the feature's defaults under what the learner stored for it.
        prep = scope.bundles["prep"]
        assert (prep.prefix, prep.field_a) == (EchoSettings().prefix, "Mine")
        assert scope.bundles["other"].prefix == "o::"
        assert scope.settings.prefix == "flat::" and scope.applies_to(_SAMPLE)
        assert "'prep' declares echo defaults that do not parse" in caplog.text

    def test_a_note_type_of_a_bundle_it_was_not_given_reads_the_sections(self):
        scope = _bundled(bundle_of={"Bundle note": "gone"}).scope()

        assert scope.bundle_of == {}
        assert scope.settings.prefix == "p::"

    def test_without_bundles_the_scope_has_none(self):
        scope = _resolver().scope()

        assert (scope.bundles, scope.bundle_of) == ({}, {})


class TestABundlesBlockWritten:
    """``merged_bundles``: what a write of one bundle's keys stores (ADR-010: merge, keep)."""

    def test_its_keys_merge_into_its_block_and_the_rest_stays(self):
        section = {"bundles": {"prep": {"a": 1, "b": 2}, "other": {"c": 3}}, "x": 0}

        assert merged_bundles(section, "prep", {"b": 9, "d": 4}) == {
            "prep": {"a": 1, "b": 9, "d": 4},
            "other": {"c": 3},
        }
        assert section["bundles"]["prep"] == {
            "a": 1,
            "b": 2,
        }  # nothing changed in place

    @pytest.mark.parametrize(
        "section", [{}, {"bundles": "broken"}, {"bundles": {"prep": ["x"]}}]
    )
    def test_what_is_not_a_table_gives_way(self, section):
        assert merged_bundles(section, "prep", {"a": 1})["prep"] == {"a": 1}

"""What the installed samples declare: ``features/declarations`` (ADR-040)."""

from __future__ import annotations

import logging

import pytest

from omnia.plugins.samples.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.features import ConversationViewFeature
from omnia.plugins.samples.sample_library.features.declarations import (
    FeatureDeclarations,
)
from tests.plugins.samples.sample_library.features.feature_fakes import Echo
from tests.plugins.samples.sample_library.library_fakes import (
    FIELDS,
    TEMPLATES,
    FakeRepo,
    write_sample,
)

_ECHO = {"echo": {"note_type": {"field_a": "Meaning"}}}


def _another(root, sample_id: str, name: str, **manifest) -> None:
    """A second sample: the test sample's shape under another id and note type name."""
    write_sample(
        root,
        sample_id,
        manifest={"title": name, **manifest},
        note_type={"name": name, "fields": FIELDS, "templates": TEMPLATES, "css": ""},
        entry={"note_type": name, "fields": []},
    )


@pytest.fixture
def catalog(tmp_path) -> SampleCatalog:
    write_sample(tmp_path, "vocab", manifest={"features": _ECHO})
    _another(tmp_path, "plain", "Plain")
    catalog = SampleCatalog(tmp_path)
    assert [s.id for s in catalog.samples()] == ["plain", "vocab"]
    return catalog


def _installed(sample_id: str, note_type: str) -> FakeRepo:
    record = {"version": "1.0.0", "note_type": note_type, "tools": {}}
    return FakeRepo({"sample_library": {"installed": {sample_id: record}}})


class TestWhichNoteTypesAreInstalled:
    def test_the_note_type_the_record_names(self, catalog):
        found = FeatureDeclarations(
            catalog, _installed("vocab", "Vocab copy"), ["Vocab copy", "Vocab"]
        ).declared(Echo)

        assert list(found) == ["Vocab copy"]
        assert found["Vocab copy"].note_type == {"field_a": "Meaning"}

    def test_without_a_usable_record_the_samples_own_name(self, catalog):
        repo = _installed("vocab", "Gone")
        assert list(FeatureDeclarations(catalog, repo, ["Vocab"]).declared(Echo)) == [
            "Vocab"
        ]
        assert list(FeatureDeclarations(catalog, FakeRepo(), ["Vocab"]).declared(Echo))

    def test_a_sample_that_is_not_in_the_collection_declares_nothing(self, catalog):
        assert FeatureDeclarations(catalog, FakeRepo(), ["Basic"]).declared(Echo) == {}

    def test_a_sample_that_does_not_declare_it_gives_nothing(self, catalog):
        found = FeatureDeclarations(catalog, FakeRepo(), ["Plain"]).declared(Echo)
        assert found == {}

    def test_two_samples_declaring_it_give_both(self, tmp_path):
        write_sample(tmp_path, "vocab", manifest={"features": _ECHO})
        _another(tmp_path, "words", "Words", features=_ECHO)
        found = FeatureDeclarations(
            SampleCatalog(tmp_path), FakeRepo(), ["Vocab", "Words"]
        ).declared(Echo)
        assert sorted(found) == ["Vocab", "Words"]


class TestTheDeclarationIsChecked:
    def test_a_field_the_note_type_lacks_is_dropped_and_logged(self, tmp_path, caplog):
        features = {"echo": {"note_type": {"field_a": "Nope", "count": 3}}}
        write_sample(tmp_path, "vocab", manifest={"features": features})
        with caplog.at_level(logging.WARNING):
            found = FeatureDeclarations(
                SampleCatalog(tmp_path), FakeRepo(), ["Vocab"]
            ).declared(Echo)

        assert found["Vocab"].note_type == {"count": 3}
        assert "Nope" not in str(found) and "field_a" in caplog.text

    def test_an_unknown_feature_is_logged_and_not_offered(self, tmp_path, caplog):
        features = {"nope": {}, "thread_view": {"default_on": False}}
        write_sample(tmp_path, "vocab", manifest={"features": features})
        sample = SampleCatalog(tmp_path).get("vocab")

        with caplog.at_level(logging.WARNING):
            offered = FeatureDeclarations.offered(sample)

        assert [(cls, decl.default_on) for cls, decl in offered] == [
            (ConversationViewFeature, False)
        ]
        assert "'nope'" in caplog.text


class TestTheResolver:
    def test_reads_the_section_and_the_old_switch(self, catalog):
        repo = FakeRepo(
            {"echo": {"prefix": "x::", "note_types": {"Basic": {"enabled": True}}}},
            enabled={"echo_plugin": False},
        )
        scope = (
            FeatureDeclarations(catalog, repo, ["Vocab", "Basic"])
            .resolver(Echo)
            .scope()
        )

        assert scope.settings.prefix == "x::"
        # The old switch was stored off: the sample's own note type is off by default.
        assert (scope.applies_to("Vocab"), scope.applies_to("Basic")) == (False, True)


class TestWhichFeaturesAreOnANoteType:
    """``features_on``: the stored association a sample's pane and the Features pane share."""

    def test_a_stored_entry_adds_the_feature_to_its_note_type(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Plain": {"enabled": True}}}})

        found = FeatureDeclarations(catalog, repo, ["Plain"]).features_on("Plain")

        assert found == [ConversationViewFeature]

    def test_an_entry_switched_off_is_still_added(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Plain": {"enabled": False}}}})

        assert FeatureDeclarations(catalog, repo, ["Plain"]).features_on("Plain") == [
            ConversationViewFeature
        ]

    def test_a_note_type_without_an_entry_has_none(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Other": {"enabled": True}}}})

        assert FeatureDeclarations(catalog, repo, ["Plain"]).features_on("Plain") == []


class TestDescribe:
    """What the library tells the Assistant about a note type (ADR-058)."""

    def test_a_samples_note_type_names_its_sample_and_its_features(
        self, catalog, monkeypatch
    ):
        from omnia.plugins.samples.sample_library.features import declarations

        monkeypatch.setattr(
            declarations, "registered_sample_features", lambda: {"echo": Echo}
        )
        repo = _installed("vocab", "Vocab")

        line = FeatureDeclarations(catalog, repo, ["Vocab"]).describe("Vocab")

        assert line.startswith('installed from the Omnia sample "Vocab" (vocab)')
        assert "sample feature Echo (echo) is" in line

    def test_a_note_type_of_its_own_says_nothing(self, catalog):
        assert (
            FeatureDeclarations(catalog, FakeRepo(), ["Basic"]).describe("Basic") == ""
        )

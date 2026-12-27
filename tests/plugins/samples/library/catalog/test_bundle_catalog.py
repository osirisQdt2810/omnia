"""Bundle samples in the catalog (ADR-107): members read as plain samples, offered as one."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.library.catalog import (
    ManifestError,
    SampleCatalog,
    SampleFeatureDecl,
    SampleManifest,
)
from tests.plugins.samples.library.library_fakes import (
    write_bundle,
    write_member,
)


def _manifest(**extra) -> dict:
    return {
        "manifest_version": 1,
        "id": "prep",
        "title": "Prep",
        "summary": "s",
        "version": "1.0.0",
        **extra,
    }


@pytest.fixture
def root(tmp_path):
    write_member(tmp_path, "vocab", "Vocab")
    write_member(tmp_path, "speak", "Speak")
    return tmp_path


class TestTheManifest:
    def test_members_make_a_bundle(self):
        manifest = SampleManifest.from_dict(
            _manifest(members=["vocab", "speak"]), folder_name="prep"
        )

        assert manifest.members == ("vocab", "speak") and manifest.is_bundle

    def test_a_plain_sample_is_no_bundle(self):
        assert not SampleManifest.from_dict(_manifest(), folder_name="prep").is_bundle

    @pytest.mark.parametrize(
        "members", [["prep"], ["vocab", "vocab"], ["Not An Id"], "vocab"]
    )
    def test_bad_members_are_refused(self, members):
        with pytest.raises(ManifestError):
            SampleManifest.from_dict(_manifest(members=members), folder_name="prep")

    @pytest.mark.parametrize("unused", ["opening", [1], {"opening": True}])
    def test_settings_a_feature_leaves_out_are_a_list_of_names(self, unused):
        """A bare word would be read as its letters."""
        with pytest.raises(ManifestError, match="'unused'"):
            SampleFeatureDecl.all_from({"echo": {"unused": unused}})

    @pytest.mark.parametrize(
        "intro", ["Two lines.", {"en": "Two lines."}, {"en": "Two lines.", "vi": " "}]
    )
    def test_an_intro_is_written_in_both_languages(self, intro):
        with pytest.raises(ManifestError, match="'intro'"):
            SampleManifest.from_dict(_manifest(intro=intro), folder_name="prep")

    def test_a_feature_may_name_only_members(self):
        features = {"echo": {"members": {"other": {"role": "learn"}}}}

        with pytest.raises(ManifestError, match="not members"):
            SampleManifest.from_dict(
                _manifest(members=["vocab"], features=features), folder_name="prep"
            )


class TestTheMemberRoles:
    _ROLE = {"title": {"en": "Learning", "vi": "Học"}, "help": {"en": "Lessons."}}

    def test_each_member_gets_its_title_and_help(self):
        manifest = SampleManifest.from_dict(
            _manifest(members=["vocab"], member_roles={"vocab": self._ROLE}),
            folder_name="prep",
        )

        role = manifest.member_roles["vocab"]
        assert (str(role.title), role.title.vi) == ("Learning", "Học")
        # No Vietnamese: the English in both languages.
        assert role.help.vi == "Lessons."

    def test_a_role_may_name_only_members(self):
        with pytest.raises(ManifestError, match="not members"):
            SampleManifest.from_dict(
                _manifest(members=["vocab"], member_roles={"speak": self._ROLE}),
                folder_name="prep",
            )

    @pytest.mark.parametrize(
        "role", [{"title": {"en": "x"}}, {"title": "x", "help": "y"}, "learn"]
    )
    def test_a_role_without_english_title_and_help_is_refused(self, role):
        with pytest.raises(ManifestError):
            SampleManifest.from_dict(
                _manifest(members=["vocab"], member_roles={"vocab": role}),
                folder_name="prep",
            )


class TestTheFeatureDeclaration:
    def test_reads_an_entry_per_member(self):
        (decl,) = SampleFeatureDecl.all_from(
            {"study_path": {"members": {"vocab": {"role": "learn"}}}}
        )

        assert decl.for_member("vocab") == SampleFeatureDecl(
            "study_path", True, {"role": "learn"}
        )
        assert decl.for_member("speak").note_type == {}

    def test_members_must_be_objects(self):
        with pytest.raises(ManifestError):
            SampleFeatureDecl.all_from({"x": {"members": {"vocab": "learn"}}})


class TestABundlesOwnDefaults:
    """ADR-128: ``features.<id>.defaults``, the bundle's own feature-wide defaults."""

    def test_are_read_as_written_with_a_key_this_build_does_not_know(self):
        (decl,) = SampleFeatureDecl.all_from(
            {"study_path": {"defaults": {"learned_share": 0.8, "later_key": [1]}}}
        )

        assert decl.defaults == {"learned_share": 0.8, "later_key": [1]}

    def test_absent_they_are_none(self):
        (decl,) = SampleFeatureDecl.all_from({"study_path": {}})

        assert decl.defaults == {}

    def test_a_member_entry_carries_none_of_them(self):
        (decl,) = SampleFeatureDecl.all_from(
            {"study_path": {"defaults": {"a": 1}, "members": {"vocab": {}}}}
        )

        assert decl.for_member("vocab").defaults == {}

    @pytest.mark.parametrize("defaults", [["learned_share"], "0.8", 3])
    def test_they_must_be_an_object(self, defaults):
        with pytest.raises(ManifestError, match="'defaults' must be an object"):
            SampleFeatureDecl.all_from({"study_path": {"defaults": defaults}})

    def test_only_a_bundle_may_declare_them(self):
        features = {"study_path": {"defaults": {"learned_share": 0.8}}}

        with pytest.raises(ManifestError, match="only a bundle"):
            SampleManifest.from_dict(_manifest(features=features), folder_name="prep")
        bundle = SampleManifest.from_dict(
            _manifest(members=["vocab"], features=features), folder_name="prep"
        )
        assert bundle.features[0].defaults == {"learned_share": 0.8}


class TestTheCatalog:
    def test_lists_the_bundle_and_keeps_its_members(self, root):
        write_bundle(root)

        catalog = SampleCatalog(root)
        bundle = catalog.get("prep")

        assert bundle is not None and bundle.is_bundle and bundle.installable
        assert [m.id for m in catalog.members(bundle)] == ["vocab", "speak"]
        assert catalog.bundle_of(catalog.get("speak")) is bundle
        assert {s.id for s in catalog.samples()} == {"prep", "vocab", "speak"}

    def test_a_member_has_no_bundle_of_its_own(self, root):
        catalog = SampleCatalog(root)

        assert catalog.bundle_of(catalog.get("vocab")) is None
        assert catalog.members(catalog.get("vocab")) == []

    def test_a_missing_member_breaks_the_bundle(self, root):
        write_bundle(root, members=("vocab", "gone"))

        catalog = SampleCatalog(root)

        assert catalog.get("prep") is None
        assert "gone" in catalog.broken["prep"]

    def test_a_bundle_inside_a_bundle_is_refused(self, root):
        write_bundle(root, "inner", ("vocab",))
        write_bundle(root, "outer", ("inner",))

        catalog = SampleCatalog(root)

        assert catalog.get("outer") is None and catalog.get("inner") is not None

    def test_a_sample_belongs_to_one_bundle(self, root):
        write_bundle(root, "aaa", ("vocab",))
        write_bundle(root, "bbb", ("vocab", "speak"))

        catalog = SampleCatalog(root)

        assert catalog.get("aaa") is not None and catalog.get("bbb") is None

    def test_a_bundle_cannot_carry_a_note_type(self, root):
        from omnia.plugins.samples.library.catalog.document import (
            DOCUMENT_FILE,
            SampleDocument,
        )

        folder = write_bundle(root)
        document = SampleDocument.read(folder / DOCUMENT_FILE)
        SampleDocument(
            manifest=document.manifest,
            note_type={
                "name": "X",
                "fields": ["A"],
                "templates": [{"name": "C", "front": "{{A}}", "back": "{{A}}"}],
                "css": "",
                "sort_field": "A",
            },
        ).write(folder / DOCUMENT_FILE)

        catalog = SampleCatalog(root)

        assert "not one of its own" in catalog.broken["prep"]

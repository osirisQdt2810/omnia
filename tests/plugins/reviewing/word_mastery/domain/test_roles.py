"""What each of a note type's templates is for: core, truth or relation."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles


class TestNoteTypeRoles:
    def test_unset_core_means_every_non_relation_template(self):
        roles = NoteTypeRoles.of(relation=["Synonym"])
        assert roles.is_core("Definition")
        assert not roles.is_core("Synonym")

    def test_an_explicit_empty_core_means_none(self):
        roles = NoteTypeRoles.of(core=[], relation=["Synonym"])
        assert not roles.is_core("Definition")

    def test_an_explicit_empty_truth_is_not_defaulted(self):
        roles = NoteTypeRoles.of(truth=[])
        assert roles.with_default_truth(["Typed"]) is roles
        assert not roles.is_truth("Typed")

    def test_a_template_in_both_lists_is_a_relation(self):
        roles = NoteTypeRoles.of(core=["Synonym"], relation=["Synonym"])
        assert roles.is_relation("Synonym")
        assert not roles.is_core("Synonym")

    def test_default_truth_fills_only_when_none_configured(self):
        unset = NoteTypeRoles.of(relation=["Synonym"])
        configured = NoteTypeRoles.of(truth=["Mean->Word"])

        filled = unset.with_default_truth(["Typed", "Synonym"])

        assert filled.truth_templates == frozenset(
            {"Typed"}
        )  # never a relation template
        assert configured.with_default_truth(["Typed"]) is configured

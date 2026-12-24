"""Roles by note type and card template: a card's own role wins, a stranger has none."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.rules import Role, RoleMap

_NOTE_TYPES = {
    "Learning Quiz": (10, ["Quiz"]),
    "Interview Speaking": (20, ["Ask", "Order", "Shadow", "Run", "Mock"]),
}


def _map(**entries) -> RoleMap:
    return RoleMap.of(
        entries
        or {
            "Learning Quiz": ("learn", {}),
            "Interview Speaking": ("practice", {"Mock": "mock"}),
        },
        _NOTE_TYPES,
    )


class TestRole:
    def test_reads_stored_values(self):
        assert Role.read("Practice") is Role.PRACTICE
        assert Role.read("newer-role") is Role.NONE
        assert Role.read(None) is Role.NONE

    def test_only_practice_and_mock_wait(self):
        assert [r for r in Role if r.gated] == [Role.PRACTICE, Role.MOCK]


class TestRoleMap:
    def test_a_card_template_role_wins_over_its_note_type(self):
        roles = _map()

        assert roles.role(20, 0) is Role.PRACTICE
        assert roles.role(20, 4) is Role.MOCK
        assert roles.role(10, 0) is Role.LEARN

    def test_an_unknown_note_type_or_ord_has_the_fallback(self):
        roles = _map()

        assert roles.role(99, 0) is Role.NONE
        assert (
            roles.role(20, 9) is Role.PRACTICE
        )  # a template added since: the note type's

    def test_a_note_type_the_collection_lacks_is_left_out(self):
        roles = RoleMap.of({"Gone": ("learn", {})}, _NOTE_TYPES)

        assert roles.is_empty

    def test_note_types_with_a_role(self):
        roles = RoleMap.of(
            {
                "Learning Quiz": ("none", {}),
                "Interview Speaking": ("none", {"Mock": "mock"}),
            },
            _NOTE_TYPES,
        )

        assert roles.note_type_ids() == {20}
        assert not roles.is_empty

"""Study Path per bundle: one path per group of note types sharing settings (ADR-128)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.study_path.bundles import (
    StudyPath,
    StudyPaths,
)
from omnia.plugins.samples.sample.shared_features.study_path.config import (
    StudyPathNoteType,
    StudyPathSettings,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role

_IELTS = StudyPathSettings(learned_share=0.8, mock_deck="2 Exam")


def _entry(role: str, **card_roles: str) -> StudyPathNoteType:
    return StudyPathNoteType(enabled=True, role=role, card_roles=card_roles)


def _scope(**entries: StudyPathNoteType) -> FeatureScope:
    """Interview Prep on the default path, the IELTS note types on IELTS's own."""
    return FeatureScope(
        StudyPathSettings(),
        {name.replace("_", " "): entry for name, entry in entries.items()},
        StudyPathNoteType(),
        bundles={"ielts": _IELTS},
        bundle_of={"IELTS Reading": "ielts", "IELTS Writing": "ielts"},
    )


class TestGrouping:
    def test_the_default_path_first_then_each_bundle_with_its_note_types(self):
        paths = StudyPaths.of(
            _scope(
                Learning_Quiz=_entry("learn"),
                IELTS_Reading=_entry("learn", Exam="mock"),
                Interview_Speaking=_entry("practice", Mock="mock"),
            )
        )

        default, ielts = paths
        assert (default.id, ielts.id) == ("", "ielts")
        assert default.entries == {
            "Learning Quiz": ("learn", {}),
            "Interview Speaking": ("practice", {"Mock": "mock"}),
        }
        assert ielts.entries == {"IELTS Reading": ("learn", {"Exam": "mock"})}

    def test_each_path_runs_with_its_own_settings(self):
        paths = StudyPaths.of(_scope())

        assert paths.default.settings == StudyPathSettings()
        assert paths.get("ielts").settings is _IELTS
        assert paths.get("ielts").settings.layout().stage_names[Role.MOCK] == "2 Exam"

    def test_a_bundle_path_is_there_while_none_of_its_note_types_is_on(self):
        paths = StudyPaths.of(_scope(Learning_Quiz=_entry("learn")))

        assert paths.get("ielts").entries == {}
        assert [path.id for path in paths] == ["", "ielts"]

    def test_without_bundles_there_is_the_default_path_alone(self):
        scope = FeatureScope(StudyPathSettings(), {"Basic": _entry("learn")})

        (only,) = StudyPaths.of(scope)

        assert only.id == "" and only.entries == {"Basic": ("learn", {})}

    def test_every_paths_note_types_together(self):
        paths = StudyPaths.of(
            _scope(Learning_Quiz=_entry("learn"), IELTS_Writing=_entry("learn"))
        )

        assert set(paths.entries()) == {"Learning Quiz", "IELTS Writing"}

    def test_a_path_it_does_not_run_is_none(self):
        assert StudyPaths.of(_scope()).get("gone") is None

    def test_settings_of_another_model_read_as_the_defaults(self):
        from omnia.core.components.config.base import PersistedModel

        (only,) = StudyPaths.of(FeatureScope(PersistedModel()))

        assert only.settings == StudyPathSettings()


class TestWhatAMockWaitsOn:
    @pytest.mark.parametrize(
        ("entries", "waits_on"),
        [
            ({"A": ("learn", {}), "B": ("practice", {"Mock": "mock"})}, Role.PRACTICE),
            ({"A": ("learn", {"Drill": "practice", "Exam": "mock"})}, Role.PRACTICE),
            ({"A": ("learn", {"Echo": "none", "Exam": "mock"})}, Role.LEARN),
            ({"A": ("LEARN", {}), "B": ("mock", {})}, Role.LEARN),
            ({}, Role.LEARN),
        ],
    )
    def test_practice_when_any_card_practices_else_the_lessons(self, entries, waits_on):
        path = StudyPath("x", StudyPathSettings(), entries)

        assert path.mock_waits_on is waits_on

    def test_practice_cards_added_later_make_it_three_stage(self):
        before = StudyPath("ielts", _IELTS, {"IELTS Reading": ("learn", {})})
        after = StudyPath(
            "ielts", _IELTS, {**before.entries, "My drills": ("practice", {})}
        )

        assert (before.mock_waits_on, after.mock_waits_on) == (
            Role.LEARN,
            Role.PRACTICE,
        )


class TestPanes:
    def test_the_default_path_is_drawn_in_the_pane_of_the_bundle_that_shares_it(self):
        paths = StudyPaths.of(FeatureScope(StudyPathSettings(), home="course"))

        assert paths.default.pane == "sample:course"

    def test_a_bundles_path_in_its_own(self):
        assert StudyPath("ielts", _IELTS).pane == "sample:ielts"

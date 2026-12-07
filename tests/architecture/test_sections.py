"""``plugins/`` mirrors the settings window's sections (ADR-063).

Each direct child of ``omnia.plugins`` is a section package that registers its ``Section``, and
every component sits under the package of the section its ``group`` names — the folder and the
declaration say the same thing, and this keeps them in step. Smart Notes is the one exception:
it stays at ``plugins/smart_notes`` because its config and engine are the user-tool import
surface (ADR-039), and belongs to the AI section by its ``group`` alone.
"""

from __future__ import annotations

import pytest

from omnia.core.components.sections import (
    SectionFacility,
    SectionSetting,
    registered_sections,
)
from omnia.core.registry import get_registered
from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

#: Components that stay outside their section's folder, and why.
OUTSIDE_THEIR_SECTION = {"smart_notes": "ADR-039: the user-tool import surface"}


@pytest.fixture(scope="module")
def shipped() -> dict:
    import omnia.plugins  # noqa: F401 - the import registers every component and section

    return {
        component_id: cls
        for component_id, cls in get_registered().items()
        if cls.__module__.startswith("omnia.plugins.")
    }


@pytest.fixture(scope="module")
def sections() -> dict:
    import omnia.plugins  # noqa: F401 - the import registers every component and section

    return registered_sections()


class TestPluginsMirrorTheSections:
    def test_every_component_sits_under_its_sections_package(self, shipped, sections):
        misplaced = {
            component_id: (cls.group, cls.__module__)
            for component_id, cls in shipped.items()
            if component_id not in OUTSIDE_THEIR_SECTION
            and not (
                cls.group in sections
                and cls.__module__.startswith(sections[cls.group].__module__ + ".")
            )
        }

        assert misplaced == {}

    def test_every_child_of_plugins_is_a_section_package(self, sections):
        tree = SourceTree(REPO_ROOT)
        children = {
            module.name
            for module in tree.packages("omnia.plugins")
            if module.name.count(".") == 2
        }
        declared = {section.__module__ for section in sections.values()}
        outside = {f"omnia.plugins.{component}" for component in OUTSIDE_THEIR_SECTION}

        assert children - outside == declared

    def test_each_section_is_declared_by_its_own_package(self, sections):
        for group, section in sections.items():
            assert section.__module__.count(".") == 2, group

    def test_general_holds_facilities_only(self, shipped):
        general = [
            component_id
            for component_id, cls in shipped.items()
            if cls.group == "General" and not issubclass(cls, SectionFacility)
        ]

        assert general == []


class TestSectionsListTheirSettingsAndFacilities:
    def test_every_listed_id_is_a_component_of_that_kind_and_group(
        self, shipped, sections
    ):
        wrong = [
            (group, component_id)
            for group, section in sections.items()
            for kind, ids in (
                (SectionSetting, section.settings),
                (SectionFacility, section.facilities),
            )
            for component_id in ids
            if not (
                component_id in shipped
                and issubclass(shipped[component_id], kind)
                and shipped[component_id].group == group
            )
        ]

        assert wrong == []

    def test_every_setting_and_facility_is_listed_exactly_once(self, shipped, sections):
        listed = [
            component_id
            for section in sections.values()
            for component_id in (*section.settings, *section.facilities)
        ]
        bound = sorted(
            component_id
            for component_id, cls in shipped.items()
            if issubclass(cls, (SectionSetting, SectionFacility))
        )

        assert sorted(listed) == bound

"""Registering a settings section (``core/components/sections/declaration``)."""

from __future__ import annotations

import pytest

from omnia.core.components.sections import (
    SECTION_REGISTRY,
    Section,
    register_section,
    registered_sections,
)


@pytest.fixture(autouse=True)
def _clean_sections():
    before = dict(SECTION_REGISTRY)
    yield
    SECTION_REGISTRY.clear()
    SECTION_REGISTRY.update(before)


class TestRegisterSection:
    def test_a_section_is_found_by_its_group(self):
        @register_section
        class Tidy(Section):
            group = "Tidying"
            settings = ("first", "second")

        assert registered_sections()["Tidying"] is Tidy
        assert registered_sections()["Tidying"].settings == ("first", "second")

    def test_a_section_without_a_group_is_refused(self):
        class Nameless(Section):
            pass

        with pytest.raises(ValueError, match="needs a group"):
            register_section(Nameless)

    def test_a_group_registered_twice_is_refused(self):
        register_section(type("One", (Section,), {"group": "Twice"}))

        with pytest.raises(ValueError, match="Duplicate"):
            register_section(type("Two", (Section,), {"group": "Twice"}))

    def test_the_copy_is_a_copy(self):
        registered_sections().clear()

        assert registered_sections()


class TestTheShippedSections:
    def test_every_settings_section_is_declared(self):
        import omnia.plugins  # noqa: F401 - the import registers every section

        assert set(registered_sections()) == {
            "Reviewing",
            "Grading",
            "AI",
            "Editing",
            "Samples & study",
            "Progress",
            "General",
        }

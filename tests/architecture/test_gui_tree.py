"""``gui/`` mirrors ``plugins/``, and every web asset is read and named for what it is.

- R15: each child of ``omnia.gui`` is a settings section's package (by the same name as under
  ``omnia.plugins``) or ``shell``, the Omnia-level window, kit, guides, Assistant and Sync. A
  package directly under a gui section, or under ``gui/grading/settings``, is named after a
  component of that section, or is ``settings``: under ``gui/grading``, the section settings'
  GUIs by id; elsewhere the section's own settings pane, whose packages are its own. Or it is
  named after a package of the section's plugins that is not a component (the Samples section's
  ``library`` and ``sample``, ADR-108); then every gui package below it sits at the same path
  as a plugins package (``gui/samples/sample/shared_features/study_path``). So a feature's views
  sit where its plugin sits. A mirroring package with views of its own to group names them in
  ``VIEWS_OF_THEIR_OWN``.
- R16: every file in a ``web/`` folder is named in some Python module (none is left behind by a
  move), and its name does not repeat its feature folder's (``answer_grading/web/stats.css``,
  not ``answer_grading/web/answer_grading.css``).
"""

from __future__ import annotations

import re

import pytest

from tests.architecture.source_tree import SourceTree
from tests.architecture.test_names import fold
from tests.conftest import REPO_ROOT, SRC_ROOT

#: The gui child that belongs to no section.
SHELL = "shell"
#: A section's own settings pane, a package under its gui section.
SECTION_SETTINGS = "settings"
#: Packages with no plugin of the same path: the views of the mirroring package they are in,
#: grouped by what they draw (the Sample Library has more than one flat package can hold).
VIEWS_OF_THEIR_OWN = frozenset({"omnia.gui.samples.library.leads"})


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _ids_by_section() -> dict[str, set[str]]:
    """``{section package name: the component ids it holds}``."""
    import omnia.plugins  # noqa: F401 - the import registers every component and section
    from omnia.core.components.sections import registered_sections
    from omnia.core.registry import get_registered

    package_of = {
        group: section.__module__.rpartition(".")[2]
        for group, section in registered_sections().items()
    }
    found: dict[str, set[str]] = {name: set() for name in package_of.values()}
    for component_id, cls in get_registered().items():
        if cls.group in package_of:
            found[package_of[cls.group]].add(component_id)
    return found


def _mirrors_a_plugins_package(tree: SourceTree, parts: list[str]) -> bool:
    """Whether ``gui.<parts>`` sits under a non-component plugins package, at a path it has."""
    return f"omnia.plugins.{'.'.join(parts)}" in tree.modules


def mirror_offenders(tree: SourceTree) -> set[str]:
    """R15: gui packages that are not a section, a component of it, or its settings."""
    ids = _ids_by_section()
    found = set()
    for package in tree.packages("omnia.gui"):
        parts = package.name.split(".")[2:]
        if not parts or parts[0] == SHELL or package.name in VIEWS_OF_THEIR_OWN:
            continue
        section = parts[0]
        if section not in ids:
            found.add(package.name)
        elif len(parts) == 1:
            continue
        elif parts[1] not in ids[section] | {SECTION_SETTINGS}:
            # Not a component's nor the settings pane: it mirrors a plugins package, all the way.
            if not _mirrors_a_plugins_package(tree, parts):
                found.add(package.name)
        elif len(parts) == 3 and parts[1] == SECTION_SETTINGS:
            # A section whose plugins hold settings components (Grading's) keeps their GUIs
            # here, by id; any other section's ``settings`` is its own pane, free below.
            settings_root = tree.modules.get(f"omnia.plugins.{section}.settings")
            if settings_root is not None and parts[2] not in ids[section]:
                found.add(package.name)
    return found


def _python_text() -> str:
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in (SRC_ROOT / "omnia").rglob("*.py")
        if "__pycache__" not in path.parts
    )


def _web_files() -> list:
    return sorted(
        path
        for path in (SRC_ROOT / "omnia").rglob("*")
        if path.is_file() and path.parent.name == "web"
    )


def unread_asset_offenders() -> set[str]:
    """R16: web files no Python module names."""
    text = _python_text()
    root = SRC_ROOT / "omnia"
    return {
        path.relative_to(root).as_posix()
        for path in _web_files()
        if path.name not in text
    }


def _words(name: str) -> list[str]:
    return [fold(w) for w in re.split(r"[_\-]", re.sub(r"^\d+-", "", name)) if w]


def echo_offenders() -> set[str]:
    """R16: web files whose name is their feature folder's (or starts with its words)."""
    root = SRC_ROOT / "omnia"
    found = set()
    for path in _web_files():
        folder = _words(path.parent.parent.name)
        stem = _words(path.name.partition(".")[0])
        if stem[: len(folder)] == folder:
            found.add(path.relative_to(root).as_posix())
    return found


class TestGuiMirrorsPlugins:
    def test_every_gui_package_sits_under_its_section(self, tree):
        assert sorted(mirror_offenders(tree)) == [], "R15"


class TestWebAssets:
    def test_every_web_file_is_read_by_name(self):
        assert sorted(unread_asset_offenders()) == [], "R16-read"

    def test_no_web_file_repeats_its_folder_name(self):
        assert sorted(echo_offenders()) == [], "R16-name"

    def test_the_assets_are_found(self):
        assert len(_web_files()) >= 100

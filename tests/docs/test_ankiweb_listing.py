"""The AnkiWeb listing describes the add-on people actually install.

It is the one page a stranger reads before deciding whether to install anything, and it is also
the file furthest from the code — nothing imports it, so it goes stale silently. This add-on has
already shipped a listing describing a feature that did not exist, caught in review rather than
by anything here.

What is checked is only what can be checked mechanically: that every plugin and every sample
feature has a row, and that no row survives one being removed. What a row *says* is still a human's job — but a feature
that ships with no mention at all, or a mention of one that is gone, is now a failing test.
"""

from __future__ import annotations

import re

import pytest

from tests.conftest import REPO_ROOT

LISTING = REPO_ROOT / "docs" / "ankiweb.md"


@pytest.fixture(scope="module")
def listing() -> str:
    return LISTING.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def plugins() -> dict:
    """Every registered plugin, by id. Imported the way Anki imports them."""
    import omnia.plugins  # noqa: F401 - the import is what runs every @register
    from omnia.core.registry import COMPONENT_REGISTRY

    return dict(COMPONENT_REGISTRY)


@pytest.fixture(scope="module")
def sample_features() -> dict:
    """Every sample feature (ADR-040), by id: features a learner gets with a sample."""
    import omnia.plugins  # noqa: F401 - the import is what runs every registration
    from omnia.plugins.samples.sample import SAMPLE_FEATURE_REGISTRY

    return dict(SAMPLE_FEATURE_REGISTRY)


def _rows(listing: str) -> dict[str, str]:
    """The list of everything inside, as ``{bolded name: what it says}``."""
    inside = listing.partition("## Everything inside")[2].partition("\n## ")[0]
    rows = {}
    for line in inside.splitlines():
        match = re.match(r"^- \*\*(.+?)\*\*: (.+)$", line)
        if match:
            rows[match.group(1)] = match.group(2)
    return rows


class TestWhatAnkiWebDraws:
    def test_there_is_no_table(self, listing):
        # AnkiWeb's Markdown has none: a table shows as one paragraph full of pipes.
        assert not re.search(r"^\|", listing, re.M)

    def test_the_title_is_not_repeated(self, listing):
        # The page prints the add-on's name above the description.
        assert not listing.startswith("# ")

    def test_every_picture_is_a_file_here(self, listing):
        names = re.findall(r"/main/(docs/images/ankiweb/[\w-]+\.png)", listing)

        assert len(names) >= 5
        assert all((REPO_ROOT / name).is_file() for name in names)


class TestEveryPluginIsListed:
    def test_the_table_was_found_at_all(self, listing):
        # Guards the parser, not the content: a reformatted list that stopped matching would
        # make every test below pass vacuously, which is the failure mode of this whole file.
        assert len(_rows(listing)) >= 5

    def test_each_registered_plugin_has_a_row(self, listing, plugins):
        named = _rows(listing)
        missing = [
            plugin.name
            for plugin in (cls() for cls in plugins.values())
            if plugin.name not in named
        ]

        assert not missing, (
            f"shipped but not described on AnkiWeb: {missing}. Someone installs the add-on "
            f"and finds a feature the listing never mentioned."
        )

    def test_each_sample_feature_has_a_row(self, listing, sample_features):
        named = _rows(listing)
        missing = [
            cls.name for cls in sample_features.values() if cls.name not in named
        ]

        assert not missing, f"not described on AnkiWeb: {missing}"

    def test_no_row_describes_something_that_is_gone(
        self, listing, plugins, sample_features
    ):
        real = {plugin.name for plugin in (cls() for cls in plugins.values())}
        real |= {cls.name for cls in sample_features.values()}
        ghosts = [name for name in _rows(listing) if name not in real]

        assert not ghosts, (
            f"described on AnkiWeb but not in the add-on: {ghosts}. This listing has already "
            f"shipped a feature that did not exist."
        )

    def test_every_row_actually_says_something(self, listing):
        empty = [name for name, text in _rows(listing).items() if len(text) < 30]

        assert not empty, f"rows with nothing useful in them: {empty}"

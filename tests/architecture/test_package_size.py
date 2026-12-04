"""A package holds at most seven modules of its own (CONVENTIONS, "Package structure").

Past that, it is split into subpackages named after a responsibility. The packages that were
already over the limit when the rule was written are listed in :data:`OVER_LIMIT` with their
count. It is a ratchet: a listed package may not grow, and when one shrinks its entry must
follow it down (or go, once the package is within the limit). The restructure empties it, down
to ``omnia.core``, whose root holds the seams' fixed paths.
"""

from __future__ import annotations

import pytest

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

MAX_OWN_MODULES = 7

#: ``{package: own modules}`` of the packages over the limit. Only ever shrinks.
OVER_LIMIT = {
    "omnia.core": 9,
    "omnia.core.config": 8,
    "omnia.core.providers": 10,
    "omnia.core.providers.tts": 15,
    "omnia.core.sync": 11,
    "omnia.gui": 10,
    "omnia.gui.sync": 9,
    "omnia.plugins.cultivation": 9,
    "omnia.plugins.note_maintenance": 10,
    "omnia.plugins.sample_library": 10,
    "omnia.plugins.smart_notes.engine": 13,
    "omnia.plugins.smart_notes.engine.tools": 8,
    "omnia.plugins.smart_notes.integration": 14,
    "omnia.plugins.voice_answer": 12,
    "omnia.plugins.word_mastery": 10,
}


@pytest.fixture(scope="module")
def sizes() -> dict[str, int]:
    tree = SourceTree(REPO_ROOT)
    return {
        package.name: len(tree.own_modules(package))
        for package in tree.packages("omnia")
    }


class TestPackageSize:
    def test_no_package_outgrows_the_limit(self, sizes):
        over = {
            name: count
            for name, count in sizes.items()
            if count > OVER_LIMIT.get(name, MAX_OWN_MODULES)
        }

        assert over == {}, f"split these before adding to them: {over}"

    def test_the_ratchet_follows_every_package_that_shrank(self, sizes):
        stale = {
            name: sizes.get(name)
            for name, count in OVER_LIMIT.items()
            if sizes.get(name) != count or count <= MAX_OWN_MODULES
        }

        assert stale == {}, (
            "set these OVER_LIMIT entries to the package's size now, or drop them once it "
            f"holds {MAX_OWN_MODULES} or fewer (None: the package is gone): {stale}"
        )

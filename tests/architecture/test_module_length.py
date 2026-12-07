"""A module stays short enough to have one responsibility (CONVENTIONS, "Code Organization").

Past :data:`MAX_MODULE_LINES` a module is split by responsibility. The modules that were already
longer when the rule was written are listed in :data:`LONG_MODULES` with a ceiling. It is a
shrink-only ratchet: a listed module may not grow past its ceiling, and its entry goes once the
module is back within the limit (or gone). Unlike the package-size ratchet it does not demand an
exact count, so an ordinary fix that shortens a file causes no churn.

:data:`CONTENT_MODULES` are words, not logic (Memory Stages' in-dialog help, one module per
language): their length is the length of what they say.
"""

from __future__ import annotations

import pytest

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

MAX_MODULE_LINES = 600

#: ``{path under src/omnia: ceiling}`` of the modules over the limit. Only ever shrinks.
#:
#: The venv-side servers that used to be exempted here (``core/system/native_runtimes/speech/server/
#: speech_server.py``, ``core/providers/tts/local/kokoro_server.py``) are gone: every model
#: that used to run inside Omnia moved into omnia-infer (ADR-071, §5.1).
LONG_MODULES = {
    # On the user-tool import surface (ADR-039): "a module on the list stays a module", and its
    # public names are a breaking-change contract for tools saved on learners' machines.
    "plugins/smart_notes/config.py": 699,
    # Transitional, while the restructure lands: its longer import paths wrap. The
    # native-runtime base takes the managed-venv parts out of it, and this entry with them.
    "core/system/native_runtimes/omnia_infer/control/facade.py": 608,
}

#: Modules that hold words rather than logic, exempt from the limit.
CONTENT_MODULES = frozenset(
    {
        "gui/word_mastery/help/en.py",
        "gui/word_mastery/help/vi.py",
    }
)


@pytest.fixture(scope="module")
def lengths() -> dict[str, int]:
    tree = SourceTree(REPO_ROOT)
    root = tree.src_root / "omnia"
    return {
        module.path.relative_to(root).as_posix(): len(module.source.splitlines())
        for module in tree.under("omnia")
    }


class TestModuleLength:
    def test_no_module_outgrows_its_ceiling(self, lengths):
        over = {
            path: count
            for path, count in lengths.items()
            if path not in CONTENT_MODULES
            and count > LONG_MODULES.get(path, MAX_MODULE_LINES)
        }

        assert over == {}, f"split these by responsibility: {over}"

    def test_the_ratchet_drops_every_module_back_within_the_limit(self, lengths):
        stale = {
            path: lengths.get(path)
            for path in LONG_MODULES
            if lengths.get(path, 0) <= MAX_MODULE_LINES
        }

        assert stale == {}, (
            f"drop these LONG_MODULES entries: they hold {MAX_MODULE_LINES} lines or "
            f"fewer now (None: the module is gone): {stale}"
        )

    def test_the_content_modules_still_exist(self, lengths):
        assert sorted(CONTENT_MODULES - set(lengths)) == []

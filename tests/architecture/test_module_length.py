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
LONG_MODULES = {
    "core/runtime/native_runtime.py": 1406,
    "gui/settings/dialog.py": 1212,
    "plugins/smart_notes/integration/generation/batch.py": 1198,
    "plugins/smart_notes/authoring/author.py": 1002,
    "core/config/repository.py": 940,
    "plugins/smart_notes/engine/tools/builtin/cloze_audio.py": 929,
    "plugins/smart_notes/integration/external/installer.py": 906,
    "plugins/smart_notes/integration/generation/regen.py": 875,
    "core/runtime/speech/server/speech_server.py": 874,
    "plugins/general/word_lookup/service.py": 844,
    "gui/ai_settings/controllers/account.py": 835,
    "plugins/smart_notes/engine/execution/batching.py": 810,
    "core/runtime/omnia_infer/service.py": 798,
    "plugins/smart_notes/engine/tools/builtin/cloze.py": 782,
    "gui/smart_notes/html.py": 758,
    "gui/smart_notes/dialogs/controllers/user_tools.py": 746,
    "gui/smart_notes/dialogs/controllers/config.py": 722,
    "plugins/samples/sample_library/domain/catalog.py": 713,
    "plugins/smart_notes/config.py": 699,
    "core/providers/usage.py": 677,
    "gui/word_mastery/form.py": 673,
    "plugins/reviewing/word_mastery/__init__.py": 679,
    "plugins/smart_notes/transfer/collection.py": 669,
    "core/providers/hub.py": 660,
    "core/network/http.py": 637,
    "plugins/general/word_lookup/__init__.py": 634,
    "gui/settings/config_panel.py": 631,
    "plugins/reviewing/voice_answer/services/controller.py": 626,
    "core/providers/tts/local/kokoro_server.py": 617,
    "plugins/reviewing/word_mastery/domain/overlay/quiz.py": 610,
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

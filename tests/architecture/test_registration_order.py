"""What registers itself at import time still registers, in the same order, after a move.

Plugins, providers, runtimes, Smart Notes tools and maintenance tasks register themselves when
their module is imported, so their order is the order of the imports that reach them. That
order is visible: the settings page lists plugins and providers in it. A move that drops or
reorders one of those imports changes what the learner sees and raises no error.

The lists are read in a fresh interpreter, as the add-on reads them at startup: in the test
session, other tests register and unregister their own fakes.

A new registration appends to its list, so these pins are prefixes. A deliberate removal or
reorder edits the pin and says why.

Removed so far: ``thread_view`` from the plugins, when Conversation View became a sample feature
(ADR-040); it is pinned among the sample features instead.

Reordered so far: ``typed_accuracy`` became ``answer_grading`` (ADR-094), and moved to its
alphabetical place at the top of the plugins.
Renamed in place: ``word_mastery`` became ``memory_stage`` (ADR-131) and keeps its last slot,
out of alphabetical order on purpose, so the activation and injection order did not move.
Inserted in place: ``word_sound``, at its alphabetical place before that last slot (it injects
nothing).
"""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from tests.conftest import REPO_ROOT

PINNED_FEATURES = [
    "answer_grading",
    "answer_key",
    "assistant_panel",
    "audio_speed",
    "auto_flip",
    "cultivation",
    "display_interval",
    "grading_status",
    "note_maintenance",
    "overdue_guard",
    "phrase_check",
    "sample_library",
    "smart_notes",
    "translate",
    "voice_answer",
    "word_lookup",
    "word_sound",
    "memory_stage",
]
PINNED_SAMPLE_FEATURES = ["thread_view", "study_path"]
PINNED_LLM = ["gemini", "gemini_vertex", "openai", "openrouter", "openai_compatible"]
PINNED_TTS = [
    "edge_tts",
    "google_cloud",
    "google_translate",
    "openai",
    "openrouter",
    "openai_compatible",
    "infer",
]
PINNED_STT = ["openai", "openai_compatible", "groq"]
#: Sorted by the registry itself; pinned for membership. The local engines (speech, kokoro,
#: piper, viettts) moved into omnia-infer (ADR-071, §5.1); only the audio codec and omnia-infer
#: itself remain Omnia-managed runtimes.
PINNED_NATIVE_RUNTIMES = {
    "audio": ["audio"],
    "llm": ["omnia_infer"],
}
PINNED_BUILTIN_TOOLS = ["ai", "cloze", "cloze_audio", "picture_text"]
PINNED_TASKS = [
    "extract_audio_file_name",
    "fill_first_example",
    "reformat_synonyms",
    "replace_text_all_fields",
    "strip_ipa",
]

#: Fed to the child on stdin. The imports are what the add-on's startup reaches.
_READ_REGISTRIES = """
import json

import tests.conftest  # the Anki stubs, before omnia is imported
import omnia.plugins
import omnia.core.intelligence.providers.llm
import omnia.core.intelligence.providers.stt
import omnia.core.system.native_runtimes.omnia_infer  # the profile-open hook imports it (_restore_omnia_infer)
import omnia.core.intelligence.providers.tts
from omnia.core.registry import COMPONENT_REGISTRY
from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
from omnia.core.intelligence.providers.stt.registry import STT_REGISTRY
from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY
from omnia.core.system.native_runtimes import native_runtimes_by_section
from omnia.plugins.editing.note_maintenance.tasks.registry import TASK_REGISTRY
from omnia.plugins.samples.sample.registry import SAMPLE_FEATURE_REGISTRY
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import TOOL_REGISTRY

print(json.dumps({
    "features": list(COMPONENT_REGISTRY),
    "sample_features": list(SAMPLE_FEATURE_REGISTRY),
    "llm": list(LLM_REGISTRY),
    "tts": list(TTS_REGISTRY),
    "stt": list(STT_REGISTRY),
    "native": {s: [r.name for r in specs] for s, specs in native_runtimes_by_section().items()},
    "tools": [name for name in TOOL_REGISTRY if not name.startswith("user:")],
    "tasks": list(TASK_REGISTRY),
}))
"""


@pytest.fixture(scope="module")
def registries() -> dict:
    done = subprocess.run(
        [sys.executable, "-"],
        input=_READ_REGISTRIES,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


class TestRegistrationOrder:
    """Each registry still starts with what it held when the restructure began."""

    @pytest.mark.parametrize(
        "key,pinned",
        [
            ("features", PINNED_FEATURES),
            ("sample_features", PINNED_SAMPLE_FEATURES),
            ("llm", PINNED_LLM),
            ("tts", PINNED_TTS),
            ("stt", PINNED_STT),
            ("tools", PINNED_BUILTIN_TOOLS),
            ("tasks", PINNED_TASKS),
        ],
    )
    def test_a_registry_keeps_its_order(self, registries, key, pinned):
        assert registries[key][: len(pinned)] == pinned

    def test_every_native_runtime_is_still_registered(self, registries):
        lost = {
            section: sorted(set(names) - set(registries["native"].get(section, [])))
            for section, names in PINNED_NATIVE_RUNTIMES.items()
        }

        assert {s: n for s, n in lost.items() if n} == {}

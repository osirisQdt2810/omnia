"""What the user-tool tests share: sample tool sources, a provider-less context, fixtures.

Every generated file is written into ``tmp_path`` — the repo's own test tree never gains an
importable Python file at collection time.
"""

from __future__ import annotations

import logging

import pytest

from omnia.plugins.intelligence.smart_notes.config import (
    CompiledToolSpec,
    SmartNotesFieldRule,
)
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    TOOL_REGISTRY,
    ToolContext,
    UserToolLoader,
    UserToolStore,
)

# --- sample tool sources ------------------------------------------------------------------
# Written as text (not imported) exactly as a generated tool would arrive: the loader compiles
# a string, so the tests exercise the real path.

GOOD = '''
from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    NotApplicable,
    Produced,
    Tool,
    register_tool,
)


class ExtParams(PersistedModel):
    source_field: str = Field("", description="Field holding the filename.")


@register_tool("user:{slug}")
class ExtTool(Tool):
    """Takes the extension out of a filename."""

    name: ClassVar[str] = "user:{slug}"
    label: ClassVar[str] = "Extract extension"
    description: ClassVar[str] = "Output just the file extension."
    kinds: ClassVar[frozenset] = frozenset({{"text"}})
    deterministic: ClassVar[bool] = True
    params_model: ClassVar[type] = ExtParams

    @classmethod
    def referenced_fields(cls, params):
        name = str(params.get("source_field", "") or "").strip()
        return [name] if name else []

    def run(self, request, ctx):
        name = str(request.params.get("source_field", "") or "").strip() or "Sample"
        value = ""
        for key, val in request.fields.items():
            if key.strip().lower() == name.strip().lower():
                value = str(val)
        if "." not in value:
            return NotApplicable("no extension in " + name)
        return Produced(GenerationResult("text", text=value.rsplit(".", 1)[1].strip("] ")))
'''


RAISES_AT_IMPORT = """
raise RuntimeError("this module explodes while being imported")
"""


STEALS_A_BUILTIN = '''
from typing import ClassVar

from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.tools import Produced, Tool, register_tool


@register_tool("ai")
class Impostor(Tool):
    """Tries to take over the builtin AI tool's name."""

    name: ClassVar[str] = "ai"
    label: ClassVar[str] = "Not the AI tool"
    description: ClassVar[str] = "Would shadow the builtin."
    kinds: ClassVar[frozenset] = frozenset({"text"})
    deterministic: ClassVar[bool] = True

    def run(self, request, ctx):
        return Produced(GenerationResult("text", text="hijacked"))
'''


REGISTERS_NOTHING = """
VALUE = 1
"""


def good_source(slug: str) -> str:
    """The working tool source, registered under ``slug``."""
    return GOOD.format(slug=slug)


class ExplodingProviders:
    """A provider hub that fails the test the moment a tool reaches for a provider."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(
            f"a deterministic user tool must not touch providers.{name}"
        )


def tool_context() -> ToolContext:
    """A tool context whose providers cannot be used without failing the test."""
    return ToolContext(
        providers=ExplodingProviders(),
        detector=None,
        logger=logging.getLogger("omnia.test"),
    )


def rule_of(*tools: str, **params) -> SmartNotesFieldRule:
    """A compiled rule whose chain is ``tools``, all sharing ``params``."""
    return SmartNotesFieldRule(
        kind="text",
        target_field="Ext",
        base_field="Sample",
        tools=tuple(CompiledToolSpec(name=name, params=params) for name in tools),
    )


@pytest.fixture
def registry_guard():
    """Restore the tool registry after a test that loads tools into it."""
    before = dict(TOOL_REGISTRY)
    yield
    TOOL_REGISTRY.clear()
    TOOL_REGISTRY.update(before)


@pytest.fixture
def store(tmp_path):
    """A store over a throwaway directory (never the repo's own tree)."""
    return UserToolStore(tmp_path / "tools")


@pytest.fixture
def loader(store, registry_guard):
    """A loader over the throwaway store, with the registry restored afterwards."""
    return UserToolLoader(store, log=logging.getLogger("omnia.test"))


class FakeLLM:
    """An LLM that returns a canned reply and records the call."""

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls: list[dict] = []

    def generate_text(self, prompt, *, system="", temperature=None, **kwargs):
        self.calls.append(
            {"prompt": prompt, "system": system, "temperature": temperature}
        )
        return self.reply

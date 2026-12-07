"""Tests for :class:`UserToolLoader` and a loaded tool at run time.

The load-bearing properties, all pinned here:

* **One bad file costs only itself.** A module that raises at import is skipped and logged, and
  every other file still loads — this runs at plugin start, so anything else would mean a
  broken tool file bricks smart_notes.
* **A user tool cannot shadow a builtin.** Whatever a file's ``@register_tool`` argument says,
  the loader only accepts the name ``user:<its own slug>`` and rolls the rest back.
* **At run time it is just a registered tool.** A loaded tool goes through the REAL
  :class:`GenerationPipeline` — same params validation, same outcome taxonomy, same fall-through
  — and never touches a provider, which is the entire point (no tokens).
* **Nothing is saved unseen.** :class:`ReviewGate` only lets through the exact source that was
  test-run, so editing the code after a test re-arms it.

Every generated file is written into ``tmp_path`` — the repo's own test tree never gains an
importable Python file at collection time.
"""

from __future__ import annotations

import logging
from typing import ClassVar

import pytest

from omnia.plugins.intelligence.smart_notes.config import (
    CompiledToolSpec,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    GenerationPipeline,
    Tool,
    ToolContext,
    UserToolSource,
    get_tool,
    register_tool,
    unregister_tool,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
    tool_referenced_fields,
)
from tests.plugins.intelligence.smart_notes.toolbox.user.fixtures import (
    RAISES_AT_IMPORT,
    REGISTERS_NOTHING,
    STEALS_A_BUILTIN,
    good_source,
    rule_of,
    tool_context,
)


class TestUserToolLoader:
    def test_a_good_tool_registers_under_its_user_name(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))

        loads = loader.load_all()

        assert [(load.slug, load.ok) for load in loads] == [("ext", True)]
        assert get_tool("user:ext") is not None
        assert loader.loaded == ("user:ext",)

    def test_a_module_that_raises_is_skipped_and_logged(self, store, loader, caplog):
        store.write(UserToolSource(slug="boom", code=RAISES_AT_IMPORT))

        with caplog.at_level(logging.ERROR, logger="omnia.test"):
            loads = loader.load_all()

        assert loads[0].ok is False
        assert "explodes" in loads[0].error
        assert get_tool("user:boom") is None
        assert "boom" in caplog.text

    def test_one_broken_file_does_not_stop_the_others(self, store, loader):
        store.write(UserToolSource(slug="aaa-boom", code=RAISES_AT_IMPORT))
        store.write(UserToolSource(slug="zzz-good", code=good_source("zzz-good")))

        loads = {load.slug: load.ok for load in loader.load_all()}

        assert loads == {"aaa-boom": False, "zzz-good": True}
        assert get_tool("user:zzz-good") is not None

    def test_a_user_file_cannot_shadow_a_builtin(self, store, loader):
        store.write(UserToolSource(slug="impostor", code=STEALS_A_BUILTIN))
        before = get_tool("ai")

        load = loader.load("impostor")

        assert load.ok is False
        assert "'ai' already registered" in load.error
        assert get_tool("ai") is before  # the builtin is untouched
        assert get_tool("user:impostor") is None

    def test_a_user_file_cannot_claim_a_bare_name_at_all(self, store, loader):
        # Not just the builtins: a FREE bare name would collide with a builtin a future
        # release adds, so the namespace rule is "exactly your own user: name, or nothing".
        store.write(
            UserToolSource(
                slug="impostor", code=STEALS_A_BUILTIN.replace('"ai"', '"helper"')
            )
        )

        load = loader.load("impostor")

        assert load.ok is False
        assert "must register exactly 'user:impostor'" in load.error
        assert get_tool("helper") is None

    def test_a_registration_that_is_not_a_tool_is_refused(self, store, loader):
        store.write(
            UserToolSource(
                slug="notatool",
                code=(
                    "from omnia.plugins.intelligence.smart_notes.engine.tools import register_tool\n"
                    'register_tool("user:notatool")(object())\n'
                ),
            )
        )

        load = loader.load("notatool")

        assert load.ok is False
        assert "not a Tool subclass" in load.error
        assert get_tool("user:notatool") is None

    def test_a_file_that_registers_nothing_is_an_error(self, store, loader):
        store.write(UserToolSource(slug="empty", code=REGISTERS_NOTHING))

        load = loader.load("empty")

        assert load.ok is False
        assert "registered nothing" in load.error

    def test_a_disallowed_import_is_refused_at_load_not_only_at_save(
        self, store, loader
    ):
        # Still enforced at LOAD, not just at save: a file edited by hand after review must not
        # gain a capability silently. `socket` stands in for the modules still outside the list
        # now that the filesystem ones are in.
        store.write(UserToolSource(slug="sneaky", code="import socket\n"))

        load = loader.load("sneaky")

        assert load.ok is False
        assert "may not import 'socket'" in load.error

    def test_reloading_an_edited_file_rebinds_the_name(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()
        first = get_tool("user:ext")
        store.write(
            UserToolSource(
                slug="ext", code=good_source("ext").replace("Extract", "Take")
            )
        )

        loader.load_all()

        assert get_tool("user:ext") is not first
        assert get_tool("user:ext").label == "Take extension"

    def test_a_deleted_file_is_unregistered_on_the_next_load(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()
        store.delete("ext")

        loader.load_all()

        assert get_tool("user:ext") is None
        assert loader.loaded == ()

    def test_unload_all_removes_exactly_what_it_registered(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        loader.unload_all()

        assert get_tool("user:ext") is None
        assert get_tool("cloze") is not None  # builtins are untouched

    def test_compiling_does_not_register_globally(self, store, loader):
        source = UserToolSource(slug="ext", code=good_source("ext"))

        cls = loader.compile_tool(source)

        assert cls.name == "user:ext"
        assert get_tool("user:ext") is None


class TestUserToolRuntime:
    """A loaded user tool is a registered tool — nothing about the pipeline knows otherwise."""

    def test_it_runs_through_the_real_pipeline_without_touching_a_provider(
        self, store, loader
    ):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        result = GenerationPipeline(tool_context()).run(
            rule_of("user:ext", source_field="Audio"),
            {"Audio": "[sound:omnia-1-Audio.mp3]"},
        )

        assert result.produced.text == "mp3"
        assert [(a.tool, a.status) for a in result.attempts] == [
            ("user:ext", "produced")
        ]

    def test_the_produced_result_is_stamped_with_the_tool(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        result = GenerationPipeline(tool_context()).run(
            rule_of("user:ext", source_field="Audio"), {"Audio": "clip.wav"}
        )

        assert result.produced.tool == "user:ext"

    def test_declining_falls_through_to_the_next_tool(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        class _Fallback(Tool):
            name: ClassVar[str] = "t_fallback"
            label: ClassVar[str] = "Fallback"
            description: ClassVar[str] = "Always produces."
            kinds: ClassVar[frozenset[str]] = frozenset({"text"})
            deterministic: ClassVar[bool] = True

            def run(self, request, ctx):
                from omnia.plugins.intelligence.smart_notes.engine.generators import (
                    GenerationResult,
                )
                from omnia.plugins.intelligence.smart_notes.engine.tools import Produced

                return Produced(GenerationResult("text", text="fallback"))

        register_tool("t_fallback")(_Fallback)
        try:
            result = GenerationPipeline(tool_context()).run(
                rule_of("user:ext", "t_fallback", source_field="Audio"),
                {"Audio": "no-extension-here"},
            )
        finally:
            unregister_tool("t_fallback")

        assert result.produced.text == "fallback"
        assert [a.status for a in result.attempts] == ["not_applicable", "produced"]

    def test_a_missing_user_tool_degrades_to_unknown_tool(self):
        result = GenerationPipeline(tool_context()).run(
            rule_of("user:never-installed"), {}
        )

        assert result.produced is None
        assert result.attempts[0].status == "unknown_tool"

    def test_its_params_feed_the_dependency_graph_like_a_builtin(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        referenced = tool_referenced_fields(
            [CompiledToolSpec(name="user:ext", params={"source_field": "Audio"})]
        )

        assert referenced == ["Audio"]

    def test_its_params_model_validates_like_a_builtin(self, store, loader):
        store.write(UserToolSource(slug="ext", code=good_source("ext")))
        loader.load_all()

        assert get_tool("user:ext").parse_params({}) == {"source_field": ""}


class TestAMalformedToolClassCostsOnlyItsField:
    """Reading a class attribute stopped being safe when the registry gained non-repo classes.

    ``getattr(cls, "kinds", frozenset())`` only swallows AttributeError. The likelier slip in
    generated code is ``kinds`` written as a ``@property``: the attribute EXISTS, so getattr
    returns the property object and ``kind in cls.kinds`` raises TypeError — out of
    ``tools_catalog``, which reads them outside the pipeline's per-attempt guard, taking the whole note
    and every sibling field that had already generated with it.
    """

    @pytest.mark.parametrize("shape", ["property", "string", "raises"])
    def test_tool_kinds_reads_a_broken_class_as_empty(self, shape):
        from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
            tool_kinds,
        )

        class _Property:
            @property
            def kinds(self):
                return frozenset({"text"})

        class _String:
            kinds = "text"  # `"tts" in "text"` is a substring test, not membership

        class _Raises:
            @property
            def kinds(self):
                raise RuntimeError("nope")

        cls = {"property": _Property, "string": _String, "raises": _Raises}[shape]

        assert tool_kinds(cls) == frozenset()

    def test_a_good_class_is_unaffected(self):
        from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
            tool_kinds,
        )

        class _Good:
            kinds = frozenset({"text", "tts"})

        assert tool_kinds(_Good) == frozenset({"text", "tts"})


class TestTeardownIsKeyedOnTheNamespace:
    """More than one loader exists per process; the registry is the shared truth.

    The plugin builds a loader at enable and the settings dialog builds another when it opens.
    Iterating a per-instance set meant a tool authored in the dialog survived disabling the
    feature, because the plugin's loader had never heard of it — a plugin must leave no trace.
    """

    def test_unload_all_drops_a_tool_another_loader_registered(self, tmp_path):
        from omnia.plugins.intelligence.smart_notes.engine.tools.base import Empty
        from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
            TOOL_REGISTRY,
            get_tool,
            register_tool,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
            UserToolLoader,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
            UserToolStore,
        )

        before = dict(TOOL_REGISTRY)
        try:

            class _Authored(Tool):
                name = "user:authored-elsewhere"
                label = "Authored elsewhere"
                description = ""
                kinds = frozenset({"text"})

                def run(self, request, ctx):
                    return Empty("")

            register_tool("user:authored-elsewhere")(_Authored)
            # A DIFFERENT loader instance — the plugin's, which never loaded that file.
            plugin_loader = UserToolLoader(UserToolStore(tmp_path / "tools"))

            plugin_loader.unload_all()

            assert get_tool("user:authored-elsewhere") is None
        finally:
            TOOL_REGISTRY.clear()
            TOOL_REGISTRY.update(before)

    def test_a_builtin_is_never_dropped(self, tmp_path):
        from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
            get_tool,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
            UserToolLoader,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
            UserToolStore,
        )

        UserToolLoader(UserToolStore(tmp_path / "tools")).unload_all()

        assert get_tool("ai") is not None
        assert get_tool("cloze") is not None


class TestToolUsage:
    """Deleting a tool must be able to name the fields it leaves behind."""

    def _settings(self) -> SmartNotesSettings:
        return SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Audio Ext",
                            tools=[FieldToolConfig(tool="user:ext")],
                        ),
                        SmartNotesFieldConfig(
                            field="Meaning", tools=[FieldToolConfig(tool="ai")]
                        ),
                    ],
                ),
                SmartNotesNoteTypeConfig(
                    note_type="Phrases",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Ext",
                            tools=[
                                FieldToolConfig(tool="user:ext"),
                                FieldToolConfig(tool="ai"),
                            ],
                        )
                    ],
                ),
            ]
        )

    def test_every_referencing_field_is_reported(self):
        usages = self._settings().fields_using_tool("user:ext")

        assert [str(usage) for usage in usages] == [
            "Vocab · Audio Ext",
            "Phrases · Ext",
        ]

    def test_an_unused_tool_reports_nothing(self):
        assert self._settings().fields_using_tool("user:other") == []


class TestMediaAccess:
    """A tool can find the collection's media folder — the missing half of a conversion tool.

    Output already worked (``GenerationResult(data=..., ext=...)`` is how ``cloze_audio``
    writes a clip). What no tool could do was find the INPUT: a note stores only the bare
    filename, and deriving the folder per-tool means guessing a per-platform profile path.
    """

    def test_the_default_is_empty_rather_than_an_exception(self):
        # Tools call `ctx.media_dir()`; "" is a value they can test and decline on. Raising
        # would take the field down in any headless build or test.
        assert ToolContext(providers=None, detector=None, logger=None).media_dir() == ""

    def test_the_folder_is_injected_as_a_callable(self):
        # A callable, not a string: the context is built on the Qt main thread while a tool
        # runs on a worker, so resolving the collection at build time would touch Anki early
        # and break every headless test of the service.
        ctx = ToolContext(
            providers=None, detector=None, logger=None, media_dir=lambda: "/m"
        )

        assert ctx.media_dir() == "/m"

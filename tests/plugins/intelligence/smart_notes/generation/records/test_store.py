"""Tests for the collection-backed smart_notes settings store.

The store persists the per-note-type rules in the collection config (``get_config`` /
``set_config``) so they sync across devices. A fake collection with a plain dict exercises the
round-trip + the empty-collection default without needing a real Anki collection.

Because the blob syncs, devices running DIFFERENT Omnia versions read each other's writes —
hence the forward-compat suite: a blob carrying keys (or values) only a newer version knows
about must load here AND survive being written straight back.
"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesFieldRule,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.records import SmartNotesStore


class _FakeCol:
    """A stand-in collection exposing ``get_config``/``set_config`` over a plain dict."""

    def __init__(self) -> None:
        self.conf: dict[str, object] = {}

    def get_config(self, key, default=None):
        return self.conf.get(key, default)

    def set_config(self, key, value):
        self.conf[key] = value


def _settings() -> SmartNotesSettings:
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type="Basic",
                base_field="Word",
                fields=[
                    SmartNotesFieldConfig(
                        field="Def", enabled=True, type="text", prompt="define {{Word}}"
                    )
                ],
                decks=[1, 2],
            )
        ]
    )


def _blob_from_a_newer_client() -> dict:
    """Return a raw blob as a FUTURE Omnia would write it: unknown keys at every level.

    The unknown keys are the ones the tools work is slated to add (``tools`` per field,
    ``custom_tools`` globally) plus invented ones, so the fixture documents the real scenario
    this compat flip exists for. Every value here IS understood by this version — the unknown
    VALUES (a new generation type, a new dep kind) get their own tests below.
    """
    return {
        "note_types": [
            {
                "note_type": "Basic",
                "base_field": "Word",
                "fields": [
                    {
                        "field": "Def",
                        "enabled": True,
                        "type": "text",
                        "prompt": "define {{Word}}",
                        # field-level unknown keys
                        "tools": [{"tool": "cloze", "params": {}}],
                        "depends_on": [
                            # dep-level unknown key
                            {"field": "Word", "kind": "soft", "confidence": 0.75}
                        ],
                    }
                ],
                "decks": [1, 2],
                # note-type-level unknown key
                "note_type_icon": "star",
            }
        ],
        "allow_empty_fields": True,
        # top-level unknown keys
        "custom_tools": [{"name": "user:extract-ext", "steps": []}],
        "future_flag": True,
    }


class TestSmartNotesStore:
    def test_save_then_load_round_trips_note_types(self):
        fake = _FakeCol()
        store = SmartNotesStore(col_provider=lambda: fake)
        store.save(_settings())
        loaded = store.load()
        assert [nt.note_type for nt in loaded.note_types] == ["Basic"]
        nt = loaded.note_type_config("Basic")
        assert nt is not None
        assert nt.base_field == "Word"
        assert nt.decks == [1, 2]
        assert [f.field for f in nt.generatable_fields()] == ["Def"]

    def test_load_on_empty_collection_returns_default(self):
        store = SmartNotesStore(col_provider=lambda: _FakeCol())
        loaded = store.load()
        assert loaded.note_types == []

    def test_load_without_collection_returns_default(self):
        # A col_provider that fails (e.g. mw.col not ready) degrades to a default, not a crash.
        def boom():
            raise RuntimeError("col not ready")

        store = SmartNotesStore(col_provider=boom)
        assert store.load().note_types == []
        store.save(_settings())  # save is a silent no-op without a collection


class TestSyncedBlobForwardCompat:
    """An OLDER Omnia must survive — and never damage — a blob written by a NEWER one.

    The models are :class:`~omnia.core.components.config.base.PersistedModel`s (``extra = "allow"``), so
    unknown keys are kept AND written back verbatim. ``extra = "ignore"`` would also load, but
    ``store.save`` serializes ``settings.dict()`` — so the old client would silently erase the
    newer device's settings on its next write.
    """

    def test_load_keeps_known_values_when_blob_has_unknown_keys(self):
        fake = _FakeCol()
        fake.set_config(SmartNotesStore.KEY, _blob_from_a_newer_client())

        loaded = SmartNotesStore(col_provider=lambda: fake).load()

        assert loaded.allow_empty_fields is True
        nt = loaded.note_type_config("Basic")
        assert nt is not None
        assert nt.base_field == "Word"
        assert nt.decks == [1, 2]
        field = nt.fields[0]
        assert (field.field, field.type, field.prompt) == (
            "Def",
            "text",
            "define {{Word}}",
        )
        assert [(d.field, d.kind) for d in field.depends_on] == [("Word", "soft")]

    def test_save_after_load_preserves_every_unknown_key(self):
        # THE data-loss regression: an old client that loads and saves must hand the newer
        # device's keys back untouched, at every level of the tree.
        fake = _FakeCol()
        blob = _blob_from_a_newer_client()
        fake.set_config(SmartNotesStore.KEY, blob)
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(store.load())

        saved = fake.get_config(SmartNotesStore.KEY)
        assert saved["custom_tools"] == blob["custom_tools"]  # top level
        assert saved["future_flag"] is True
        note_type = saved["note_types"][0]
        assert note_type["note_type_icon"] == "star"  # note-type level
        field = note_type["fields"][0]
        assert (
            field["tools"] == blob["note_types"][0]["fields"][0]["tools"]
        )  # field level
        assert field["depends_on"][0]["confidence"] == 0.75  # dependency level
        # …and the known settings still work after the round trip.
        reloaded = store.load()
        nt = reloaded.note_type_config("Basic")
        assert nt is not None
        assert [f.field for f in nt.generatable_fields()] == ["Def"]

    def test_unsupported_field_type_loads_verbatim_and_never_generates(self):
        # A generation type only a NEWER Omnia implements: the blob must load, the row must be
        # kept EXACTLY as written (rewriting it here would make save() hand the damage back —
        # store.save serializes the whole tree, including note types this user never opened),
        # and this version must not generate the wrong kind of content into it.
        fake = _FakeCol()
        fake.set_config(
            SmartNotesStore.KEY,
            {
                "note_types": [
                    {
                        "note_type": "Basic",
                        "base_field": "Word",
                        "fields": [
                            {"field": "Clip", "enabled": True, "type": "video"},
                            {"field": "Def", "enabled": True, "type": "text"},
                        ],
                    }
                ]
            },
        )
        store = SmartNotesStore(col_provider=lambda: fake)

        settings = store.load()

        nt = settings.note_type_config("Basic")
        assert nt is not None
        assert [f.field for f in nt.generatable_fields()] == ["Def"]
        clip = nt.fields[0]
        assert (clip.type, clip.enabled) == ("video", True)
        # …and saving from this older device leaves the row's semantics intact.
        store.save(settings)
        saved_clip = fake.get_config(SmartNotesStore.KEY)["note_types"][0]["fields"][0]
        assert (saved_clip["type"], saved_clip["enabled"]) == ("video", True)

    def test_unsupported_field_type_compiles_to_an_inert_rule(self):
        # The graph / consistency views compile EVERY row, generatable or not, into a strict
        # SmartNotesFieldRule — so the unknown type must degrade there instead of raising.
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        row = SmartNotesFieldConfig(field="Clip", enabled=True, type="video")

        rule = compile_field_rule(row, "Word")

        assert rule.kind == "text"
        assert row.supports_generation() is False

    def test_unknown_dep_kind_survives_and_never_blocks(self):
        # A dependency kind from a future release: kept verbatim (so the newer device gets it
        # back) and treated as the weaker "soft" semantics — it orders, it cannot block.
        from omnia.plugins.intelligence.smart_notes.engine.dependencies.graph import (
            FieldGraph,
        )

        config = SmartNotesNoteTypeConfig(
            note_type="Basic",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Def",
                    enabled=True,
                    type="text",
                    prompt="define {{Word}}",
                    depends_on=[FieldDep(field="Word", kind="conditional")],
                )
            ],
        )

        assert config.dict()["fields"][0]["depends_on"][0]["kind"] == "conditional"
        edge = FieldGraph.from_config(config).edges[0]
        assert edge.kind == "conditional"
        assert config.fields[0].depends_on[0].kind != "hard"  # never blocks generation

    def test_a_legacy_config_still_writes_no_tools_key_at_all(self):
        # The one key THIS release adds must not reach the blob until a field really has a
        # chain: a device on a pre-ADR-010 release validates the synced blob with
        # extra="forbid" and has no try/except around load(), so an unknown key there is not a
        # lost setting — it is a crash on every note-add hook. A legacy config must therefore
        # serialize exactly as a pre-tools build serialized it.
        fake = _FakeCol()
        fake.set_config(
            SmartNotesStore.KEY,
            {
                "note_types": [
                    {
                        "note_type": "Basic",
                        "base_field": "Word",
                        "fields": [{"field": "Def", "enabled": True, "type": "text"}],
                    }
                ]
            },
        )
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(store.load())

        saved = fake.get_config(SmartNotesStore.KEY)
        assert "tools" not in json.dumps(saved)  # nowhere in the tree, at any depth
        # …and the write is stable: loading and saving again changes nothing.
        store.save(store.load())
        assert fake.get_config(SmartNotesStore.KEY) == saved

    def test_a_default_config_still_writes_no_concurrency_key_at_all(self):
        # Same rule as the tools key above, for the key LAYER 1 adds: while it holds the
        # shipped default it carries no information, so a user who never opens Advanced keeps
        # writing a blob byte-identical to one from a build that has no such setting.
        fake = _FakeCol()
        fake.set_config(
            SmartNotesStore.KEY,
            {
                "note_types": [
                    {
                        "note_type": "Basic",
                        "base_field": "Word",
                        "fields": [{"field": "Def", "enabled": True, "type": "text"}],
                    }
                ]
            },
        )
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(store.load())

        saved = fake.get_config(SmartNotesStore.KEY)
        assert "max_concurrent_generations" not in json.dumps(saved)
        assert "batch_notes_per_call" not in json.dumps(saved)
        store.save(store.load())
        assert fake.get_config(SmartNotesStore.KEY) == saved

    def test_a_changed_concurrency_setting_is_persisted_and_round_trips(self):
        # The flip side: once the user changes it, the key MUST be written and read back.
        fake = _FakeCol()
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(SmartNotesSettings(max_concurrent_generations=8))

        assert fake.get_config(SmartNotesStore.KEY)["max_concurrent_generations"] == 8
        assert store.load().max_concurrent_generations == 8

    @pytest.mark.parametrize(
        "key", ["max_concurrent_generations", "batch_notes_per_call"]
    )
    def test_a_value_the_user_set_survives_being_the_shipped_default(self, key):
        """The prune is on PROVENANCE, not on equality with this build's default.

        This is the bug the 1 -> 8 defaults move created and this test exists to stop it coming
        back. While the prune asked "does it equal the default?", the day the default became 8
        every user who had deliberately chosen 8 wrote a blob byte-identical to a user who had
        never opened Advanced — so a device on a build with a different default silently ran
        something else, and 8 could not be pinned at all (only 7 or 9 survived a save). Both of
        these knobs move as the measurements do, so equality is never a safe test for either.
        """
        default = SmartNotesSettings.__fields__[key].default
        fake = _FakeCol()
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(SmartNotesSettings(**{key: default}))

        assert fake.get_config(SmartNotesStore.KEY)[key] == default
        # …and it is still there after a load/save cycle: parse_obj marks a key that was in the
        # blob as set, so re-saving does not quietly drop it on the second write.
        store.save(store.load())
        assert fake.get_config(SmartNotesStore.KEY)[key] == default

    def test_a_stored_value_is_not_dropped_when_the_default_moves_to_it(
        self, monkeypatch
    ):
        """Moving a default must never discard what the collection already stored.

        Simulated by moving the default TO the stored value, which is exactly the shape of the
        1 -> 8 change: the user picked 8 back when the default was 1, then upgraded.
        """
        fake = _FakeCol()
        fake.set_config(SmartNotesStore.KEY, {"max_concurrent_generations": 8})
        store = SmartNotesStore(col_provider=lambda: fake)
        monkeypatch.setattr(
            SmartNotesSettings.__fields__["max_concurrent_generations"], "default", 8
        )

        store.save(store.load())

        assert fake.get_config(SmartNotesStore.KEY)["max_concurrent_generations"] == 8

    def test_a_changed_batch_size_is_persisted_and_round_trips(self):
        fake = _FakeCol()
        store = SmartNotesStore(col_provider=lambda: fake)

        store.save(SmartNotesSettings(batch_notes_per_call=4))

        assert fake.get_config(SmartNotesStore.KEY)["batch_notes_per_call"] == 4
        assert store.load().batch_notes_per_call == 4

    def test_a_batch_size_from_a_newer_release_loads_instead_of_crashing(
        self, monkeypatch
    ):
        # Same ADR-010 rule as the concurrency key: a number from a build that raised the
        # ceiling must degrade at the point of use, never turn into a ValidationError that
        # PluginManager swallows into "the feature silently never enables".
        fake = _FakeCol()
        fake.set_config(SmartNotesStore.KEY, {"batch_notes_per_call": 500})
        store = SmartNotesStore(col_provider=lambda: fake)

        loaded = store.load()

        assert loaded.batch_notes_per_call == 500  # stored untouched
        # Clamped where it is USED, and by TWO ceilings: this build's MAX_NOTES_PER_CALL and the
        # env knob, whichever is lower. Raised above the build ceiling here so the test measures
        # the build's clamp rather than the environment's.
        monkeypatch.setenv("OMNIA_SMART_NOTES_BATCHING", "100")
        assert loaded.notes_per_call() == 20

    def test_a_concurrency_value_from_a_newer_release_loads_instead_of_crashing(self):
        # A future build may raise the ceiling. Loading must not raise — PluginManager swallows
        # a ValidationError into "the feature never enables" — so out-of-range values are
        # clamped where they are USED, not rejected here.
        fake = _FakeCol()
        fake.set_config(SmartNotesStore.KEY, {"max_concurrent_generations": 64})
        store = SmartNotesStore(col_provider=lambda: fake)

        settings = store.load()

        # The property ADR-016 actually states: the stored number ROUND-TRIPS UNTOUCHED. A bare
        # "did not raise" assertion would still pass if someone added the clamp-on-load that
        # ADR-010 forbids — and that clamp would rewrite the other device's value on the next
        # save. The bound is applied by .workers(), at the point of use, which is asserted next.
        assert settings.max_concurrent_generations == 64
        assert (
            settings.workers() == 16
        )  # clamped where it is USED, not where it is stored

    def test_a_configured_tool_chain_is_persisted(self):
        # The flip side: once the user configures a chain, the key MUST be written (and load
        # back) — the omission above is about an empty chain carrying no information.
        fake = _FakeCol()
        store = SmartNotesStore(col_provider=lambda: fake)
        settings = SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Basic",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Def",
                            enabled=True,
                            type="text",
                            tools=[
                                FieldToolConfig(
                                    tool="cloze", params={"sentence_field": "Sentence"}
                                )
                            ],
                        )
                    ],
                )
            ]
        )

        store.save(settings)

        saved_field = fake.get_config(SmartNotesStore.KEY)["note_types"][0]["fields"][0]
        assert saved_field["tools"] == [
            {"tool": "cloze", "params": {"sentence_field": "Sentence"}}
        ]
        reloaded = store.load().note_type_config("Basic")
        assert reloaded is not None
        assert [t.tool for t in reloaded.fields[0].tools] == ["cloze"]

    def test_unpersisted_rule_model_still_rejects_unknown_keys(self):
        # SmartNotesFieldRule is compiled in memory from GUI/engine input and never stored, so
        # strictness stays: an unknown key there is a typo, not a future version's data.
        with pytest.raises(ValidationError):
            SmartNotesFieldRule(target_field="Def", not_a_real_key=1)


class TestAFieldsOwnSpeedNeverEntersTheBlobUnasked:
    """A new key in the synced collection blob is not a new setting — it is a crash risk.

    The blob syncs to devices on OTHER releases, and one on a build from before
    :class:`~omnia.core.components.config.base.PersistedModel` (ADR-010) validates with ``extra="forbid"``
    and has no ``try`` around the store's load. A single unknown key there is not a lost
    setting: it raises on every note-add hook. ``speed`` follows ``tools``: zero means "use the
    central rate", which is exactly what a row with no key has always meant, so a field nobody
    has set a pace on writes nothing.
    """

    def _row(self, **kw):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        return SmartNotesFieldConfig(field="Def", **kw)

    def test_an_untouched_field_writes_no_speed_key(self):
        assert "speed" not in self._row().dict()

    def test_a_field_that_inherits_explicitly_writes_nothing_either(self):
        # Zero IS inherit, so setting it back to inherit must UNDO the key, not pin a zero.
        assert "speed" not in self._row(speed=0.0).dict()

    def test_a_field_with_a_chosen_pace_does_write_it(self):
        assert self._row(speed=0.8).dict()["speed"] == 0.8

    def test_a_legacy_row_round_trips_byte_identically(self):
        """The whole point: a collection full of pre-speed rows must serialize as it did.

        ``store.save`` persists the WHOLE settings tree, so one field on one note type is
        enough to rewrite the blob for every device that syncs it.
        """
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        before = self._row(type="tts", voice="v", language="vi").dict()
        after = SmartNotesFieldConfig(**before).dict()

        assert before == after
        assert "speed" not in after

    def test_a_pace_survives_the_round_trip(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        stored = self._row(type="tts", speed=1.25).dict()

        assert SmartNotesFieldConfig(**stored).speed == 1.25


class TestAListCleanupNeverEntersTheBlobUnasked:
    """``list_cleanup`` follows ``speed``: a row without one writes no key."""

    def test_a_row_without_one_writes_no_key(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        assert "list_cleanup" not in SmartNotesFieldConfig(field="Antonyms").dict()

    def test_one_survives_the_round_trip_and_reaches_the_rule(self):
        from omnia.plugins.intelligence.smart_notes.config import (
            ListCleanup,
            SmartNotesFieldConfig,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        stored = SmartNotesFieldConfig(
            field="Antonyms", list_cleanup=ListCleanup(exclude_field="Synonyms")
        ).dict()
        row = SmartNotesFieldConfig(**stored)

        assert stored["list_cleanup"] == {"head_field": "", "exclude_field": "Synonyms"}
        assert compile_field_rule(row, "Word").list_cleanup == row.list_cleanup


class TestARandomVoiceIsAnOrdinaryVoiceValue:
    """A "Random voice (<Language>)" choice lives in the existing ``voice`` key (ADR-010).

    No new key means an older device loads the blob unchanged and writes it back unchanged;
    the value is only interpreted at generation time, never rewritten on load.
    """

    def test_it_loads_and_round_trips_byte_identically(self):
        fake = _FakeCol()
        blob = {
            "note_types": [
                {
                    "note_type": "Basic",
                    "base_field": "Word",
                    "fields": [
                        {
                            "field": "Audio",
                            "enabled": True,
                            "type": "tts",
                            "provider": "edge_tts",
                            "voice": "random:vi",
                        }
                    ],
                }
            ]
        }
        fake.set_config(SmartNotesStore.KEY, blob)
        store = SmartNotesStore(col_provider=lambda: fake)

        loaded = store.load()
        row = loaded.note_type_config("Basic").fields[0]
        before = row.dict()

        assert row.voice == "random:vi"
        assert json.dumps(SmartNotesFieldConfig(**before).dict(), sort_keys=True) == (
            json.dumps(before, sort_keys=True)
        )
        assert set(before) <= set(SmartNotesFieldConfig.__fields__)


class TestAnAudioTagNeverEntersTheBlobUnasked:
    """``audio_tag`` follows ``list_cleanup``: pruned while "" (ADR-010), else kept."""

    def test_a_row_without_one_writes_no_key(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        assert "audio_tag" not in SmartNotesFieldConfig(field="Word (audio)").dict()

    def test_one_survives_the_round_trip_and_reaches_the_rule(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        stored = SmartNotesFieldConfig(
            field="Word (audio)", type="tts", audio_tag="html5"
        ).dict()
        row = SmartNotesFieldConfig(**stored)

        assert stored["audio_tag"] == "html5"
        assert compile_field_rule(row, "Word").audio_tag == "html5"


class TestOneClipPerItemNeverEntersTheBlobUnasked:
    """``audio_split`` follows ``audio_tag``: pruned while "" (ADR-010), else kept."""

    def test_a_row_without_one_writes_no_key(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        assert "audio_split" not in SmartNotesFieldConfig(field="Parts audio").dict()

    def test_one_survives_the_round_trip_and_reaches_the_rule(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        stored = SmartNotesFieldConfig(
            field="Parts audio", type="tts", audio_split="items"
        ).dict()

        assert stored["audio_split"] == "items"
        row = SmartNotesFieldConfig(**stored)
        assert compile_field_rule(row, "Prompt").audio_split == "items"


class TestARowsConditionNeverEntersTheBlobUnasked:
    """``applies_when`` follows ``audio_split``: pruned while "" (ADR-010), else kept."""

    def test_a_row_without_one_writes_no_key(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig

        assert "applies_when" not in SmartNotesFieldConfig(field="Exam audio").dict()

    def test_one_survives_the_round_trip_and_reaches_the_rule(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        stored = SmartNotesFieldConfig(
            field="Exam audio", applies_when="ExamCard"
        ).dict()

        assert stored["applies_when"] == "ExamCard"
        row = SmartNotesFieldConfig(**stored)
        assert compile_field_rule(row, "Script").applies_when == "ExamCard"

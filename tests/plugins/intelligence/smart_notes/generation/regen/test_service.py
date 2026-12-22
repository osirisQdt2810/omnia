"""Tests for the regeneration capability Smart Notes publishes to other plugins.

Two things are pinned here that ordinary unit tests would let slide:

* **the status vocabulary.** Those seven strings cross an HTTP boundary into a clipper that
  ships separately, so each one gets a test that fails if its branch is removed — a rename is a
  protocol break, and a silently-missing branch is a button that never explains itself.
* **the threading contract.** ``_FakeCompat`` REFUSES every collection call that does not arrive
  inside ``run_on_main``, so any read or write this service forgets to marshal fails the whole
  file rather than only crashing inside a real Anki. The provider, conversely, records the hop
  depth it was called at and must be zero: an LLM round trip on the Qt main thread would freeze
  Anki for as long as the model takes.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers import ProviderError
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.system.concurrency.dispatch import SEQUENTIAL_DISPATCH
from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.generation import regen
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    NOT_OURS,
    OURS_ONLY,
    to_store,
    unstamp,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import (
    REGENERATION_SERVICE,
    RegenerationService,
)
from tests.conftest import FakeLLMProvider, FakeTTSProvider


class _FakeNote:
    def __init__(self, nid, note_type, fields):
        self.id = nid
        self._note_type = note_type
        self._fields = dict(fields)

    def keys(self):
        return list(self._fields.keys())

    def __contains__(self, key):
        return key in self._fields

    def __getitem__(self, key):
        return self._fields[key]

    def __setitem__(self, key, value):
        self._fields[key] = value

    def note_type(self):
        return {"name": self._note_type}


class _FakeCompat:
    """An ``anki_compat`` stand-in that enforces "collection calls run on the main thread".

    ``run_on_main`` runs its closure inline (there is no Qt loop) but raises the hop depth while
    it does, and every collection call asserts that depth is non-zero. A service that read a
    note straight from its worker thread would therefore fail loudly here instead of corrupting
    a real collection.
    """

    def __init__(self, notes, deck_ids=(1,)):
        self._notes = notes
        self._deck_ids = list(deck_ids)
        self.depth = 0
        self.hops = 0
        self.updated = []
        self.media = []

    def _require_main(self, what):
        if self.depth == 0:
            raise AssertionError(f"{what} touched the collection off the main thread")

    def run_on_main(self, callback):
        self.hops += 1
        self.depth += 1
        try:
            callback()
        finally:
            self.depth -= 1

    def get_note(self, nid, col=None):
        self._require_main("get_note")
        if nid not in self._notes:
            raise KeyError(f"no note {nid}")
        return self._notes[nid]

    def update_notes(self, notes, col=None):
        """One write for many notes — what a batch slice actually uses.

        Recorded through the singular form so `updated` stays the list of notes persisted,
        which is what these tests assert on; how many transactions it took is not.
        """
        for note in notes:
            self.update_note(note)

    def update_note(self, note, col=None):
        self._require_main("update_note")
        self.updated.append(note.id)

    def note_deck_ids(self, note, col=None):
        self._require_main("note_deck_ids")
        return list(self._deck_ids)

    def add_media_file(self, filename, data, col=None):
        self._require_main("add_media_file")
        self.media.append(filename)
        return filename


class _StubHub:
    def __init__(self, llm=None, tts=None):
        self._llm = llm
        self._tts = tts

    def llm(self, *, model="", provider="", image_model=""):
        if self._llm is None:
            raise AssertionError("no LLM in this test")
        return self._llm

    def tts(self, *, provider="", voice="", model=""):
        if self._tts is None:
            raise AssertionError("no TTS in this test")
        return self._tts

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0


class _RecordingLLM(FakeLLMProvider):
    """Records the main-thread hop depth each call was made at (must always be 0)."""

    def __init__(self, compat, text="generated"):
        super().__init__(text=text)
        self._compat = compat
        self.depths = []

    def generate_text(self, prompt, **kwargs):
        self.depths.append(self._compat.depth)
        return super().generate_text(prompt, **kwargs)


class _BrokenLLM(FakeLLMProvider):
    """Fails only for the prompts naming ``breaks_on``; generates normally for the rest."""

    def __init__(self, breaks_on, message="provider exploded"):
        super().__init__(text="generated")
        self._breaks_on = breaks_on
        self._message = message

    def generate_text(self, prompt, **kwargs):
        if self._breaks_on in prompt:
            raise ProviderError(self._message)
        return super().generate_text(prompt, **kwargs)


def _patch(monkeypatch, fake):
    for name in (
        "run_on_main",
        "get_note",
        "update_note",
        "update_notes",
        "note_deck_ids",
        "add_media_file",
    ):
        monkeypatch.setattr(regen.note_access.anki_compat, name, getattr(fake, name))


def _row(field, **overrides):
    values = {"field": field, "enabled": True, "type": "text"}
    values.update(overrides)
    return SmartNotesFieldConfig(**values)


def _config(fields=None, **overrides):
    values = {
        "note_type": "Vocab",
        "base_field": "Word",
        "fields": (
            fields
            if fields is not None
            else [
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Word}}"),
            ]
        ),
    }
    values.update(overrides)
    return SmartNotesNoteTypeConfig(**values)


def _soft_dep_config():
    """A field whose only source is SOFT — the one shape that can reach the silent skip gate."""
    return _config(
        fields=[
            _row(
                "Definition",
                prompt="define {{Word}}",
                depends_on=[FieldDep(field="Word", kind="soft")],
            )
        ]
    )


def _soft_dep_note():
    return _FakeNote(1, "Vocab", {"Word": "", "Definition": ""})


def _settings(config=None, **overrides):
    return SmartNotesSettings(
        note_types=[config if config is not None else _config()], **overrides
    )


def _service(compat, llm=None, tts=None):
    return GenerationService(
        _StubHub(llm if llm is not None else _RecordingLLM(compat), tts),
        detect_tts_language=False,
    )


def _build(monkeypatch, note, settings, *, llm=None, tts=None, deck_ids=(1,)):
    """Wire a RegenerationService over a single fake note; returns ``(service, compat)``."""
    compat = _FakeCompat({note.id: note}, deck_ids=deck_ids)
    _patch(monkeypatch, compat)
    return RegenerationService(lambda: settings, _service(compat, llm, tts)), compat


def _statuses(outcomes):
    return {outcome.field: outcome.status for outcome in outcomes}


def _plugin_context():
    """The minimum PluginContext SmartNotesPlugin's enable/disable path actually reads."""
    import logging
    import tempfile
    from pathlib import Path

    from omnia.core.intelligence.providers import ProviderHub
    from omnia.core.plugin import AddonPaths, PluginContext
    from omnia.core.reviewer.bottom_bar import BottomBar
    from omnia.core.reviewer.ease_pipeline import EasePipeline
    from omnia.core.reviewer.voice_input import VoiceInput
    from omnia.core.reviewer.web_injector import WebInjector

    tmp = Path(tempfile.mkdtemp())
    return PluginContext(
        plugin_id="smart_notes",
        settings=SmartNotesSettings(),
        log=logging.getLogger("omnia.test"),
        ease=EasePipeline(),
        web=WebInjector(),
        bar=BottomBar(WebInjector()),
        voice=VoiceInput(WebInjector()),
        answers=AnswerEvents(WebInjector()),
        providers=ProviderHub(),
        paths=AddonPaths(tmp, tmp, tmp),
        config=None,  # not read by the enable/disable path exercised here
        reload_self=lambda: None,
    )


class TestDispatch:
    def test_a_whole_note_regenerate_fans_out_rather_than_running_serially(
        self, monkeypatch
    ):
        # Ten fields is ten provider round trips with a person watching a spinner, and the
        # DAG's independent branches have no reason to wait on each other. Pinned explicitly
        # because dropping back to the default sequential dispatch changes no OUTCOME — every
        # other test in this file would still pass while the feature got several times slower.
        settings = _settings(max_concurrent_generations=4)
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(monkeypatch, note, settings)
        seen = {}
        inner = service._service.generate_note

        def spy(*args, **kwargs):
            seen["dispatch"] = kwargs.get("dispatch")
            return inner(*args, **kwargs)

        monkeypatch.setattr(service._service, "generate_note", spy)

        service.regenerate(1)

        assert seen["dispatch"] is not None
        assert seen["dispatch"] is not SEQUENTIAL_DISPATCH


class TestStatusVocabulary:
    def test_status_strings_are_the_wire_format(self):
        # These cross an HTTP boundary into a separately-shipped clipper: changing one is a
        # protocol break, so they are asserted literally rather than through the constants.
        assert regen.STATUS_GENERATED == "generated"
        assert regen.STATUS_SKIPPED == "skipped"
        assert regen.STATUS_BLOCKED == "blocked"
        assert regen.STATUS_ERROR == "error"
        assert regen.STATUS_NO_RULE == "no_rule"
        assert regen.STATUS_RULE_OFF == "rule_off"
        assert regen.STATUS_NOT_GENERATABLE == "not_generatable"
        assert regen.STATUS_READY == "ready"

    def test_service_name_is_the_published_name(self):
        assert REGENERATION_SERVICE == "smart_notes.regeneration"


class TestTheSetting:
    def test_defaults_on_and_is_always_serialized(self):
        # Deliberately NOT in _PRUNE_WHILE_UNSET: a plain bool costs nothing to sync, and a
        # clipper reading a blob written by another device must see the user's actual answer.
        settings = SmartNotesSettings()
        assert settings.regenerate_from_clippers is True
        assert settings.dict()["regenerate_from_clippers"] is True

    def test_survives_a_round_trip_through_the_collection_blob(self):
        stored = SmartNotesSettings(regenerate_from_clippers=False).dict()
        assert SmartNotesSettings.parse_obj(stored).regenerate_from_clippers is False

    def test_a_blob_from_before_the_setting_loads_with_the_default(self):
        # ADR-010: the blob syncs, so an older device's config must still validate.
        legacy = {"note_types": [], "regenerate_when_batching": False}
        assert SmartNotesSettings.parse_obj(legacy).regenerate_from_clippers is True


class TestCanRegenerate:
    def test_on_by_default(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(monkeypatch, note, _settings())
        assert service.can_regenerate() is True

    def test_off_when_the_setting_is_off(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(
            monkeypatch, note, _settings(regenerate_from_clippers=False)
        )
        assert service.can_regenerate() is False

    def test_off_without_settings(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat"})
        compat = _FakeCompat({1: note})
        _patch(monkeypatch, compat)
        service = RegenerationService(lambda: None, _service(compat))
        assert service.can_regenerate() is False

    def test_separate_switch_from_regenerate_when_batching(self, monkeypatch):
        # The user asked for its own option: turning batch regeneration off must not disarm the
        # clipper buttons, and vice versa.
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(
            monkeypatch, note, _settings(regenerate_when_batching=False)
        )
        assert service.can_regenerate() is True


class TestFieldStates:
    def test_reports_one_state_per_field_and_generates_nothing(self, monkeypatch):
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "old", "Example": "", "Notes": ""}
        )
        service, compat = _build(monkeypatch, note, _settings())
        states = service.field_states(1)
        assert states == {
            "Word": "no_rule",  # the base field is the input, never generated
            "Definition": "ready",
            "Example": "ready",
            "Notes": "no_rule",  # no row targets it
        }
        assert compat.updated == []
        assert note["Definition"] == "old"

    def test_rule_off_and_not_generatable_are_distinguished(self, monkeypatch):
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}", enabled=False),
                _row("Hologram", prompt="project {{Word}}", type="hologram"),
            ]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Hologram": ""})
        service, _ = _build(monkeypatch, note, _settings(config))
        states = service.field_states(1)
        assert states["Definition"] == "rule_off"
        assert states["Hologram"] == "not_generatable"

    def test_blocked_when_a_hard_prerequisite_is_empty(self, monkeypatch):
        # "Sentence" is an ordinary note field nothing generates, so an empty one can never be
        # filled by this run — the button must say so before the user pays for a round trip.
        config = _config(
            fields=[_row("Example", prompt="use {{Word}} like {{Sentence}}")]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Sentence": "", "Example": ""})
        service, _ = _build(monkeypatch, note, _settings(config))
        assert service.field_states(1)["Example"] == "blocked"

    def test_ready_when_the_hard_prerequisite_is_filled(self, monkeypatch):
        config = _config(
            fields=[_row("Example", prompt="use {{Word}} like {{Sentence}}")]
        )
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Sentence": "a cat sat", "Example": ""}
        )
        service, _ = _build(monkeypatch, note, _settings(config))
        assert service.field_states(1)["Example"] == "ready"

    def test_unreadable_note_degrades_to_an_empty_map(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat"})
        service, _ = _build(monkeypatch, note, _settings())
        assert (
            service.field_states(999) == {}
        )  # must not raise: the UI cannot act on that

    def test_note_type_without_config_has_no_rules(self, monkeypatch):
        note = _FakeNote(1, "Other", {"Front": "cat", "Back": ""})
        service, _ = _build(monkeypatch, note, _settings())
        assert service.field_states(1) == {"Front": "no_rule", "Back": "no_rule"}


class TestRegenerateGenerated:
    def test_generates_every_field_and_writes_the_note(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, compat = _build(monkeypatch, note, _settings())
        outcomes = service.regenerate(1)
        # One status per field of the NOTE — the base field included, saying why it is not
        # generated. See TestAWholeNoteRequestAnswersForEveryField for why that matters.
        assert _statuses(outcomes) == {
            "Word": "no_rule",
            "Definition": "generated",
            "Example": "generated",
        }
        generated = [o for o in outcomes if o.status == "generated"]
        assert [outcome.text for outcome in generated] == ["generated", "generated"]
        assert [outcome.message for outcome in generated] == ["", ""]
        assert unstamp(note["Definition"]) == "generated"
        assert compat.updated == [1]

    def test_always_overwrites_an_already_filled_field(self, monkeypatch):
        # The per-field ``overwrite`` flag is off (the default) and the target is full: an
        # automatic batch would leave it alone, but "regenerate" means make it again.
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "stale", "Example": "stale"}
        )
        service, _ = _build(monkeypatch, note, _settings())
        assert _statuses(service.regenerate(1)) == {
            "Word": "no_rule",
            "Definition": "generated",
            "Example": "generated",
        }
        assert unstamp(note["Definition"]) == "generated"

    def test_explicit_fields_touch_only_those(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": "e"})
        service, _ = _build(monkeypatch, note, _settings())
        outcomes = service.regenerate(1, ["Definition"])
        assert [outcome.field for outcome in outcomes] == ["Definition"]
        assert note["Example"] == "e"

    def test_outcomes_come_back_in_the_requested_order(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, _ = _build(monkeypatch, note, _settings())
        outcomes = service.regenerate(1, ["Example", "Word", "Definition"])
        assert [outcome.field for outcome in outcomes] == [
            "Example",
            "Word",
            "Definition",
        ]

    def test_media_bytes_are_added_exactly_once(self, monkeypatch):
        # The chain needs the [sound:…] reference DURING the run and the write-back needs it
        # after; a second add_media_file would store a renamed duplicate the note never points at.
        config = _config(
            fields=[_row("Audio", type="tts", prompt="{{Word}}", voice="alloy")]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Audio": ""})
        service, compat = _build(
            monkeypatch, note, _settings(config), tts=FakeTTSProvider()
        )
        outcomes = {outcome.field: outcome for outcome in service.regenerate(1)}
        assert compat.media == ["omnia-1-Audio.mp3"]
        assert note["Audio"] == "[sound:omnia-1-Audio.mp3]"
        assert outcomes["Audio"].text == "[sound:omnia-1-Audio.mp3]"


class TestRegenerateHonoursTheEnabledCheckbox:
    """The one place this deliberately differs from ``single_field_config``.

    That helper forces ``enabled=True`` so the editor's right-click menu can generate a field
    the user disabled for batching — correct there, because the user is looking at the field and
    just asked for it. A clipper is not that, so reusing it here would silently generate a field
    whose Generate box was deliberately unticked. Delete the ``rule_off`` branch (or swap the
    sub-config for ``single_field_config``) and these two tests fail.
    """

    def test_a_disabled_field_is_refused_not_generated(self, monkeypatch):
        config = _config(
            fields=[_row("Definition", prompt="define {{Word}}", enabled=False)]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, compat = _build(monkeypatch, note, _settings(config))
        outcome = service.regenerate(1, ["Definition"])[0]
        assert outcome.status == "rule_off"
        assert "tick it" in outcome.message
        assert note["Definition"] == ""  # nothing was generated into it
        assert compat.updated == []  # and the note was never written

    def test_a_disabled_field_does_not_stop_its_enabled_siblings(self, monkeypatch):
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}", enabled=False),
                _row("Example", prompt="use {{Word}}"),
            ]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, _ = _build(monkeypatch, note, _settings(config))
        assert _statuses(service.regenerate(1, ["Definition", "Example"])) == {
            "Definition": "rule_off",
            "Example": "generated",
        }
        assert note["Definition"] == ""
        assert unstamp(note["Example"]) == "generated"

    def test_regenerate_all_reports_a_disabled_field_rather_than_dropping_it(
        self, monkeypatch
    ):
        # It is still not generated — that is the rule this class protects. What changed is
        # that a whole-note request now SAYS so: the order used to be built from
        # ``generatable_fields()``, which filters ``enabled`` first, so the one field the user
        # needed an explanation for was the one silently missing from the answer.
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}", enabled=False),
                _row("Example", prompt="use {{Word}}"),
            ]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, _ = _build(monkeypatch, note, _settings(config))
        assert _statuses(service.regenerate(1)) == {
            "Word": "no_rule",
            "Definition": "rule_off",
            "Example": "generated",
        }
        assert note["Definition"] == ""


class TestAWholeNoteRequestAnswersForEveryField:
    """ "Generate all" must report on the same fields ``field_states`` previewed — or say nothing.

    The order for ``fields=None`` used to be derived from the CONFIG, and both ways it could be
    empty while ``field_states`` reported on every field of the note: no config at all gave
    ``[]``, and a config with every Generate box unticked gave ``[]`` too, because
    ``generatable_fields()`` filters ``enabled`` before the order is built. A clipper then got
    ``200 {"results": []}`` for a button it had just been told to show — nothing rendered, and
    nothing said. Revert the note-derived order in ``_classify`` and every test here fails.
    """

    def test_an_unconfigured_note_type_answers_for_every_field(self, monkeypatch):
        note = _FakeNote(1, "Other", {"Front": "cat", "Back": ""})
        service, _ = _build(monkeypatch, note, _settings())
        outcomes = service.regenerate(1)
        assert _statuses(outcomes) == {"Front": "no_rule", "Back": "no_rule"}
        assert "no Smart Notes configuration" in outcomes[0].message

    def test_a_config_with_every_row_disabled_answers_rule_off(self, monkeypatch):
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}", enabled=False),
                _row("Example", prompt="use {{Word}}", enabled=False),
            ]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, compat = _build(monkeypatch, note, _settings(config))
        outcomes = {outcome.field: outcome for outcome in service.regenerate(1)}
        assert _statuses(outcomes.values()) == {
            "Word": "no_rule",
            "Definition": "rule_off",
            "Example": "rule_off",
        }
        assert "tick it" in outcomes["Definition"].message
        assert compat.updated == []

    def test_it_reports_on_exactly_what_field_states_previewed(self, monkeypatch):
        # The two are one promise, so they are pinned against each other rather than against a
        # literal: whatever the panel drew a button for, the run has an answer for.
        note = _FakeNote(1, "Other", {"Front": "cat", "Back": "", "Extra": ""})
        service, _ = _build(monkeypatch, note, _settings())
        assert [outcome.field for outcome in service.regenerate(1)] == list(
            service.field_states(1)
        )


class TestRegenerateRefusals:
    def test_no_rule_for_the_base_field_and_for_an_unconfigured_field(
        self, monkeypatch
    ):
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "", "Example": "", "Notes": ""}
        )
        service, _ = _build(monkeypatch, note, _settings())
        outcomes = service.regenerate(1, ["Word", "Notes"])
        assert _statuses(outcomes) == {"Word": "no_rule", "Notes": "no_rule"}
        assert "input field" in outcomes[0].message

    def test_no_rule_for_a_field_the_note_does_not_have(self, monkeypatch):
        # The request arrives over HTTP from a UI that may be looking at a stale note type.
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(monkeypatch, note, _settings())
        outcome = service.regenerate(1, ["Ghost"])[0]
        assert outcome.status == "no_rule"
        assert "no field named" in outcome.message

    def test_not_generatable_for_a_type_this_build_cannot_make(self, monkeypatch):
        config = _config(
            fields=[_row("Hologram", type="hologram", prompt="project {{Word}}")]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Hologram": ""})
        service, compat = _build(monkeypatch, note, _settings(config))
        outcome = service.regenerate(1, ["Hologram"])[0]
        assert outcome.status == "not_generatable"
        assert "update Omnia" in outcome.message
        assert compat.updated == []

    def test_blocked_when_the_master_switch_is_off(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, compat = _build(
            monkeypatch, note, _settings(regenerate_from_clippers=False)
        )
        outcomes = {outcome.field: outcome for outcome in service.regenerate(1)}
        assert _statuses(outcomes.values()) == {
            "Word": "no_rule",  # the switch does not relabel a field that has no rule
            "Definition": "blocked",
            "Example": "blocked",
        }
        assert "switched off" in outcomes["Definition"].message
        assert compat.updated == []

    def test_the_switch_does_not_relabel_a_field_that_has_no_rule(self, monkeypatch):
        # Sending the user to a setting that would not help them is worse than saying nothing.
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, _ = _build(
            monkeypatch, note, _settings(regenerate_from_clippers=False)
        )
        assert service.regenerate(1, ["Word"])[0].status == "no_rule"

    def test_blocked_when_the_note_is_outside_the_config_deck_scope(self, monkeypatch):
        config = _config(decks=[7])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        service, compat = _build(monkeypatch, note, _settings(config), deck_ids=(1, 2))
        outcome = service.regenerate(1, ["Definition"])[0]
        assert outcome.status == "blocked"
        assert "deck scope" in outcome.message
        assert compat.updated == []

    def test_no_rule_when_the_note_type_has_no_config(self, monkeypatch):
        note = _FakeNote(1, "Other", {"Front": "cat", "Back": ""})
        service, _ = _build(monkeypatch, note, _settings())
        outcome = service.regenerate(1, ["Back"])[0]
        assert outcome.status == "no_rule"
        assert "no Smart Notes configuration" in outcome.message

    def test_no_rule_for_a_row_the_note_is_not_meant_for(self, monkeypatch):
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Word}}", applies_when="Kind"),
            ]
        )
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Kind": "", "Definition": "", "Example": ""}
        )
        note.tags = ["omnia::gen::blocked"]
        service, _ = _build(monkeypatch, note, _settings(config))

        assert service.field_states(1)["Example"] == "no_rule"
        outcomes = {outcome.field: outcome for outcome in service.regenerate(1)}

        assert outcomes["Example"].status == "no_rule"
        assert "“Kind” is filled" in outcomes["Example"].message
        assert outcomes["Definition"].status == "generated"
        assert note["Example"] == ""
        assert note.tags == []  # the run judged the whole note: Example is not its row


class TestRegenerateRunOutcomes:
    def test_blocked_names_the_empty_hard_prerequisite(self, monkeypatch):
        config = _config(
            fields=[_row("Example", prompt="use {{Word}} like {{Sentence}}")]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Sentence": "", "Example": ""})
        service, _ = _build(monkeypatch, note, _settings(config))
        outcome = service.regenerate(1, ["Example"])[0]
        assert outcome.status == "blocked"
        assert "Sentence" in outcome.message

    def test_skipped_names_the_blank_source_field(self, monkeypatch):
        # The silent gate: every referenced source is blank and allow_empty_fields is off, so
        # the engine drops the field without reporting it ANYWHERE. Derived, not signalled.
        #
        # The dep must be SOFT to reach it: a blank HARD prerequisite is caught one gate earlier
        # and reported as blocked, so ``should_skip_rule``'s empty-sources branch is only ever
        # the last word for a field that explicitly said "order me after this, but don't wait
        # for it".
        service, compat = _build(
            monkeypatch, _soft_dep_note(), _settings(_soft_dep_config())
        )
        outcome = service.regenerate(1, ["Definition"])[0]
        assert outcome.status == "skipped"
        assert "Word" in outcome.message
        assert "empty" in outcome.message
        assert compat.updated == []

    def test_allow_empty_fields_turns_a_skip_into_a_generation(self, monkeypatch):
        service, _ = _build(
            monkeypatch,
            _soft_dep_note(),
            _settings(_soft_dep_config(), allow_empty_fields=True),
        )
        assert service.regenerate(1, ["Definition"])[0].status == "generated"

    def test_error_carries_the_chain_summary(self, monkeypatch):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, compat = _build(
            monkeypatch,
            note,
            _settings(config),
            llm=_BrokenLLM("define", "HTTP 401"),
        )
        outcome = service.regenerate(1, ["Definition"])[0]
        assert outcome.status == "error"
        assert (
            outcome.message == "ai: HTTP 401"
        )  # the field row names the field; this names the tool
        # Nothing generated, so the field is untouched — the one write is the failed tag.
        assert note["Definition"] == ""
        assert compat.updated == [1]
        assert note.tags == ["omnia::gen::failed"]

    def test_one_failing_field_does_not_stop_the_others(self, monkeypatch):
        # "gen all" must run to the end and report what broke, not abort at the first failure.
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Word}}"),
                _row("Synonyms", prompt="synonyms of {{Word}}"),
            ]
        )
        note = _FakeNote(
            1,
            "Vocab",
            {"Word": "cat", "Definition": "", "Example": "", "Synonyms": ""},
        )
        service, _ = _build(
            monkeypatch, note, _settings(config), llm=_BrokenLLM("use", "HTTP 500")
        )
        assert _statuses(service.regenerate(1)) == {
            "Word": "no_rule",
            "Definition": "generated",
            "Example": "error",
            "Synonyms": "generated",
        }
        assert unstamp(note["Synonyms"]) == "generated"


class TestRegenerateDependencies:
    def test_a_dependent_field_reads_its_freshly_generated_prerequisite(
        self, monkeypatch
    ):
        # Both requested: the DAG runs Definition first and Example interpolates its new value.
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Definition}}"),
            ]
        )
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "stale", "Example": ""}
        )
        llm = FakeLLMProvider(text="ok")
        seen: list[str] = []
        llm.generate_text = lambda prompt, **kw: (seen.append(prompt), "fresh")[1]
        service, _ = _build(monkeypatch, note, _settings(config), llm=llm)
        assert _statuses(service.regenerate(1)) == {
            "Word": "no_rule",
            "Definition": "generated",
            "Example": "generated",
        }
        assert "use fresh" in seen  # not "use stale"

    def test_a_field_asked_for_alone_reads_the_note_as_it_stands(self, monkeypatch):
        config = _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Definition}}"),
            ]
        )
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "stale", "Example": ""}
        )
        llm = FakeLLMProvider(text="ok")
        seen: list[str] = []
        llm.generate_text = lambda prompt, **kw: (seen.append(prompt), "fresh")[1]
        service, _ = _build(monkeypatch, note, _settings(config), llm=llm)
        assert service.regenerate(1, ["Example"])[0].status == "generated"
        assert seen == ["use stale"]
        assert note["Definition"] == "stale"


class TestPluginPublishesTheCapability:
    """The mechanism behind "Smart Notes off ⇒ search still works, generation does not"."""

    def test_enable_publishes_and_disable_withdraws(self):
        from omnia.core.components import services
        from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin

        assert services.lookup(REGENERATION_SERVICE) is None
        plugin = SmartNotesPlugin()
        ctx = _plugin_context()
        try:
            plugin.on_enable(ctx)
            published = services.lookup(REGENERATION_SERVICE)
            assert isinstance(published, RegenerationService)
            plugin.on_disable(ctx)
            # A consumer holds no import of this plugin, only a name — and it stops resolving.
            assert services.lookup(REGENERATION_SERVICE) is None
        finally:
            services.revoke(REGENERATION_SERVICE)

    def test_re_enable_publishes_the_new_instance(self):
        from omnia.core.components import services
        from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin

        plugin = SmartNotesPlugin()
        ctx = _plugin_context()
        try:
            plugin.on_enable(ctx)
            first = services.lookup(REGENERATION_SERVICE)
            plugin.on_disable(ctx)
            plugin.on_enable(ctx)
            second = services.lookup(REGENERATION_SERVICE)
            assert second is not first
        finally:
            plugin.on_disable(ctx)
            services.revoke(REGENERATION_SERVICE)

    # The next two are ONE check, split across the boundary they are about: a registry entry
    # must not outlive the test that made it. Nothing else can express that — the subject is
    # what happens BETWEEN two tests — so they run in definition order (pytest's default; this
    # suite has no shuffling plugin) and the second is the assertion.
    def test_a_publication_that_is_never_revoked_still_resolves(self):
        # What an ``on_enable`` whose ``on_disable`` is never reached leaves behind — the two
        # tests above only stay clean because each one revokes in a ``finally``.
        from omnia.core.components import services

        services.provide(REGENERATION_SERVICE, object())

        assert services.lookup(REGENERATION_SERVICE) is not None

    def test_and_the_next_test_finds_the_registry_clean(self):
        # ADR-019 promised "a fixture that clears it"; the only one lived in
        # tests/core/components/services/test_registry.py, i.e. the single file no other test
        # could dirty. Without
        # the autouse fixture in tests/conftest.py the publication above is still resolvable
        # here — and in every later test asserting a consumer degrades when NOBODY provides.
        from omnia.core.components import services

        assert services.lookup(REGENERATION_SERVICE) is None


class TestThreading:
    def test_collection_work_hops_to_the_main_thread_and_providers_do_not(
        self, monkeypatch
    ):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        compat = _FakeCompat({1: note})
        _patch(monkeypatch, compat)
        llm = _RecordingLLM(compat)
        service = RegenerationService(
            lambda: _settings(), GenerationService(_StubHub(llm))
        )
        service.regenerate(1)
        # The read and the write-back each took a hop (_FakeCompat asserts the rest).
        assert compat.hops >= 2
        # The expensive part stayed off it: an LLM call inside run_on_main would freeze Anki.
        assert llm.depths == [0, 0]

    def test_settings_are_read_on_the_main_thread_by_every_entry_point(
        self, monkeypatch
    ):
        # The provider reads the collection's config; every public method may run off the
        # main thread (an HTTP worker, a background op without the collection).
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        compat = _FakeCompat({1: note})
        _patch(monkeypatch, compat)
        settings = _settings(refresh_after_review_edit=True)
        depths = []

        def provider():
            depths.append(compat.depth)
            return settings

        service = RegenerationService(provider, _service(compat))
        service.can_regenerate()
        service.field_states(1)
        service.regenerate(1, ["Definition"])
        service.refresh(1, ["Example"])

        assert len(depths) == 4
        assert all(depth > 0 for depth in depths), depths

    def test_a_wedged_main_thread_raises_instead_of_hanging(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        compat = _FakeCompat({1: note})
        _patch(monkeypatch, compat)
        monkeypatch.setattr(
            regen.note_access.anki_compat, "run_on_main", lambda callback: None
        )
        monkeypatch.setattr(regen.note_access, "_MAIN_THREAD_TIMEOUT_SECONDS", 0.05)
        service = RegenerationService(lambda: _settings(), _service(compat))
        with pytest.raises(TimeoutError):
            service.regenerate(1)
        # field_states swallows it, because a UI cannot render an exception.
        assert service.field_states(1) == {}


class TestOneRowIsOneRoundTrip:
    """Every candidate becomes a rule, and every rule is a provider call on a paid key."""

    def test_a_field_named_twice_is_generated_once(self, monkeypatch):
        settings = _settings()
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        compat = _FakeCompat({note.id: note})
        _patch(monkeypatch, compat)
        llm = _RecordingLLM(compat)
        service = RegenerationService(lambda: settings, _service(compat, llm))

        outcomes = service.regenerate(1, ["Definition", "Definition"])

        # The caller asked twice, so it hears twice — but the model is only asked once.
        assert [o.field for o in outcomes] == ["Definition", "Definition"]
        assert len(llm.depths) == 1

    def test_fifty_repeats_are_still_one_round_trip(self, monkeypatch):
        # The body cap admits thousands of names. Without the dedupe one authenticated request
        # buys thousands of identical generations — and a retry loop in either separately
        # shipped clipper produces exactly that request without anyone meaning to.
        settings = _settings()
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        compat = _FakeCompat({note.id: note})
        _patch(monkeypatch, compat)
        llm = _RecordingLLM(compat)
        service = RegenerationService(lambda: settings, _service(compat, llm))

        outcomes = service.regenerate(1, ["Definition"] * 50)

        assert len(outcomes) == 50
        assert {o.status for o in outcomes} == {regen.STATUS_GENERATED}
        assert len(llm.depths) == 1


class TestWhoIsBlamedForASkip:
    """A blank source is the usual reason a field is skipped — not always the real one."""

    def test_a_source_that_failed_is_named_instead_of_being_called_empty(
        self, monkeypatch
    ):
        # Word is generated first and fails; Definition reads it SOFTLY, so it passes the block
        # gate and reaches the silent skip gate with Word still empty. Telling the user to fill
        # Word, or to turn on "generate even when sources are empty", points away from the
        # actual cause and the second suggestion would change nothing at all.
        config = _config(
            base_field="Base",
            fields=[
                _row("Word", prompt="the word"),
                _row(
                    "Definition",
                    prompt="define {{Word}}",
                    depends_on=[FieldDep(field="Word", kind="soft")],
                ),
            ],
        )
        note = _FakeNote(1, "Vocab", {"Base": "seed", "Word": "", "Definition": ""})
        compat = _FakeCompat({note.id: note})
        _patch(monkeypatch, compat)
        service = RegenerationService(
            lambda: _settings(config),
            _service(compat, _BrokenLLM("the word", "HTTP 401")),
        )

        outcomes = {o.field: o for o in service.regenerate(1)}

        assert outcomes["Word"].status == regen.STATUS_ERROR
        assert outcomes["Definition"].status == regen.STATUS_SKIPPED
        assert "Word" in outcomes["Definition"].message
        assert "did not generate" in outcomes["Definition"].message
        assert "empty" not in outcomes["Definition"].message

    def test_a_genuinely_blank_source_is_still_named_as_blank(self, monkeypatch):
        service, _ = _build(
            monkeypatch, _soft_dep_note(), _settings(_soft_dep_config())
        )

        outcome = service.regenerate(1, ["Definition"])[0]

        assert outcome.status == regen.STATUS_SKIPPED
        assert "empty" in outcome.message


class TestAClipperReplyStaysEnglish:
    """The outcomes go back to a clipper, which speaks its own language (ADR-032)."""

    def test_a_failed_field_reads_english_while_omnia_speaks_vietnamese(
        self, monkeypatch
    ):
        from omnia.core.language import i18n
        from omnia.core.language.i18n import Text

        i18n.set_language("vi")
        config = _config(base_field="Base", fields=[_row("Word", prompt="the word")])
        note = _FakeNote(1, "Vocab", {"Base": "seed", "Word": ""})
        compat = _FakeCompat({note.id: note})
        _patch(monkeypatch, compat)
        broken = _BrokenLLM(
            "the word", Text("HTTP 401: invalid key", "HTTP 401: key không hợp lệ")
        )
        service = RegenerationService(
            lambda: _settings(config), _service(compat, broken)
        )

        (outcome,) = service.regenerate(1, ["Word"])

        assert outcome.status == regen.STATUS_ERROR
        assert outcome.message == "ai: HTTP 401: invalid key"
        assert type(outcome.message) is str


class TestTheClipperHonoursTheOverwriteScope:
    """`overwrite_scope` matters most HERE, and here is where it was not passed.

    This is the one entry point that forces overwrite — the editor button and review
    pre-generation only fill empty fields, which every scope permits. So a user who chose
    `ours_only` precisely to protect what they typed by hand, then used the clipper's
    "generate this field", had it destroyed anyway. The `Regenerate from clippers` tooltip
    warns about exactly that, and the scope picker sits three rows above it under a label
    general enough to look like the answer.
    """

    def _note(self, definition):
        return _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": definition, "Example": ""}
        )

    def test_ours_only_leaves_a_hand_written_field_alone(self, monkeypatch):
        note = self._note("a definition I wrote myself")
        service, _compat = _build(
            monkeypatch, note, _settings(overwrite_scope=OURS_ONLY)
        )

        service.regenerate(1, ["Definition"])

        assert (
            note["Definition"] == "a definition I wrote myself"
        ), "the clipper destroyed hand-written content under the scope chosen to protect it"

    def test_it_says_WHY_rather_than_inventing_a_reason(self, monkeypatch):
        """A protected field is dropped silently by `should_skip_rule`, so the reason has to be
        reconstructed afterwards.

        `_account_for_skips` derived it from absence, on the premise that forcing overwrite
        rules out every branch but "all sources blank". The scope is a second way to be dropped
        and it leaves the sources perfectly fine, so the derivation fell through to its
        catch-all: a user who had just asked for a regeneration, of a field that is not empty,
        was told Smart Notes found nothing to generate — false, and pointing away from the one
        setting that caused it.
        """
        note = self._note("a definition I wrote myself")
        service, _compat = _build(
            monkeypatch, note, _settings(overwrite_scope=OURS_ONLY)
        )

        (outcome,) = service.regenerate(1, ["Definition"])

        assert outcome.status == "skipped"
        assert "nothing to generate" not in outcome.message, outcome.message
        assert "When overwriting, replace" in outcome.message, outcome.message
        assert "Definition" in outcome.message

    def test_a_genuinely_blank_source_still_says_so(self):
        """The new branch sits in FRONT of the blank-source one and must not swallow it.

        Asked of `_skip_message` directly: the whole-service route reports a blank source as
        `blocked` before the skip derivation ever runs, so it cannot reach this branch.
        """
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )
        from omnia.plugins.intelligence.smart_notes.generation.regen.wording import (
            skip_message,
        )

        rule = compile_field_rule(
            SmartNotesFieldConfig(
                field="Definition", enabled=True, prompt="define {{Word}}"
            ),
            "Word",
        )

        message = skip_message(rule, {"Word": "", "Definition": ""})

        assert "empty" in message, message

    def test_an_unprotected_field_gets_no_scope_excuse(self):
        # `always` is the default; the new branch must be silent under it.
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )
        from omnia.plugins.intelligence.smart_notes.generation.regen.wording import (
            skip_message,
        )

        rule = compile_field_rule(
            SmartNotesFieldConfig(
                field="Definition", enabled=True, prompt="define {{Word}}"
            ),
            "Word",
        )

        message = skip_message(rule, {"Word": "cat", "Definition": "mine"})

        assert "When overwriting, replace" not in message, message

    def test_ours_only_still_refreshes_what_omnia_wrote(self, monkeypatch):
        # The scope must not become "never regenerate anything".
        note = self._note(to_store("an older definition", "text"))
        service, _compat = _build(
            monkeypatch, note, _settings(overwrite_scope=OURS_ONLY)
        )

        service.regenerate(1, ["Definition"])

        assert unstamp(note["Definition"]) == "generated"

    def test_not_ours_refreshes_the_hand_written_one(self, monkeypatch):
        note = self._note("a definition I wrote myself")
        service, _compat = _build(
            monkeypatch, note, _settings(overwrite_scope=NOT_OURS)
        )

        service.regenerate(1, ["Definition"])

        assert unstamp(note["Definition"]) == "generated"

    def test_always_is_unchanged(self, monkeypatch):
        # The default, and what this path did before the scope reached it.
        note = self._note("a definition I wrote myself")
        service, _compat = _build(monkeypatch, note, _settings())

        service.regenerate(1, ["Definition"])

        assert unstamp(note["Definition"]) == "generated"


class TestThePreviewAgreesWithTheRun:
    """The clipper greys a field out and says it needs something. Pressing generate anyway
    produced it fine.

    `_predicted_blocks` filtered `rule_prerequisites` on `kind == "hard"` inline — which WAS
    the run's rule, until the run's changed. Two copies of one rule is how a preview comes to
    disagree with the thing it is previewing, and a preview that refuses a field the engine
    would have generated is worse than no preview: it tells the user not to try.

    The edge has to point at a field with no rule of its own — a hand-written `Notes`,
    `Example 1` — because a generatable target is already counted present by `_predicted_blocks`.
    """

    def _config_with_stale_edge(self):
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        config = _config()
        config.fields = [f for f in config.fields if f.field == "Definition"]
        # `Definition`'s prompt is "define {{Word}}" — nothing reads `Notes`.
        config.fields[0].depends_on = [FieldDep(field="Notes", kind="hard", auto=False)]
        return config

    def _service(self, monkeypatch):
        config = self._config_with_stale_edge()
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "", "Example": "", "Notes": ""}
        )
        service, _compat = _build(monkeypatch, note, _settings(config))
        return service

    def test_the_preview_does_not_call_it_blocked(self, monkeypatch):
        service = self._service(monkeypatch)

        assert service.field_states(1).get("Definition") != "blocked"

    def test_and_the_run_generates_it(self, monkeypatch):
        # The other half of the same claim: the two must AGREE, so both are asserted.
        service = self._service(monkeypatch)

        (outcome,) = service.regenerate(1, ["Definition"])

        assert outcome.status == "generated"

    def test_a_genuinely_missing_input_is_still_previewed_as_blocked(self, monkeypatch):
        """The fix must not turn the preview into "nothing is ever blocked"."""
        config = _config()
        config.fields = [f for f in config.fields if f.field == "Definition"]
        note = _FakeNote(1, "Vocab", {"Word": "", "Definition": "", "Example": ""})
        service, _compat = _build(monkeypatch, note, _settings(config))

        assert service.field_states(1).get("Definition") == "blocked"


class TestAPromptlessRowWithABlankBaseIsHeldEverywhere:
    """A row with no prompt sends the base field as its whole prompt.

    With a blank base and no edge drawn, the run called the model with an empty prompt. The fix
    lives in the one gate every surface asks, so the clipper's preview has to agree: blocked in
    the preview, blocked in the run, and the model not called by either.
    """

    def _service(self, monkeypatch, word):
        config = _config()
        config.fields = [f for f in config.fields if f.field == "Definition"]
        config.fields[0].prompt = ""
        config.fields[0].depends_on = []
        note = _FakeNote(1, "Vocab", {"Word": word, "Definition": "", "Example": ""})
        service, _compat = _build(monkeypatch, note, _settings(config))
        return service

    def test_the_preview_calls_it_blocked(self, monkeypatch):
        service = self._service(monkeypatch, word="")

        assert service.field_states(1).get("Definition") == "blocked"

    def test_and_the_run_does_not_generate_it(self, monkeypatch):
        service = self._service(monkeypatch, word="")

        (outcome,) = service.regenerate(1, ["Definition"])

        assert outcome.status != "generated", outcome

    def test_a_filled_base_is_neither_previewed_nor_run_as_blocked(self, monkeypatch):
        service = self._service(monkeypatch, word="cat")

        assert service.field_states(1).get("Definition") != "blocked"
        (outcome,) = service.regenerate(1, ["Definition"])
        assert outcome.status == "generated"


class TestAPromptlessRowIsHeldToTheSameRule:
    """`source_is_base_fallback` says the row has no prompt — not that anything reads one.

    The base field is added to the blocking set for a promptless row because a promptless AI
    row feeds the base field straight to the model, and nothing else would notice it was
    empty. But a promptless CLONE row reads its own `sentence_field` and never opens the
    prompt, so the base field is not its input either. Adding it unconditionally put the
    original bug back through the branch meant to be the exception: a leftover hard edge onto
    the base field held the row forever and reported it as needed.
    """

    def _rule(self, tools, prompt="", depends_on=()):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        return compile_field_rule(
            SmartNotesFieldConfig(
                field="Audio",
                enabled=True,
                type="text",
                prompt=prompt,
                tools=list(tools),
                depends_on=list(depends_on),
            ),
            "Word",
        )

    def _blockers(self, rule):
        from omnia.plugins.intelligence.smart_notes.engine import blocking_prerequisites

        return {name.strip().lower() for name in blocking_prerequisites(rule)}

    def _dep(self, field, kind="hard"):
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        return FieldDep(field=field, kind=kind)

    def _clone(self, source):
        from omnia.plugins.intelligence.smart_notes.config import FieldToolConfig

        return FieldToolConfig(tool="cloze", params={"sentence_field": source})

    def test_a_promptless_clone_row_does_not_block_on_the_base_field(self):
        rule = self._rule([self._clone("Backup")], depends_on=[self._dep("Word")])

        assert "word" not in self._blockers(rule)

    def test_it_still_blocks_on_what_it_reads(self):
        rule = self._rule([self._clone("Backup")], depends_on=[self._dep("Word")])

        assert "backup" in self._blockers(rule)

    def test_a_promptless_ai_row_still_blocks_on_the_base_field(self):
        """This is the case the branch exists for: the base field IS the whole prompt, so an
        empty one means calling the model with nothing and paying for what it invents.
        """
        from omnia.plugins.intelligence.smart_notes.config import FieldToolConfig

        rule = self._rule(
            [FieldToolConfig(tool="ai", params={})], depends_on=[self._dep("Word")]
        )

        assert "word" in self._blockers(rule)

    def test_switching_the_tool_moves_the_blocker(self):
        """Dependencies follow the tool, which is the whole point of the change."""
        from omnia.plugins.intelligence.smart_notes.config import FieldToolConfig

        deps = [self._dep("Word"), self._dep("Backup")]
        cloned = self._blockers(self._rule([self._clone("Backup")], depends_on=deps))
        aied = self._blockers(
            self._rule([FieldToolConfig(tool="ai", params={})], depends_on=deps)
        )

        assert cloned == {"backup"}
        assert aied == {"word"}


class TestTheRefreshSetting:
    def test_defaults_off_and_is_always_serialized(self):
        # Off: every refresh is provider spend the user did not explicitly ask for. Always
        # serialized (not in _PRUNE_WHILE_UNSET), like regenerate_from_clippers.
        settings = SmartNotesSettings()
        assert settings.refresh_after_review_edit is False
        assert settings.dict()["refresh_after_review_edit"] is False

    def test_survives_a_round_trip_through_the_collection_blob(self):
        stored = SmartNotesSettings(refresh_after_review_edit=True).dict()
        assert SmartNotesSettings.parse_obj(stored).refresh_after_review_edit is True

    def test_a_blob_from_before_the_setting_loads_with_the_default(self):
        legacy = {"note_types": [], "regenerate_from_clippers": True}
        assert SmartNotesSettings.parse_obj(legacy).refresh_after_review_edit is False


class TestRefresh:
    """``refresh`` is ``regenerate`` behind its own switch, plus compare-and-set."""

    def _refresh_settings(self, config=None, **overrides):
        values = {"refresh_after_review_edit": True}
        values.update(overrides)
        return _settings(config, **values)

    def _chain(self):
        return _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Example", prompt="use {{Definition}}"),
            ]
        )

    def test_works_with_the_clipper_switch_off(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Example": ""})
        settings = self._refresh_settings(regenerate_from_clippers=False)
        service, compat = _build(monkeypatch, note, settings)
        assert _statuses(service.refresh(1, ["Definition"])) == {
            "Definition": "generated"
        }
        assert compat.updated == [1]

    def test_refused_when_its_own_switch_is_off(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "old"})
        service, compat = _build(monkeypatch, note, _settings())
        (outcome,) = service.refresh(1, ["Definition"])
        assert outcome.status == "blocked"
        assert "review edit" in outcome.message
        assert note["Definition"] == "old"
        assert compat.updated == []

    def test_regenerates_a_filled_dependent_whose_overwrite_is_off(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "stale"})
        service, _ = _build(monkeypatch, note, self._refresh_settings())
        assert service.refresh(1, ["Definition"])[0].status == "generated"
        assert unstamp(note["Definition"]) == "generated"

    def test_ours_only_keeps_a_hand_written_dependent(self, monkeypatch):
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "mine", "Example": ""}
        )
        settings = self._refresh_settings(overwrite_scope=OURS_ONLY)
        service, _ = _build(monkeypatch, note, settings)
        assert service.refresh(1, ["Definition"])[0].status == "skipped"
        assert note["Definition"] == "mine"

    def test_ours_only_regenerates_a_stamped_dependent(self, monkeypatch):
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": to_store("older", "text")}
        )
        settings = self._refresh_settings(overwrite_scope=OURS_ONLY)
        service, _ = _build(monkeypatch, note, settings)
        assert service.refresh(1, ["Definition"])[0].status == "generated"
        assert unstamp(note["Definition"]) == "generated"

    def test_a_rule_off_dependent_is_not_generated(self, monkeypatch):
        config = _config(
            fields=[_row("Definition", prompt="define {{Word}}", enabled=False)]
        )
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "old"})
        service, _ = _build(monkeypatch, note, self._refresh_settings(config))
        assert service.refresh(1, ["Definition"])[0].status == "rule_off"
        assert note["Definition"] == "old"

    def test_an_upstream_regenerated_in_the_same_request_feeds_its_downstream(
        self, monkeypatch
    ):
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "stale", "Example": "stale"}
        )
        llm = FakeLLMProvider(text="ok")
        seen: list[str] = []
        llm.generate_text = lambda prompt, **kw: (seen.append(prompt), "fresh")[1]
        service, _ = _build(
            monkeypatch, note, self._refresh_settings(self._chain()), llm=llm
        )
        service.refresh(1, ["Definition", "Example"])
        assert "use fresh" in seen  # not "use stale"

    def _editing_llm(self, note):
        """An LLM during whose call the user edits Definition (on a sibling card, say)."""
        llm = FakeLLMProvider(text="generated")

        def generate(prompt, **kwargs):
            note["Definition"] = "my fix"
            return "generated"

        llm.generate_text = generate
        return llm

    def test_a_target_edited_while_generating_is_kept(self, monkeypatch):
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "stale"})
        service, compat = _build(
            monkeypatch, note, self._refresh_settings(), llm=self._editing_llm(note)
        )
        (outcome,) = service.refresh(1, ["Definition"])
        assert outcome.status == "skipped"
        assert "your edit was kept" in outcome.message
        assert note["Definition"] == "my fix"
        assert compat.updated == []  # nothing else to write, so no write at all

    def test_regenerate_does_not_compare_and_set(self, monkeypatch):
        # The clipper's contract is unchanged: it always overwrites what it was asked for.
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "stale"})
        service, _ = _build(
            monkeypatch, note, self._refresh_settings(), llm=self._editing_llm(note)
        )
        assert service.regenerate(1, ["Definition"])[0].status == "generated"
        assert unstamp(note["Definition"]) == "generated"


class TestRegenerationRecordsTheGenerationStatus:
    """A clipper regeneration retags the note in the SAME update that writes the fields."""

    def test_a_clean_regeneration_clears_the_tags_in_one_write(self, monkeypatch):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        note.tags = ["vocab", "omnia::gen::failed"]
        service, compat = _build(monkeypatch, note, _settings(config))

        assert service.regenerate(1, ["Definition"])[0].status == "generated"
        assert note.tags == ["vocab"]
        assert compat.updated == [1]

    def test_the_status_field_is_written_when_opted_in(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
            STATUS_FIELD,
        )

        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "", STATUS_FIELD: "failed: x"}
        )
        service, compat = _build(
            monkeypatch, note, _settings(config, gen_status_field=True)
        )

        service.regenerate(1, ["Definition"])

        assert note[STATUS_FIELD].startswith("ok · ")
        assert compat.updated == [1]

    def test_matching_tags_on_a_failed_run_write_nothing(self, monkeypatch):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        note.tags = ["omnia::gen::failed"]
        service, compat = _build(
            monkeypatch, note, _settings(config), llm=_BrokenLLM("define", "HTTP 401")
        )

        service.regenerate(1, ["Definition"])

        assert compat.updated == []


class TestARegenerationOnlyClearsWhatItJudged:
    """A partial regeneration may add status tags but never clear them (it knows too little)."""

    def _config(self):
        return _config(
            fields=[
                _row("Definition", prompt="define {{Word}}"),
                _row("Image", prompt="picture {{Word}}"),
            ]
        )

    def test_a_definition_only_run_keeps_the_failed_image_tag(self, monkeypatch):
        # Image failed earlier and is still empty; regenerating Definition alone says nothing
        # about it, so the note must stay findable under omnia::gen::failed.
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "", "Image": ""})
        note.tags = ["omnia::gen::failed"]
        service, compat = _build(monkeypatch, note, _settings(self._config()))

        assert service.regenerate(1, ["Definition"])[0].status == "generated"
        assert note.tags == ["omnia::gen::failed"]
        assert compat.updated == [1]  # the content write, nothing extra

    def test_regenerating_the_failed_field_clears_it(self, monkeypatch):
        # Every other generatable field already holds content, so this run judged the note.
        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "a feline", "Image": ""}
        )
        note.tags = ["omnia::gen::failed"]
        service, _ = _build(monkeypatch, note, _settings(self._config()))

        assert service.regenerate(1, ["Image"])[0].status == "generated"
        assert note.tags == []

    def test_a_partial_run_writes_a_partial_status_line(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
            STATUS_FIELD,
        )

        note = _FakeNote(
            1, "Vocab", {"Word": "cat", "Definition": "", "Image": "", STATUS_FIELD: ""}
        )
        service, _ = _build(
            monkeypatch, note, _settings(self._config(), gen_status_field=True)
        )

        service.regenerate(1, ["Definition"])

        assert note[STATUS_FIELD].startswith("partial: ok · ")


class TestARefreshDuringReviewWritesNoStatusAlone:
    """Any note write redraws the card under review; a tag alone is not worth that."""

    def test_a_refresh_that_generated_nothing_writes_nothing(self, monkeypatch):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        service, compat = _build(
            monkeypatch,
            note,
            _settings(config, refresh_after_review_edit=True),
            llm=_BrokenLLM("define", "HTTP 401"),
        )

        assert service.refresh(1, ["Definition"])[0].status == "error"
        assert compat.updated == []

    def test_a_refresh_that_wrote_content_carries_the_status(self, monkeypatch):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": "stale"})
        note.tags = ["omnia::gen::blocked"]
        service, compat = _build(
            monkeypatch, note, _settings(config, refresh_after_review_edit=True)
        )

        service.refresh(1, ["Definition"])

        assert note.tags == []
        assert compat.updated == [1]


class TestAWholeNoteFailureIsRecorded:
    def test_the_note_is_tagged_failed_and_its_blocked_tag_left_alone(
        self, monkeypatch
    ):
        config = _config(fields=[_row("Definition", prompt="define {{Word}}")])
        note = _FakeNote(1, "Vocab", {"Word": "cat", "Definition": ""})
        note.tags = ["omnia::gen::blocked"]
        service, compat = _build(monkeypatch, note, _settings(config))

        def explode(*_a, **_k):
            raise RuntimeError("cycle in the rules")

        monkeypatch.setattr(service._service, "generate_note", explode)

        (outcome,) = service.regenerate(1, ["Definition"])

        assert outcome.status == "error" and "cycle" in outcome.message
        assert sorted(note.tags) == ["omnia::gen::blocked", "omnia::gen::failed"]
        assert compat.updated == [1]


class TestADetectionFailureStaysEnglishUnderneath:
    """The auto-voice detection reason travels as a pair, so the clipper reply reads English."""

    def test_the_reason_keeps_both_halves(self):
        from omnia.core.language import i18n
        from omnia.core.language.i18n import Text
        from omnia.plugins.intelligence.smart_notes.engine.voice.language import (
            LanguageDetector,
        )

        class _NoLLM:
            def llm(self):
                raise RuntimeError(
                    Text("no provider configured", "chưa cấu hình nhà cung cấp")
                )

        i18n.set_language("vi")
        guess = LanguageDetector().detect(_NoLLM(), "some text")
        outer = Text(
            " Detection failed with: {reason}.", " Lỗi khi nhận diện: {reason}."
        )

        message = outer.format(reason=guess.reason)

        assert str(message) == " Detection failed with: no provider configured."
        assert i18n.tr(message) == " Lỗi khi nhận diện: chưa cấu hình nhà cung cấp."

"""Tests for the review-edit refresher (snapshot on show, diff after answer, refresh stale).

``anki_compat`` is faked at the seams the refresher calls. Timers and background runs are both
QUEUED rather than run inline, so a test decides exactly when the settle delay elapses and when
a refresh finishes — which is the whole of the concurrency story (fast answering, a busy note,
an edit arriving while a refresh runs). The regeneration service is a spy that records the
fields it was asked for and, like the real one, writes Omnia-stamped values into the note.
"""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

import pytest

from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation import edit_refresh
from omnia.plugins.intelligence.smart_notes.generation.edit_refresh import (
    _RETRY_MS,
    _SETTLE_MS,
    ReviewEditRefresher,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    NoteLocks,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    to_store,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import (
    STATUS_ERROR,
    STATUS_GENERATED,
    STATUS_SKIPPED,
    FieldOutcome,
)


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


class _FakeCard:
    def __init__(self, card_id, note):
        self.id = card_id
        self.nid = note.id
        self._note = note

    def note(self):
        return self._note


class _FakeCompat:
    """Queues timers and background runs; the test drains them when it wants time to pass."""

    def __init__(self, notes, deck_ids=(1,)):
        self.notes = notes
        self.deck_ids = list(deck_ids)
        self.timers = []
        self.runs = []
        self.tooltips = []
        self.uses_collection = []
        # The reviewer: which card it shows, and what a redraw of it re-fires.
        self.current = None
        self.redraws = 0
        self.on_redraw = None

    def single_shot(self, milliseconds, callback):
        self.timers.append((milliseconds, callback))

    def get_note_or_none(self, nid, col=None):
        return self.notes.get(nid)

    def note_deck_ids(self, note, col=None):
        return list(self.deck_ids)

    def run_in_background(
        self, op, *, on_success, on_failure=None, label=None, uses_collection=True
    ):
        self.uses_collection.append(uses_collection)
        self.runs.append((op, on_success, on_failure))

    def show_tooltip(self, text):
        self.tooltips.append(text)

    def current_card(self):
        return self.current

    def redraw_reviewer_current_card(self):
        # Like Anki's `_redraw_current_card` on the question side: the card's question is
        # shown again, which fires `reviewer_did_show_question` for the SAME card.
        self.redraws += 1
        if self.on_redraw is not None:
            self.on_redraw()

    def fire_one(self, milliseconds):
        """Let the first timer armed with ``milliseconds`` elapse, and only that one."""
        index = next(i for i, (ms, _cb) in enumerate(self.timers) if ms == milliseconds)
        self.timers.pop(index)[1]()

    def fire_timers(self):
        """Let every armed timer elapse (including ones armed by the timers it fires)."""
        while self.timers:
            _ms, callback = self.timers.pop(0)
            callback()

    def finish_runs(self):
        """Complete every queued background run, as Anki would on the main thread."""
        while self.runs:
            op, on_success, on_failure = self.runs.pop(0)
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)


class _SpyRegen:
    """Stands in for ``RegenerationService.refresh``: records, then writes stamped values."""

    def __init__(self, notes):
        self._notes = notes
        self.calls = []
        self.status = STATUS_GENERATED
        self.raises = None

    def refresh(self, note_id, fields):
        self.calls.append((note_id, list(fields)))
        if self.raises is not None:
            raise self.raises
        note = self._notes[note_id]
        for name in fields:
            if self.status == STATUS_GENERATED:
                note[name] = to_store(f"fresh {name}", "text")
        return [FieldOutcome(name, self.status) for name in fields]


class _SpyLogger:
    def __init__(self):
        self.infos = []
        self.errors = []
        self.exceptions = []

    def info(self, *args, **kwargs):
        self.infos.append(args)

    def debug(self, *args, **kwargs):
        pass

    def error(self, *args, **kwargs):
        self.errors.append(args)

    def exception(self, *args, **kwargs):
        self.exceptions.append(args)


def _config(**overrides):
    values = {
        "note_type": "Vocab",
        "base_field": "Word",
        "fields": [
            SmartNotesFieldConfig(
                field="Example (vi)",
                enabled=True,
                prompt="translate {{Example}}",
            ),
            SmartNotesFieldConfig(
                field="Example (audio)", enabled=True, type="tts", prompt="{{Example}}"
            ),
            SmartNotesFieldConfig(
                field="Meaning", enabled=True, prompt="define {{Word}}"
            ),
        ],
    }
    values.update(overrides)
    return SmartNotesNoteTypeConfig(**values)


def _note(nid=1, **fields):
    values = {
        "Word": "cat",
        "Example": "a cat sat",
        "Example (vi)": "",
        "Example (audio)": "",
        "Meaning": "",
        "Notes": "",
    }
    values.update(fields)
    return _FakeNote(nid, "Vocab", values)


class _Harness:
    def __init__(self, monkeypatch, notes, settings, deck_ids=(1,)):
        self.notes = {note.id: note for note in notes}
        self.compat = _FakeCompat(self.notes, deck_ids)
        for name in (
            "single_shot",
            "get_note_or_none",
            "note_deck_ids",
            "run_in_background",
            "show_tooltip",
            "current_card",
            "redraw_reviewer_current_card",
        ):
            monkeypatch.setattr(
                edit_refresh.anki_compat, name, getattr(self.compat, name)
            )
        self.log = _SpyLogger()
        monkeypatch.setattr(edit_refresh, "logger", self.log)
        self.regen = _SpyRegen(self.notes)
        self.settings = settings
        self.locks = NoteLocks()
        self.refresher = ReviewEditRefresher(
            self.regen, lambda: self.settings, self.locks
        )
        self.compat.on_redraw = lambda: self.refresher.on_question_shown(
            self.compat.current
        )

    def review(self, card, **edits):
        """Show ``card``, apply the user's ``edits`` to its note, then answer it."""
        self.compat.current = card
        self.refresher.on_question_shown(card)
        for name, value in edits.items():
            card.note()[name] = value
        self.refresher.on_card_answered(None, card, 3)


def _on(**overrides):
    return SmartNotesSettings(
        note_types=[_config()], refresh_after_review_edit=True, **overrides
    )


@pytest.fixture
def one_note(monkeypatch):
    note = _note()
    return _Harness(monkeypatch, [note], _on()), note


class TestGating:
    def test_off_by_default_does_nothing(self, monkeypatch):
        note = _note()
        harness = _Harness(
            monkeypatch, [note], SmartNotesSettings(note_types=[_config()])
        )
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_no_settings_does_nothing(self, monkeypatch):
        note = _note()
        harness = _Harness(monkeypatch, [note], None)
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_no_card_is_ignored(self, one_note):
        harness, _ = one_note
        harness.refresher.on_question_shown(None)
        harness.refresher.on_card_answered(None, None, 3)
        assert harness.compat.timers == []

    def test_an_unconfigured_note_type_does_nothing(self, monkeypatch):
        note = _FakeNote(1, "Other", {"Front": "a", "Back": "b"})
        harness = _Harness(monkeypatch, [note], _on())
        harness.review(_FakeCard(10, note), Front="c")
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_a_note_outside_the_deck_scope_does_nothing(self, monkeypatch):
        note = _note()
        settings = SmartNotesSettings(
            note_types=[_config(decks=[1])], refresh_after_review_edit=True
        )
        harness = _Harness(monkeypatch, [note], settings, deck_ids=(9,))
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_an_edit_nothing_depends_on_does_nothing(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Notes="my own note")
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_switching_off_before_the_check_does_nothing(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.settings = SmartNotesSettings(note_types=[_config()])
        harness.compat.fire_timers()
        assert harness.regen.calls == []


class TestDetection:
    def test_an_edit_refreshes_its_dependents_after_the_settle_delay(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")

        assert (
            harness.regen.calls == []
        )  # nothing until the blur-save has had time to land
        assert [ms for ms, _cb in harness.compat.timers] == [_SETTLE_MS]
        harness.compat.fire_timers()

        assert harness.compat.uses_collection == [False]
        harness.compat.finish_runs()
        assert harness.regen.calls == [(1, ["Example (vi)", "Example (audio)"])]
        assert note["Example"] == "a dog sat"  # the user's edit is never a target

    def test_the_run_holds_the_note_in_flight_until_it_finishes(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        assert 1 in harness.locks
        harness.compat.finish_runs()
        assert 1 not in harness.locks

    def test_a_redraw_of_the_same_card_keeps_the_snapshot(self, one_note):
        harness, note = one_note
        card = _FakeCard(10, note)
        harness.refresher.on_question_shown(card)
        note["Example"] = "a dog sat"  # saved from the Edit window: the card redraws
        harness.refresher.on_question_shown(card)
        harness.refresher.on_card_answered(None, card, 3)
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.regen.calls == [(1, ["Example (vi)", "Example (audio)"])]

    def test_review_pre_generation_filling_a_field_is_not_an_edit(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Meaning=to_store("a small pet", "text"))
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_leaving_the_reviewer_forgets_the_snapshot(self, one_note):
        harness, note = one_note
        card = _FakeCard(10, note)
        harness.refresher.on_question_shown(card)
        note["Example"] = "a dog sat"
        harness.refresher.on_review_end()
        harness.refresher.on_card_answered(None, card, 3)
        assert harness.compat.timers == []

    def test_answering_a_card_that_was_not_snapshotted_does_nothing(self, one_note):
        harness, note = one_note
        harness.refresher.on_question_shown(_FakeCard(10, note))
        harness.refresher.on_card_answered(None, _FakeCard(11, note), 3)
        assert harness.compat.timers == []

    def test_a_note_deleted_before_the_check_does_nothing(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        del harness.notes[1]
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_a_note_whose_type_changed_does_nothing(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        note._note_type = "Other"
        harness.compat.fire_timers()
        assert harness.regen.calls == []


class TestConcurrency:
    def test_fast_answers_each_refresh_their_own_note(self, monkeypatch):
        first, second = _note(1), _note(2)
        harness = _Harness(monkeypatch, [first, second], _on())
        harness.review(_FakeCard(10, first), Example="a dog sat")
        harness.review(_FakeCard(20, second), Word="dog")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.regen.calls == [
            (1, ["Example (vi)", "Example (audio)"]),
            (2, ["Meaning"]),
        ]

    def test_a_busy_note_is_re_armed_until_free_and_edits_are_merged(self, monkeypatch):
        note = _note()
        harness = _Harness(monkeypatch, [note], _on())
        harness.locks.try_acquire(1)  # review pre-generation is writing this note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_one(_SETTLE_MS)  # the settle check: busy → one retry armed
        harness.review(_FakeCard(11, note), Word="dog")  # a sibling card, another edit
        harness.compat.fire_one(_SETTLE_MS)  # its settle check: retry already armed
        assert [ms for ms, _cb in harness.compat.timers] == [_RETRY_MS]
        assert harness.regen.calls == []
        # Still busy when the retry fires: ONE new timer, re-armed, nothing run.
        harness.compat.fire_one(_RETRY_MS)
        assert [ms for ms, _cb in harness.compat.timers] == [_RETRY_MS]
        assert harness.regen.calls == []

        harness.locks.release(1)
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.regen.calls == [
            (1, ["Example (vi)", "Example (audio)", "Meaning"])
        ]

    def test_an_edit_while_a_refresh_runs_gets_one_follow_up(self, monkeypatch):
        note = _note()
        harness = _Harness(monkeypatch, [note], _on())
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()  # the first refresh starts and stays in flight
        harness.review(_FakeCard(11, note), Word="dog")
        harness.compat.fire_one(_SETTLE_MS)  # busy → pending + a retry armed

        harness.compat.finish_runs()  # first done → the follow-up starts at once
        harness.compat.fire_timers()  # the retry finds nothing left to do
        harness.compat.finish_runs()
        assert harness.regen.calls == [
            (1, ["Example (vi)", "Example (audio)"]),
            (1, ["Meaning"]),
        ]

    def test_a_sibling_seeing_the_refresh_write_does_not_refresh_again(
        self, monkeypatch
    ):
        note = _note()
        harness = _Harness(monkeypatch, [note], _on())
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        sibling = _FakeCard(11, note)
        harness.refresher.on_question_shown(
            sibling
        )  # snapshot BEFORE the refresh lands
        harness.compat.finish_runs()  # the refresh writes stamped values
        harness.refresher.on_card_answered(None, sibling, 3)
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert len(harness.regen.calls) == 1

    def test_a_sibling_snapshot_is_rebased_onto_the_late_save(self, monkeypatch):
        note = _note()
        harness = _Harness(monkeypatch, [note], _on())
        first, sibling = _FakeCard(10, note), _FakeCard(11, note)
        harness.refresher.on_question_shown(first)
        harness.refresher.on_card_answered(None, first, 3)
        harness.refresher.on_question_shown(
            sibling
        )  # shown before the blur-save landed
        note["Example"] = "a dog sat"  # ...which lands now, inside the settle delay
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        harness.refresher.on_card_answered(None, sibling, 3)
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.regen.calls == [(1, ["Example (vi)", "Example (audio)"])]


class TestRedraw:
    """A refresh writes the note directly, which raises no change event in the reviewer."""

    def test_the_note_on_screen_is_redrawn_after_a_refresh(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.current = _FakeCard(11, note)  # a sibling is up when it lands
        harness.compat.finish_runs()
        assert harness.compat.redraws == 1

    def test_another_note_on_screen_is_left_alone(self, monkeypatch):
        first, second = _note(1), _note(2)
        harness = _Harness(monkeypatch, [first, second], _on())
        harness.review(_FakeCard(10, first), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.current = _FakeCard(20, second)
        harness.compat.finish_runs()
        assert harness.compat.redraws == 0

    def test_nothing_generated_means_no_redraw(self, one_note):
        harness, note = one_note
        harness.regen.status = STATUS_ERROR
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.compat.redraws == 0

    def test_the_redraw_keeps_the_snapshot_so_it_cannot_loop(self, monkeypatch):
        # The redraw re-fires the question for the same card id. Re-snapshotting there would
        # swallow an edit the user is making on THAT card; keeping it means their edit still
        # refreshes on answer, and the refresh's own write (Omnia's) never does.
        note = _note()
        harness = _Harness(monkeypatch, [note], _on())
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        sibling = _FakeCard(11, note)
        harness.compat.current = sibling
        harness.refresher.on_question_shown(sibling)
        note["Word"] = "dog"  # the user edits the sibling while the first refresh runs
        harness.compat.finish_runs()  # lands → redraw → question re-fired for the sibling
        assert harness.compat.redraws == 1
        harness.refresher.on_card_answered(None, sibling, 3)
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.regen.calls == [
            (1, ["Example (vi)", "Example (audio)"]),
            (1, ["Meaning"]),
        ]
        assert harness.compat.redraws == 2  # and then it stops: no third refresh


class TestPreReadSettings:
    def test_settings_passed_in_are_used_instead_of_reading_again(self, one_note):
        harness, note = one_note
        calls = []
        settings = harness.settings
        harness.refresher._settings_provider = lambda: calls.append(1) or settings
        card = _FakeCard(10, note)
        harness.refresher.on_question_shown(card, settings)
        assert calls == []
        assert harness.refresher._shown is not None


class TestRobustness:
    def test_a_card_whose_note_cannot_be_read_is_logged_not_raised(self, one_note):
        harness, note = one_note

        class _Broken(_FakeCard):
            def note(self):
                raise RuntimeError("no note")

        harness.refresher.on_question_shown(_Broken(10, note))
        assert len(harness.log.exceptions) == 1

    def test_a_failing_note_read_in_the_check_is_logged_not_raised(
        self, one_note, monkeypatch
    ):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")

        def boom(nid, col=None):
            raise RuntimeError("collection closed")

        monkeypatch.setattr(edit_refresh.anki_compat, "get_note_or_none", boom)
        harness.compat.fire_timers()
        assert len(harness.log.exceptions) == 1
        assert harness.regen.calls == []

    def test_a_refresh_that_raises_releases_the_note_and_says_so(self, one_note):
        harness, note = one_note
        harness.regen.raises = TimeoutError("main thread wedged")
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert 1 not in harness.locks
        assert len(harness.log.errors) == 1
        assert len(harness.compat.tooltips) == 1

    def test_a_scheduling_failure_releases_the_note(self, one_note, monkeypatch):
        harness, note = one_note

        def explode(op, **_kwargs):
            raise RuntimeError("no main window")

        monkeypatch.setattr(edit_refresh.anki_compat, "run_in_background", explode)
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        assert 1 not in harness.locks
        assert len(harness.log.exceptions) == 1

    def test_error_outcomes_show_a_tooltip(self, one_note):
        harness, note = one_note
        harness.regen.status = STATUS_ERROR
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.compat.tooltips == [
            "Omnia: couldn't refresh 2 field(s) after your edit — see the Omnia log."
        ]

    def test_skipped_outcomes_are_logged_only(self, one_note):
        harness, note = one_note
        harness.regen.status = STATUS_SKIPPED
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.compat.tooltips == []
        assert len(harness.log.infos) == 1

    def test_success_logs_once_and_stays_quiet(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.compat.finish_runs()
        assert harness.compat.tooltips == []
        assert len(harness.log.infos) == 1
        # Names only, never field content.
        logged = " ".join(str(part) for part in harness.log.infos[0])
        assert "Example (vi)" in logged
        assert "a dog sat" not in logged

    def test_after_teardown_armed_timers_do_nothing(self, one_note):
        harness, note = one_note
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.refresher.teardown()
        harness.compat.fire_timers()
        assert harness.regen.calls == []

    def test_a_run_finishing_after_teardown_releases_but_stays_quiet(self, one_note):
        harness, note = one_note
        harness.regen.status = STATUS_ERROR
        harness.review(_FakeCard(10, note), Example="a dog sat")
        harness.compat.fire_timers()
        harness.refresher.teardown()
        harness.compat.finish_runs()
        assert 1 not in harness.locks
        assert harness.compat.tooltips == []

    def test_after_teardown_nothing_is_snapshotted(self, one_note):
        harness, note = one_note
        harness.refresher.teardown()
        harness.review(_FakeCard(10, note), Example="a dog sat")
        assert harness.compat.timers == []


def _plugin_context():
    """The minimum PluginContext SmartNotesPlugin's enable/disable path reads."""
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
        config=None,
        reload_self=lambda: None,
    )


class TestPluginWiring:
    def test_enable_subscribes_and_disable_removes_every_hook(self, gui_hooks):
        from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin

        plugin = SmartNotesPlugin()
        ctx = _plugin_context()
        plugin.on_enable(ctx)
        try:
            assert gui_hooks.reviewer_did_answer_card.count() == 1
            assert gui_hooks.reviewer_will_end.count() == 1
            # The evaluator and the refresher share ONE in-flight set.
            assert plugin._review._locks is plugin._refresher._locks
        finally:
            refresher = plugin._refresher
            plugin.on_disable(ctx)
        assert gui_hooks.reviewer_did_answer_card.count() == 0
        assert gui_hooks.reviewer_will_end.count() == 0
        assert refresher._closed is True

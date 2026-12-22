"""Tests for the batch generator: cohorts, scope, progress and its counters.

The batch runner is Anki glue, but its orchestration — dedupe, per-note rule selection,
chunked generation, cancel handling, and the success/fail/skip summary — is exercised here by
faking the ``anki_compat`` seams it calls (collection reads, progress dialog, media writes).
The ``run_in_background`` seam is the synchronous QueryOp stub from ``conftest``, so the whole
flow runs inline.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
    BatchWriteBack,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
    _PreparedNote,
)
from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
    CannedService,
    FakeCompat,
    FakeNote,
    bare_generator,
    generator_for,
    note_type_config,
    outcome_of,
    patch_compat,
    text_of,
)


class TestBatchGenerator:
    def _settings(self, **kw) -> SmartNotesSettings:
        base = {
            "note_types": [note_type_config()],
            "regenerate_when_batching": False,
        }
        base.update(kw)
        return SmartNotesSettings(**base)

    def test_generates_and_writes_each_note(self, monkeypatch):
        notes = {
            1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""}),
            2: FakeNote(2, "Basic", {"Word": "dog", "Def": ""}),
        }
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1, 2], summaries.append)
        assert fake.updated == [1, 2]
        assert summaries[0].processed == 2
        assert text_of(notes[1], "Def") == "generated"

    def test_dedupes_note_ids(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            [1, 1, 1], summaries.append
        )
        assert summaries[0].processed == 1
        assert fake.updated == [1]

    def test_already_filled_target_is_skipped(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": "filled"})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings(regenerate_when_batching=False)
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)
        assert summaries[0].skipped == 1
        assert fake.updated == []

    def test_regenerate_when_batching_overwrites_filled_target(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": "old"})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings(regenerate_when_batching=True)
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)
        assert summaries[0].processed == 1
        assert text_of(notes[1], "Def") == "generated"

    def test_notes_without_matching_rules_are_dropped(self, monkeypatch):
        notes = {1: FakeNote(1, "Cloze", {"Text": "x"})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            [1], summaries.append, surface=fake.surface()
        )
        assert summaries[0] == summaries[0]  # ran
        assert summaries[0].processed == 0
        assert fake.progress == []  # never opened progress for an empty plan

    def test_cancel_stops_between_cohorts_and_emits_no_outcome_for_undispatched_notes(
        self, monkeypatch
    ):
        notes = {
            n: FakeNote(n, "Basic", {"Word": "w", "Def": ""}) for n in range(1, 13)
        }
        # Cancel is polled once per COHORT, before it starts; let the first through.
        fake = FakeCompat(notes, cancel_after=1)
        patch_compat(monkeypatch, fake)
        # K = 1 so the cohort is the WORKER count and nothing else: a cohort is
        # ``max(workers, K)``, and this test is about cancel granularity, not about batching.
        settings = self._settings(max_concurrent_generations=3, batch_notes_per_call=1)
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            list(range(1, 13)), summaries.append, surface=fake.surface()
        )
        assert summaries[0].cancelled is True
        # Exactly the first cohort (3 = max_concurrent_generations) was generated + written.
        assert fake.updated == [1, 2, 3]
        assert summaries[0].processed == 3
        # The notes never dispatched must leave NO trace: an outcome with no results reads as
        # "we tried and there was nothing to make", and that verdict deletes clipped notes.
        assert summaries[0].empty_note_ids == []
        assert summaries[0].errored_note_ids == []
        assert summaries[0].skipped == 0

    def test_a_cancel_never_leaves_a_note_half_generated(self, monkeypatch):
        """Every note the run touched is COMPLETE, and every one of them is counted.

        The regression this pins: polling cancel once per dependency LEVEL cut notes mid-walk,
        so a note came out with its first level written and its later levels empty — written to
        the collection, and counted in no summary bucket, so the tooltip said "Processed 3" while
        five notes had been modified. Two levels here (``Def`` from ``Word``, ``Extra`` from
        ``Def``) are what make a half-walk visible at all; a one-level note type cannot show it.
        """
        config = SmartNotesNoteTypeConfig(
            note_type="Basic",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(
                    field="Def", enabled=True, type="text", prompt="define {{Word}}"
                ),
                SmartNotesFieldConfig(
                    field="Extra", enabled=True, type="text", prompt="expand {{Def}}"
                ),
            ],
        )
        notes = {
            n: FakeNote(n, "Basic", {"Word": f"w{n}", "Def": "", "Extra": ""})
            for n in range(1, 13)
        }
        # Cancel from the very first poll of the SECOND cohort onwards; with two levels per
        # note, a per-level poll would have fired inside the first cohort's second round.
        fake = FakeCompat(notes, cancel_after=1)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[config],
            regenerate_when_batching=False,
            max_concurrent_generations=3,
            # As above: K = 1 pins the cohort to the worker count.
            batch_notes_per_call=1,
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            list(range(1, 13)), summaries.append, surface=fake.surface()
        )

        assert summaries[0].cancelled is True
        touched = sorted(set(fake.updated))
        assert touched == [1, 2, 3]
        # Complete, not half-walked: BOTH levels are filled on every note that was written.
        for nid in touched:
            assert text_of(notes[nid], "Def"), f"note {nid} lost its first level"
            assert text_of(notes[nid], "Extra"), f"note {nid} lost its second level"
        # And every touched note is accounted for — none silently in no bucket.
        assert summaries[0].processed == len(touched)


class TestTheBatchDoesNotHoldAnkisCollectionThread:
    """Why a long batch used to put a modal "Processing…" window over the whole app.

    `TaskManager` owns exactly one collection thread (`ThreadPoolExecutor(max_workers=1)`), so
    every collection operation in Anki is serialised through it. A batch that held it for the
    minutes a real run takes made everything else queue behind the WHOLE batch — and
    `ProgressManager._maybeShow` puts up its unlabelled "Processing…" for anything pending more
    than half a second. So the window was not a symptom of Anki being busy; it was the editor's
    own save waiting its turn behind us, and it stayed until the batch ended.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def test_the_op_body_touches_the_collection_only_through_media(self, monkeypatch):
        """The invariant that makes releasing the thread safe, pinned.

        Anki's rule is one thread on the collection at a time, and the single collection thread
        is how it enforces that. Letting go of it is only sound while the op's own collection
        access is marshalled — today that is exactly one call, the media write. A `get_note` or
        an `update_note` added to the generation path later would break the rule silently, so
        this runs the op on a REAL second thread and fails if anything but media is reached
        from it.
        """
        import threading

        main = threading.current_thread().name
        offences: list = []

        class _Strict(FakeCompat):
            def _check(self, what):
                if threading.current_thread().name != main:
                    offences.append(what)

            def get_note(self, nid, col=None):
                self._check("get_note")
                return super().get_note(nid, col)

            def update_notes(self, notes, col=None):
                self._check("update_notes")
                return super().update_notes(notes, col)

            def note_deck_ids(self, note, col=None):
                self._check("note_deck_ids")
                return super().note_deck_ids(note, col)

            def run_in_background(
                self,
                op,
                *,
                on_success,
                on_failure=None,
                label=None,
                uses_collection=True,
            ):
                # A real second thread, like Anki's. Running the op inline would put it on the
                # main thread and this test could never fail.
                self.uses_collection = uses_collection
                box: dict = {}

                def runner():
                    try:
                        box["value"] = op()
                    except Exception as exc:
                        box["error"] = exc

                thread = threading.Thread(target=runner, name="op-thread")
                thread.start()
                thread.join(10)
                if "error" in box:
                    if on_failure:
                        on_failure(box["error"])
                    return
                on_success(box["value"])

        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, 4)
        }
        patch_compat(monkeypatch, _Strict(notes))
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(
            [1, 2, 3], lambda _s: None
        )

        assert offences == [], (
            "the generation op reached the collection off the main thread: "
            + ", ".join(sorted(set(offences)))
        )

    def test_the_generation_op_releases_it(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run([1], lambda _s: None)

        assert fake.uses_collection is False, (
            "the batch asked for Anki's single collection thread and will hold it for the "
            "whole run, so every other collection operation queues behind it"
        )


class TestTheProgressThrottle:
    """Publishes are coalesced, and the LAST one escapes the coalescing.

    A bar nobody can read that fast gains nothing from hundreds of updates a second. The escape is what
    stops a batch that ends between ticks leaving its final frame short — which, for a
    background batch nobody is watching in real time, is the frame they actually read.
    """

    def _reporter(self, total: int):
        from omnia.plugins.intelligence.smart_notes.generation.batch.generator import (
            _ProgressReporter,
        )
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            ProgressSurface,
        )

        class Recorder(ProgressSurface):
            def __init__(self):
                self.published: list = []

            def publish(self, done, total):
                self.published.append((done, total))

        surface = Recorder()
        return _ProgressReporter(total, surface), surface

    def test_it_coalesces_the_middle_of_a_run(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.generator.time, "monotonic", lambda: 3.5)
        monkeypatch.setattr(
            batch_module.generator, "_PROGRESS_INTERVAL_SECONDS", 3600.0
        )
        reporter, surface = self._reporter(10)

        reporter.advance(1)  # the first always publishes
        reporter.advance(1)
        reporter.advance(1)

        assert surface.published == [(1, 10)], surface.published

    def test_the_last_unit_publishes_however_recently_the_last_one_did(
        self, monkeypatch
    ):
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.generator.time, "monotonic", lambda: 3.5)
        monkeypatch.setattr(
            batch_module.generator, "_PROGRESS_INTERVAL_SECONDS", 3600.0
        )
        reporter, surface = self._reporter(3)
        reporter.advance(1)

        reporter.advance(1)
        reporter.advance(1)

        assert surface.published[-1] == (3, 3), surface.published

    def test_the_first_update_publishes_on_a_clock_that_has_just_started(
        self, monkeypatch
    ):
        """`time.monotonic()` counts from an arbitrary origin — on Linux, boot.

        Seeding "last published" with 0.0 and subtracting made the first update's age depend on
        how long the machine had been up. On a long-running box it was huge and everything
        worked; on a fresh CI runner it was a few seconds, the first publish was throttled away,
        and a batch showed nothing until its final note. This is that machine.
        """
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.generator.time, "monotonic", lambda: 3.5)
        monkeypatch.setattr(
            batch_module.generator, "_PROGRESS_INTERVAL_SECONDS", 3600.0
        )
        reporter, surface = self._reporter(10)

        reporter.advance(1)

        assert surface.published == [(1, 10)]

    def test_advancing_by_nothing_publishes_nothing(self):
        reporter, surface = self._reporter(4)

        reporter.advance(0)

        assert surface.published == []


class TestTheBatchReportsToWhicheverSurfaceItWasGiven:
    """The runner calls four methods and never asks which surface it has.

    That is what let the background mode arrive without touching the cohort/round/wave logic —
    and it is the property worth pinning, because the alternative (a ``show_progress`` boolean
    branched on in five places) is what this replaced.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _recorder(self):
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            ProgressSurface,
        )

        class Recorder(ProgressSurface):
            def __init__(self):
                self.calls: list = []
                self.stop = False

            def start(self, total):
                self.calls.append(("start", total))

            def publish(self, done, total):
                self.calls.append(("publish", done, total))

            def finish(self):
                self.calls.append(("finish",))

            def cancelled(self):
                return self.stop

        return Recorder()

    def test_it_is_told_the_size_the_run_is_starting(self, monkeypatch):
        notes = {
            1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""}),
            2: FakeNote(2, "Basic", {"Word": "dog", "Def": ""}),
        }
        patch_compat(monkeypatch, FakeCompat(notes))
        surface = self._recorder()

        BatchGenerator(self._generator(), self._settings()).run(
            [1, 2], lambda _s: None, surface=surface
        )

        assert surface.calls[0] == ("start", 2)

    def test_the_count_reaches_the_surface(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        patch_compat(monkeypatch, FakeCompat(notes))
        surface = self._recorder()

        BatchGenerator(self._generator(), self._settings()).run(
            [1], lambda _s: None, surface=surface
        )

        assert ("publish", 1, 1) in surface.calls

    def test_it_is_always_told_the_run_is_over(self, monkeypatch):
        # In a `finally`: a surface left unfinished would keep a bar up over a run that ended.
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        patch_compat(monkeypatch, FakeCompat(notes))
        surface = self._recorder()

        BatchGenerator(self._generator(), self._settings()).run(
            [1], lambda _s: None, surface=surface
        )

        assert surface.calls[-1] == ("finish",)

    def test_a_surface_that_says_stop_stops_the_run(self, monkeypatch):
        notes = {
            nid: FakeNote(nid, "Basic", {"Word": "w", "Def": ""}) for nid in range(1, 5)
        }
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        surface = self._recorder()
        surface.stop = True
        summaries: list = []

        BatchGenerator(self._generator(), self._settings()).run(
            [1, 2, 3, 4], summaries.append, surface=surface
        )

        assert fake.updated == [], "it generated after being told to stop"
        assert summaries[0].cancelled is True

    def test_the_default_reports_nowhere(self, monkeypatch):
        # Every caller that wants a bar passes one (the Browser's job); anything else, such as
        # a clipper's auto-generation, is silent rather than putting a window over Anki.
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        seen: list = []
        monkeypatch.setattr(
            batch_module.generator,
            "Silent",
            lambda: seen.append(1) or Silent(),
        )
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        patch_compat(monkeypatch, FakeCompat(notes))

        BatchGenerator(self._generator(), self._settings()).run([1], lambda _s: None)

        assert seen, "the default surface was not the silent one"

    def _generator(self):
        return generator_for(self._settings())


class TestBatchGeneratorDisabledRules:
    def test_disabled_fields_are_skipped_in_batch(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[note_type_config(enabled=False)],
            regenerate_when_batching=False,
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            [1], summaries.append, surface=fake.surface()
        )
        # No enabled, generatable field → empty plan → nothing happens.
        assert summaries[0].processed == 0
        assert fake.progress == []


class TestBatchGeneratorDeckScope:
    def test_note_outside_deck_scope_is_skipped(self, monkeypatch):
        # The note's only card is in deck 9, but the config is scoped to deck 1.
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""}, decks=(9,))}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[note_type_config(decks=[1])],
            regenerate_when_batching=False,
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            [1], summaries.append, surface=fake.surface()
        )
        assert summaries[0].processed == 0
        assert summaries[0].skipped == 1
        assert fake.updated == []
        assert fake.progress == []  # no plan → progress never opened

    def test_note_inside_deck_scope_is_processed(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""}, decks=(1,))}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[note_type_config(decks=[1])],
            regenerate_when_batching=False,
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)
        assert summaries[0].processed == 1
        assert fake.updated == [1]

    def test_empty_decks_processes_any_deck(self, monkeypatch):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": ""}, decks=(42,))}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[note_type_config(decks=[])],
            regenerate_when_batching=False,
        )
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)
        assert summaries[0].processed == 1
        assert fake.updated == [1]


class TestEmptyNoteTracking:
    """Notes that generation tried and produced nothing for, so a clip can be discarded."""

    def _outcome(self, nid, **kw):
        return outcome_of(nid, **kw)

    def _apply(self, outcomes):
        """Count these outcomes without writing anything.

        These tests are about the SUMMARY, not the collection, and they build a generator with
        no Anki behind it — so the persist step is stubbed out rather than being given a fake to
        talk to. Preparation is left alone: whether a note came out with content in it is part
        of what is being counted.
        """
        gen = bare_generator()
        gen._writes._persist = lambda prepared, summary: None  # type: ignore[method-assign]
        return gen._writes.apply(outcomes)

    def test_a_note_with_no_results_is_recorded(self):
        summary = self._apply([self._outcome(11, blocked=2)])
        assert summary.empty_note_ids == [11]

    def test_a_note_that_generated_something_is_not_recorded(self, monkeypatch):
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )
        summary = self._apply([self._outcome(12, results=[("rule", "result")])])
        assert summary.empty_note_ids == []

    def test_a_hard_failure_is_NOT_recorded(self):
        # Generation raising is transient; discarding the capture over a provider hiccup would
        # lose the user's work, so a failed note is kept for a retry.
        summary = self._apply([self._outcome(13, failed=True)])
        assert summary.empty_note_ids == []

    def test_several_empties_are_all_recorded(self):
        summary = self._apply([self._outcome(1), self._outcome(2, blocked=1)])
        assert summary.empty_note_ids == [1, 2]


class TestErroredNotesAreKeptForRetry:
    """A note whose every field ERRORED is kept, not offered to the clip discarder.

    ``empty_note_ids`` means "we tried and there was nothing to make", and the gateway deletes
    those clips. A note that generated nothing because a provider was down establishes no such
    thing — one retry would fill it — so it belongs in its own list. It used to land in
    ``empty_note_ids`` and be deleted, which lost the capture over a transient outage; only a
    whole-note failure was spared.
    """

    def _outcome(self, nid, **kw):
        return outcome_of(nid, **kw)

    def _apply(self, outcomes):
        """Count these outcomes without writing anything.

        These tests are about the SUMMARY, not the collection, and they build a generator with
        no Anki behind it — so the persist step is stubbed out rather than being given a fake to
        talk to. Preparation is left alone: whether a note came out with content in it is part
        of what is being counted.
        """
        gen = bare_generator()
        gen._writes._persist = lambda prepared, summary: None  # type: ignore[method-assign]
        return gen._writes.apply(outcomes)

    def test_an_all_errored_note_is_kept_not_discarded(self):
        summary = self._apply([self._outcome(21, field_failures=2)])

        assert summary.empty_note_ids == []  # never handed to the discarder
        assert summary.errored_note_ids == [21]

    def test_a_partly_errored_note_is_still_kept(self):
        summary = self._apply([self._outcome(22, blocked=1, field_failures=1)])

        assert summary.empty_note_ids == []
        assert summary.errored_note_ids == [22]

    def test_a_declined_note_is_still_discardable(self):
        # "Every tool declined" IS "nothing to make here" — exactly what discarding is for.
        summary = self._apply([self._outcome(23, unfilled=2)])

        assert summary.empty_note_ids == [23]
        assert summary.errored_note_ids == []

    def test_the_summary_says_why_notes_were_kept(self):
        summary = self._apply([self._outcome(24, field_failures=1)])

        assert summary.message() == (
            "Processed 0 note(s), 1 field error(s), kept 1 note(s) for retry."
        )

    def test_a_clean_run_says_nothing_about_retries(self, monkeypatch):
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )
        summary = self._apply([self._outcome(25, results=[("rule", "result")])])

        assert summary.errored_note_ids == []
        assert "retry" not in summary.message()


class TestFailedNotesAreListed:
    """Every note that failed is listed (for the counts a long job shows, and a retry)."""

    def _apply(self, outcomes):
        gen = bare_generator()
        gen._writes._persist = lambda prepared, summary: None  # type: ignore[method-assign]
        return gen._writes.apply(outcomes)

    def test_a_broken_note_and_one_with_a_field_error_fail_and_a_clean_one_does_not(
        self, monkeypatch
    ):
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )
        summary = self._apply(
            [
                outcome_of(31, failed=True),
                outcome_of(32, field_failures=1, results=[("rule", "result")]),
                outcome_of(33, results=[("rule", "result")]),
                outcome_of(34, field_failures=2),
                outcome_of(35, unfilled=1),  # declined, not broken: not a failure
            ]
        )

        assert summary.failed_note_ids == [31, 32, 34]


class TestToolChainCounters:
    """The two counters a tool chain adds to the summary (plan 4.3 + graft #5).

    ``unfilled`` separates "every tool declined" from a real ``field_failures`` error, and
    ``tool_fallbacks`` makes a deterministic first tool that quietly stopped matching — and is
    therefore paying the LLM on every note — visible outside the log.
    """

    def _apply(self, outcomes):
        """Count these outcomes without writing anything.

        These tests are about the SUMMARY, not the collection, and they build a generator with
        no Anki behind it — so the persist step is stubbed out rather than being given a fake to
        talk to. Preparation is left alone: whether a note came out with content in it is part
        of what is being counted.
        """
        gen = bare_generator()
        gen._writes._persist = lambda prepared, summary: None  # type: ignore[method-assign]
        return gen._writes.apply(outcomes)

    def _outcome(self, nid, **kw):
        return outcome_of(nid, **kw)

    def _rule(self, *tools: str):
        from omnia.plugins.intelligence.smart_notes.config import (
            CompiledToolSpec,
            SmartNotesFieldRule,
        )

        return SmartNotesFieldRule(
            target_field="Def",
            tools=tuple(CompiledToolSpec(name=name) for name in tools),
        )

    def _result(self, tool: str):
        from omnia.plugins.intelligence.smart_notes.engine import GenerationResult

        return GenerationResult("text", text="x", tool=tool)

    def _generate_one(self, results, failed):
        """Run one note through the real cohort runner against a canned per-field outcome."""
        from omnia.plugins.intelligence.smart_notes.generation.batch.item import (
            NotePlan,
        )

        gen = BatchGenerator(
            CannedService(results, failed=failed), SmartNotesSettings()
        )
        outcomes = gen._run_cohort(
            [NotePlan(1, note_type_config(), {})], force_overwrite=False
        )
        return outcomes[0]

    def test_a_declined_chain_counts_as_unfilled_not_as_an_error(self):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        outcome = self._generate_one(
            [], [FailedField("Def", "cloze: no match", "unproductive")]
        )

        assert (outcome.field_failures, outcome.unfilled) == (0, 1)
        # The count alone sent the reader looking through a note type's twenty fields for a
        # tool they were never told the name of. The trace is the only actionable half.
        assert self._apply([outcome]).message() == (
            "Processed 0 note(s), 1 field(s) had no applicable tool (Def — cloze: no match)."
        )

    def test_a_broken_chain_still_counts_as_a_field_error(self):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        outcome = self._generate_one([], [FailedField("Def", "ai: HTTP 401", "error")])

        assert (outcome.field_failures, outcome.unfilled) == (1, 0)
        assert (
            "1 field error(s) (Def — ai: HTTP 401)" in self._apply([outcome]).message()
        )

    def test_a_broken_field_and_a_declined_one_are_reported_apart(self):
        # The two halves used to collapse into two bare counts, which read as one problem.
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        outcome = self._generate_one(
            [],
            [
                FailedField("Def", "ai: HTTP 401", "error"),
                FailedField("Audio", "cloze_audio: nothing to hide", "unproductive"),
            ],
        )

        message = self._apply([outcome]).message()

        assert "1 field error(s) (Def — ai: HTTP 401)" in message
        assert (
            "1 field(s) had no applicable tool (Audio — cloze_audio: nothing to hide)"
            in message
        )

    def test_an_unproductive_field_is_named_even_behind_two_errors(self):
        # The examples are picked per KIND. Slicing the failures first (the obvious way to
        # bound them) let two errored fields use up the budget and left the declined one
        # counted but unnamed — the exact report that sent the user hunting.
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        outcome = self._generate_one(
            [],
            [
                FailedField("A", "ai: HTTP 401", "error"),
                FailedField("B", "ai: HTTP 401", "error"),
                FailedField("C", "cloze: no match", "unproductive"),
            ],
        )

        assert "(C — cloze: no match)" in self._apply([outcome]).message()

    def test_the_same_failure_on_many_notes_is_named_once(self):
        # A batch is many notes of ONE type, so the same field fails the same way every time.

        summary = self._apply(
            [
                self._outcome(
                    nid,
                    unfilled=1,
                    unfilled_examples=["Def — cloze: no match"],
                )
                for nid in (1, 2, 3)
            ]
        )

        assert summary.unfilled_examples == ["Def — cloze: no match"]
        assert "3 field(s) had no applicable tool (Def — cloze: no match)" in (
            summary.message()
        )

    def test_a_long_provider_body_is_clipped_to_tooltip_length(self):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        outcome = self._generate_one(
            [], [FailedField("Def", "ai: " + "x" * 400, "error")]
        )

        (example,) = self._apply([outcome]).error_examples
        assert len(example) < 120 and example.endswith("…")

    def test_a_note_whose_fields_all_declined_is_not_counted_as_skipped(self):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        summary = self._apply(
            [self._generate_one([], [FailedField("Def", "no match", "unproductive")])]
        )

        assert summary.skipped == 0
        assert summary.empty_note_ids == [1]

    def test_a_later_tool_producing_counts_as_a_fallback(self, monkeypatch):
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )

        outcome = self._generate_one(
            [(self._rule("cloze", "ai"), self._result("ai"))], []
        )

        assert outcome.tool_fallbacks == 1
        assert (
            "1 field(s) fell back to a later tool" in self._apply([outcome]).message()
        )

    def test_the_first_tool_producing_is_not_a_fallback(self, monkeypatch):
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )

        outcome = self._generate_one(
            [(self._rule("cloze", "ai"), self._result("cloze"))], []
        )

        assert outcome.tool_fallbacks == 0
        assert self._apply([outcome]).message() == "Processed 1 note(s)."

    def test_an_unstamped_result_never_counts(self, monkeypatch):
        # Nothing in the legacy path stamps a tool; the counter must stay silent, not guess.
        monkeypatch.setattr(
            BatchWriteBack,
            "_prepare_note",
            lambda self, o, **kw: _PreparedNote(FakeNote(o.nid, "Basic", {}), True),
        )

        outcome = self._generate_one([(self._rule("ai"), self._result(""))], [])

        assert outcome.tool_fallbacks == 0


class TestAWaveFillsEveryWorker:
    """A cohort is workers × notes-per-call, so one wave hands every worker a K-note call.

    The cohort used to be the wider of the two alone (16 for 16 workers and K = 10): a wave of
    16 notes merged into two calls, and fourteen workers sat idle whatever the setting said.
    """

    def test_a_wave_dispatches_one_call_per_worker(self, monkeypatch):
        from contextlib import contextmanager

        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setenv("OMNIA_SMART_NOTES_BATCHING", "10")
        waves: list[int] = []

        class _Recording:
            def run(self, units):
                waves.append(len(units))
                return [RuntimeError("not asked") for _unit in units]

        @contextmanager
        def recording(_workers):
            yield _Recording()

        monkeypatch.setattr(batch_module.generator, "pooled_dispatch", recording)
        notes = {
            n: FakeNote(n, "Basic", {"Word": f"w{n}", "Def": ""}) for n in range(1, 81)
        }
        patch_compat(monkeypatch, FakeCompat(notes))
        settings = SmartNotesSettings(
            note_types=[note_type_config()],
            regenerate_when_batching=False,
            max_concurrent_generations=4,
            batch_notes_per_call=10,
        )

        BatchGenerator(generator_for(settings), settings).run(
            list(notes), lambda _s: None
        )

        # 80 notes = two cohorts of 4 × 10; each wave is 4 calls of 10 notes, one per worker.
        assert waves == [4, 4]


class TestGeneratedBeforeWritten:
    def test_on_generated_fires_while_the_write_waits_for_the_reviewer(
        self, monkeypatch
    ):
        notes = {n: FakeNote(n, "Basic", {"Word": f"w{n}", "Def": ""}) for n in (1, 2)}
        fake = FakeCompat(notes)
        fake.in_review = True
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[note_type_config()], regenerate_when_batching=False
        )
        generated: list[bool] = []
        summaries: list = []

        BatchGenerator(generator_for(settings), settings).run(
            [1, 2], summaries.append, on_generated=lambda: generated.append(True)
        )

        assert generated == [True]  # the caller may start its next batch now
        assert summaries == [] and fake.updated == []  # the write itself still waits
        assert fake.pending_timers, "the held write was never scheduled"
        fake.in_review = False
        fake.drain_timers()
        assert len(summaries) == 1 and fake.updated  # leaving review writes it

    def test_a_planner_handed_in_is_the_one_used(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine.batching import SOLO_PLANNER

        notes = {1: FakeNote(1, "Basic", {"Word": "w", "Def": ""})}
        patch_compat(monkeypatch, FakeCompat(notes))
        settings = SmartNotesSettings(
            note_types=[note_type_config()], regenerate_when_batching=False
        )
        used: list = []

        class _Planner:
            def plan(self, works):
                used.append(len(works))
                return SOLO_PLANNER.plan(works)

        BatchGenerator(generator_for(settings), settings).run(
            [1], lambda _s: None, planner=_Planner()
        )

        assert used == [1]


class TestANarrowedRunJudgesOnlyItsFields:
    """A Browser job narrowed to some fields clears a status tag only when it judged them all.

    It cleared them on every note it wrote: a run for Definition wiped ``blocked`` off notes
    still blocked on Image, so ``tag:omnia::gen::*`` stopped finding them.
    """

    def _full(self) -> SmartNotesSettings:
        return SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Basic",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Def",
                            enabled=True,
                            type="text",
                            prompt="define {{Word}}",
                        ),
                        SmartNotesFieldConfig(
                            field="Image",
                            enabled=True,
                            type="text",
                            prompt="draw {{Word}}",
                        ),
                    ],
                )
            ],
            regenerate_when_batching=False,
        )

    def _note(self, tags, **fields):
        note = FakeNote(1, "Basic", {"Word": "cat", "Def": "", "Image": "", **fields})
        note.tags = list(tags)
        return note

    def _run(self, monkeypatch, note, picked=None, *, results=(), failed=()):
        """Run ``note`` through a batch for ``picked`` (every field when ``None``)."""
        from omnia.plugins.intelligence.smart_notes.generation.browser import (
            GenerateJob,
        )

        fake = FakeCompat({note.id: note})
        patch_compat(monkeypatch, fake)
        full = self._full()
        if picked is None:
            gen = BatchGenerator(CannedService(results, (), failed), full)
        else:
            job = GenerateJob.new("learner", ["Basic"], picked, [note.id])
            narrowed = job.settings_for(full)
            gen = BatchGenerator(CannedService(results, (), failed), narrowed, full)
        plans, _skipped = gen._build_plans([note.id])
        gen._writes.apply(gen._run_cohort(plans, force_overwrite=False))
        return plans[0]

    def _made(self, field):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
        from omnia.plugins.intelligence.smart_notes.engine import GenerationResult

        return [
            (
                SmartNotesFieldRule(target_field=field),
                GenerationResult("text", text="x"),
            )
        ]

    def test_a_note_blocked_on_another_field_keeps_blocked(self, monkeypatch):
        note = self._note(["vocab", "omnia::gen::blocked"])

        plan = self._run(monkeypatch, note, ["Def"], results=self._made("Def"))

        assert not plan.whole_note
        assert text_of(note, "Def") == "x"
        assert note.tags == ["vocab", "omnia::gen::blocked"]

    def test_a_narrowed_run_still_adds_the_tag_of_a_field_it_judged(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        note = self._note(["omnia::gen::blocked"])

        self._run(
            monkeypatch,
            note,
            ["Def"],
            failed=[FailedField("Def", "ai: HTTP 401", "error")],
        )

        assert sorted(note.tags) == ["omnia::gen::blocked", "omnia::gen::failed"]

    def test_a_note_failed_on_the_field_regenerated_loses_failed(self, monkeypatch):
        note = self._note(["omnia::gen::failed"], Image="<img src='cat.png'>")

        plan = self._run(monkeypatch, note, ["Def"], results=self._made("Def"))

        assert plan.whole_note  # every field it left out is filled
        assert note.tags == []

    def test_a_full_run_still_judges_the_whole_note(self, monkeypatch):
        note = self._note(["omnia::gen::blocked"])

        plan = self._run(
            monkeypatch, note, results=self._made("Def") + self._made("Image")
        )

        assert plan.whole_note
        assert note.tags == []


class TestARowANoteIsNotMeantFor:
    """A row with ``applies_when`` is no note's work but its own kind's (TODO 62).

    An exam row on a clip note used to block on the exam's marker field, and the next run
    tagged the note ``omnia::gen::blocked`` for good. With the row's condition declared, the
    same run neither makes nor blocks it, counts nothing for it, and takes an older run's tag
    off: what an installed sample picks up on its update, then on its next Generate.
    """

    def _settings(self, *, condition: str = "ExamCard") -> SmartNotesSettings:
        return SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Basic",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Def",
                            enabled=True,
                            type="text",
                            prompt="define {{Word}}",
                        ),
                        SmartNotesFieldConfig(
                            field="Exam",
                            enabled=True,
                            type="text",
                            prompt="read {{ExamCard}}",
                            applies_when=condition,
                        ),
                    ],
                )
            ],
            regenerate_when_batching=False,
        )

    def _clip_note(self):
        note = FakeNote(
            1, "Basic", {"Word": "cat", "Def": "a feline", "ExamCard": "", "Exam": ""}
        )
        note.tags = ["topic", "omnia::gen::blocked"]
        return note

    def _run(self, monkeypatch, note, settings):
        fake = FakeCompat({note.id: note})
        patch_compat(monkeypatch, fake)
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            [note.id], summaries.append
        )
        return fake, summaries[0]

    def test_the_next_run_clears_an_older_runs_blocked_tag(self, monkeypatch):
        note = self._clip_note()

        fake, summary = self._run(monkeypatch, note, self._settings())

        assert note.tags == ["topic"]
        assert fake.updated == [1]  # the status alone is written
        assert (summary.blocked, summary.processed, summary.skipped) == (0, 0, 1)
        assert note["Exam"] == ""

    def test_without_the_condition_the_row_is_still_blocked(self, monkeypatch):
        note = self._clip_note()

        _fake, summary = self._run(monkeypatch, note, self._settings(condition=""))

        assert summary.blocked == 1
        assert note.tags == ["topic", "omnia::gen::blocked"]

    def test_the_kind_it_is_meant_for_still_gets_it(self, monkeypatch):
        note = FakeNote(
            1, "Basic", {"Word": "cat", "Def": "a feline", "ExamCard": "y", "Exam": ""}
        )

        _fake, summary = self._run(monkeypatch, note, self._settings())

        assert summary.processed == 1 and summary.blocked == 0
        assert text_of(note, "Exam") == "generated"

    def test_a_run_narrowed_to_another_field_judges_the_whole_note(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.browser import (
            GenerateJob,
        )

        note = self._clip_note()
        note["Def"] = ""
        fake = FakeCompat({note.id: note})
        patch_compat(monkeypatch, fake)
        full = self._settings()
        narrowed = GenerateJob.new("learner", ["Basic"], ["Def"], [1]).settings_for(
            full
        )
        gen = BatchGenerator(generator_for(narrowed), narrowed, full)

        plans, _skipped = gen._build_plans([1])

        assert plans[0].whole_note  # Exam, empty, is not this note's row

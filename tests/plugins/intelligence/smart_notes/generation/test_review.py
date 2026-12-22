"""Tests for the review-time pre-generation evaluator (best-effort, current-card-only).

Exercises the gating + current-card-only behaviour by faking the ``anki_compat`` seams the
evaluator calls (background run, note read/write, reviewer redraw). The ``run_in_background``
fake runs inline, so a tick fully generates + writes within the call.
"""

from __future__ import annotations

from types import SimpleNamespace

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationResult,
    GenerationService,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    NoteLocks,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import unstamp
from omnia.plugins.intelligence.smart_notes.generation.review import ReviewTimeEvaluator
from tests.conftest import FakeLLMProvider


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
    def __init__(self, note, did=1):
        self._note = note
        self.nid = note.id
        self.did = did

    def note(self):
        return self._note


class _StubHub:
    def __init__(self, llm):
        self._llm = llm

    def llm(self, *, model="", provider=""):
        return self._llm

    def tts(self):
        raise AssertionError("no TTS here")

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0


class _FakeCompat:
    def __init__(self, notes, current=None):
        self._notes = notes
        self._current = current
        self.updated = []
        self.redraws = 0

    def get_note(self, nid, col=None):
        return self._notes[nid]

    def update_notes(self, notes, col=None):
        """One write for many notes — what a batch slice actually uses.

        Recorded through the singular form so `updated` stays the list of notes persisted,
        which is what these tests assert on; how many transactions it took is not.
        """
        for note in notes:
            self.update_note(note)

    def update_note(self, note, col=None):
        self.updated.append(note.id)

    def add_media_file(self, filename, data, col=None):
        return filename

    def current_card(self):
        return self._current

    def redraw_reviewer_current_card(self):
        self.redraws += 1

    def run_in_background(
        self, op, *, on_success, on_failure=None, label=None, uses_collection=True
    ):
        # `uses_collection` is recorded rather than ignored: a batch that stopped asking
        # for the collection thread is the difference between Anki staying usable and
        # Anki putting a modal window over itself for the length of the run.
        self.uses_collection = uses_collection
        try:
            on_success(op())
        except Exception as exc:
            if on_failure:
                on_failure(exc)


def _patch(monkeypatch, fake):
    import omnia.plugins.intelligence.smart_notes.generation.review as rev

    for name in (
        "get_note",
        "update_note",
        "update_notes",
        "add_media_file",
        "current_card",
        "redraw_reviewer_current_card",
        "run_in_background",
    ):
        monkeypatch.setattr(rev.anki_compat, name, getattr(fake, name))


def _service():
    return GenerationService(_StubHub(FakeLLMProvider(text="generated")))


def _note_type_config():
    return SmartNotesNoteTypeConfig(
        note_type="Basic",
        base_field="Word",
        fields=[
            SmartNotesFieldConfig(
                field="Def", enabled=True, type="text", prompt="define {{Word}}"
            )
        ],
    )


class TestReviewTimeEvaluator:
    def test_disabled_by_default_does_nothing(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        fake = _FakeCompat({1: note}, current=_FakeCard(note))
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()]
        )  # generate_at_review defaults off
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(_FakeCard(note))
        assert fake.updated == []

    def test_generates_and_redraws_current_card(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        card = _FakeCard(note)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(card)
        assert fake.updated == [1]
        assert unstamp(note["Def"]) == "generated"
        assert fake.redraws == 1

    def test_skips_when_target_already_filled(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": "filled"})
        fake = _FakeCompat({1: note}, current=_FakeCard(note))
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(_FakeCard(note))
        assert fake.updated == []

    def test_skips_when_the_only_empty_row_is_not_meant_for_the_note(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": "", "ExamCard": ""})
        fake = _FakeCompat({1: note}, current=_FakeCard(note))
        _patch(monkeypatch, fake)
        config = _note_type_config()
        config.fields[0] = config.fields[0].copy(update={"applies_when": "ExamCard"})
        settings = SmartNotesSettings(note_types=[config], generate_at_review=True)
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(_FakeCard(note))
        assert not hasattr(fake, "uses_collection")  # no run was even started

    def test_no_redraw_when_card_moved_on(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        other = _FakeNote(2, "Basic", {"Word": "dog", "Def": ""})
        # The reviewer has moved on to note 2 by the time generation completes.
        fake = _FakeCompat({1: note}, current=_FakeCard(other))
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(_FakeCard(note))
        assert fake.updated == [1]
        assert fake.redraws == 0

    def test_failure_is_swallowed(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        fake = _FakeCompat({1: note}, current=_FakeCard(note))

        def explode(op, **_k):
            raise RuntimeError("scheduling boom")

        fake.run_in_background = explode
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        # on_card_shown wraps everything: a thrown scheduling error must not propagate.
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(_FakeCard(note))

    def test_card_out_of_deck_scope_is_not_generated(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        # The card lives in deck 9, but the config is scoped to deck 1 only.
        card = _FakeCard(note, did=9)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)
        config = _note_type_config().copy(update={"decks": [1]})
        settings = SmartNotesSettings(note_types=[config], generate_at_review=True)
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(card)
        assert fake.updated == []

    def test_same_show_regeneration_is_guarded(self, monkeypatch):
        # A provider that returns EMPTY text leaves the target empty, so the post-write redraw's
        # re-fire (same nid) would regenerate forever. The single-nid guard must let the first
        # show generate ONCE and skip the immediate re-show.
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        card = _FakeCard(note)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)

        class _CountingService:
            def __init__(self):
                self.calls = 0

            def generate_note(self, config, fields, **kwargs):
                self.calls += 1
                rule = SimpleNamespace(target_field="Def")
                return [(rule, GenerationResult("text", text=""))], [], []

        service = _CountingService()
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        evaluator = ReviewTimeEvaluator(service, lambda: settings)
        evaluator.on_card_shown(card)
        evaluator.on_card_shown(
            card
        )  # the redraw's re-fire equivalent — must NOT regenerate
        assert service.calls == 1

    def test_card_in_deck_scope_is_generated(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        card = _FakeCard(note, did=1)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)
        config = _note_type_config().copy(update={"decks": [1]})
        settings = SmartNotesSettings(note_types=[config], generate_at_review=True)
        ReviewTimeEvaluator(_service(), lambda: settings).on_card_shown(card)
        assert fake.updated == [1]

    def test_a_note_locked_by_the_refresher_waits_for_it(self, monkeypatch):
        # The review-edit refresher holds the note: pre-generating it now would race its write.
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        card = _FakeCard(note)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        locks = NoteLocks()
        locks.try_acquire(1)
        evaluator = ReviewTimeEvaluator(_service(), lambda: settings, locks)
        evaluator.on_card_shown(card)
        assert fake.updated == []

        locks.release(1)
        evaluator.on_card_shown(card)
        assert fake.updated == [1]
        assert 1 not in locks

    def test_a_scheduling_failure_releases_the_shared_lock(self, monkeypatch):
        # Neither callback runs for an op that was never scheduled; a leaked lock would make
        # the refresher wait on this note for the rest of the session.
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        fake = _FakeCompat({1: note}, current=_FakeCard(note))

        def explode(op, **_k):
            raise RuntimeError("scheduling boom")

        fake.run_in_background = explode
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )
        locks = NoteLocks()
        ReviewTimeEvaluator(_service(), lambda: settings, locks).on_card_shown(
            _FakeCard(note)
        )
        assert 1 not in locks

    def test_settings_passed_in_are_used_instead_of_reading_again(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": ""})
        card = _FakeCard(note)
        fake = _FakeCompat({1: note}, current=card)
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_note_type_config()], generate_at_review=True
        )

        def must_not_read():
            raise AssertionError("settings were already read for this show")

        ReviewTimeEvaluator(_service(), must_not_read).on_card_shown(card, settings)
        assert fake.updated == [1]


class _PartlyBrokenLLM(FakeLLMProvider):
    """Generates, except for prompts naming ``BOOM``."""

    def generate_text(self, prompt, **kwargs):
        if "BOOM" in prompt:
            from omnia.core.intelligence.providers import ProviderError

            raise ProviderError("HTTP 401")
        return super().generate_text(prompt, **kwargs)


class TestReviewTimeGenerationRecordsTheStatus:
    """Status rides on a content write; alone, it is not worth redrawing the card."""

    def _config(self, *prompts):
        return SmartNotesNoteTypeConfig(
            note_type="Basic",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(field=name, enabled=True, type="text", prompt=p)
                for name, p in prompts
            ],
        )

    def _show(self, monkeypatch, note, config):
        card = _FakeCard(note)
        fake = _FakeCompat({note.id: note}, current=card)
        _patch(monkeypatch, fake)
        settings = SmartNotesSettings(note_types=[config], generate_at_review=True)
        service = GenerationService(_StubHub(_PartlyBrokenLLM(text="generated")))
        ReviewTimeEvaluator(service, lambda: settings).on_card_shown(card)
        return fake

    def test_a_content_write_carries_the_failed_tag(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Def": "", "Pic": ""})
        note.tags = []
        config = self._config(("Def", "define {{Word}}"), ("Pic", "BOOM {{Word}}"))

        fake = self._show(monkeypatch, note, config)

        assert fake.updated == [1]
        assert note.tags == ["omnia::gen::failed"]

    def test_a_run_that_generated_nothing_writes_nothing(self, monkeypatch):
        note = _FakeNote(1, "Basic", {"Word": "cat", "Pic": ""})
        note.tags = []

        fake = self._show(monkeypatch, note, self._config(("Pic", "BOOM {{Word}}")))

        assert fake.updated == []
        assert note.tags == []
        assert fake.redraws == 0

"""The background refresh of a note type's derived fields, driven with Anki faked out."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DerivedFieldRefresher,
    PendingRefreshes,
)

_PICK = SmartNotesFieldConfig(
    field="Pick",
    type="text",
    enabled=True,
    tools=[FieldToolConfig(tool="cloze", params={"sentence_field": "Synonyms"})],
    depends_on=[FieldDep(field="Synonyms", recompute=True)],
)


def _settings(*rows):
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type="Vocab", base_field="Word", fields=list(rows)
            )
        ]
    )


class _Service:
    """Picks the first listed synonym, as the real picker would."""

    def generate_note(self, config, fields, **_kwargs):
        rule = SimpleNamespace(target_field="Pick")
        first = fields["Synonyms"].split(",")[0].strip()
        return [(rule, GenerationResult("text", text=first))], [], []


class _Notes:
    def __init__(self, notes):
        self._notes = notes

    def read(self, note_id, timeout=None):
        return SimpleNamespace(
            note_id=note_id, fields=dict(self._notes[note_id]), deck_ids=[1]
        )


@pytest.fixture
def anki(monkeypatch):
    """Anki's thread and collection seams, run inline; what was shown and written is kept."""
    seen = SimpleNamespace(tooltips=[], ops=[], retries=[], queries=[])

    def run_in_background(op, *, on_success, on_failure=None, **_kw):
        on_success(op())

    def run_collection_op(op, *, on_success=None, on_failure=None, **_kw):
        seen.ops.append(op)
        on_success(None)

    def find_note_ids(query):
        seen.queries.append(query)
        return [1, 2]

    monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)
    monkeypatch.setattr(anki_compat, "run_on_main", lambda callback: callback())
    monkeypatch.setattr(anki_compat, "run_collection_op", run_collection_op)
    monkeypatch.setattr(anki_compat, "find_note_ids", find_note_ids)
    monkeypatch.setattr(
        anki_compat,
        "show_tooltip",
        lambda text, period_ms=None: seen.tooltips.append(text),
    )
    monkeypatch.setattr(
        anki_compat, "single_shot", lambda ms, callback: seen.retries.append(ms)
    )
    return seen


def _refresher(settings, notes, tracker=None, pending=None):
    refresher = DerivedFieldRefresher(
        lambda: settings,
        _Service(),
        tracker or JobTracker(),
        pending,
        lambda: "learner",
    )
    refresher._notes = _Notes(notes)
    return refresher


class TestARefresh:
    def test_writes_only_the_notes_whose_pick_changed_in_one_op(self, anki):
        notes = {
            1: {"Word": "glad", "Synonyms": "cheerful, glad", "Pick": "glad"},
            2: {"Word": "calm", "Synonyms": "still, quiet", "Pick": "still"},
        }
        tracker = JobTracker()

        started = _refresher(_settings(_PICK), notes, tracker).refresh_note_type(
            "Vocab"
        )

        assert started is True
        assert anki.queries == ['note:"Vocab"']
        assert len(anki.ops) == 1
        writer = anki.ops[0].args[1]
        assert [(c.note_id, c.field) for c in writer._changes] == [(1, "Pick")]
        assert not tracker.active
        assert anki.tooltips  # the learner is told what happened

    def test_a_note_type_with_nothing_derived_does_nothing(self, anki):
        plain = SmartNotesFieldConfig(field="Pick", type="text", enabled=True)

        assert _refresher(_settings(plain), {}).refresh_note_type("Vocab") is False
        assert _refresher(_settings(_PICK), {}).refresh_note_type("Other") is False
        assert anki.ops == [] and anki.queries == []

    def test_waits_for_a_running_batch(self, anki):
        tracker = JobTracker()
        tracker.start(10)

        assert _refresher(_settings(_PICK), {}, tracker).refresh_note_type("Vocab")
        assert anki.retries and anki.queries == []

    def test_after_teardown_it_answers_nothing(self, anki):
        refresher = _refresher(_settings(_PICK), {})
        refresher.teardown()

        assert refresher.refresh_note_type("Vocab") is False


_NOTES = {
    1: {"Word": "glad", "Synonyms": "cheerful, glad", "Pick": "glad"},
    2: {"Word": "calm", "Synonyms": "still, quiet", "Pick": "still"},
}


class _ClosingNotes(_Notes):
    """Reads the first note, then the profile closes (teardown runs on the main thread)."""

    def __init__(self, notes, refresher_box):
        super().__init__(notes)
        self._box = refresher_box
        self.reads = 0

    def read(self, note_id, timeout=None):
        self.reads += 1
        self._box["refresher"].teardown()
        return super().read(note_id, timeout)


class _GoneNotes:
    """A collection that is gone: every read fails the same way."""

    def __init__(self):
        self.reads = 0

    def read(self, note_id, timeout=None):
        self.reads += 1
        raise anki_compat.CollectionClosedError("the collection is closed")


class TestACloseOrAGoneCollection:
    def test_a_close_mid_pass_stops_at_the_next_note_writes_nothing_and_stays_pending(
        self, anki, tmp_path
    ):
        pending = PendingRefreshes(tmp_path)
        tracker = JobTracker()
        refresher = _refresher(_settings(_PICK), _NOTES, tracker, pending)
        notes = _ClosingNotes(_NOTES, {"refresher": refresher})
        refresher._notes = notes

        assert refresher.refresh_note_type("Vocab") is True

        assert notes.reads == 1  # the second note was never read
        assert anki.ops == []  # nothing written on the way out
        assert not tracker.active
        assert pending.of("learner") == ["Vocab"]

    def test_a_gone_collection_ends_the_pass_at_once_with_one_log_line(
        self, anki, tmp_path, caplog
    ):
        pending = PendingRefreshes(tmp_path)
        tracker = JobTracker()
        refresher = _refresher(_settings(_PICK), _NOTES, tracker, pending)
        notes = _GoneNotes()
        refresher._notes = notes

        with caplog.at_level("WARNING"):
            refresher.refresh_note_type("Vocab")

        assert notes.reads == 1
        assert anki.ops == []
        assert not tracker.active
        lines = [
            r for r in caplog.records if "derived refresh stopped" in r.getMessage()
        ]
        assert len(lines) == 1
        assert not [r for r in caplog.records if r.levelname == "ERROR"]
        assert pending.of("learner") == ["Vocab"]

    def test_a_media_write_after_the_collection_closed_stops_the_pass_quietly(
        self, anki, monkeypatch, tmp_path, caplog
    ):
        # TODO 56(a): Anki closed while a follower's voice was being written. The note read
        # fine, then the media write found no collection: one log line, no traceback, nothing
        # written, still pending.
        class _VoiceService:
            def __init__(self):
                self.calls = 0

            def generate_note(self, config, fields, *, materialize, **_kwargs):
                self.calls += 1
                rule = SimpleNamespace(target_field="Pick", audio_tag="")
                materialize(rule, GenerationResult("tts", data=b"x", ext="mp3"))
                return [], [], []

        monkeypatch.setattr(
            anki_compat,
            "main_window",
            lambda: SimpleNamespace(col=None, inMainThread=lambda: True),
        )
        pending = PendingRefreshes(tmp_path)
        tracker = JobTracker()
        refresher = _refresher(_settings(_PICK), _NOTES, tracker, pending)
        service = _VoiceService()
        refresher._service = service

        with caplog.at_level("WARNING"):
            refresher.refresh_note_type("Vocab")

        assert service.calls == 1  # the second note was never tried
        assert anki.ops == []
        assert not tracker.active
        assert [
            r for r in caplog.records if "derived refresh stopped" in r.getMessage()
        ]
        assert not [r for r in caplog.records if r.levelname == "ERROR" or r.exc_info]
        assert pending.of("learner") == ["Vocab"]

    def test_the_learners_stop_writes_what_was_found_and_is_not_rerun(
        self, anki, tmp_path
    ):
        pending = PendingRefreshes(tmp_path)
        tracker = JobTracker()
        refresher = _refresher(_settings(_PICK), _NOTES, tracker, pending)

        class _StoppingNotes(_Notes):
            def read(self, note_id, timeout=None):
                tracker.cancel()  # Stop pressed on the card while the first note is read
                return super().read(note_id, timeout)

        refresher._notes = _StoppingNotes(_NOTES)
        refresher.refresh_note_type("Vocab")

        assert len(anki.ops) == 1
        assert pending.of("learner") == []


class TestARerunAtTheNextLoad:
    def test_an_unfinished_refresh_runs_again_once_and_is_then_crossed_off(
        self, anki, tmp_path
    ):
        pending = PendingRefreshes(tmp_path)
        pending.add("learner", "Vocab")  # the last load's pass was cut short
        refresher = _refresher(_settings(_PICK), _NOTES, None, pending)

        refresher.resume_pending()
        refresher.resume_pending()  # once per load

        assert anki.queries == ['note:"Vocab"']
        assert len(anki.ops) == 1
        assert pending.of("learner") == []

    def test_another_profiles_refresh_is_left_for_it(self, anki, tmp_path):
        pending = PendingRefreshes(tmp_path)
        pending.add("someone", "Vocab")

        _refresher(_settings(_PICK), _NOTES, None, pending).resume_pending()

        assert anki.queries == []
        assert pending.of("someone") == ["Vocab"]

    def test_a_note_type_with_nothing_left_to_refresh_is_crossed_off(
        self, anki, tmp_path
    ):
        pending = PendingRefreshes(tmp_path)
        pending.add("learner", "Gone")

        _refresher(_settings(_PICK), _NOTES, None, pending).resume_pending()

        assert pending.of("learner") == []


class TestSavingAsItGoes:
    """A long pass saves what it found on the way, so being cut short loses little."""

    @pytest.fixture(autouse=True)
    def after_every_note(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.derived import refresher

        monkeypatch.setattr(refresher, "_SAVE_EVERY", 1)

    @staticmethod
    def _both_stale():
        return {
            1: {"Word": "glad", "Synonyms": "cheerful", "Pick": "glad"},
            2: {"Word": "calm", "Synonyms": "still", "Pick": "quiet"},
        }

    @staticmethod
    def _saved(anki):
        return [[c.note_id for c in op.args[1]._changes] for op in anki.ops]

    def test_each_part_is_written_once_and_the_end_waits_for_them(self, anki, tmp_path):
        pending = PendingRefreshes(tmp_path)
        _refresher(
            _settings(_PICK), self._both_stale(), None, pending
        ).refresh_note_type("Vocab")

        assert self._saved(anki) == [[1], [2], []]
        assert pending.of("learner") == []

    def test_a_gone_collection_keeps_what_was_saved_and_stays_pending(
        self, anki, tmp_path
    ):
        class _GoneAtTheSecond(_Notes):
            def read(self, note_id, timeout=None):
                if note_id == 2:
                    raise anki_compat.CollectionClosedError("closed")
                return super().read(note_id, timeout)

        pending = PendingRefreshes(tmp_path)
        refresher = _refresher(_settings(_PICK), {}, None, pending)
        refresher._notes = _GoneAtTheSecond(self._both_stale())

        refresher.refresh_note_type("Vocab")

        assert self._saved(anki) == [[1]]
        assert pending.of("learner") == ["Vocab"]

    def test_a_part_that_could_not_be_saved_keeps_the_refresh_pending(
        self, anki, monkeypatch, tmp_path
    ):
        def run_collection_op(op, *, on_success=None, on_failure=None, **_kw):
            if [c.note_id for c in op.args[1]._changes] == [1]:
                on_failure(RuntimeError("locked"))
            else:
                on_success(None)

        monkeypatch.setattr(anki_compat, "run_collection_op", run_collection_op)
        pending = PendingRefreshes(tmp_path)

        _refresher(
            _settings(_PICK), self._both_stale(), None, pending
        ).refresh_note_type("Vocab")

        assert pending.of("learner") == ["Vocab"]


class TestTrashingWhatWasReplaced:
    """Asking who still names a file reads every note, so it is not done at each save."""

    @pytest.fixture
    def asked(self, monkeypatch):
        asked: list = []
        monkeypatch.setattr(
            anki_compat, "media_still_referenced", lambda names, _col=None: set()
        )
        monkeypatch.setattr(
            anki_compat,
            "trash_media_files",
            lambda names, _col=None: asked.append(names),
        )
        return asked

    @staticmethod
    def _save(found, name, last=False):
        writer = SimpleNamespace(write=lambda _col: "changes", replaced=[name])
        return DerivedFieldRefresher._save(found, writer, last, object())

    def test_the_parts_are_asked_about_together_at_the_end(self, asked):
        found = SimpleNamespace(replaced=[])

        assert self._save(found, "a.mp3") == "changes"
        self._save(found, "b.mp3")
        assert asked == []
        self._save(found, "c.mp3", last=True)

        assert asked == [["a.mp3", "b.mp3", "c.mp3"]]

    def test_a_very_long_pass_asks_on_the_way_too(self, asked, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.derived import refresher

        monkeypatch.setattr(refresher, "_TRASH_EVERY", 2)
        found = SimpleNamespace(replaced=[])
        for name in ("a.mp3", "b.mp3", "c.mp3"):
            self._save(found, name)

        assert asked == [["a.mp3", "b.mp3"]]
        assert found.replaced == ["c.mp3"]

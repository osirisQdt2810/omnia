"""Tests for turning a generation result into the field's HTML."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
)
from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
    CannedService,
)


class TestNoteMaterializer:
    """The memoisation is the load-bearing half of the media-chaining fix.

    Its job is that the filename handed to the generation chain is the one the note ends up
    referencing. `materialize` adds bytes to the media folder and Anki renames on collision, so
    a second call for the same field would return a DIFFERENT name — and a tool that already
    extracted the first one would be pointing at a file the note does not reference.

    The previous version of this suite asserted only that the ENGINE invoked a hand-rolled
    callback once, which was true before the fix as well: the engine reaches that line once per
    rule regardless. These call `note_materializer` itself.
    """

    @staticmethod
    def _rule(field="Audio"):
        from types import SimpleNamespace

        return SimpleNamespace(target_field=field)

    def test_the_same_field_is_written_once_and_answers_the_same(self, monkeypatch):
        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            note_materializer,
        )

        writes: list[str] = []
        monkeypatch.setattr(
            anki_compat,
            "add_media_file",
            lambda name, data: writes.append(name) or name,
        )
        materialize_once = note_materializer(7)
        rule = self._rule()
        result = GenerationResult("tts", data=b"aa", ext="mp3")

        first = materialize_once(rule, result)
        second = materialize_once(rule, result)

        assert first == second
        assert len(writes) == 1, writes

    def test_a_second_field_is_its_own_file(self, monkeypatch):
        # Memoising per NOTE rather than per field would collapse two fields into one clip.
        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            note_materializer,
        )

        writes: list[str] = []
        monkeypatch.setattr(
            anki_compat,
            "add_media_file",
            lambda name, data: writes.append(name) or name,
        )
        materialize_once = note_materializer(7)
        result = GenerationResult("tts", data=b"aa", ext="mp3")

        a = materialize_once(self._rule("Audio"), result)
        b = materialize_once(self._rule("Example"), result)

        assert a != b
        assert len(writes) == 2, writes

    def test_generation_and_the_write_share_one_materializer(self):
        """The regression the reviewer showed stays green without this.

        Swapping `outcome.materialize(...)` for a fresh `note_materializer(outcome.nid)(...)`
        at the write passes every other test in the suite while restoring the bug in its worse
        form — a second media write under a renamed file. Only identity catches that.
        """
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        service = CannedService()
        settings = SmartNotesSettings(note_types=[])
        generator = BatchGenerator(service, settings)
        plan = batch_module.item.NotePlan(
            nid=7,
            config=SmartNotesNoteTypeConfig(note_type="T", base_field="Front"),
            fields={"Front": "x"},
        )

        outcomes = generator._run_cohort([plan], force_overwrite=False)

        assert service.materializers == [outcomes[0].materialize]

    def test_the_write_reuses_the_generation_materializer(self, monkeypatch):
        """Catches the swap the identity test above cannot see.

        Replacing `outcome.materialize(...)` at the write with a FRESH
        `note_materializer(outcome.nid)(...)` leaves every other test green while restoring the
        bug in its worse form: the same bytes added a second time, Anki renaming on collision,
        and the filename a tool already extracted pointing at a file the note does not
        reference. Counting the media writes across generation AND the write is what sees it.
        """
        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        writes: list[str] = []
        monkeypatch.setattr(
            anki_compat,
            "add_media_file",
            lambda name, data: writes.append(name) or name,
        )
        note: dict[str, str] = {"Audio": ""}
        monkeypatch.setattr(anki_compat, "get_note", lambda nid: note)
        monkeypatch.setattr(anki_compat, "update_note", lambda n: None)

        materialize_once = batch_module.note_materializer(7)
        rule = self._rule("Audio")
        result = GenerationResult("tts", data=b"aa", ext="mp3")
        during_generation = materialize_once(rule, result)  # what the chain saw

        outcome = batch_module.item.NoteOutcome(
            7, materialize=materialize_once, results=[(rule, result)]
        )
        settings = SmartNotesSettings(note_types=[])
        BatchGenerator(object(), settings)._writes._prepare_note(
            outcome, counted_as_processed=True
        )

        assert (
            len(writes) == 1
        ), writes  # generation wrote it; the write must not write again
        assert note["Audio"] == during_generation  # and must agree on the name

    def test_a_text_result_needs_no_materializer_at_all(self):
        """A note of pure text must not be punished for carrying no materializer.

        The first version of `_unmaterialized` raised for ANY kind, so an outcome built without
        one — every default construction, including the three helpers in this file — turned a
        perfectly writable text result into a note swallowed by the broad `except Exception`,
        written nowhere, and counted as FAILED. That is the same "no output, no error" shape
        this change set out to remove, one layer down.
        """
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.item import (
            _unmaterialized,
        )

        assert (
            _unmaterialized(self._rule(), GenerationResult("text", text="hello"))
            == "hello"
        )
        assert _unmaterialized(self._rule(), GenerationResult("text", text=None)) == ""

    def test_media_without_a_materializer_still_refuses(self):
        # Bytes with nowhere to store them is a real bug; silence there would hide it.
        import pytest as _pytest

        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.item import (
            _unmaterialized,
        )

        with _pytest.raises(RuntimeError, match="no materializer"):
            _unmaterialized(self._rule(), GenerationResult("tts", data=b"x", ext="mp3"))


class TestAudioTag:
    """A tts row with ``audio_tag="html5"`` writes an ``<audio>`` element (ADR-102)."""

    @staticmethod
    def _materialize(monkeypatch, audio_tag="", kind="tts"):
        from types import SimpleNamespace

        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.materializer import (
            materialize,
        )

        monkeypatch.setattr(anki_compat, "add_media_file", lambda name, data: name)
        rule = SimpleNamespace(target_field="Word (audio)", audio_tag=audio_tag)
        ext = "mp3" if kind == "tts" else "png"
        return materialize(7, rule, GenerationResult(kind, data=b"a", ext=ext))

    def test_html5_writes_an_audio_element(self, monkeypatch):
        assert self._materialize(monkeypatch, "html5") == (
            '<audio src="omnia-7-Word (audio).mp3" preload="none"></audio>'
        )

    def test_the_default_stays_a_sound_tag(self, monkeypatch):
        assert self._materialize(monkeypatch) == "[sound:omnia-7-Word (audio).mp3]"

    def test_an_image_is_unchanged(self, monkeypatch):
        assert self._materialize(monkeypatch, "html5", kind="image") == (
            '<img src="omnia-7-Word (audio).png">'
        )


class TestOneClipPerItem:
    """A per-item tts result is written as one file per clip, its tags in the items' order."""

    @staticmethod
    def _write(monkeypatch, audio_tag=""):
        from types import SimpleNamespace

        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.materializer import (
            materialize,
        )

        written: list = []
        monkeypatch.setattr(
            anki_compat,
            "add_media_file",
            lambda name, data: written.append((name, data)) or name,
        )
        rule = SimpleNamespace(target_field="Parts audio", audio_tag=audio_tag)
        result = GenerationResult("tts", data=b"a", ext="mp3", clips=(b"a", b"b"))
        return materialize(7, rule, result), written

    def test_html5_clips_one_element_each(self, monkeypatch):
        value, written = self._write(monkeypatch, "html5")

        assert written == [
            ("omnia-7-Parts audio-1.mp3", b"a"),
            ("omnia-7-Parts audio-2.mp3", b"b"),
        ]
        assert value.count("<audio") == 2
        assert value.index("audio-1.mp3") < value.index("audio-2.mp3")

    def test_sound_tags_by_default(self, monkeypatch):
        value, _written = self._write(monkeypatch)

        assert value == (
            "[sound:omnia-7-Parts audio-1.mp3][sound:omnia-7-Parts audio-2.mp3]"
        )

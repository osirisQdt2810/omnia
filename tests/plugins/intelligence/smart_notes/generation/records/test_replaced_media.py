"""``ReplacedMedia``: every path that writes a field again trashes the clip it replaced."""

from __future__ import annotations

import contextlib
import sys
from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.engine import GenerationResult
from omnia.plugins.intelligence.smart_notes.generation import field_menu
from omnia.plugins.intelligence.smart_notes.generation.editor import (
    EditorGeneration,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    StatusRecorder,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
    NoteLocks,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import NoteAccess
from omnia.plugins.intelligence.smart_notes.generation.review import ReviewTimeEvaluator

OLD = "[sound:omnia-1-Say-old.mp3]"
NEW = "[sound:omnia-1-Say-new.mp3]"


class _Note(dict):
    id = 1
    tags: list = []


@pytest.fixture
def anki(monkeypatch):
    """A collection of one note, and what was written and trashed, in order."""
    seen = SimpleNamespace(note=_Note(Say=OLD), did=[], still=set())
    fakes = {
        "get_note": lambda nid, col=None: seen.note,
        "update_note": lambda note, col=None: seen.did.append(("write", note["Say"])),
        "media_still_referenced": lambda names, col=None: set(names) & seen.still,
        "trash_media_files": lambda names, col=None: seen.did.append(("trash", names)),
        "redraw_reviewer_if_showing": lambda nid: None,
        "run_on_main": lambda work: work(),
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(anki_compat, name, fake)
    return seen


def _run():
    rule = SimpleNamespace(target_field="Say")
    writer = GeneratedNoteWriter(StatusRecorder())
    result = GenerationResult(kind="tts", data=b"x", ext="mp3")
    return [(rule, result)], (lambda _rule, _result: NEW), writer


class TestBetween:
    def test_only_our_files_the_field_stopped_naming_each_once(self):
        before = f"{OLD}{OLD}{NEW}[sound:mine.mp3]"
        assert ReplacedMedia.between(before, NEW) == ["omnia-1-Say-old.mp3"]


class TestTrash:
    def test_a_file_a_note_still_names_stays(self, anki):
        anki.still = {"a.mp3"}
        ReplacedMedia.trash(["a.mp3", "b.mp3", "b.mp3"])
        assert anki.did == [("trash", ["b.mp3"])]

    def test_nothing_replaced_asks_nothing(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "media_still_referenced", None)
        ReplacedMedia.trash([])

    def test_a_trash_that_fails_never_reaches_the_caller(self, monkeypatch, anki):
        monkeypatch.setattr(anki_compat, "media_still_referenced", None)
        ReplacedMedia.trash(["a.mp3"])
        assert anki.did == []


class TestEveryPathThatWritesOneNote:
    """The write first, then the old clip: a failed write still needs its file."""

    AFTER = [("write", NEW), ("trash", ["omnia-1-Say-old.mp3"])]

    def test_generating_a_field_again(self, anki):
        results, materialize, writer = _run()
        NoteAccess().write_back(
            SimpleNamespace(note_id=1, marks=None),
            results,
            materialize,
            writer,
            GenerationStatus.of({}, {}),
            status_alone=False,
        )
        assert anki.did == self.AFTER

    def test_during_a_review(self, anki):
        results, materialize, writer = _run()
        evaluator = ReviewTimeEvaluator.__new__(ReviewTimeEvaluator)
        evaluator._locks = NoteLocks()
        evaluator._apply(1, results, materialize, writer, GenerationStatus.of({}, {}))
        assert anki.did == self.AFTER

    def test_in_the_editor(self, anki, monkeypatch):
        quiet = {"tooltip": lambda *_a: None, "showWarning": lambda *_a: None}
        monkeypatch.setitem(sys.modules, "aqt.utils", SimpleNamespace(**quiet))
        results, materialize, writer = _run()
        button = EditorGeneration.__new__(EditorGeneration)
        monkeypatch.setattr(button, "_reload_editor", lambda _e: None, raising=False)
        button._apply(
            SimpleNamespace(web=None),
            anki.note,
            results,
            materialize,
            writer,
            GenerationStatus.of({}, {}),
        )
        assert anki.did == self.AFTER

    def test_with_a_prompt_of_its_own(self, anki, monkeypatch):
        dialog = SimpleNamespace(
            CustomPromptDialog=lambda *_a, on_save, **_k: on_save(NEW)
        )
        monkeypatch.setitem(
            sys.modules, "omnia.gui.intelligence.smart_notes.prompt", dialog
        )
        with contextlib.suppress(AttributeError):  # the stand-in dialog has no exec()
            field_menu._open_custom_prompt(
                SimpleNamespace(providers=None),
                SimpleNamespace(),
                anki.note,
                "Basic",
                ["Say"],
                "Say",
                "tts",
            )
        assert anki.did == self.AFTER

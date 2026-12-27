"""The scenes that lack something, and the only fields ever written, in a real collection."""

from __future__ import annotations

import pytest
from anki.errors import NotFoundError

from omnia.plugins.samples.sample.movie_listening.quiz.completing import OlderScenes

_LINES = (
    "0:02.0 - 0:03.2 | You're packing the lamp? | Đèn à?<br>"
    "0:04.6 - 0:06.5 | It's the only thing he left us. | Thứ duy nhất.<br>"
    "0:28.6 - 0:31.3 | Fine. But you're carrying it down the stairs. | Thôi được."
)
_FIELDS = {
    "ID": "harbour-light-00201",
    "Film": "Harbour Light",
    "Scene": "4 / 18 | The lamp stays here | Nora and Theo pack.",
    "Lines": _LINES,
    "Words": "0:02.0 = 0 30 60 90",
    "Notes": "<b>mine</b>&nbsp;",
    "IPA": "",
    "Quiz": "",
    "Talk": "<br>",
}
_NEW = {"IPA": "a", "Quiz": "b", "Talk": "c"}


class _Note(dict):
    def __init__(self, note_id, note_type, fields):
        super().__init__(fields)
        self.id, self.type = note_id, note_type


class _Collection:
    """What :class:`OlderScenes` uses of Anki's collection: a note is a copy until it is saved."""

    def __init__(self):
        self.notes, self.steps, self.saved = {}, [], []

    def add(self, note_type="Film", **fields):
        names = [*_FIELDS][:6] if note_type == "Old Film" else [*_FIELDS]
        values = {**_FIELDS, **fields}
        note = _Note(
            len(self.notes) + 1, note_type, {name: values[name] for name in names}
        )
        self.notes[note.id] = note
        return note.id

    def find_notes(self, query):
        return [n.id for n in self.notes.values() if query == f'"note:{n.type}"']

    def get_note(self, note_id):
        note = self.notes.get(note_id)
        if note is None:
            raise NotFoundError(note_id)
        return _Note(note.id, note.type, note)

    def update_notes(self, notes):
        self.saved.append([note.id for note in notes])
        self.notes.update({note.id: note for note in notes})

    def add_custom_undo_entry(self, label):
        self.steps.append(label)
        return 3

    def merge_undo_entries(self, step):
        return f"changes {step}"


@pytest.fixture
def col():
    return _Collection()


class TestWhatIsLacking:
    def test_a_scene_added_before_lacks_all_three(self, col):
        col.add()

        [scene] = OlderScenes(["Film"]).lacking(col)

        assert scene.lacks == {"IPA", "Quiz", "Talk"} and scene.asks
        assert (scene.film, scene.text.title) == (
            "Harbour Light",
            "The lamp stays here",
        )
        assert scene.text.about == "Nora and Theo pack." and len(scene.text.lines) == 3

    def test_a_whole_scene_and_one_of_another_note_type_are_left_alone(self, col):
        col.add(**_NEW)
        col.add("Old Film")

        assert OlderScenes(["Film"]).lacking(col) == []
        assert OlderScenes(["Old Film"]).lacking(col) == [], "it has no such fields"

    def test_a_scene_that_says_little_lacks_no_questions(self, col):
        col.add(IPA="a", Lines="0:02.0 - 0:03.2 | Hello. | Chào.")

        assert OlderScenes(["Film"]).lacking(col) == []

    def test_a_scene_nobody_named(self, col):
        col.add(Scene="4 / 18")

        [scene] = OlderScenes(["Film"]).lacking(col)

        assert scene.text.title == "" and scene.text.about == ""


class TestTheWrite:
    def test_only_empty_fields_are_filled_and_the_rest_stays_byte_for_byte(self, col):
        note = col.add(Quiz="mine")
        before = dict(col.notes[note])

        OlderScenes(["Film"]).write(col, {note: {**_NEW, "Lines": "x"}})

        assert dict(col.notes[note]) == {**before, "IPA": "a", "Talk": "c"}

    def test_all_of_it_is_one_undo_step(self, col):
        notes = [col.add(), col.add(ID="harbour-light-00300")]

        changes = OlderScenes(["Film"]).write(col, dict.fromkeys(notes, _NEW))

        assert changes == "changes 3" and col.steps == ["Complete older scenes"]
        assert col.saved == [notes]

    def test_a_note_with_nothing_to_fill_or_gone_is_not_saved(self, col):
        OlderScenes(["Film"]).write(col, {col.add(**_NEW): _NEW, 123: _NEW})

        assert col.saved == []

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo
from omnia.plugins.samples.sample.movie_listening.add_film.checking import (
    Finding,
    SceneReport,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import (
    FilmNotes,
    deck_of,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    MODEL,
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class _Collection:
    """What :class:`FilmNotes` uses of Anki's collection."""

    def __init__(self):
        self.added, self.files, self.steps = [], [], []
        self.models = self.decks = self.media = self

    def by_name(self, name):
        return {"name": name}

    def id(self, name, create=True):
        self.deck = name
        return 7

    def add_file(self, path):
        self.files.append(Path(path).name)
        # Anki renames a file whose name is taken by other bytes.
        return Path(path).name.replace(".webm", "-1.webm")

    def new_note(self, _model):
        return {}

    def add_note(self, note, deck_id):
        self.added.append((note, deck_id))

    def add_custom_undo_entry(self, label):
        self.steps.append(label)
        return 3

    def merge_undo_entries(self, step):
        return f"changes {step}"


@pytest.fixture
def draft(tmp_path):
    request = FilmRequest(
        FilmInfo(tmp_path / "f.mp4", 100),
        "Tom & Co",
        1,
        LineSource(MODEL),
        LineSource(MODEL),
    )
    scenes = []
    for number, start in enumerate((20.4, 95.0), 1):
        clip = tmp_path / f"mv-tom-co-{int(start):05d}.webm"
        clip.write_bytes(b"x" * 2_000_000)
        report = SceneReport((Finding(Text("listen", "nghe"), 0),))
        scene = Scene(start, start + 9, (line(start + 1, start + 2, "Hello there"),))
        scenes.append(DraftScene(number, scene, clip, report))
    return FilmDraft(request, tmp_path, "Lines written by x", scenes)


class TestWrite:
    def test_each_scene_is_a_note_in_the_films_deck_as_one_step(
        self, draft, monkeypatch
    ):
        notes, col = FilmNotes("Movie Listening"), _Collection()
        monkeypatch.setattr(notes, "known", lambda _slug, _col=None: set())

        changes = notes.write(col, draft, draft.scenes)

        assert changes == "changes 3" and notes.added == 2
        assert col.deck == "Movie Listening::Tom & Co"
        note, deck = col.added[0]
        assert deck == 7 and note["ID"] == "tom-co-00020"
        assert note["Clip"].startswith('<video src="mv-tom-co-00020-1.webm"')
        assert note["Film"] == "Tom &amp; Co" and note["Scene"] == "1 / 2"
        assert note["Lines"] == "0:01.0 - 0:02.0 | Hello there"
        assert note["Check"] == "1: listen" and note["Starts at"] == "0:20"

    def test_a_scene_added_before_is_left_as_it_is(self, draft, monkeypatch):
        notes, col = FilmNotes("Movie Listening"), _Collection()
        monkeypatch.setattr(notes, "known", lambda _slug, _col=None: {"tom-co-00020"})

        notes.write(col, draft, draft.scenes)

        assert notes.added == 1 and len(col.files) == 1

    def test_the_weight_is_the_clips_own(self, draft):
        assert draft.megabytes == pytest.approx(4)
        assert draft.weight(draft.scenes[:1]) == pytest.approx(2)


class TestNames:
    def test_a_films_own_colons_make_no_subdeck(self):
        assert deck_of("Alien::Two") == "Movie Listening::Alien - Two"
        assert deck_of("Alien: Two") == "Movie Listening::Alien: Two"

    def test_sound_alone_is_an_audio_element(self):
        assert FilmNotes.clip_html("a b.mp3").startswith('<audio src="a b.mp3"')

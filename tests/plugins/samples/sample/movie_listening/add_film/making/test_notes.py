from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmInfo,
    FilmTrack,
)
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
from omnia.plugins.samples.sample.movie_listening.scene.fields import SceneTalk
from omnia.plugins.samples.sample.movie_listening.scene.writing import Asked
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class _Note(dict):
    """A note with one card in deck ``did``, borrowed from ``odid`` by a filtered deck."""

    def __init__(self, note_id, did, odid=0):
        super().__init__(ID=note_id)
        self._card = SimpleNamespace(did=did, odid=odid)

    def cards(self):
        return [self._card]


class _Collection:
    """What :class:`FilmNotes` uses of Anki's collection.

    Args:
        there: The notes it has already; a search finds them all, as Anki's finds
            ``alien-two-00020`` for ``alien-*``.
        decks: Its decks, by id.
    """

    def __init__(self, there=(), decks=None):
        self.added, self.files, self.steps = [], [], []
        self.there, self.names = list(there), decks or {}
        self.models = self.decks = self.media = self
        self.fields = ("IPA", "Quiz", "Talk")

    def find_notes(self, _query):
        return range(len(self.there))

    def get_note(self, index):
        return self.there[index]

    def name_if_exists(self, deck_id):
        return self.names.get(deck_id)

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
        return dict.fromkeys(self.fields, "")

    def add_notes(self, requests):
        """All at once: added one by one, a long list pushes the undo step out."""
        assert not self.added
        self.added = [(request.note, request.deck_id) for request in requests]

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
    def test_each_scene_is_a_note_in_the_films_deck_as_one_step(self, draft):
        notes, col = FilmNotes("Movie Listening"), _Collection()

        changes = notes.write(col, draft, draft.scenes)

        assert changes == "changes 3" and notes.added == 2
        assert col.deck == "Movie Listening::Tom & Co"
        note, deck = col.added[0]
        assert deck == 7 and note["ID"] == "tom-co-00020"
        assert note["Clip"].startswith('<video src="mv-tom-co-00020-1.webm"')
        assert note["Film"] == "Tom &amp; Co" and note["Scene"] == "1 / 2"
        assert note["Lines"] == "0:01.0 - 0:02.0 | Hello there"
        assert note["Check"] == "1: listen" and note["Starts at"] == "0:20"

    @pytest.mark.parametrize("talk", [True, False])
    def test_a_podcasts_part_says_so_to_its_card(self, draft, tmp_path, talk):
        """A film whose sound alone was kept is still a film: it draws no wave."""
        clip = tmp_path / "part.mp3"
        clip.write_bytes(b"x")
        sound = (FilmTrack(1, "audio"),)
        film = FilmInfo(tmp_path / "f.mp4", 100, 0, 640, 360, sound)
        episode = FilmInfo(tmp_path / "f.m4a", 100, tracks=sound)
        request = replace(draft.request, film=episode if talk else film)
        col, parts = _Collection(), [replace(draft.scenes[0], clip=clip)]

        FilmNotes("Movie Listening").write(
            col, replace(draft, request=request, scenes=parts), parts
        )

        clip_field = col.added[0][0]["Clip"]
        assert clip_field.startswith("<audio ")
        assert ('data-kind="podcast"' in clip_field) is talk

    def test_it_says_how_the_words_are_said_and_what_to_ask(self, draft):
        asked = Asked(talk=SceneTalk("Why?"))
        parts = [replace(draft.scenes[0], asked=asked)]
        new, old = _Collection(), _Collection()
        old.fields = ()

        for col in (new, old):
            FilmNotes("Movie Listening").write(col, draft, parts)

        note = new.added[0][0]
        assert "həˈloʊ" in note["IPA"] and note["Talk"] == "Why?"
        assert "IPA" not in old.added[0][0], "the note type of an older version"

    def test_a_named_scene_says_where_we_are_beside_its_number(self, draft):
        first = draft.scenes[0]
        scene = replace(first.scene, title="At the door", about="Tom & Jo meet.")

        fields = FilmNotes.fields(draft, replace(first, scene=scene))

        assert fields["Scene"] == "1 / 2 | At the door | Tom &amp; Jo meet."

    def test_a_scene_added_before_is_left_as_it_is_and_new_ones_join_it(self, draft):
        # Wherever its deck is now: not under the parent the settings name today.
        notes = FilmNotes("Movie Listening", "English::Films")
        col = _Collection([_Note("tom-co-00020", 5)], {5: "Later::Tom"})

        notes.write(col, draft, draft.scenes)

        assert notes.added == 1 and len(col.files) == 1
        assert col.deck == "Later::Tom"

    def test_a_new_film_goes_under_the_deck_chosen(self, draft):
        col = _Collection()

        FilmNotes("Movie Listening", "English::Films").write(col, draft, draft.scenes)

        assert col.deck == "English::Films::Tom & Co"

    def test_the_weight_is_the_clips_own(self, draft):
        assert draft.megabytes == pytest.approx(4)
        assert draft.weight(draft.scenes[:1]) == pytest.approx(2)


class TestTheDeckOfAFilm:
    def test_it_is_where_most_of_its_scenes_are(self):
        there = [_Note("alien-00001", 1), _Note("alien-00050", 2)]
        there.append(_Note("alien-00090", 2))
        col = _Collection(there, {1: "A", 2: "B"})

        assert FilmNotes("Movie Listening").deck("Alien", col) == "B"

    def test_a_scene_in_a_filtered_deck_counts_for_its_own(self):
        col = _Collection([_Note("alien-00001", 9, odid=2)], {2: "B", 9: "Cram"})

        assert FilmNotes("Movie Listening").deck("Alien", col) == "B"

    def test_a_film_whose_name_goes_on_from_this_one_is_another_film(self):
        notes = FilmNotes("Movie Listening", "Films")
        col = _Collection([_Note("alien-two-00020", 2)], {2: "B"})

        assert notes.deck("Alien", col) == "Films::Alien"
        assert notes.known("alien", col) == set()
        assert notes.known("alien-two", col) == {"alien-two-00020"}


class TestNames:
    @pytest.mark.parametrize(
        ("parent", "deck"),
        [
            ("", "Movie Listening::Alien - Two"),
            ("  ", "Movie Listening::Alien - Two"),
            ("English::Films", "English::Films::Alien - Two"),
        ],
    )
    def test_the_parent_is_the_one_chosen(self, parent, deck):
        assert deck_of("Alien::Two", parent) == deck

    def test_a_films_own_colons_make_no_subdeck(self):
        assert deck_of("Alien::Two") == "Movie Listening::Alien - Two"
        assert deck_of("Alien: Two") == "Movie Listening::Alien: Two"

    def test_sound_alone_is_an_audio_element(self):
        assert FilmNotes.clip_html("a b.mp3").startswith('<audio src="a b.mp3"')

    def test_a_podcasts_says_so_to_its_card(self):
        assert 'data-kind="podcast"' in FilmNotes.clip_html("a.mp3", talk=True)
        assert "data-kind" not in FilmNotes.clip_html("a.mp3")

"""What the windows that make notes find in the guides' pictures: every file is there and reads."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.config import (
    AddTapesSettings,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.service import (
    AddTapesService,
)
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    AddFilmNoteType,
    AddFilmSettings,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
    AddFilmService,
)
from omnia.plugins.samples.sample.scope import FeatureScope
from scripts.dev.guide_shots.driver.fakes.making import CannedFilms, CannedTapes
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (
    OldLine,
    old_tape,
)


@pytest.fixture
def films() -> CannedFilms:
    scope = FeatureScope(AddFilmSettings(), {"Films": AddFilmNoteType(enabled=True)})
    return CannedFilms(AddFilmService(SimpleNamespace(), scope))


def _made(films: CannedFilms, name: str):
    """The film ``name`` as probed, and its draft."""
    found: list = []
    films.probe(films.file(name), found.append, found.append)
    info = found[0]
    films.make(SimpleNamespace(talk=info.video < 0), on_done=found.append)
    return info, found[1]


class TestAFilm:
    def test_its_scenes_have_stills_and_some_have_a_line_to_look_at(self, films):
        info, draft = _made(films, "film")

        assert info.path.name == "Tears of Steel.mkv" and info.subtitles
        assert all(scene.still.stat().st_size > 1000 for scene in draft.scenes)
        assert sum(scene.report.flagged for scene in draft.scenes) == 2
        assert 5 < draft.megabytes < 10
        draft.discard()

    def test_the_strip_and_the_large_one(self, films):
        told: list = []
        films.stills(
            None, 8, on_still=lambda n, _: told.append(n), on_large=told.append
        )

        assert told[:8] == list(range(8)) and told[8][:2] == b"\xff\xd8"


class TestAnEpisode:
    def test_it_has_a_wave_and_no_stills(self, films):
        info, draft = _made(films, "episode")
        waves: list = []
        films.waves([Path("a"), Path("b")], 32, waves.extend)

        assert info.video < 0 and not any(s.still.exists() for s in draft.scenes)
        assert [len(wave) for wave in waves] == [32, 32] and waves[0] != waves[1]
        draft.discard()


class TestTapes:
    def test_the_lines_the_file_names_are_heard_otherwise(self):
        tapes = CannedTapes(
            AddTapesService(SimpleNamespace(), FeatureScope(AddTapesSettings(), {}))
        )
        lines = (
            OldLine("A", "She's reading."),
            OldLine("B", "Customers are waiting for their cofee."),
        )
        made: list = []
        tapes.make([old_tape(1, lines=lines)], on_done=made.append)

        [tape] = made[0].ready
        assert [line.heard for line in tape.doubts] == [
            "Customers are waiting for their coffee."
        ]
        made[0].discard()

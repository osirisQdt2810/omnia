"""What a film brings for its lines, and which of it is chosen for the learner."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.movie_listening.add_film.options import (  # isort: skip
    LineOptions,
    Option,
    Options,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (  # isort: skip
    FILE,
    MODEL,
    NONE,
    TRACK,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (  # isort: skip
    ENGLISH,
    OTHER,
    VIETNAMESE,
    FoundSubtitle,
)


def _found(*languages: str) -> list[FoundSubtitle]:
    return [
        FoundSubtitle(LineSource(TRACK, track=n), language, f"track {n}")
        for n, language in enumerate(languages)
    ]


class TestOptions:
    def test_the_first_is_chosen_and_only_what_is_there_can_be(self):
        options = Options([Option("a", "A", "", 1), Option("b", "B", "", 2)], "gone")
        assert options.value == 1

        options.choose("b")
        options.choose("gone")
        assert (options.chosen, options.value) == ("b", 2)

    def test_none_to_choose(self):
        assert Options([]).value is None


class TestEnglish:
    def test_an_english_subtitle_is_chosen(self):
        options = LineOptions.english(_found(VIETNAMESE, OTHER, ENGLISH))

        assert options.value == LineSource(TRACK, track=2) and options.by_subtitle
        # The one in a language nobody could tell is offered too, the Vietnamese one is not.
        assert len(options) == 3

    @pytest.mark.parametrize("languages", [(), (OTHER,), (VIETNAMESE,)])
    def test_without_one_a_model_listens(self, languages):
        options = LineOptions.english(_found(*languages))

        assert options.value.kind == MODEL and not options.by_subtitle


class TestVietnamese:
    def test_a_subtitle_then_a_model_then_none(self):
        assert LineOptions.vietnamese(_found(VIETNAMESE), translates=True).by_subtitle
        assert LineOptions.vietnamese([], translates=True).value.kind == MODEL

        none = LineOptions.vietnamese([], translates=False)
        assert none.value.kind == NONE and not none.by_subtitle


class TestAFilePicked:
    def test_it_goes_first_and_is_chosen_and_the_same_one_stands_once(self):
        options = LineOptions.english([])
        options.pick(Path("a.srt"))
        options.pick(Path("b.srt"))
        options.pick(Path("a.srt"))

        assert options.value == LineSource(FILE, path=Path("a.srt"))
        hints = [option["hint"] for option in options.payload()["options"]]
        assert hints == ["a.srt", "b.srt", ""]

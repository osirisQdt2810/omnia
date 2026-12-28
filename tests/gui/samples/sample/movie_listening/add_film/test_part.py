"""The part of a film: typed times, handles, five minutes to try, and what it comes to."""

from __future__ import annotations

import pytest

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.movie_listening.add_film.part import (  # isort: skip
    Estimate,
    FilmPart,
    seconds_of,
)
from omnia.plugins.samples.sample.movie_listening.add_film.config import (  # isort: skip
    CLEAR,
    SMALL,
    SOUND,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (  # isort: skip
    FilmLine,
)


class TestSecondsOf:
    @pytest.mark.parametrize(
        ("typed", "seconds"),
        [("45", 45), ("12:30", 750), (" 1:05:00 ", 3900), ("0:01.5", 1.5)],
    )
    def test_a_time_as_it_is_typed(self, typed, seconds):
        assert seconds_of(typed) == seconds

    @pytest.mark.parametrize(
        "typed", ["", "  ", "soon", "1:2:3:4", "-5", "1:", "nan", "inf"]
    )
    def test_anything_else_is_none(self, typed):
        assert seconds_of(typed) is None


class TestFilmPart:
    def test_it_begins_as_the_whole_film(self):
        part = FilmPart(1200)

        assert (part.start, part.end, part.whole, part.problem()) == (0, None, True, "")

    def test_typed_times_and_none_typed_for_the_films_own(self):
        part = FilmPart(1200)
        part.type("from", "2:00")
        part.type("to", "17:30")
        assert (part.start, part.end, part.length) == (120, 1050, 930)

        part.type("to", " ")
        assert part.end is None

    def test_what_is_no_time_is_kept_as_typed_until_it_is_put_right(self):
        part = FilmPart(1200)
        part.type("from", "soon")

        assert "12:30" in part.problem()
        assert part.payload()["from"] == "soon" and part.payload()["wrong"] == ["from"]

        part.put("from", 60)
        assert part.problem() == "" and part.payload()["from"] == "1:00"

    def test_a_part_that_ends_before_it_starts(self):
        part = FilmPart(1200)
        part.type("from", "10:00")
        part.type("to", "5:00")

        assert part.problem() == "The part ends before it starts." and part.length == 0

    def test_a_handle_stays_in_the_film(self):
        part = FilmPart(1200)
        part.put("from", -4)
        part.put("to", 5000)

        assert part.whole

    def test_five_minutes_to_try_begin_after_the_titles(self):
        part = FilmPart(6000)
        part.try_first()
        assert (part.start, part.end) == (600, 900)

        part.all()
        assert part.whole

    def test_a_short_film_is_not_tried_first(self):
        assert (
            not FilmPart(300).payload()["can_try"]
            and FilmPart(900).payload()["can_try"]
        )


def _line(start, end, text="Shall we go down there now?"):
    return FilmLine(start, end, text)


class TestEstimate:
    def test_by_its_length_while_nobody_has_read_the_lines(self):
        estimate = Estimate(FilmPart(6000), talk=False)

        assert 80 <= estimate.scenes <= 130
        assert [estimate.megabytes(p) for p in (SMALL, CLEAR, SOUND)] == [150, 225, 22]

    def test_a_podcast_is_talk_from_end_to_end(self):
        estimate = Estimate(FilmPart(1800), talk=True)

        assert estimate.scenes == 40 and estimate.megabytes(SMALL) == 9

    def test_with_the_lines_the_scenes_are_those_that_will_be_cut(self):
        lines = [_line(10, 20), _line(300, 310), _line(900, 910)]
        part = FilmPart(1200)
        assert Estimate(part, talk=False, lines=lines).scenes == 3

        part.type("from", "4:00")
        part.type("to", "10:00")
        assert Estimate(part, talk=False, lines=lines).scenes == 1

        part.type("from", "8:00")
        assert Estimate(part, talk=False, lines=lines).scenes == 0

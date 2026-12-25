from __future__ import annotations

import pytest

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.movie_listening.add_film.choices import (  # isort: skip
    seconds_of,
)


class TestSecondsOf:
    @pytest.mark.parametrize(
        ("typed", "seconds"),
        [("45", 45), ("12:30", 750), (" 1:05:00 ", 3900), ("0:01.5", 1.5)],
    )
    def test_a_time_as_it_is_typed(self, typed, seconds):
        assert seconds_of(typed) == seconds

    @pytest.mark.parametrize("typed", ["", "  ", "soon", "1:2:3:4", "-5", "1:"])
    def test_anything_else_is_none(self, typed):
        assert seconds_of(typed) is None

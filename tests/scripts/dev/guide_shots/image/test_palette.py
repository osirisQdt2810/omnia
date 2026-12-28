"""A picture with photographs in it, redrawn with few colours."""

from __future__ import annotations

import pytest

from scripts.dev.guide_shots.image import FewColours

INK, PAPER = b"\x2b\x0d\x14", b"\xfb\xe3\xb4"


def _photo(pixels: int) -> bytes:
    return b"".join(
        bytes((n * 7 % 256, n * 13 % 256, n * 29 % 256)) for n in range(pixels)
    )


def _colours(rgb: bytes) -> set[bytes]:
    return {rgb[at : at + 3] for at in range(0, len(rgb), 3)}


class TestFewColours:
    def test_a_photograph_is_gathered_and_the_interface_around_it_stays(self):
        flat = (INK * 4 + PAPER) * 300
        drawn = FewColours(16).redraw(flat + _photo(900))

        assert len(_colours(drawn)) <= 16 and len(drawn) == len(flat) + 2700
        assert drawn[: len(flat)] == flat

    def test_few_enough_colours_are_left_alone(self):
        assert FewColours(2).redraw(INK + PAPER + INK) == INK + PAPER + INK

    def test_the_same_pixels_give_the_same_picture(self):
        assert FewColours(24).redraw(_photo(700)) == FewColours(24).redraw(_photo(700))

    def test_a_colour_becomes_one_near_it(self):
        photo = _photo(600)
        drawn = FewColours(64).redraw(photo)
        off = [abs(a - b) for a, b in zip(photo, drawn, strict=True)]

        assert sum(off) / len(off) < 25

    @pytest.mark.parametrize("colours", [0, 1, 257])
    def test_a_palette_has_its_limits(self, colours):
        with pytest.raises(ValueError, match="2 to 256"):
            FewColours(colours)

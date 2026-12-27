"""Tests for ``ImageBudget``, and the budget itself on every picture the harness published.

Guide pictures ship inside the ``.ankiaddon``: each one stays under 100 KB and 960 px wide, all
of them together under 15 MB. The last class holds the published pictures to it, so a re-shot
that grew past the budget fails here rather than in the package.
"""

from __future__ import annotations

import pytest

from scripts.dev.guide_shots.image import ImageBudget, PngEncoder, PngHeader
from scripts.dev.guide_shots.shot_list import ShotFile
from tests.conftest import REPO_ROOT


def _png(width: int, height: int) -> bytes:
    return PngEncoder().encode(width, height, bytes(3 * width * height))


def _harness_pictures() -> list:
    roots = (REPO_ROOT / "docs" / "guidance", REPO_ROOT / "docs" / "samples")
    return sorted(
        path
        for root in roots
        for path in root.rglob("*.png")
        if ShotFile.is_harness_image(path.name)
    )


class TestTheHeader:
    def test_the_size_is_read_from_ihdr(self):
        assert PngHeader.read(_png(12, 7)) == PngHeader(12, 7)

    def test_anything_else_is_not_a_png(self):
        with pytest.raises(ValueError, match="not a PNG"):
            PngHeader.read(b"GIF89a" + bytes(30))


class TestOnePicture:
    def test_a_small_picture_is_within_budget(self):
        assert ImageBudget().problems("a.png", _png(960, 10)) == []

    def test_too_wide_is_named(self):
        assert ImageBudget().problems("a.png", _png(961, 1)) == [
            "a.png: 961 px wide, over 960"
        ]

    def test_too_heavy_is_named(self):
        data = _png(10, 10)

        assert ImageBudget(max_bytes=len(data) - 1).problems("a.png", data) == [
            f"a.png: {len(data):,} bytes, over {len(data) - 1:,}"
        ]

    def test_a_file_that_is_no_png_is_one_problem(self):
        assert ImageBudget().problems("a.png", b"nope") == ["a.png: not a PNG"]


class TestManyPictures:
    def test_their_total_has_a_ceiling_of_its_own(self, tmp_path):
        files = []
        for n in range(3):
            path = tmp_path / f"{n:02d}-a.png"
            path.write_bytes(_png(4, 4))
            files.append(path)
        size = files[0].stat().st_size

        assert ImageBudget(max_total=3 * size).check_files(files) == []
        assert ImageBudget(max_total=3 * size - 1).check_files(files) == [
            f"all pictures: {3 * size:,} bytes, over {3 * size - 1:,}"
        ]

    def test_each_files_problem_is_listed(self, tmp_path):
        wide = tmp_path / "01-wide.png"
        wide.write_bytes(_png(1000, 1))

        assert ImageBudget().check_files([wide]) == [
            f"{wide.as_posix()}: 1000 px wide, over 960"
        ]


class TestThePublishedPictures:
    """Every picture named the harness's way under ``docs/`` keeps the budget."""

    def test_every_published_picture_keeps_the_budget(self):
        assert ImageBudget().check_files(_harness_pictures()) == []

    def test_every_published_picture_is_an_opaque_png(self):
        # Colour type 2 (RGB) or 3 (a palette) at byte 25, no transparency beside the palette:
        # the encoder's, never a grab saved with alpha.
        wrong = [
            path.name
            for path in _harness_pictures()
            if path.read_bytes()[25] not in (2, 3) or b"tRNS" in path.read_bytes()[:900]
        ]

        assert wrong == []

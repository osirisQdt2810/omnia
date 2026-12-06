"""Every guide picture is shown somewhere, and every picture a guide shows is there.

The guides' pictures are re-shot whenever the interface changes, and a step renamed or dropped
leaves its old file behind: shipped in every ``.ankiaddon``, shown nowhere. The other way round, a
guide that names a picture the harness no longer writes shows a broken image to a learner. Both
are checked here over ``docs/guidance`` and ``docs/samples``, and the repo's own READMEs count as
places a picture is shown.

A Vietnamese picture (``.vi``) and a dark one (``.dark``) are variants of an English, light one:
the guide reader falls back to it, so it must exist; a dark variant is shown through its partner
(the reader picks it in the dark theme), so it counts as shown when its partner is.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.conftest import REPO_ROOT

_ROOTS = (REPO_ROOT / "docs" / "guidance", REPO_ROOT / "docs" / "samples")
#: Pages outside the guide folders that show guide pictures.
_ALSO_SHOWN_FROM = (REPO_ROOT / "README.md", REPO_ROOT / "docs" / "README.md")
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+\.(?:png|jpe?g|gif|webp|svg))\)")


def _pictures() -> list[Path]:
    return sorted(
        path
        for root in _ROOTS
        for path in root.rglob("images/*")
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
    )


def _pages() -> list[Path]:
    pages = [page for root in _ROOTS for page in root.rglob("*.md")]
    return pages + [page for page in _ALSO_SHOWN_FROM if page.is_file()]


def _shown() -> dict[Path, list[Path]]:
    """Each picture a page shows (resolved), with the pages that show it."""
    shown: dict[Path, list[Path]] = {}
    for page in _pages():
        for source in _IMAGE.findall(page.read_text(encoding="utf-8")):
            if "://" in source:
                continue
            target = (page.parent / source).resolve()
            shown.setdefault(target, []).append(page)
    return shown


def _partner(path: Path) -> Path:
    """The English, light picture a variant falls back to (itself for one)."""
    name = path.name.replace(".dark.", ".").replace(".vi.", ".")
    return path.with_name(name)


class TestTheGuidePictures:
    def test_every_picture_a_page_shows_exists(self):
        missing = sorted(
            f"{target.relative_to(REPO_ROOT)} (in {pages[0].relative_to(REPO_ROOT)})"
            for target, pages in _shown().items()
            if target.is_relative_to(REPO_ROOT / "docs") and not target.is_file()
        )

        assert not missing, missing

    def test_every_picture_is_shown_by_a_page(self):
        shown = set(_shown())
        orphans = sorted(
            str(path.relative_to(REPO_ROOT))
            for path in _pictures()
            if path.resolve() not in shown
            and not (".dark." in path.name and _partner(path).resolve() in shown)
        )

        assert not orphans, orphans

    @pytest.mark.parametrize(
        "path",
        [p for p in _pictures() if ".vi." in p.name or ".dark." in p.name],
        ids=lambda p: str(p.relative_to(REPO_ROOT)),
    )
    def test_a_variant_has_the_picture_it_falls_back_to(self, path):
        assert _partner(path).is_file()

"""Finds and reads the shot lists (:class:`ShotListLoader`): one JSON file per guide.

Pure: stdlib only.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from scripts.dev.guide_shots.shot_list.naming import ShotFile
from scripts.dev.guide_shots.shot_list.parser import ShotListError, ShotListParser
from scripts.dev.guide_shots.shot_list.schema import ShotList

#: Where the shot lists live: ``scripts/dev/guide_shots/lists``.
LISTS_DIR = Path(__file__).resolve().parent.parent / "lists"
#: Working lists that show every surface and step in use (``--lists`` runs them); a guide's
#: own list borrows from them.
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


class ShotListLoader:
    """Reads the shot lists in one folder."""

    def __init__(self, folder: Path = LISTS_DIR) -> None:
        self._folder = folder
        self._parser = ShotListParser()

    def guides(self) -> list[str]:
        """Every guide that has a list, in file-name order."""
        return [self.read(path).guide for path in sorted(self._folder.glob("*.json"))]

    def load(self, guide: str) -> ShotList:
        """The list of ``guide`` (``"voice-answer"``, ``"samples/learning-quiz"``).

        Raises:
            ShotListError: There is no list for ``guide``, or it does not parse.
        """
        path = self._folder / ShotFile.list_name(guide)
        if not path.is_file():
            raise ShotListError(f"no shot list for {guide!r} ({path.name})")
        shots = self.read(path)
        if shots.guide != guide:
            raise ShotListError(
                f"{path.name}: says it is {shots.guide!r}, not {guide!r}"
            )
        return shots

    def load_many(self, guides: Iterable[str]) -> list[ShotList]:
        """The lists of ``guides`` (every list when ``guides`` is empty)."""
        wanted = list(guides) or self.guides()
        return [self.load(guide) for guide in wanted]

    def read(self, path: Path) -> ShotList:
        """The list in ``path``.

        Raises:
            ShotListError: It is not JSON, or does not follow the schema; the message names
                the file.
        """
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return self._parser.parse(data)
        except json.JSONDecodeError as exc:
            raise ShotListError(f"{path.name}: not JSON ({exc})") from exc
        except ShotListError as exc:
            raise ShotListError(f"{path.name}: {exc}") from exc

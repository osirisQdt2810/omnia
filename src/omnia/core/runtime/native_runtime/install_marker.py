"""``InstallMarker``: the file a runtime's venv gets once its ``pip install`` fully succeeded.

Its presence (with the venv's python) is what makes a runtime installed, so an install killed
mid-pip is redone. It names what was installed (the runtime's pinned packages, the version in
them), so a runtime this Omnia pins differently reads as needing an update rather than as
current. An older marker says only ``ok``: installed, and never current.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path


class InstallMarker:
    """The marker of one venv."""

    NAME = ".omnia-installed"

    def __init__(self, venv_dir: Path) -> None:
        self.path = venv_dir / self.NAME

    def present(self) -> bool:
        return self.path.exists()

    def matches(self, packages: Sequence[str]) -> bool:
        """Whether the venv holds exactly ``packages`` (the pins it was installed with)."""
        try:
            return self.path.read_text(encoding="utf-8") == self.stamp(packages)
        except OSError:
            return False

    def write(self, packages: Sequence[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.stamp(packages), encoding="utf-8")

    @staticmethod
    def stamp(packages: Sequence[str]) -> str:
        return "\n".join(packages)

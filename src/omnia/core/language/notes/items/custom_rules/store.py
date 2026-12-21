"""The learner's custom item rules, on this computer only (:class:`CodeStore`).

Pure: no ``aqt``/``anki`` imports (the directory is injected). One file per source, named
for what it is and its content (``items-<digest>.py``, ``answer-<digest>.py``), so the synced
setting holds only that name: the code itself never reaches the collection, and approving it
on one computer cannot run it on another (the reason Smart Notes keeps its user tools in
``user_files`` too). A computer without the file reads the field the Auto way. Nothing is
deleted: every profile of this computer shares the folder, and a file is a few hundred bytes.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional

#: What a stored source is: an item splitter or an answer picker.
ITEMS = "items"
ANSWER = "answer"
_SLUG = re.compile(r"^(?:items|answer)-[0-9a-f]{16}$")


class CodeStore:
    """The directory of the learner's custom rules (created on first write).

    Args:
        directory: The folder in ``user_files`` its feature keeps them in (a temporary
            folder in tests).
    """

    def __init__(self, directory: Path) -> None:
        self._directory = Path(directory)

    @staticmethod
    def is_slug(slug: str) -> bool:
        """``slug`` names a stored source (so it cannot reach outside the directory)."""
        return bool(_SLUG.match(slug or ""))

    @staticmethod
    def slug_for(kind: str, code: str) -> str:
        """The name a source of ``kind`` (:data:`ITEMS` or :data:`ANSWER`) is stored under."""
        digest = hashlib.sha256(code.encode("utf-8", "replace")).hexdigest()[:16]
        return f"{kind}-{digest}"

    def path_for(self, slug: str) -> Path:
        """The file of ``slug``.

        Raises:
            ValueError: ``slug`` is not a stored source's name.
        """
        if not self.is_slug(slug):
            raise ValueError(f"not a custom rule name: {slug!r}")
        return self._directory / f"{slug}.py"

    def read(self, slug: str) -> Optional[str]:
        """The source stored as ``slug``; None when this computer has no such file."""
        if not self.is_slug(slug):
            return None
        path = self.path_for(slug)
        try:
            return path.read_text(encoding="utf-8") if path.is_file() else None
        except OSError:
            return None

    def write(self, kind: str, code: str) -> str:
        """Store ``code`` and return its name (the same code, the same name)."""
        slug = self.slug_for(kind, code)
        path = self.path_for(slug)
        self._directory.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text(code, encoding="utf-8")
        return slug

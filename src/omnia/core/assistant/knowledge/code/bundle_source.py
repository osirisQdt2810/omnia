"""Omnia's companion repositories as passages, from the knowledge bundle the build ships.

omnia-infer (the local model runtime), the web clipper and the desktop clipper are separate
repositories: their code does not ship inside the add-on, yet learners ask about them ("why
does the clipper say the port is busy?"). The build packs their source and documents into one
compressed file, ``knowledge/subrepos.json.gz`` beside the package
(``scripts/packaging/knowledge_bundle.py`` writes it); this reads it and cuts every file like
Omnia's own code, cited as ``<repository>/<path>:symbol``.

The bundle::

    {"format": 1,
     "repos": {"omnia-infer": {"commit": "<sha>", "files": {"src/x.py": "<text>", ...}}, ...}}

A missing or unreadable bundle is no error: the Assistant then knows Omnia's own code only.

Pure: stdlib only.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any, ClassVar, Optional

from omnia.core.assistant.knowledge.code.chunker import CodeChunker
from omnia.core.assistant.knowledge.code.code_source import CodeSource
from omnia.core.assistant.knowledge.passage import Passage
from omnia.core.logging import get_logger

logger = get_logger("assistant")


class BundleSource:
    """The companion repositories' files, read from the bundle (see the module docstring).

    Args:
        path: The bundle.
        chunker: Cuts a file into pieces.
    """

    #: The bundle's file name, in ``knowledge/`` beside the package.
    FILE: ClassVar[str] = "subrepos.json.gz"
    #: The bundle format this reads (the writer stamps it).
    FORMAT: ClassVar[int] = 1

    def __init__(self, path: Path, chunker: Optional[CodeChunker] = None) -> None:
        self._path = path
        self._chunker = chunker or CodeChunker()

    @classmethod
    def default_path(cls) -> Path:
        """``knowledge/`` beside the add-on (deployed), else the checkout's ``build/knowledge``."""
        from omnia import addon_dir

        candidates = (
            addon_dir() / "knowledge" / cls.FILE,
            addon_dir().parents[1] / "build" / "knowledge" / cls.FILE,
        )
        return next((c for c in candidates if c.is_file()), candidates[0])

    def passages(self) -> list[Passage]:
        """Every piece of every bundled file; none when there is no bundle."""
        found: list[Passage] = []
        for repo, files in self._repos().items():
            for rel, text in sorted(files.items()):
                found += CodeSource.passages_of(f"{repo}/{rel}", text, self._chunker)
        return found

    def fingerprint(self) -> str:
        """The bundle's size and modification time (``absent`` without one)."""
        try:
            stat = self._path.stat()
        except OSError:
            return "absent"
        return f"{stat.st_size}|{stat.st_mtime_ns}"

    def repos(self) -> dict[str, str]:
        """Each bundled repository's commit, by name (what the build packed)."""
        try:
            data = self._read()
        except (OSError, ValueError):
            return {}
        return {
            str(name): str(repo.get("commit", ""))
            for name, repo in data.get("repos", {}).items()
            if isinstance(repo, dict)
        }

    def _repos(self) -> dict[str, dict[str, str]]:
        if not self._path.is_file():
            return {}
        try:
            data = self._read()
        # Boundary: a broken bundle costs the companion repositories, never the Assistant.
        except (OSError, ValueError):
            logger.exception("assistant: cannot read the knowledge bundle")
            return {}
        if data.get("format") != self.FORMAT:
            logger.warning(
                "assistant: the knowledge bundle has format %r, not %d; skipped",
                data.get("format"),
                self.FORMAT,
            )
            return {}
        repos: dict[str, dict[str, str]] = {}
        for name, repo in data.get("repos", {}).items():
            files = repo.get("files", {}) if isinstance(repo, dict) else {}
            repos[str(name)] = {
                str(rel): str(text)
                for rel, text in files.items()
                if isinstance(text, str)
            }
        return repos

    def _read(self) -> dict[str, Any]:
        with gzip.open(self._path, "rt", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("the knowledge bundle is not an object")
        return data

"""Pack the companion repositories' source and documents into the Assistant's knowledge bundle.

omnia-infer, the web clipper and the desktop clipper are git submodules under ``3rdparty/``; their
code does not ship in the add-on, yet the Assistant answers questions about them (ADR-069). The
build packs their readable files into one compressed JSON file, ``knowledge/subrepos.json.gz``
beside the package, which the add-on reads (``core/intelligence/assistant/knowledge/sources/bundle.py``)::

    {"format": 1,
     "repos": {"omnia-infer": {"commit": "<sha>", "files": {"src/x.py": "<text>", ...}}, ...}}

What is packed: the files git tracks with a ``.py``, ``.js``, ``.css`` or ``.md`` suffix, minus
tests, CI, hidden, private (``archive``) and vendored or built folders, minified scripts and any
file over :attr:`KnowledgeBundle.MAX_FILE_BYTES`. **It fails closed:** a checkout whose files git
cannot list (a "dubious ownership" refusal in a CI container) is skipped, never packed by
walking its folder, which would sweep its git-ignored files into a public archive. Only a plain
folder that is not a checkout at all is walked. A submodule that is
not checked out is skipped with a warning; with none, there is no bundle, and the Assistant
knows Omnia's own code only.

The archive is written with a fixed timestamp, so the same sources give the same bytes.

Stdlib only (CI runs the build before anything is vendored).

Usage:
    python -m scripts.packaging.knowledge_bundle [target-dir]   # default: build/knowledge
"""

from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.console import Utf8Console


class KnowledgeBundle:
    """Collects and writes the companion repositories' bundle (see the module docstring).

    Args:
        repo_root: The checkout whose ``3rdparty/`` holds the submodules.
    """

    #: The repositories packed, by their folder under ``3rdparty/``.
    REPOS = ("omnia-infer", "omnia-web-clipper", "omnia-desktop-clipper")
    #: The bundle's file name (the reader looks for it in ``knowledge/``).
    FILE = "subrepos.json.gz"
    FORMAT = 1
    SUFFIXES = frozenset({".py", ".js", ".css", ".md"})
    SKIP_PARTS = frozenset(
        {
            "tests",
            "test",
            ".github",
            "node_modules",
            "__pycache__",
            "vendor",
            "dist",
            "build",
            "archive",
        }
    )
    MAX_FILE_BYTES = 300_000

    def __init__(self, repo_root: Path = REPO_ROOT) -> None:
        self._root = repo_root / "3rdparty"

    def collect(self) -> dict[str, dict[str, object]]:
        """``{repo: {"commit": sha, "files": {path: text}}}`` for every checked-out repo."""
        repos: dict[str, dict[str, object]] = {}
        for name in self.REPOS:
            folder = self._root / name
            files = {rel: text for rel, text in self._files(folder)}
            if not files:
                print(
                    f"WARNING: {name} is not checked out; not in the knowledge bundle"
                )
                continue
            repos[name] = {"commit": self._commit(folder), "files": files}
        return repos

    def data(self) -> Optional[bytes]:
        """The bundle's bytes, or None when no repository is checked out."""
        repos = self.collect()
        if not repos:
            return None
        text = json.dumps(
            {"format": self.FORMAT, "repos": repos}, ensure_ascii=False, sort_keys=True
        )
        return gzip.compress(text.encode("utf-8"), compresslevel=9, mtime=0)

    def write(self, directory: Path) -> Optional[Path]:
        """Write the bundle into ``directory``; return its path (None when there is none)."""
        data = self.data()
        if data is None:
            return None
        directory.mkdir(parents=True, exist_ok=True)
        target = directory / self.FILE
        target.write_bytes(data)
        return target

    def _files(self, folder: Path) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        for rel in self._tracked(folder):
            path = folder / rel
            parts = Path(rel).parts
            if (
                path.suffix not in self.SUFFIXES
                or self.SKIP_PARTS.intersection(parts[:-1])
                or any(part.startswith(".") for part in parts[:-1])
                or path.name.startswith("test_")
                or path.name.endswith(".min.js")
                or not path.is_file()
                or path.stat().st_size > self.MAX_FILE_BYTES
            ):
                continue
            found.append((rel, path.read_text(encoding="utf-8", errors="replace")))
        return sorted(found)

    @staticmethod
    def _tracked(folder: Path) -> list[str]:
        """The files git tracks in ``folder``; every file of a plain folder (not a checkout);
        nothing for a checkout git cannot list (see the module docstring)."""
        if not folder.is_dir():
            return []
        if not (folder / ".git").exists():
            return [
                p.relative_to(folder).as_posix()
                for p in folder.rglob("*")
                if p.is_file()
            ]
        try:
            return subprocess.run(
                ["git", "-C", str(folder), "ls-files"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.splitlines()
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"WARNING: git cannot list {folder.name} ({exc}); not packed")
            return []

    @staticmethod
    def _commit(folder: Path) -> str:
        try:
            return subprocess.run(
                ["git", "-C", str(folder), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return ""


def main(argv: Optional[list[str]] = None) -> None:
    """Write the bundle (``build/knowledge`` by default) and say how big it is."""
    Utf8Console.enable()
    args = sys.argv[1:] if argv is None else argv
    directory = Path(args[0]) if args else REPO_ROOT / "build" / "knowledge"
    target = KnowledgeBundle().write(directory)
    if target is None:
        print("No companion repository is checked out: no knowledge bundle.")
        return
    print(f"Wrote {target} ({target.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

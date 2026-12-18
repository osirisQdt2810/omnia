"""Omnia's own source code as passages: every ``.py``, ``.js`` and ``.css`` file of the add-on.

The add-on ships as source, so the Assistant can read the code it runs: the package's own items
(``__init__.py``, ``envs.py``, ``core``, ``gui``, ``plugins``) under the add-on's folder, never
what sits beside them there (vendored libraries, the learner's files, samples and guides, which
are read as guides). In a development install each item is a link into the checkout; each is
followed on its own, so the paths read the same either way: ``core/reviewer/ease_pipeline/fold/folder.py``.

A passage's reference names its file and symbol (``path:symbol``, the section index being the
line it starts on), and its key is the file's folder, so a feature named in a question finds the
code under its package (``plugins/grading/answer_grading``). Tests are never indexed, nor are
the Assistant's own vocabulary modules (:attr:`CodeSource.OMNIA_SKIPPED`): ``knowledge``,
``guard``, ``tools``, ``answering`` and ``collection`` talk ABOUT every feature (the facts
sheet, the topics, the glossary quote feature names and learners' questions), so they
outranked each feature's own code for any question about a feature. The Assistant's agent
(``agent/``, ADR-070, a generic tool-calling loop naming no feature) and its own top-level
modules stay readable like any other code. The Assistant's guide says what a learner needs to
know about it.

The index is static per build: its fingerprint is the files' sizes and modification times,
read without opening them.

A piece that reads as an instruction to a model (the speech servers' prompts, a test string
quoting an attack) is left out, as a template or a note that does is withheld: whatever it
says, the model never reads it as a source.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator, Sequence
from pathlib import Path, PurePosixPath
from typing import ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.intelligence.assistant.knowledge.sources.chunker import CodeChunker

logger = get_logger("assistant")

_DETECTOR = InjectionDetector()


class CodeSource:
    """Source files under a root, cut into code passages (see the module docstring).

    Args:
        root: The folder the items are in.
        items: The files and folders under ``root`` to read (each may be a link).
        chunker: Cuts a file into pieces.
    """

    #: The add-on's own source items, under its folder.
    OMNIA_ITEMS: ClassVar[tuple[str, ...]] = (
        "__init__.py",
        "envs.py",
        "core",
        "gui",
        "plugins",
    )
    #: Folders of the add-on not read as its code (see the module docstring). Named one level
    #: below ``assistant``/``settings`` so the agent (``assistant/agent``, ADR-070) and the
    #: Assistant's own top-level modules are not swallowed by a package-root prefix.
    OMNIA_SKIPPED: ClassVar[tuple[str, ...]] = (
        "core/intelligence/assistant/knowledge",
        "core/intelligence/assistant/guard",
        "core/intelligence/assistant/tools",
        "core/intelligence/assistant/answering",
        "core/intelligence/assistant/collection",
        "gui/shell/assistant",
    )
    #: Folders never read: caches, tests, dependencies.
    SKIP_DIRS: ClassVar[frozenset[str]] = frozenset(
        {"__pycache__", "tests", "test", "node_modules", "vendor", ".git"}
    )

    def __init__(
        self,
        root: Path,
        items: Sequence[str],
        chunker: Optional[CodeChunker] = None,
        *,
        skipped: Sequence[str] = (),
    ) -> None:
        self._root = root
        self._items = tuple(items)
        self._chunker = chunker or CodeChunker()
        self._skipped = tuple(skipped)

    @classmethod
    def omnia(cls, root: Optional[Path] = None) -> CodeSource:
        """The add-on's own code, under its folder (``root``: another copy of the package)."""
        from omnia import addon_dir

        return cls(root or addon_dir(), cls.OMNIA_ITEMS, skipped=cls.OMNIA_SKIPPED)

    def passages(self) -> list[Passage]:
        """Every piece of every file; none when the root is missing."""
        found: list[Passage] = []
        for rel, path in self.files():
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                logger.warning("assistant: cannot read the code file %s", rel)
                continue
            found += self.passages_of(rel, text, self._chunker)
        return found

    def fingerprint(self) -> str:
        """What changes when a file is added, removed or edited (paths, sizes, mtimes)."""
        digest = hashlib.sha256()
        for rel, path in self.files():
            try:
                stat = path.stat()
            except OSError:
                continue
            digest.update(f"{rel}|{stat.st_size}|{stat.st_mtime_ns}\n".encode())
        return digest.hexdigest()

    def files(self) -> list[tuple[str, Path]]:
        """``(path as cited, file)`` for every file read, in a stable order."""
        return sorted(
            (rel, path)
            for rel, path in self._walk()
            if not any(rel.startswith(f"{skip}/") for skip in self._skipped)
        )

    def _walk(self) -> Iterator[tuple[str, Path]]:
        for item in self._items:
            path = self._root / item
            if path.is_file() and path.suffix in self._chunker.SUFFIXES:
                yield item, path
                continue
            if not path.is_dir():
                continue
            real = path.resolve()
            for found in real.rglob("*"):
                rel = found.relative_to(real)
                if (
                    found.suffix not in self._chunker.SUFFIXES
                    or self.SKIP_DIRS.intersection(rel.parts[:-1])
                    or found.name.startswith("test_")
                    or not found.is_file()
                ):
                    continue
                yield f"{item}/{rel.as_posix()}", found

    @staticmethod
    def passages_of(path: str, text: str, chunker: CodeChunker) -> list[Passage]:
        """The file at ``path`` (as cited) as code passages (the sub-repos' bundle too)."""
        folder = PurePosixPath(path).parent.as_posix()
        found: list[Passage] = []
        parts: dict[int, int] = {}
        left_out = 0
        for piece in chunker.pieces(path, text):
            if _DETECTOR.detect(piece.text):
                left_out += 1
                continue
            # Pieces that start on one line (a long Markdown section's paragraphs) are parts.
            part = parts[piece.line] = parts.get(piece.line, -1) + 1
            found.append(
                Passage(
                    id=f"code:{path}#{piece.line}.{part}",
                    ref=SourceRef(
                        kind="code",
                        key="" if folder == "." else folder,
                        path=path,
                        section=piece.line,
                        title=piece.symbol,
                        doc_title=path,
                    ),
                    language="en",
                    text=piece.text,
                    part=part,
                )
            )
        if left_out:
            logger.info(
                "assistant: left out %d piece(s) of %s that read as instructions",
                left_out,
                path,
            )
        return found

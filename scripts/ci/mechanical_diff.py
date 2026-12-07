"""Which files of a PR's diff are mechanical, so the Claude review can skip reading them.

A package refactor (#276: 2184 files) mostly moves files and rewrites import paths. Tests verify
those strictly (``test_import_paths``, ``test_docstring_refs``, ``test_path_references``, the
whole suite), and a reviewer reading them one by one runs out of time before the files that
matter. A changed file is MECHANICAL when its diff is:

- a pure rename: 100% similar, no mode change, no hunk; or
- a modified (or renamed and modified) Python file in which every removed and added line is
  - blank, outside any multi-line string other than a docstring;
  - part of an import statement (``import x``, ``from x import ...``, the continuation lines
    of a parenthesised import), judged by the line's position in the parsed file, on a line
    no other statement shares; or
  - a comment or docstring line paired, in its hunk, with a counterpart that differs from it
    only in module-path tokens (``omnia.core.x``, ``core/x/y.py``). For a comment the code
    before the ``#`` must be identical.

Anything else is a REVIEW file: an added, deleted or binary file, a mode change, a non-Python
file with any hunk, one either side of which does not parse, any other code line. Unsure means
review. A rename's old path follows its new path: both mechanical, or neither.

The diff is ``git diff -M -U0`` (see :class:`~scripts.ci.pr_changes.PullRequestChanges`);
this module only parses text, so it is tested without git.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

#: ``(side, path) -> source``, or None when it cannot be read; the side is
#: :attr:`MechanicalDiff.OLD` (the PR base) or :attr:`MechanicalDiff.NEW` (HEAD).
SourceReader = Callable[[str, str], "str | None"]


@dataclass
class Hunk:
    """One ``-U0`` hunk: the removed lines from ``old_start``, the added ones from ``new_start``."""

    old_start: int
    new_start: int
    removed: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)


@dataclass
class FilePatch:
    """One file's section of a ``git diff``: its headers and its hunks."""

    header: str
    lines: list[str] = field(default_factory=list)
    hunks: list[Hunk] = field(default_factory=list)

    HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")

    def _value(self, prefix: str) -> str | None:
        """Return the rest of the first header line starting with ``prefix``."""
        for line in self.lines:
            if line.startswith(prefix):
                return line[len(prefix) :]
        return None

    def _flag(self, *prefixes: str) -> bool:
        return any(line.startswith(prefixes) for line in self.lines)

    @property
    def renamed_from(self) -> str | None:
        """Return the old path of a rename, or None."""
        return self._value("rename from ")

    @property
    def path(self) -> str | None:
        """Return the file's path after the change (before it, for a deletion), or None."""
        target = self._value("+++ ")
        if target is not None and target.startswith("b/"):
            return target[2:]
        renamed = self._value("rename to ")
        if renamed is not None:
            return renamed
        source = self._value("--- ")
        if source is not None and source.startswith("a/"):
            return source[2:]
        # No hunk and no rename (a mode change): only ``diff --git a/<p> b/<p>`` names it.
        rest = self.header[len("diff --git ") :]
        half = (len(rest) - 1) // 2
        old, new = rest[:half], rest[half + 1 :]
        if old.startswith("a/") and new.startswith("b/") and old[2:] == new[2:]:
            return new[2:]
        return None

    @property
    def old_path(self) -> str | None:
        """Return the path before the change."""
        return self.renamed_from or self.path

    @property
    def structural(self) -> bool:
        """Return whether the file was added, deleted, made binary or had its mode changed."""
        return self._flag(
            "new file mode",
            "deleted file mode",
            "old mode",
            "new mode",
            "Binary files",
            "GIT binary patch",
        )


class PatchParser:
    """Split ``git diff`` output into one :class:`FilePatch` per file."""

    @staticmethod
    def parse(patch: str) -> list[FilePatch]:
        """Return every file section of ``patch`` in order."""
        files: list[FilePatch] = []
        current: FilePatch | None = None
        hunk: Hunk | None = None
        for line in patch.split("\n"):
            if line.startswith("diff --git "):
                current, hunk = FilePatch(line), None
                files.append(current)
            elif current is None:
                continue
            elif line.startswith("@@"):
                found = FilePatch.HUNK.match(line)
                if found is None:
                    # An unreadable hunk header: mark the file structural, never mechanical.
                    current.lines.append("Binary files (unreadable hunk header)")
                    continue
                hunk = Hunk(int(found[1]), int(found[2]))
                current.hunks.append(hunk)
            elif hunk is None:
                # A header line. Inside a hunk, "--- x" is the removed line "-- x" instead.
                current.lines.append(line)
            elif line.startswith("-"):
                hunk.removed.append(line[1:])
            elif line.startswith("+"):
                hunk.added.append(line[1:])
        return files


class PythonLayout:
    """Where a Python source's imports, docstrings, comments and multi-line strings are."""

    #: The nodes whose first statement may be a docstring.
    DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)

    def __init__(self, source: str) -> None:
        """Parse ``source``.

        Raises:
            SyntaxError: it does not parse (``ValueError`` too, for a null byte).
        """
        tree = ast.parse(source)
        self.lines = source.split("\n")
        imports: set[int] = set()
        docstrings: set[int] = set()
        special: set[int] = set()  # id() of the import and docstring statements
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.update(self._span(node))
                special.add(id(node))
            body = getattr(node, "body", None)
            if isinstance(node, self.DOCUMENTED) and body:
                first = body[0]
                if (
                    isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)
                ):
                    docstrings.update(self._span(first))
                    special.add(id(first))
        # A line another statement starts on is never "only an import" or "only a docstring":
        # ``import a; run()`` or ``if TYPE_CHECKING: import a``.
        shared = {
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.stmt) and id(node) not in special
        }
        self.imports = imports - shared
        self.docstrings = docstrings - shared
        self.comments: dict[int, int] = {}
        self.in_string: set[int] = set()
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            (start_row, start_col), (end_row, _) = token.start, token.end
            if token.type == tokenize.COMMENT:
                self.comments[start_row] = start_col
            if end_row > start_row:
                self.in_string.update(range(start_row + 1, end_row + 1))

    @staticmethod
    def _span(node: ast.stmt) -> range:
        return range(node.lineno, (node.end_lineno or node.lineno) + 1)

    def blank_is_free(self, line: int) -> bool:
        """Return whether a blank ``line`` carries no meaning: not inside a non-doc string."""
        return line not in self.in_string or line in self.docstrings


class MechanicalDiff:
    """Classify a PR's ``git diff -M -U0`` into mechanical files (the rest are review)."""

    OLD = "old"
    NEW = "new"

    #: A module path: identifiers joined by ``.`` or ``/`` (``omnia.core.x``, ``core/x.py``),
    #: optionally led by ``./``, ``../`` or ``/`` and closed by ``/``.
    PATH_TOKEN = re.compile(
        r"(?:\.{0,2}/)?[A-Za-z_][\w-]*(?:[./][A-Za-z_][\w-]*)+/?", re.ASCII
    )

    def __init__(self, patch: str) -> None:
        """Hold the files of ``patch``, a ``git diff -M -U0``."""
        self._files = [
            (file, file.path, file.old_path) for file in PatchParser.parse(patch)
        ]

    @staticmethod
    def _needs_source(file: FilePatch, path: str, old_path: str) -> bool:
        """Return whether only the parsed sources can tell whether ``file`` is mechanical."""
        return (
            not file.structural
            and bool(file.hunks)
            and path.endswith(".py")
            and old_path.endswith(".py")
        )

    def needs(self) -> list[tuple[str, str]]:
        """Return every ``(side, path)`` whose source :meth:`mechanical` will read."""
        needed: list[tuple[str, str]] = []
        for file, path, old_path in self._files:
            if path and old_path and self._needs_source(file, path, old_path):
                needed += [(self.OLD, old_path), (self.NEW, path)]
        return needed

    def mechanical(self, read: SourceReader) -> set[str]:
        """Return the paths (old and new) of every mechanical file.

        ``read(side, path)`` returns a side's source, or None when it cannot be read.
        """
        found: set[str] = set()
        for file, path, old_path in self._files:
            if path and old_path and self._is_mechanical(file, path, old_path, read):
                found.update({path, old_path})
        return found

    def _is_mechanical(
        self, file: FilePatch, path: str, old_path: str, read: SourceReader
    ) -> bool:
        if file.structural:
            return False
        if not file.hunks:
            # No content change: a pure rename is mechanical, anything else is unexplained.
            return file.renamed_from is not None
        if not self._needs_source(file, path, old_path):
            return False
        old = self._layout(read(self.OLD, old_path))
        new = self._layout(read(self.NEW, path))
        if old is None or new is None:
            return False
        return all(self._hunk_is_mechanical(hunk, old, new) for hunk in file.hunks)

    @staticmethod
    def _layout(source: str | None) -> PythonLayout | None:
        if source is None:
            return None
        try:
            return PythonLayout(source)
        except (SyntaxError, ValueError, tokenize.TokenError):
            return None

    @staticmethod
    def _numbered(start: int, lines: list[str]) -> Iterator[tuple[int, str]]:
        return ((start + offset, text) for offset, text in enumerate(lines))

    @classmethod
    def _rest(
        cls, start: int, lines: list[str], layout: PythonLayout
    ) -> list[tuple[int, str]] | None:
        """Return the lines that are neither imports nor free blanks; None if one is unreadable."""
        rest: list[tuple[int, str]] = []
        for number, text in cls._numbered(start, lines):
            if number < 1 or number > len(layout.lines):
                return None
            if layout.lines[number - 1] != text:
                # The hunk does not match the source read: trust neither.
                return None
            if number in layout.imports:
                continue
            if not text.strip() and layout.blank_is_free(number):
                continue
            rest.append((number, text))
        return rest

    def _hunk_is_mechanical(
        self, hunk: Hunk, old: PythonLayout, new: PythonLayout
    ) -> bool:
        removed = self._rest(hunk.old_start, hunk.removed, old)
        added = self._rest(hunk.new_start, hunk.added, new)
        if removed is None or added is None or len(removed) != len(added):
            return False
        return all(
            self._path_only(old, before, new, after)
            for before, after in zip(removed, added, strict=True)
        )

    def _masked(self, text: str) -> str:
        return self.PATH_TOKEN.sub("\0", text)

    def _path_only(
        self,
        old: PythonLayout,
        before: tuple[int, str],
        new: PythonLayout,
        after: tuple[int, str],
    ) -> bool:
        """Return whether a removed/added pair differs only in module paths, in prose."""
        (old_no, old_text), (new_no, new_text) = before, after
        if self._masked(old_text) != self._masked(new_text):
            return False
        if old_no in old.docstrings and new_no in new.docstrings:
            return True
        old_col, new_col = old.comments.get(old_no), new.comments.get(new_no)
        if old_col is None or new_col is None:
            return False
        return old_text[:old_col] == new_text[:new_col]

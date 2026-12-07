"""Source code cut into the pieces the Assistant finds and cites: one per function, class or rule.

A guide says what a feature does; its code says exactly when (ADR-069). A question about the
order the graders decide in is answered best by the guide AND by the few lines that fold the
graders, so code is indexed like the guides, in pieces a citation can name: ``path:symbol``.

* **Python**, read with :mod:`ast`: the module's docstring with its top-level constants; each
  top-level function; each class as its header, docstring, class attributes (a plugin's
  ``priority``, ``yields_to_measured``) and method signatures; each method on its own as
  ``Class.method``.
* **JavaScript**: cut where a function starts (``function name(``, ``const name = (…) =>``,
  ``name: function``, ``window.name = function``), at most four spaces in.
* **CSS**: whole rules, grouped up to the size of a piece, named by the first selector.
* **Markdown** (a repository's README and docs): one piece per ``##`` section, cut between
  paragraphs like a guide.

A piece is at most :attr:`CodeChunker.MAX_CHARS` characters; a longer one is cut at a line and
continues as ``symbol (2)``. A Python file that does not parse is read as plain text.

Pure: stdlib only.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import ClassVar

from omnia.core.intelligence.assistant.knowledge.sources.guides import GuideSource
from omnia.core.language.guides import GuideSections

#: Where a JavaScript function starts (at most four spaces in: nested code stays inside).
_JS_START = re.compile(
    r"^ {0,4}(?:export\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\("
    r"|^ {0,4}(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
    r"(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)"
    r"|^ {0,4}([A-Za-z_$][\w$]*)\s*:\s*(?:async\s*)?function\b"
    r"|^ {0,4}((?:window\.)?[A-Za-z_$][\w$.]*)\s*=\s*(?:async\s*)?function\b"
)


@dataclass(frozen=True)
class CodePiece:
    """One piece of a source file.

    Attributes:
        symbol: What it is: ``Class.method``, a function's name, a CSS selector, a heading.
        line: The line it starts on (1-based).
        text: Its source.
    """

    symbol: str
    line: int
    text: str


class CodeChunker:
    """Cuts a source file into :class:`CodePiece` s (see the module docstring)."""

    MAX_CHARS: ClassVar[int] = 1500
    SUFFIXES: ClassVar[frozenset[str]] = frozenset({".py", ".js", ".css", ".md"})

    def pieces(self, path: str, text: str) -> list[CodePiece]:
        """``text``, the file at ``path``, in pieces; none for a kind it does not read."""
        suffix = PurePosixPath(path).suffix
        stem = PurePosixPath(path).stem
        if suffix == ".py":
            found = self._python(stem, text)
        elif suffix == ".js":
            found = self._script(stem, text)
        elif suffix == ".css":
            found = self._styles(stem, text)
        elif suffix == ".md":
            found = self._markdown(stem, text)
        else:
            return []
        return [piece for piece in self._bounded(found) if piece.text.strip()]

    # --- Python -----------------------------------------------------------------------------
    def _python(self, stem: str, text: str) -> list[CodePiece]:
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            return [CodePiece(stem, 1, text)]
        lines = text.splitlines()
        found = [self._module(stem, tree, lines)]
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.append(CodePiece(node.name, node.lineno, _source(lines, node)))
            elif isinstance(node, ast.ClassDef):
                found.append(self._class(node, lines))
                found += [
                    CodePiece(
                        f"{node.name}.{sub.name}", sub.lineno, _source(lines, sub)
                    )
                    for sub in node.body
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]
        return found

    @staticmethod
    def _module(stem: str, tree: ast.Module, lines: Sequence[str]) -> CodePiece:
        """The module's docstring and its top-level statements that are neither imports nor
        definitions (its constants, its tables)."""
        parts = []
        for node in tree.body:
            if isinstance(
                node,
                (
                    ast.Import,
                    ast.ImportFrom,
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef,
                ),
            ):
                continue
            parts.append(_source(lines, node))
        return CodePiece(stem, 1, "\n".join(parts))

    @staticmethod
    def _class(node: ast.ClassDef, lines: Sequence[str]) -> CodePiece:
        """A class without its method bodies: its header, docstring, attributes, signatures."""
        start = node.decorator_list[0].lineno if node.decorator_list else node.lineno
        parts = ["\n".join(lines[start - 1 : node.lineno])]
        for sub in node.body:
            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                parts.append(lines[sub.lineno - 1] + " ...")
            else:
                parts.append(_source(lines, sub))
        return CodePiece(node.name, start, "\n".join(parts))

    # --- JavaScript, CSS, Markdown ----------------------------------------------------------
    @staticmethod
    def _script(stem: str, text: str) -> list[CodePiece]:
        found: list[CodePiece] = []
        symbol, start = stem, 1
        current: list[str] = []
        for number, line in enumerate(text.splitlines(), start=1):
            match = _JS_START.match(line)
            if match and current:
                found.append(CodePiece(symbol, start, "\n".join(current)))
                current = []
            if match:
                symbol = next(group for group in match.groups() if group)
                start = number
            current.append(line)
        if current:
            found.append(CodePiece(symbol, start, "\n".join(current)))
        return found

    def _styles(self, stem: str, text: str) -> list[CodePiece]:
        found: list[CodePiece] = []
        rules: list[str] = []
        rule: list[str] = []
        start = first = 1
        depth = 0
        for number, line in enumerate(text.splitlines(), start=1):
            if not rule:
                start = number
            rule.append(line)
            depth += line.count("{") - line.count("}")
            if depth <= 0 and "}" in line:
                if not rules:
                    first = start
                rules.append("\n".join(rule))
                rule, depth = [], 0
                if sum(len(r) + 1 for r in rules) >= self.MAX_CHARS:
                    found.append(
                        CodePiece(_selector(rules, stem), first, "\n".join(rules))
                    )
                    rules = []
        if rule:
            rules.append("\n".join(rule))
        if rules:
            found.append(CodePiece(_selector(rules, stem), first, "\n".join(rules)))
        return found

    @staticmethod
    def _markdown(stem: str, text: str) -> list[CodePiece]:
        title, sections = GuideSections.split(text)
        found = []
        for section in sections:
            heading = section.title or title or stem
            line = _line_of(text, section.title)
            found += [
                CodePiece(heading, line, piece)
                for piece in GuideSource.paragraphs(section.markdown)
            ]
        return found

    # --- size -------------------------------------------------------------------------------
    def _bounded(self, pieces: Iterable[CodePiece]) -> list[CodePiece]:
        """Each piece at most :attr:`MAX_CHARS`, a longer one cut at a line and continued."""
        bounded: list[CodePiece] = []
        for piece in pieces:
            if len(piece.text) <= self.MAX_CHARS:
                bounded.append(piece)
                continue
            lines = piece.text.splitlines()
            part, start = 1, piece.line
            current: list[str] = []
            for offset, line in enumerate(lines):
                size = sum(len(x) + 1 for x in current)
                if current and size + len(line) + 1 > self.MAX_CHARS:
                    name = piece.symbol if part == 1 else f"{piece.symbol} ({part})"
                    bounded.append(CodePiece(name, start, "\n".join(current)))
                    part, start, current = part + 1, piece.line + offset, []
                current.append(line[: self.MAX_CHARS])
            if current:
                name = piece.symbol if part == 1 else f"{piece.symbol} ({part})"
                bounded.append(CodePiece(name, start, "\n".join(current)))
        return bounded


def _source(lines: Sequence[str], node: ast.AST) -> str:
    """The lines ``node`` spans, its decorators included."""
    start = int(getattr(node, "lineno", 1))
    decorators = getattr(node, "decorator_list", None)
    if decorators:
        start = min(start, *(int(d.lineno) for d in decorators))
    end = int(getattr(node, "end_lineno", start) or start)
    return "\n".join(lines[start - 1 : end])


def _selector(rules: Sequence[str], stem: str) -> str:
    """The first selector of a group of CSS rules (comments skipped), or the file's stem."""
    for rule in rules:
        head = re.sub(r"/\*.*?\*/", "", rule, flags=re.S).split("{", 1)[0].strip()
        if head:
            return " ".join(head.split())[:60]
    return stem


def _line_of(text: str, heading: str) -> int:
    """The line a ``##`` heading stands on (1 when it has none)."""
    if not heading:
        return 1
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## ") and heading in line:
            return number
    return 1

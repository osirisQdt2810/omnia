"""Every path-like reference in tracked prose resolves: a comment, a docstring, a guide.

A move rewrites an import (something runs it); it does not rewrite a sibling pointer sitting in
a comment or a guide, and nothing short of reading every file catches those by hand — which is
exactly how round after round of this PR's own review kept finding one more. This is the
general form of that check: every ``src/omnia`` Python comment and docstring, every JS/CSS/HTML
comment, every guide and every top-level ``.claude`` doc, and every test module's comments and
docstrings, scanned for two shapes —

* a dotted ``omnia.…`` module or attribute chain;
* a slash path rooted at ``core``/``gui``/``plugins`` (``src/omnia``-relative), with or
  without a real extension on the last segment — ``gui/shell/kit/assets.with_tokens`` is read as
  the path ``gui/shell/kit/assets``, the ``.with_tokens`` left unchecked, since this shorthand
  names a module and one of its functions, not a file.

— and asserts each one names a real module, package or file. :mod:`tests.architecture.test_docstring_refs`
already checks a Sphinx role and a double-backtick literal inside a ``src/omnia`` docstring more
strictly (the attribute itself, not just the module); this test is the broader, looser net over
every other place the same kind of reference gets written.

:data:`_ALLOWED` is the escape hatch for a token that reads like a path but is not one — a
hypothetical example illustrating a naming rule (``tests/architecture/test_names.py``'s own
``hub/hub.py``), never a real reference left dangling by a move. ``.claude/DECISIONS.md``,
``JOURNAL.md`` and ``FEATURE_LOG.md`` are append-only logs whose entire content is a history of
paths that used to exist; excluded here rather than threaded with per-entry exemptions.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

SRC = REPO_ROOT / "src" / "omnia"

#: The kinds of file this test reads comments/docstrings out of.
_SCANNED_EXTS = (".py", ".js", ".css", ".html")
#: Every real extension a slash path's last segment, or a bare basename, is checked against.
_FILE_EXTS = (*_SCANNED_EXTS, ".json", ".sh")

#: ``{root segment: where it resolves from}``. ``core``/``gui``/``plugins`` are ``src/omnia``-
#: relative (the convention every docstring already writes them in); ``tests``/``scripts`` spell
#: their own repo-root-relative path in full, since nothing else would tell the two apart.
_ROOTS = {
    "core": REPO_ROOT / "src" / "omnia",
    "gui": REPO_ROOT / "src" / "omnia",
    "plugins": REPO_ROOT / "src" / "omnia",
    "tests": REPO_ROOT,
    "scripts": REPO_ROOT,
}

#: A dotted ``omnia.`` module/attribute chain.
_DOTTED = re.compile(r"\bomnia(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
#: A slash path rooted at one of :data:`_ROOTS`'s keys, 2+ segments, an optional real extension
#: on the last one, with a word boundary after so a longer extension (``.json`` after ``.js``)
#: is never cut short. A trailing ``.attr`` that is not a real extension is not consumed: the
#: path up to it is what gets checked (``gui/shell/kit/assets.with_tokens`` reads as the path
#: ``gui/shell/kit/assets``, the ``.with_tokens`` left unchecked — this shorthand names a module
#: and one of its functions, not a file).
_REPO_PATH = re.compile(
    r"\b(?:core|gui|plugins|tests|scripts)(?:/[\w-]+)+(?:\.(?:py|js|css|html|json|sh)\b)?"
)

#: Logs whose entire content narrates paths that used to exist; excluded rather than threaded
#: with a per-entry exemption (CONVENTIONS: these are append-only history).
_HISTORY_LOGS = frozenset({"DECISIONS.md", "JOURNAL.md", "FEATURE_LOG.md"})

#: ``(file relative to the repo root, token)`` a human confirmed is not a dangling reference —
#: a deliberately historical mention (past tense, narrating what a path used to be) or a
#: hypothetical example, never a live reference a move could leave dangling.
_ALLOWED: frozenset[tuple[str, str]] = frozenset(
    {
        # R8's own illustration of a name repeating its path's last word: invented, not real.
        ("tests/architecture/test_names.py", "hub/hub.py"),
        ("tests/architecture/test_names.py", "guard/scope_guard.py"),
        # "generic layer packages under plugins/gui" — prose shorthand for "plugins or gui",
        # not a path (there is no package literally named ``plugins/gui``).
        ("tests/architecture/test_names.py", "plugins/gui"),
        # "once stayed at `plugins/smart_notes`" (ADR-039) — explicitly past tense.
        ("tests/architecture/test_sections.py", "plugins/smart_notes"),
        # "the venv-side servers that used to be exempted here (…) are gone" — explicitly past
        # tense; the two tokens are a single path split across a wrapped ``#:`` comment line.
        (
            "tests/architecture/test_module_length.py",
            "core/system/native_runtimes/speech/server",
        ),
        (
            "tests/architecture/test_module_length.py",
            "core/intelligence/providers/tts/local/kokoro_server.py",
        ),
        # "handy for tests/JS docs" — "tests and JS docs", not a path.
        ("src/omnia/core/reviewer/web_injector.py", "tests/JS"),
        # A templated output filename (``live_100notes_<date>.json``); ``<date>`` is not a word
        # character, so the token the regex sees stops mid-name. Nothing to resolve: it names no
        # file until a real date is substituted in.
        (
            "tests/benchmarks/smart_notes_live.py",
            "tests/benchmarks/data/live_100notes_",
        ),
        # ``tests/i18n/pending/*.txt`` is read with ``directory.glob(...) if directory.is_dir()
        # else []`` (i18n_collect.Pending.load): the folder need not exist while no lane has an
        # unfinished area, which is the state today.
        (".claude/CONVENTIONS.md", "tests/i18n/pending"),
        ("tests/i18n/test_completeness.py", "tests/i18n/pending"),
        ("tests/i18n/i18n_collect.py", "tests/i18n/pending"),
    }
)


def _py_blocks(text: str) -> list[str]:
    """Every ``#`` comment (crudely — no string-literal awareness) and docstring in ``text``."""
    blocks = [m.group(0) for m in re.finditer(r"#.*", text)]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return blocks
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            doc = ast.get_docstring(node)
            if doc:
                blocks.append(doc)
    return blocks


def _comment_blocks(text: str, suffix: str) -> list[str]:
    """Every comment-ish block of ``text``, by its file kind — never a string or code body."""
    if suffix == ".py":
        return _py_blocks(text)
    if suffix in (".js", ".css"):
        return re.findall(r"/\*.*?\*/", text, re.DOTALL) + re.findall(r"//[^\n]*", text)
    if suffix == ".html":
        return re.findall(r"<!--.*?-->", text, re.DOTALL)
    if suffix == ".md":
        return [text]
    return []


def _tokens(blocks: list[str]) -> set[str]:
    found: set[str] = set()
    for block in blocks:
        found.update(m.group(0) for m in _DOTTED.finditer(block))
        found.update(m.group(0) for m in _REPO_PATH.finditer(block))
    return found


def _resolves(token: str, tree: SourceTree) -> bool:
    """Whether ``token`` names a real ``omnia`` module/attribute or a real repo path."""
    if token.startswith("omnia."):
        parts = token.split(".")
        return any(
            ".".join(parts[:cut]) in tree.modules for cut in range(len(parts), 0, -1)
        )
    base = _ROOTS[token.split("/", 1)[0]]
    if token.endswith(_FILE_EXTS):
        return (base / token).is_file()
    # A bare basename: a directory (a package), or any real extension — the ``.{css,js}``/
    # ``.*`` shorthand a comment uses for "both of this module's assets" or "whichever it is".
    return (base / token).is_dir() or any(
        (base / f"{token}{ext}").is_file() for ext in _FILE_EXTS
    )


#: This file's own prose is full of the very tokens it is checking the SHAPE of (``hub/hub.py``,
#: ``gui/shell/kit/assets.with_tokens``…) — excluded for the same reason ``table.py`` was
#: excluded from the legacy-path sweep it replaced: a module whose whole purpose is naming the
#: pattern is not an instance of the defect the pattern catches.
_SELF = Path(__file__)


def _files() -> list[Path]:
    found: list[Path] = []
    for ext in _SCANNED_EXTS:
        found += SRC.rglob(f"*{ext}")
    found += (REPO_ROOT / "docs").rglob("*.md")
    found += (
        p for p in (REPO_ROOT / ".claude").glob("*.md") if p.name not in _HISTORY_LOGS
    )
    found += (REPO_ROOT / "tests").rglob("*.py")
    return [p for p in found if "__pycache__" not in p.parts and p != _SELF]


def _rel(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


class TestEveryPathLikeReferenceResolves:
    """A comment, a docstring or a guide naming a path a move left behind fails here."""

    def test_every_reference_names_something_real(self, tree):
        broken = []
        for path in _files():
            rel = _rel(path)
            text = path.read_text(encoding="utf-8")
            for token in sorted(_tokens(_comment_blocks(text, path.suffix))):
                if (rel, token) in _ALLOWED or _resolves(token, tree):
                    continue
                broken.append(f"{rel}: {token}")

        assert broken == [], "dangling path-like references:\n" + "\n".join(broken)

    def test_the_walk_finds_references(self, tree):
        """The check above passes on an empty walk too; the tree must carry some."""
        found = any(
            _tokens(_comment_blocks(path.read_text(encoding="utf-8"), path.suffix))
            for path in _files()
        )

        assert found, "no path-like reference found; is the walk reading the files?"

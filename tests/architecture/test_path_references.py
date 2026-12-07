"""Every path-like reference in tracked prose resolves: a comment, a docstring, a guide.

A move rewrites an import (something runs it); it does not rewrite a sibling pointer sitting in
a comment or a guide, and nothing short of reading every file catches those by hand — which is
exactly how round after round of this PR's own review kept finding one more. This is the
general form of that check: every ``src/omnia`` Python comment and docstring, every JS/CSS/HTML
comment, every guide and every top-level ``.claude`` doc, and every test module's comments and
docstrings, scanned for three shapes —

* a dotted ``omnia.…`` module or attribute chain, checked by actually importing the longest
  module prefix and checking the attribute remainder — :class:`~.test_import_paths._PathResolver`,
  the same resolver :mod:`tests.architecture.test_docstring_refs` already reuses across test
  modules, not a weaker lookalike: ``"omnia"`` alone is a real module (``src/omnia/__init__.py``),
  so a check that stops at "some prefix is A module" is a tautology — every such token would
  "resolve" through the package root no matter what garbage follows it;
* a slash path rooted at ``core``/``gui``/``plugins`` (``src/omnia``-relative), with or
  without a real extension on the last segment — ``gui/shell/kit/assets.with_tokens`` is read as
  the path ``gui/shell/kit/assets``, the ``.with_tokens`` left unchecked, since this shorthand
  names a module and one of its functions, not a file;
* a bare dotted chain written relative to the surrounding package — this repo's most common and
  most fragile style (`` ``feedback.recheck_choice.RecheckChoice`` `` inside
  ``voice_answer/config.py``, a sibling's name with no ``omnia.`` or section prefix at all).
  Checked loosely, as a suffix of some real module's dotted name (there is no way to know
  generically which package it was written relative to): accepted at the longest segment-
  aligned match, the remainder read as an attribute and not itself verified.

— and asserts each one names something real. A floor and a bite test (below) keep this file from
silently going vacuous the way the dotted branch above once did for an entire round.

:data:`_ALLOWED` is the escape hatch for a token that reads like a path but is not one — a
hypothetical example illustrating a naming rule (``tests/architecture/test_names.py``'s own
``hub/hub.py``), a real file outside this check's reach (a dotted module path that is not under
``omnia`` at all, such as a packaging artefact's own name), never a real reference left dangling
by a move. ``.claude/DECISIONS.md``, ``JOURNAL.md`` and ``FEATURE_LOG.md`` are append-only logs
whose entire content is a history of paths that used to exist; excluded here rather than
threaded with per-entry exemptions.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tests.architecture.source_tree import SourceTree
from tests.architecture.test_import_paths import _PathResolver
from tests.conftest import REPO_ROOT

SRC = REPO_ROOT / "src" / "omnia"
#: How many distinct tokens the walk must find at least, so this cannot go quietly vacuous the
#: way the dotted branch once did for a whole round (~500 dotted + ~250 slash/relative today).
MIN_TOKENS = 700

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
#: A bare dotted chain written relative to the surrounding package — never anchored on
#: ``omnia``/``core``/``gui``/``plugins``/``tests``/``scripts`` (those are the two shapes
#: above), always inside a double-backtick literal (the convention every such reference in this
#: repo already uses), 2+ segments.
_RELATIVE_DOTTED = re.compile(r"``([a-z_][a-zA-Z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)``")
#: The root words :data:`_DOTTED`/:data:`_REPO_PATH` already own; a :data:`_RELATIVE_DOTTED`
#: match starting with one of these is the same reference, read twice.
_RESERVED_ROOTS = frozenset({"omnia", "core", "gui", "plugins", "tests", "scripts"})

#: Logs whose entire content narrates paths that used to exist; excluded rather than threaded
#: with a per-entry exemption (CONVENTIONS: these are append-only history).
_HISTORY_LOGS = frozenset({"DECISIONS.md", "JOURNAL.md", "FEATURE_LOG.md"})

#: A dotted ``omnia.…`` token whose *last* segment is one of these is a real filename, not a
#: module: ``omnia.toml``/``omnia.example.toml`` (the config), ``omnia.log`` (the crash log),
#: ``omnia.ankiaddon`` (the built distributable), ``omnia.git`` (a bare clone URL). Dozens of
#: comments/guides name these; nothing under ``src/omnia`` is itself named any of them, so this
#: is a blanket rule rather than a per-file :data:`_ALLOWED` entry for each mention.
_FILENAME_SUFFIXES = frozenset({"toml", "log", "ankiaddon", "git"})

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
        # A docstring's own placeholder for "some attribute of some class" — invented, not real.
        ("tests/architecture/test_import_paths.py", "omnia.x.Class.method"),
        # test_mechanical_diff.py's fixture is a fabricated ``BASE`` source string the test
        # mutates to exercise the diff tool; its crude ``#.*`` comment scan (``_py_blocks``)
        # cannot tell that string's contents apart from a real comment. ``omnia.core.config``
        # (the fixture's "old" path) and ``omnia.a.b``/``omnia.a.b.models`` (its "new" ones,
        # after a simulated rename) are both invented for the fixture, never a real reference.
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.core.config"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.core.config.models"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.a.b"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.a.b.models"),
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
        found.update(
            m.group(1)
            for m in _RELATIVE_DOTTED.finditer(block)
            if m.group(1).split(".", 1)[0] not in _RESERVED_ROOTS
        )
    return found


class _RelativeIndex:
    """What a bare, package-relative dotted reference (``domain.recheck_choice.RecheckChoice``,
    no ``omnia.``/section prefix at all) is checked against — there is no way to know generically
    which package it was written relative to, so this is deliberately loose, matched as a SUFFIX
    of some real module's dotted name rather than resolved from one exact anchor.
    """

    def __init__(self, tree: SourceTree) -> None:
        #: Every dotted suffix of every real module's own name (itself included):
        #: ``omnia.plugins.reviewing.voice_answer.feedback.recheck_choice`` contributes
        #: ``recheck_choice``, ``feedback.recheck_choice``,
        #: ``voice_answer.feedback.recheck_choice``… up to its own full name.
        self._suffixes = frozenset(
            ".".join(parts[cut:])
            for name in tree.modules
            for parts in [name.split(".")]
            for cut in range(len(parts))
        )
        #: Every real module's own (last-segment) name — the gate a chain must pass first.
        #: ``self.x``, ``window.omniaVoice``, ``col.sched``, ``sys.platform`` all read as a
        #: dotted chain too; none is a reference to anything under ``src/omnia``, and none
        #: would pass this gate (``self``/``window``/``col``/``sys`` name no real module). The
        #: reviewer-suggested shape — ``domain.``/``word_mastery.``/``quiz.`` — always does.
        self._basenames = frozenset(name.rpartition(".")[2] for name in tree.modules)

    def resolves(self, token: str) -> bool:
        """Whether ``token`` is a real module's suffix, a trailing attribute chain aside.

        Out of scope entirely — and so trivially true — unless the first segment is itself a
        real module's own name somewhere in the tree.
        """
        parts = token.split(".")
        if parts[0] not in self._basenames:
            return True
        return any(
            ".".join(parts[:cut]) in self._suffixes for cut in range(len(parts), 0, -1)
        )


def _resolves(
    token: str, tree: SourceTree, resolver: _PathResolver, relative: _RelativeIndex
) -> bool:
    """Whether ``token`` names a real ``omnia`` module/attribute or a real repo path."""
    if token.startswith("omnia."):
        if token.rsplit(".", 1)[1] in _FILENAME_SUFFIXES:
            return True
        return not resolver.target_problem(token)
    if "/" not in token:
        return relative.resolves(token)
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


@pytest.fixture(scope="module")
def resolver(tree) -> _PathResolver:
    return _PathResolver(tree)


@pytest.fixture(scope="module")
def relative(tree) -> _RelativeIndex:
    return _RelativeIndex(tree)


def _all_tokens() -> set[str]:
    found: set[str] = set()
    for path in _files():
        found |= _tokens(_comment_blocks(path.read_text(encoding="utf-8"), path.suffix))
    return found


class TestEveryPathLikeReferenceResolves:
    """A comment, a docstring or a guide naming a path a move left behind fails here."""

    def test_every_reference_names_something_real(self, tree, resolver, relative):
        broken = []
        for path in _files():
            rel = _rel(path)
            text = path.read_text(encoding="utf-8")
            for token in sorted(_tokens(_comment_blocks(text, path.suffix))):
                if (rel, token) in _ALLOWED or _resolves(
                    token, tree, resolver, relative
                ):
                    continue
                broken.append(f"{rel}: {token}")

        assert broken == [], "dangling path-like references:\n" + "\n".join(broken)

    def test_the_walk_finds_at_least_the_known_floor(self):
        """Passes on an empty walk too (``any(...)``) — this is the floor the round-5 review
        asked for, so the dotted half going quietly vacuous again fails here on its own,
        without waiting for a human to notice the count.
        """
        found = _all_tokens()

        assert len(found) >= MIN_TOKENS, (
            f"only {len(found)} tokens found (floor {MIN_TOKENS}); "
            "is the walk still reading every file kind?"
        )

    def test_a_known_dead_reference_of_each_shape_is_reported(
        self, tree, resolver, relative
    ):
        """Non-vacuous: a dotted path and a slash path this PR deleted must both still fail —
        the exact gap round 5 found (the dotted branch resolved through the bare package root
        no matter what followed it, and nothing pinned that it could ever fail again).
        """
        dead_dotted = "omnia.core.providers.registry"  # pre-regroup; this PR moved it
        dead_slash = "core/providers/registry.py"  # the same move, slash-shaped

        assert not _resolves(dead_dotted, tree, resolver, relative)
        assert not _resolves(dead_slash, tree, resolver, relative)

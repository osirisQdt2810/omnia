"""Moving a user tool's ``omnia`` imports to where those modules live now.

A user tool imports a few Omnia modules by path (ADR-039). When those paths move, a tool saved
on a learner's computer, a tool shipped in a sample and a tool carried in a transfer bundle all
still spell the old ones. :class:`ImportRewriter` rewrites them, and only them: the source span
of each ``import`` and ``from … import`` statement that names a moved module, and each dotted
chain in the body that spells one (``omnia.core.intelligence.speech.audio.wav.WavClip`` after
``import omnia.core.intelligence.speech.audio.wav``). A name that was renamed is imported under its old name
(``import … as``), so the rest of the tool stays byte for byte what it was.

An aliased import (``import omnia.core.audio as a``, ``from omnia.core import audio as a``) is
tracked too: its own statement already moves to the new module, but a chain hanging off the
alias (``a.AudioSidecar()``) cannot be told apart from any other attribute access by that
statement alone, so a renamed name reached through one is resolved against the ALIAS's legacy
module and, when a rename applies, rewritten to the fully-qualified new name — the rewriter
cannot make the alias itself follow a name to a module its own import did not move to.

Pure: no ``aqt``/``anki``. Reads the source with :mod:`ast` and executes nothing.
"""

from __future__ import annotations

import ast
from collections.abc import Mapping
from dataclasses import dataclass, field

from omnia.plugins.intelligence.smart_notes.toolbox.imports.table import (
    LEGACY_PATHS,
    RENAMED_NAMES,
)

#: Black's own line length (``pyproject.toml``): a rewritten ``from … import`` statement past
#: this re-wraps parenthesised, one name per line, rather than collapsing onto one long line.
_MAX_LINE = 88


@dataclass(frozen=True)
class Rewrite:
    """What :meth:`ImportRewriter.rewrite` made of one source.

    Attributes:
        text: The rewritten source (the original when nothing changed or it does not parse).
        moved: The legacy module paths it rewrote, in first-seen order.
        error: Why the source was left alone (``""`` when it parsed).
    """

    text: str
    moved: tuple[str, ...] = ()
    error: str = ""

    @property
    def changed(self) -> bool:
        """Whether :attr:`text` differs from the source it was made from."""
        return bool(self.moved)


@dataclass
class _Edit:
    start: int
    end: int
    text: str


@dataclass
class _Plan:
    edits: list[_Edit] = field(default_factory=list)
    moved: list[str] = field(default_factory=list)
    #: ``{local name: legacy module path}`` for a name an import statement bound to a module
    #: object (``import … as x``, or ``from … import submodule`` with or without ``as``), read
    #: back by :meth:`ImportRewriter._resolved_chain`.
    module_aliases: dict[str, str] = field(default_factory=dict)

    def note(self, legacy: str) -> None:
        if legacy not in self.moved:
            self.moved.append(legacy)


class ImportRewriter:
    """Rewrites the import statements of a tool's source from legacy paths to new ones.

    Args:
        paths: ``{legacy module path: new module path}``. A path below a key moves with it
            (``omnia.core.intelligence.speech.audio.wav`` follows ``omnia.core.intelligence.speech.audio``); the longest key wins.
        renamed: ``{(legacy module, old name): (new module, new name)}`` for a name that
            changed as it moved, looked up before ``paths``.
    """

    def __init__(
        self,
        paths: Mapping[str, str] = LEGACY_PATHS,
        renamed: Mapping[tuple[str, str], tuple[str, str]] = RENAMED_NAMES,
    ) -> None:
        self._paths = dict(paths)
        self._renamed = dict(renamed)
        self._keys = sorted(self._paths, key=len, reverse=True)

    def new_path(self, module: str) -> str | None:
        """Where ``module`` lives now, or None when it did not move."""
        for key in self._keys:
            if module == key or module.startswith(key + "."):
                return self._paths[key] + module[len(key) :]
        return None

    def rewrite(self, source: str) -> Rewrite:
        """Return ``source`` with every legacy ``omnia`` import moved to its new path.

        A source that does not parse is returned unchanged, with the reason. Running the result
        through again changes nothing: no new path starts with a legacy one.
        """
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            return Rewrite(source, error=f"line {exc.lineno}: {exc.msg}")
        offsets = _LineOffsets(source)
        plan = _Plan()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self._plan_import(node, offsets, plan)
            elif isinstance(node, ast.ImportFrom) and not node.level:
                self._plan_from(node, offsets, plan)
        self._plan_chains(tree, offsets, plan)
        if not plan.edits:
            return Rewrite(source)
        text = source
        for edit in sorted(plan.edits, key=lambda e: e.start, reverse=True):
            text = text[: edit.start] + edit.text + text[edit.end :]
        return Rewrite(text, tuple(plan.moved))

    # --- import statements -------------------------------------------------------------
    def _plan_import(
        self, node: ast.Import, offsets: _LineOffsets, plan: _Plan
    ) -> None:
        parts = []
        changed = False
        for alias in node.names:
            if alias.asname and alias.name.startswith("omnia."):
                plan.module_aliases[alias.asname] = alias.name
            new = self.new_path(alias.name)
            if new is not None:
                changed = True
                plan.note(alias.name)
            name = new or alias.name
            parts.append(f"{name} as {alias.asname}" if alias.asname else name)
        if changed:
            plan.edits.append(_Edit(*offsets.span(node), "import " + ", ".join(parts)))

    def _plan_from(
        self, node: ast.ImportFrom, offsets: _LineOffsets, plan: _Plan
    ) -> None:
        module = node.module or ""
        moved_module = self.new_path(module)
        groups: dict[str, list[str]] = {}
        changed = moved_module is not None
        if changed:
            plan.note(module)
        for alias in node.names:
            local = alias.asname or alias.name
            target, name = self._target(module, moved_module, alias.name, local, plan)
            if (target, name) != (moved_module or module, alias.name):
                changed = True
            groups.setdefault(target, []).append(
                name if local == name else f"{name} as {local}"
            )
        if not changed:
            return
        start, end = offsets.span(node)
        indent = offsets.indent(node)
        statements = [
            self._from_statement(target, names, indent)
            for target, names in groups.items()
        ]
        plan.edits.append(_Edit(start, end, f"\n{indent}".join(statements)))

    @staticmethod
    def _from_statement(target: str, names: list[str], indent: str) -> str:
        """One ``from target import names``, parenthesised, one name per line, when it is long.

        Rewritten tools are shown to the learner in the mandatory review dialog, so a name list
        that only got longer because a legacy module's new name is wordier should read the way
        the learner's own editor would wrap it, not collapse onto one line regardless of length.
        """
        joined = f"from {target} import {', '.join(names)}"
        if len(indent) + len(joined) <= _MAX_LINE:
            return joined
        body = "".join(f"{indent}    {name},\n" for name in names)
        return f"from {target} import (\n{body}{indent})"

    def _target(
        self,
        module: str,
        moved_module: str | None,
        name: str,
        local: str,
        plan: _Plan,
    ) -> tuple[str, str]:
        """Where ``from module import name`` imports ``name`` from now, and as what."""
        renamed = self._renamed.get((module, name))
        if renamed is not None:
            plan.note(f"{module}.{name}")
            return renamed
        submodule = self.new_path(f"{module}.{name}")
        if submodule is not None:
            plan.module_aliases[local] = f"{module}.{name}"
            if submodule != f"{moved_module}.{name}":
                plan.note(f"{module}.{name}")
                parent, _, leaf = submodule.rpartition(".")
                return parent, leaf
        return moved_module or module, name

    # --- dotted chains in the body -----------------------------------------------------
    def _plan_chains(self, tree: ast.AST, offsets: _LineOffsets, plan: _Plan) -> None:
        inner: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                inner.add(id(node.value))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Attribute) or id(node) in inner:
                continue
            dotted = _dotted(node)
            if dotted is None:
                continue
            legacy, new = self._resolved_chain(dotted, plan)
            if new is not None:
                plan.note(legacy)
                plan.edits.append(_Edit(*offsets.span(node), new))

    def _resolved_chain(self, dotted: str, plan: _Plan) -> tuple[str, str | None]:
        """``(legacy dotted path, its new spelling)`` for a chain rooted in ``omnia`` or an alias.

        An alias's own import statement already moves the module it is bound to, so a chain
        off one (``a.AudioSidecar`` after ``import omnia.core.audio as a``) only needs an edit
        when the NAME moved to a different module than its import did — the rewriter cannot
        make the alias itself follow it; a plain move that keeps the same module needs none,
        since the alias already resolves there.
        """
        if dotted.startswith("omnia."):
            return dotted, self._new_chain(dotted)
        root, _, rest = dotted.partition(".")
        legacy_root = plan.module_aliases.get(root)
        if legacy_root is None or not rest:
            return dotted, None
        legacy = f"{legacy_root}.{rest}"
        return legacy, self._renamed_chain(legacy)

    def _new_chain(self, dotted: str) -> str | None:
        """Where ``dotted`` (``a.b.Name`` or deeper) lives now: a renamed name first.

        Tried longest legacy module first (``cut`` from the end): a rename only ever moves a
        name one level below its legacy module, so this must win before :meth:`new_path`'s
        prefix match — that one matches the whole chain (the legacy module is a dotted prefix
        of ``dotted`` too) and would otherwise always return first, leaving the rename dead.
        """
        return self._renamed_chain(dotted) or self.new_path(dotted)

    def _renamed_chain(self, dotted: str) -> str | None:
        """Where ``dotted`` lands through :data:`RENAMED_NAMES` alone, longest prefix first."""
        parts = dotted.split(".")
        for cut in range(len(parts) - 1, 0, -1):
            renamed = self._renamed.get((".".join(parts[:cut]), parts[cut]))
            if renamed is not None:
                return ".".join([*renamed, *parts[cut + 1 :]])
        return None


def _dotted(node: ast.expr) -> str | None:
    """``a.b.c`` for a chain of names, or None for anything else (a call, a subscript…)."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    parts.append(node.id)
    return ".".join(reversed(parts))


class _LineOffsets:
    """Turns an AST node's ``(line, UTF-8 byte column)`` positions into string offsets."""

    def __init__(self, source: str) -> None:
        self._lines = source.splitlines(keepends=True)
        self._starts = [0]
        for line in self._lines:
            self._starts.append(self._starts[-1] + len(line))

    def _offset(self, line: int, byte_col: int) -> int:
        text = self._lines[line - 1] if line - 1 < len(self._lines) else ""
        column = len(text.encode("utf-8")[:byte_col].decode("utf-8", "replace"))
        return self._starts[line - 1] + column

    def span(self, node: ast.AST) -> tuple[int, int]:
        start = self._offset(node.lineno, node.col_offset)  # type: ignore[attr-defined]
        end = self._offset(node.end_lineno, node.end_col_offset)  # type: ignore[attr-defined]
        return start, end

    def indent(self, node: ast.AST) -> str:
        line = self._lines[node.lineno - 1]  # type: ignore[attr-defined]
        return line[: len(line) - len(line.lstrip(" \t"))]

"""The reviewing and grading plugins, and the reviewer seams, serve every deck: none of them is
written for one sample.

A sample's own behaviour is a sample feature that composes the general seams (ADR-040, ADR-108).
``test_layering`` refuses the import the wrong way round; this refuses the name: no identifier
and no string that runs, in ``plugins/reviewing``, ``plugins/grading``, ``core/reviewer`` or the
``gui`` packages that mirror them, may name a sample, a sample feature, a sample's note type, or
speak of what one deck is made of (:data:`DECK_WORDS`). Docstrings, comments and the words a
learner reads (``Text``, ``Help``, ``t``) may: a guide needs its examples.

A card template's name ("Exam", "Scene") is an ordinary word, so it is refused only as a whole
string.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import registered_sample_features
from tests.conftest import REPO_ROOT, SRC_ROOT

_OMNIA = SRC_ROOT / "omnia"
BASE = (
    _OMNIA / "plugins" / "reviewing",
    _OMNIA / "plugins" / "grading",
    _OMNIA / "core" / "reviewer",
    _OMNIA / "gui" / "reviewing",
    _OMNIA / "gui" / "grading",
)
#: What one deck is made of.
DECK_WORDS = frozenset({"lesson", "lessons", "idea", "ideas", "ielts"})
#: Calls whose words a learner reads.
_READ = frozenset({"Text", "Help", "t"})

#: What names one today, by module, with why. Shrink only: a new entry is a new coupling.
KNOWN: dict[str, dict[str, str]] = {
    "core/reviewer/voice_input/spoken/choice.py": {
        "idea": "a word of “no idea”, one way to say I don't know",
    },
}


def _words(name: str) -> list[str]:
    """``cardSteps_of`` → ``["card", "steps", "of"]``."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    return re.findall(r"[a-z0-9]+", spaced.casefold())


class SampleNames:
    """Everything the shipped samples are called by."""

    def __init__(self) -> None:
        samples = SampleCatalog(REPO_ROOT / "docs" / "samples").samples(
            include_hidden=True
        )
        notes = [sample.note_type for sample in samples if sample.note_type]
        self.names = [
            _words(name)
            for name in (
                *(sample.id for sample in samples),
                *registered_sample_features(),
                *(note.name for note in notes),
            )
        ]
        self.templates = {
            template.name for note in notes for template in note.templates
        }

    def in_name(self, name: str) -> bool:
        """Whether ``name`` (an identifier or a string) carries one, or a deck's word."""
        words = _words(name)
        if DECK_WORDS & set(words):
            return True
        return any(
            words[at : at + len(found)] == found
            for found in self.names
            for at in range(len(words) - len(found) + 1)
        )


def _skipped(tree: ast.AST) -> set[int]:
    """The nodes that are explanation: docstrings, and what a learner reads."""
    skip: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
            skip.add(id(body[0].value))
        if isinstance(node, ast.Call):
            called = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if called in _READ:
                skip |= {id(inner) for inner in ast.walk(node)}
    return skip


def _named(tree: ast.AST) -> Iterator[tuple[int, str, bool]]:
    """``(line, what, whether it is a string)`` of every name and string that runs."""
    skip = _skipped(tree)
    for node in ast.walk(tree):
        if id(node) in skip:
            continue
        line = getattr(node, "lineno", 0)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield line, node.value, True
        for attribute in ("id", "attr", "name", "arg", "asname"):
            value = getattr(node, attribute, None)
            if isinstance(value, str):
                yield line, value, False


def _modules() -> list[Path]:
    return sorted(p for root in BASE for p in root.rglob("*.py"))


@pytest.fixture(scope="module")
def sample_names() -> SampleNames:
    return SampleNames()


def test_the_samples_are_read(sample_names):
    assert ["ielts", "listening"] in sample_names.names
    assert ["study", "path"] in sample_names.names
    assert "Exam" in sample_names.templates


def test_no_base_module_names_a_sample(sample_names):
    new, gone = [], []
    for path in _modules():
        module = path.relative_to(_OMNIA).as_posix()
        known = KNOWN.get(module, {})
        found = {
            what: line
            for line, what, is_text in _named(ast.parse(path.read_text("utf-8")))
            if sample_names.in_name(what)
            or (is_text and what in sample_names.templates)
        }
        new += [f"{module}:{at}: {w!r}" for w, at in found.items() if w not in known]
        gone += [f"{module}: {what!r}" for what in known if what not in found]

    assert not new, "a base plugin names one sample:\n" + "\n".join(new)
    assert not gone, "no longer named: take it out of KNOWN:\n" + "\n".join(gone)


@pytest.mark.parametrize(
    ("code", "caught"),
    [
        ("def grade_lesson(card): ...", True),
        ("class IdeaTimer: ...", True),
        ('if note_type == "IELTS Listening": ...', True),
        ('lookup("study_path.now")', True),
        ('if card == "Exam": ...', True),
        ('help = Text("Pause an Exam", "Tạm dừng Exam")', False),
        ('"""An Exam card, say, or one idea of a lesson."""', False),
        ('mode = "example"', False),
        ("def grade_step(card): ...", False),
    ],
)
def test_what_counts_as_naming_one(sample_names, code, caught):
    found = [
        what
        for _line, what, is_text in _named(ast.parse(code))
        if sample_names.in_name(what) or (is_text and what in sample_names.templates)
    ]

    assert bool(found) is caught, found

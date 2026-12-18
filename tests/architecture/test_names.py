"""Module and package names say what the code does, once (CONVENTIONS, "Package structure").

- R7: no name shadows a standard-library module (``logging``, ``http``, ``html``…): inside the
  package it reads as the stdlib one, and a bare ``import`` of it in a script picks the wrong one.
- R8: a name does not end in a word its own path already says (``hub/hub.py``,
  ``guard/scope_guard.py``); singular and plural count as one word. When the class's whole
  name is in the path, the module is named for what the class does (``repository/facade.py``).
  An interface module is named for its concept (ADR-110): a module defining an abstract class
  may be its package's name in the singular (``tasks/task.py``, ``transport/transport.py``) or
  the last word of that class's name (``providers/llm/provider.py`` for ``LLMProvider``).
- R9: among one package's own modules, at most two share a first word and at most two a last
  word: three ``speech_*`` siblings are a subpackage waiting to be made.
- R10: a module under :data:`SMALL_MODULE` lines that exactly one sibling imports (and not the
  package ``__init__``) is merged into that sibling.
- R12: no package under ``plugins`` or ``gui`` is a generic layer (``domain``, ``integration``,
  ``ui``, ``utils``…), and no module is named ``logic``, ``utils`` or ``helpers``: a subpackage
  is named for what its code does.
"""

from __future__ import annotations

import re
import sys
from collections import Counter

import pytest

from tests.architecture.interfaces import Interfaces
from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

#: Modules the stdlib dropped after Python 3.10 (Anki's minimum): still taken on 3.10-3.12.
_REMOVED_FROM_STDLIB = frozenset(
    {
        "aifc",
        "asynchat",
        "asyncore",
        "audioop",
        "cgi",
        "cgitb",
        "chunk",
        "crypt",
        "distutils",
        "imghdr",
        "imp",
        "lib2to3",
        "mailcap",
        "msilib",
        "nis",
        "nntplib",
        "ossaudiodev",
        "pipes",
        "smtpd",
        "sndhdr",
        "spwd",
        "sunau",
        "telnetlib",
        "uu",
        "xdrlib",
    }
)
STDLIB_NAMES = frozenset(sys.stdlib_module_names) | _REMOVED_FROM_STDLIB

#: Shared words a package's own modules may each start (or end) with at most this often.
MAX_SHARED_WORD = 2
#: A module shorter than this that one sibling alone imports belongs inside that sibling.
SMALL_MODULE = 40

#: Generic layer names a plugin or gui package may not take (R12).
GENERIC_PACKAGES = frozenset(
    {
        "domain",
        "integration",
        "ui",
        "logic",
        "utils",
        "helpers",
        "misc",
        "common",
        "runtime",
    }
)
GENERIC_MODULES = frozenset({"logic", "utils", "helpers"})

#: R8 exemptions, each with its reason: a package that must carry its component's id (R15 in
#: ``test_gui_tree``), where the id is persisted (ADR-010) and repeats its section's word.
NAMED_BY_PERSISTED_ID = {
    # Answer Grading's id (ADR-094), under the Grading section.
    "omnia.plugins.grading.answer_grading": "answer_grading",
    "omnia.gui.grading.answer_grading": "answer_grading",
}
#: R8 exemptions by design, each with its reason.
NAMED_BY_DESIGN = {
    # What samples are made of, beside the library that manages them (ADR-108): one sample's
    # code is ``samples/sample/<name>``, read as "the sample <name>".
    "omnia.plugins.samples.sample": "sample",
    "omnia.gui.samples.sample": "sample",
}


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def fold(word: str) -> str:
    """One spelling for the singular and plural of ``word`` (``runtimes`` → ``runtime``)."""
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _leaf(module: ModuleFile) -> str:
    return module.name.rpartition(".")[2]


def _named(tree: SourceTree) -> list[ModuleFile]:
    """Every package and module below ``omnia`` (``omnia`` itself has no name to judge)."""
    return [m for m in tree.under("omnia") if m.name != "omnia"]


def stdlib_offenders(tree: SourceTree) -> set[str]:
    """R7: names that shadow a standard-library module."""
    return {m.name for m in _named(tree) if _leaf(m) in STDLIB_NAMES}


_CAMEL_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z0-9]+")


def _named_for_its_concept(interfaces: Interfaces, module: ModuleFile) -> bool:
    """An interface module named for its package's concept or its abstract class's (R8)."""
    if module.is_package:
        return False
    abstract = interfaces.abstract_classes(module)
    if not abstract:
        return False
    word = fold(_leaf(module))
    package = module.name.rpartition(".")[0].rpartition(".")[2]
    concepts = {fold(package.split("_")[-1])}
    for name in abstract:
        words = _CAMEL_WORD.findall(name)
        if words:
            concepts.add(fold(words[-1].lower()))
    return word in concepts


def repeated_word_offenders(tree: SourceTree) -> set[str]:
    """R8: names whose last word is a word of their own package path."""
    found = set()
    interfaces = Interfaces(tree)
    for module in _named(tree):
        if module.name in NAMED_BY_PERSISTED_ID or module.name in NAMED_BY_DESIGN:
            continue
        parts = module.name.split(".")[1:]
        path_words = {fold(w) for part in parts[:-1] for w in part.split("_")}
        if fold(parts[-1].split("_")[-1]) in path_words and not _named_for_its_concept(
            interfaces, module
        ):
            found.add(module.name)
    return found


def shared_word_offenders(tree: SourceTree) -> set[str]:
    """R9: ``package:first:word`` / ``package:last:word`` shared by three or more modules."""
    found = set()
    for package in tree.packages("omnia"):
        stems = [_leaf(m) for m in tree.own_modules(package)]
        for end, index in (("first", 0), ("last", -1)):
            counts = Counter(fold(stem.split("_")[index]) for stem in stems)
            found.update(
                f"{package.name}:{end}:{word}"
                for word, count in counts.items()
                if count > MAX_SHARED_WORD
            )
    return found


def _importers(tree: SourceTree) -> dict[str, set[str]]:
    """``{module: the src/scripts modules that import it}``, lazy imports included."""
    found: dict[str, set[str]] = {}
    for module in tree.modules.values():
        if not module.name.startswith(("omnia", "scripts")):
            continue
        for ref in module.imports():
            targets = {ref.module} | {f"{ref.module}.{n}" for n in ref.names}
            for target in targets:
                if target in tree.modules and target != module.name:
                    found.setdefault(target, set()).add(module.name)
    return found


def small_module_offenders(tree: SourceTree) -> set[str]:
    """R10: short modules imported by one sibling only, not by their package's ``__init__``."""
    importers = _importers(tree)
    found = set()
    for module in tree.under("omnia"):
        if module.is_package or len(module.source.splitlines()) >= SMALL_MODULE:
            continue
        users = importers.get(module.name, set())
        package = module.package
        if len(users) == 1:
            (user,) = users
            if user != package and user.rpartition(".")[0] == package:
                found.add(module.name)
    return found


def generic_name_offenders(tree: SourceTree) -> set[str]:
    """R12: generic layer packages under plugins/gui, and generic module names anywhere."""
    found = set()
    for module in _named(tree):
        leaf = _leaf(module)
        if module.is_package:
            if module.name.startswith(("omnia.plugins.", "omnia.gui.")) and (
                leaf in GENERIC_PACKAGES
            ):
                found.add(module.name)
        elif leaf in GENERIC_MODULES:
            found.add(module.name)
    return found


class TestNames:
    def test_no_name_shadows_the_standard_library(self, tree):
        assert sorted(stdlib_offenders(tree)) == [], "R7"

    def test_no_name_ends_in_a_word_its_path_says(self, tree):
        assert sorted(repeated_word_offenders(tree)) == [], "R8"

    def test_at_most_two_siblings_share_a_first_or_last_word(self, tree):
        assert sorted(shared_word_offenders(tree)) == [], "R9"

    def test_a_small_module_one_sibling_imports_is_merged_into_it(self, tree):
        assert sorted(small_module_offenders(tree)) == [], "R10"

    def test_no_generic_layer_names(self, tree):
        assert sorted(generic_name_offenders(tree)) == [], "R12"


def fake_module(
    tree: SourceTree, name: str, source: str = '"""Fake."""\n', package: bool = False
) -> ModuleFile:
    """Add a module that exists only in ``tree``'s index, to prove a rule finds it."""
    tail = "__init__.py" if package else "fake.py"
    module = ModuleFile(name, REPO_ROOT / "fake" / tail, source=source)
    tree.modules[name] = module
    return module


@pytest.fixture
def fresh() -> SourceTree:
    """An index of its own, for a test that adds fake modules to it."""
    return SourceTree(REPO_ROOT)


class TestTheRulesBite:
    """Each rule finds what it is written to find, so an empty result means something."""

    def test_fold_treats_singular_and_plural_alike(self):
        assert fold("runtimes") == fold("runtime")
        assert fold("categories") == fold("category")
        assert fold("class") == "class"

    def test_a_stdlib_name_is_found(self, fresh):
        fake_module(fresh, "omnia.core.fake.logging")
        assert "omnia.core.fake.logging" in stdlib_offenders(fresh)

    def test_a_repeated_last_word_is_found(self, fresh):
        fake_module(fresh, "omnia.core.hubs.hub")
        fake_module(fresh, "omnia.core.guard.scope_guard")
        found = repeated_word_offenders(fresh)
        assert {"omnia.core.hubs.hub", "omnia.core.guard.scope_guard"} <= found

    def test_an_interface_module_may_be_named_for_its_concept(self, fresh):
        abstract = "from abc import ABC\nclass {0}(ABC): ...\n"
        fake_module(fresh, "omnia.core.fake.tasks.task", abstract.format("CleanUp"))
        fake_module(fresh, "omnia.core.fakes.llm.fake", abstract.format("LLMFake"))
        fake_module(fresh, "omnia.core.fake.modes.mode", "class Mode: ...\n")
        found = repeated_word_offenders(fresh)
        assert "omnia.core.fake.tasks.task" not in found
        assert "omnia.core.fakes.llm.fake" not in found
        # Not an interface: the exemption does not reach a concrete class.
        assert "omnia.core.fake.modes.mode" in found

    def test_three_siblings_sharing_a_word_are_found(self, fresh):
        fake_module(fresh, "omnia.core.fake", package=True)
        for stem in ("speech_check", "speech_test", "speech_words"):
            fake_module(fresh, f"omnia.core.fake.{stem}")
        assert "omnia.core.fake:first:speech" in shared_word_offenders(fresh)

    def test_a_small_module_one_sibling_imports_is_found(self, fresh):
        fake_module(fresh, "omnia.core.fake", package=True)
        fake_module(fresh, "omnia.core.fake.tiny")
        fake_module(
            fresh, "omnia.core.fake.user", "from omnia.core.fake.tiny import X\n"
        )
        assert "omnia.core.fake.tiny" in small_module_offenders(fresh)

    def test_a_generic_layer_is_found(self, fresh):
        fake_module(fresh, "omnia.plugins.fake.domain", package=True)
        fake_module(fresh, "omnia.core.fake.utils")
        found = generic_name_offenders(fresh)
        assert {"omnia.plugins.fake.domain", "omnia.core.fake.utils"} <= found

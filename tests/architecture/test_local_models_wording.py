"""The AI settings' "Native runtimes" is called "Local models" on screen, everywhere.

The tab says what it is for: running AI models on this computer. The old name ("Native
runtimes", in Vietnamese "Runtime cục bộ") must not come back in anything a learner reads:

* the in-app guides (``docs/guidance``), English and Vietnamese;
* every interface string in Python: the ``Text(en, vi)`` and ``t(en, vi)`` pairs;
* the pages' markup and scripts (``.html``, ``.js``), comments aside.

Code keeps its names: the ``native_runtimes`` package, the ``NativeRuntime`` class, the
``native_runtimes`` op and the ``native_envs`` folder are identifiers, not words on screen.
They are the only allowlist (:data:`IDENTIFIERS`), removed before a text is searched.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from tests.conftest import REPO_ROOT, SRC_ROOT

#: The retired name, in English (any case, spaced or hyphenated) and in Vietnamese.
RETIRED = re.compile(r"native[ \-]runtimes?|runtime cục bộ", re.IGNORECASE)

#: Code identifiers that may carry the words: never shown, so never searched.
IDENTIFIERS = re.compile(r"\w*native_runtimes?\w*|\w*NativeRuntimes?\w*|native_envs")

#: The calls an interface string is made with (``core/language/i18n``).
_PAIRS = {"Text", "t"}

_JS_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def _hits(text: str) -> list[str]:
    return RETIRED.findall(IDENTIFIERS.sub("", text))


def _guide_offenders() -> dict[str, list[str]]:
    found = {}
    for page in sorted((REPO_ROOT / "docs" / "guidance").rglob("*.md")):
        hits = _hits(page.read_text(encoding="utf-8"))
        if hits:
            found[page.relative_to(REPO_ROOT).as_posix()] = hits
    return found


def _pair_strings(source: str) -> list[str]:
    """Every string a ``Text(...)`` or ``t(...)`` call is given, in one module."""
    strings = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if name not in _PAIRS:
            continue
        strings.extend(
            arg.value
            for arg in node.args
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
        )
    return strings


def _python_offenders(root: Path) -> dict[str, list[str]]:
    found = {}
    for module in sorted(root.rglob("*.py")):
        if "__pycache__" in module.parts:
            continue
        hits = [
            hit
            for text in _pair_strings(module.read_text(encoding="utf-8"))
            for hit in _hits(text)
        ]
        if hits:
            found[module.relative_to(REPO_ROOT).as_posix()] = hits
    return found


def _page_offenders(root: Path) -> dict[str, list[str]]:
    found = {}
    for asset in sorted(root.rglob("*")):
        if asset.suffix not in (".js", ".html"):
            continue
        text = asset.read_text(encoding="utf-8")
        text = _HTML_COMMENT.sub("", text) if asset.suffix == ".html" else text
        hits = _hits(_JS_COMMENT.sub("", text))
        if hits:
            found[asset.relative_to(REPO_ROOT).as_posix()] = hits
    return found


class TestNoNativeRuntimesOnScreen:
    def test_the_guides_say_local_models(self):
        assert _guide_offenders() == {}

    def test_no_interface_string_says_native_runtimes(self):
        assert _python_offenders(SRC_ROOT / "omnia") == {}

    def test_no_page_says_native_runtimes(self):
        assert _page_offenders(SRC_ROOT / "omnia") == {}


class TestTheCheckBites:
    def test_an_interface_pair_is_caught(self):
        source = 'X = Text("Open Native runtimes", "Mở Runtime cục bộ")\n'

        assert _pair_strings(source) == ["Open Native runtimes", "Mở Runtime cục bộ"]
        assert len(_hits(" ".join(_pair_strings(source)))) == 2

    def test_a_log_line_or_an_identifier_is_not(self):
        source = 'logger.error("a native runtime failed")\nNativeRuntime = 1\n'

        assert _pair_strings(source) == []
        assert _hits("send('native_runtimes'); class NativeRuntime: native_envs") == []

    def test_a_comment_in_a_page_is_not(self):
        text = "// Native runtimes, once\n/* Native runtimes */ t('Local models')"

        assert _hits(_JS_COMMENT.sub("", text)) == []

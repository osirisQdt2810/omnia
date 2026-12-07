"""Find every user-visible string in ``src/omnia`` and whether it carries its Vietnamese.

Shared by ``test_completeness`` (nothing bare outside the pending areas) and ``test_glossary``
(every pair agrees with the terminology). Run it directly for the coverage of every area,
pending ones included, and the bare strings of one area::

    python tests/i18n/i18n_collect.py                 # coverage table
    python tests/i18n/i18n_collect.py smart_notes     # + that area's findings (area or glob)

Four scanners, one result shape:

* :class:`PythonScanner` (``ast``) — ``Text(...)``/``t(...)`` pairs, the ways a pair goes wrong
  (no Vietnamese, an f-string or non-literal English, ``t()`` at import time), and bare literals
  reaching a UI SINK: a Qt setter or constructor, ``hint_label``/``hint_with_details``/
  ``rich_tooltip``, Anki's ``showInfo``/``showWarning``/``showCritical``/``askUser``/``tooltip``,
  ``QMessageBox.question(...)``, ``GraderStatus(...)``, ``ProviderError(...)``, and (in ``gui/``
  and ``plugins/``) dict values under a UI key (:data:`UI_DICT_KEYS`).
* :class:`JsScanner` (a small tokenizer) over ``gui/**/web/*.js`` — ``t(en, vi)`` pairs, a
  one-argument ``t()``, and bare literals assigned to ``textContent``/``innerText``/
  ``innerHTML``/``title``/``placeholder``/``alt``/``label``, passed to ``el(tag, cls, text)``,
  ``confirm``/``alert`` or ``setAttribute("title"|"placeholder"|"aria-label"|"alt", …)``, under
  an object key in :data:`UI_DICT_KEYS`, or written as text/attributes inside markup strings.
* :class:`HtmlScanner` (``html.parser``) over ``gui/**/web/*.html`` — every text node and every
  ``title``/``placeholder``/``aria-label``/``alt`` needs its ``data-vi…`` twin.
* :class:`RegistryScanner` (imports the registry) — each plugin's ``description``/``usage``/
  ``tooltip``; for a plugin drawn by the generic form, each field's label, help, section, choice
  labels and bands; the settings categories' titles and blurbs; the windows the sidebar opens.

"Bare" means a literal that reads as words to a person (:func:`is_human`): placeholders, tags,
identifiers (``omnia-card``, ``set-language``), URLs and strings made only of protected terms
(``"Omnia"``, ``"FSRS"``) are not. Opt out of one line with ``# i18n: keep`` (Python) or
``// i18n: keep`` (JS); in HTML, ``i18n: keep`` anywhere on the line (``<!-- i18n: keep -->``).
"""

from __future__ import annotations

import ast
import fnmatch
import inspect
import re
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional

TESTS_I18N = Path(__file__).resolve().parent
REPO = TESTS_I18N.parents[1]
SRC = REPO / "src" / "omnia"
PENDING_DIR = TESTS_I18N / "pending"
KEEP = "i18n: keep"

# --- terminology --------------------------------------------------------------------------

#: Terms that stay English inside Vietnamese text (CONVENTIONS, "i18n"). Plugin names, provider
#: names and model ids are added from the registries by :func:`protected_terms`.
PROTECTED_TERMS: tuple[str, ...] = (
    # Brands and products
    "Omnia",
    "Anki",
    "AnkiWeb",
    "AnkiConnect",
    "AnkiDroid",
    "AnkiMobile",
    "FSRS",
    "Gemini",
    "Vertex AI",
    "AI Studio",
    "OpenRouter",
    "OpenAI",
    "Anthropic",
    "Claude",
    "Google",
    "Google Cloud",
    "Edge TTS",
    "Piper",
    "VietTTS",
    "Kokoro",
    "Whisper",
    "Chrome",
    "Firefox",
    "macOS",
    "Windows",
    "Ubuntu",
    "Linux",
    "AI",
    "API",
    "LLM",
    "TTS",
    "JSON",
    "URL",
    "IPA",
    "EN",
    "VI",
    "OK",
    # Anki's own words: its buttons, its menus, its nouns
    "Again",
    "Hard",
    "Good",
    "Easy",
    "Browse",
    "Tools",
    "note type",
    "card template",
    "deck",
    "field",
    # Memory Stages vocabulary
    "retrievability",
    "stability",
    "cued",
    "produce",
    "choice",
    "Core",
    "Truth",
    "Relation",
)
#: Lower-case terms matched regardless of case and with a plural ``s`` ("Decks", "fields").
_NOUN_TERMS = frozenset(
    {"note type", "card template", "deck", "field", "retrievability", "stability"}
)
#: Memory Stages format names that are also ordinary words: a term only when marked as one
#: (``**choice**``, `` `choice` ``, ``"choice"``, “choice”).
_ROLE_TERMS = frozenset({"cued", "produce", "choice"})


#: The one Vietnamese for a recurring UI string, enforced when a pair's whole English is one of
#: these (test_glossary). The table in CONVENTIONS ("i18n") is its human-readable copy — change
#: both together.
STANDARD_VI: dict[str, str] = {
    "Settings": "Cài đặt",
    "Configure…": "Thiết lập…",
    "Save": "Lưu",
    "Cancel": "Hủy",
    "Close": "Đóng",
    "Back": "Quay lại",
    "Open": "Mở",
    "Install": "Cài",
    "Remove": "Gỡ",
    "Delete": "Xóa",
    "Add": "Thêm",
    "Edit": "Sửa",
    "Search": "Tìm kiếm",
    "Apply": "Áp dụng",
    "Reset": "Đặt lại",
    "Refresh": "Làm mới",
    "Copy": "Sao chép",
    "Stop": "Dừng",
    "Try again": "Thử lại",
    "Preview": "Xem trước",
    "Details": "Chi tiết",
    "Details →": "Chi tiết →",
    "How to use": "Cách dùng",
    "What it is": "Đây là gì",
    "What it does": "Tác dụng",
    "What it does on your cards": "Tác dụng trên thẻ của bạn",
    "Example": "Ví dụ",
    "Tips": "Mẹo",
    "Terms": "Thuật ngữ",
    "Enabled": "Đang bật",
    "Disabled": "Đang tắt",
    "On": "Bật",
    "Off": "Tắt",
    "Yes": "Có",
    "No": "Không",
    "Language": "Ngôn ngữ",
    "Guide": "Hướng dẫn",
    "Help": "Trợ giúp",
    "Default": "Mặc định",
    "Omnia’s default": "Mặc định của Omnia",
    "Loading…": "Đang tải…",
    "Saving…": "Đang lưu…",
    "Saved": "Đã lưu",
    "Error": "Lỗi",
    "Status": "Trạng thái",
    "Why this matters": "Vì sao nên quan tâm",
    "Show less": "Thu gọn",
    "Sync": "Đồng bộ",
    "Copied": "Đã sao chép",
    "Done": "Xong",
    "Running…": "Đang chạy…",
    "Installing…": "Đang cài…",
    "Not installed": "Chưa cài",
    "Generate": "Tạo",
    "Import": "Nhập",
    "Provider": "Nhà cung cấp",
    "(default)": "(mặc định)",
    "(not set)": "(chưa đặt)",
}


def _registry_terms() -> list[str]:
    """Plugin and sample feature names, provider ids and curated model ids, from the live
    registries."""
    terms: list[str] = []
    try:
        import omnia.plugins  # noqa: F401  (registration side effect)
        from omnia.core.registry import COMPONENT_REGISTRY
        from omnia.plugins.samples.sample_library.features import (
            SAMPLE_FEATURE_REGISTRY,
        )

        terms += [cls.name for cls in COMPONENT_REGISTRY.values() if cls.name]
        terms += [cls.name for cls in SAMPLE_FEATURE_REGISTRY.values() if cls.name]
    except (
        Exception
    ):  # pragma: no cover - the completeness test reports a broken registry
        pass
    try:
        from omnia.core.intelligence.providers.llm import _TEXT_MODELS, LLM_PROVIDERS
        from omnia.core.intelligence.providers.stt import available_stt_providers
        from omnia.core.intelligence.providers.tts import TTS_PROVIDERS

        terms += [*LLM_PROVIDERS, *TTS_PROVIDERS, *available_stt_providers()]
        for models in _TEXT_MODELS.values():
            terms += list(models)
    except Exception:  # pragma: no cover
        pass
    return terms


_TERMS_CACHE: Optional[tuple[str, ...]] = None


def protected_terms() -> tuple[str, ...]:
    """Every protected term, longest first (so "Vertex AI" is matched before "AI")."""
    global _TERMS_CACHE
    if _TERMS_CACHE is None:
        terms = dict.fromkeys([*PROTECTED_TERMS, *_registry_terms()])
        _TERMS_CACHE = tuple(sorted(terms, key=len, reverse=True))
    return _TERMS_CACHE


def term_pattern(term: str) -> re.Pattern[str]:
    """How ``term`` is found in a text (see :data:`_NOUN_TERMS` and :data:`_ROLE_TERMS`)."""
    word = re.escape(term)
    if term in _ROLE_TERMS:
        return re.compile(rf"(?:\*\*|`|\"|“){word}(?:\*\*|`|\"|”)")
    if term in _NOUN_TERMS:
        return re.compile(rf"(?<![\w-]){word}s?(?![\w-])", re.IGNORECASE)
    return re.compile(rf"(?<![\w-]){word}(?![\w-])")


def strip_protected(text: str) -> str:
    """``text`` with every protected term blanked out."""
    for term in protected_terms():
        if term in _ROLE_TERMS:
            continue
        text = term_pattern(term).sub(" ", text)
    return text


# --- what counts as words -----------------------------------------------------------------

#: A tag, including the halves of one split across two string literals (``'<path d="'`` …
#: ``'"></path>'``), as markup is in a page bundle that builds it by concatenation.
_TAG = re.compile(r"<[^>]*>|<[^>]*$|^[^<>]*>")
_NOISE = re.compile(
    r"\{[^{}]*\}|%\([a-z_]+\)[sdrf]|%[sdrfi]|&[a-z]+;|&#\d+;|\\u[0-9a-fA-F]{4}"
)
#: One code-like token: it carries punctuation no word does (``omnia-card``, ``a/b.md``,
#: ``translate(``), or it is camelCase (``viewBox``).
_CODE = re.compile(
    r"[\w.:;/\\#%=@*?!\[\]()+,|$^'\"-]*[-_.:;/#=@\[\]$()\"]"
    r"[\w.:;/\\#%=@*?!\[\]()+,|$^'\"-]*"
    r"|[a-z]+[A-Z][A-Za-z0-9]*"
)
_LOWER_WORD = re.compile(r"[a-z]+")
_URL = re.compile(r"^(?:https?|mailto|file|data|javascript):", re.IGNORECASE)
_LETTERS = re.compile(r"[A-Za-z]{2,}")


def is_human(text: str, *, lower_words: bool = False) -> bool:
    """Whether ``text`` reads as words to a person (and so needs its Vietnamese).

    Not words: markup, placeholders, entities, URLs, an identifier or path with no space
    (``omnia-card``, ``set-language``, ``a/b.md``), and anything made only of protected terms.
    A single lower-case word (``"off"``) counts only with ``lower_words`` — at a JS sink it is
    shown; in a Python dict it is usually a status code.
    """
    stripped = _NOISE.sub(" ", _TAG.sub(" ", text)).strip()
    if not stripped or _URL.match(stripped):
        return False
    if all(_CODE.fullmatch(token) for token in stripped.split()):
        return False
    if not lower_words and _LOWER_WORD.fullmatch(stripped):
        return False
    return bool(_LETTERS.search(strip_protected(stripped)))


# --- results ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Pair:
    """One English/Vietnamese pair found in the source."""

    file: str
    line: int
    en: str
    vi: str
    keep: bool = False


@dataclass(frozen=True)
class Finding:
    """One user-visible string that does not carry its Vietnamese (or a broken pair)."""

    file: str
    line: int
    message: str
    text: str = ""

    def __str__(self) -> str:
        shown = f" {self.text[:70]!r}" if self.text else ""
        return f"{self.file}:{self.line}: {self.message}{shown}"


@dataclass
class Inventory:
    """Every pair and every finding, by file (paths relative to ``src/omnia``, POSIX)."""

    pairs: list[Pair] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    def extend(self, other: Inventory) -> None:
        self.pairs += other.pairs
        self.findings += other.findings

    @classmethod
    def build(cls) -> Inventory:
        """Scan everything: Python, JS, HTML and the registry."""
        inventory = cls()
        for path in sorted(SRC.rglob("*.py")):
            if "vendor" not in path.parts and rel(path) not in EXEMPT_FILES:
                inventory.extend(PythonScanner(path).scan())
        for path in sorted(SRC.glob("gui/**/web/*.js")):
            inventory.extend(JsScanner(path).scan())
        for path in sorted(SRC.glob("gui/**/web/*.html")):
            inventory.extend(HtmlScanner(path).scan())
        inventory.extend(RegistryScanner().scan())
        return inventory


def rel(path: Path) -> str:
    """``path`` relative to ``src/omnia``, POSIX."""
    return path.resolve().relative_to(SRC.resolve()).as_posix()


def area_of(path: str) -> str:
    """The coverage area a file belongs to: a feature (``smart_notes``), ``core``, ``settings & shared gui``."""
    parts = path.split("/")
    if (
        parts[0] in ("plugins", "gui")
        and len(parts) > 2
        and parts[1]
        not in (
            "web",
            "guides",
            "settings",
        )
    ):
        return parts[1]
    if parts[0] == "gui":
        return "settings & shared gui"
    if parts[0] == "core":
        return "core"
    return "omnia"


# --- pending areas ------------------------------------------------------------------------


class Pending:
    """The areas a lane has not finished yet: ``tests/i18n/pending/*.txt``, one glob per line.

    A glob is relative to ``src/omnia`` (``plugins/intelligence/smart_notes/**``); ``#`` starts a comment;
    a line starting ``!`` takes files back out (``!core/language/i18n/text.py`` after ``core/**``). ``*``
    crosses folders (``fnmatch``), so ``gui/shell/sync/**`` covers everything below it.
    """

    def __init__(self, globs: dict[str, list[str]]) -> None:
        self.globs = globs

    @classmethod
    def load(cls, directory: Path = PENDING_DIR) -> Pending:
        globs: dict[str, list[str]] = {}
        for path in sorted(directory.glob("*.txt")) if directory.is_dir() else []:
            lines = path.read_text(encoding="utf-8").splitlines()
            globs[path.stem] = [
                line.split("#", 1)[0].strip()
                for line in lines
                if line.split("#", 1)[0].strip()
            ]
        return cls(globs)

    def owner(self, path: str) -> str:
        """The lane whose pending file covers ``path``, or ``""``."""
        for lane, globs in self.globs.items():
            taken = [g for g in globs if not g.startswith("!")]
            back = [g[1:] for g in globs if g.startswith("!")]
            if any(fnmatch.fnmatchcase(path, g) for g in taken) and not any(
                fnmatch.fnmatchcase(path, g) for g in back
            ):
                return lane
        return ""

    def without(self, inventory: Inventory) -> Inventory:
        """``inventory`` minus everything a pending file covers."""
        return Inventory(
            pairs=[p for p in inventory.pairs if not self.owner(p.file)],
            findings=[f for f in inventory.findings if not self.owner(f.file)],
        )


# --- coverage -----------------------------------------------------------------------------


def coverage(
    inventory: Inventory, pending: Optional[Pending] = None
) -> dict[str, tuple[int, int, str]]:
    """``{area: (paired, bare, pending lanes)}``. ``pending`` only labels; nothing is dropped."""
    paired: Counter[str] = Counter(area_of(p.file) for p in inventory.pairs)
    bare: Counter[str] = Counter(area_of(f.file) for f in inventory.findings)
    lanes: dict[str, set[str]] = {}
    if pending is not None:
        for item in [*inventory.pairs, *inventory.findings]:
            owner = pending.owner(item.file)
            if owner:
                lanes.setdefault(area_of(item.file), set()).add(owner)
    return {
        area: (paired[area], bare[area], ",".join(sorted(lanes.get(area, ()))))
        for area in sorted(set(paired) | set(bare))
    }


def coverage_table(rows: dict[str, tuple[int, int, str]]) -> str:
    """The coverage as a fixed-width table, one area per line."""
    lines = [f"{'area':<24}{'paired':>8}{'bare':>7}{'cover':>8}  pending"]
    for area, (good, bad, lanes) in rows.items():
        total = good + bad
        percent = 100.0 * good / total if total else 100.0
        lines.append(f"{area:<24}{good:>8}{bad:>7}{percent:>7.1f}%  {lanes}")
    return "\n".join(lines)


# --- Python -------------------------------------------------------------------------------

#: Qt methods whose string arguments are shown.
QT_SETTERS = frozenset(
    {
        "setText",
        "setWindowTitle",
        "setToolTip",
        "setPlaceholderText",
        "setTitle",
        "setStatusTip",
        "setWhatsThis",
        "setLabelText",
        "setTabText",
        "setTabToolTip",
        "setItemText",
        "setItemToolTip",
        "addItem",
        "insertItem",
        "addItems",
        "addTab",
        "insertTab",
        "addAction",
        "addMenu",
        "setHeaderLabels",
        "setHorizontalHeaderLabels",
        "setVerticalHeaderLabels",
        "setInformativeText",
        "setDetailedText",
        "showMessage",
        "setSpecialValueText",
        "setSuffix",
        "setPrefix",
        "setAccessibleName",
        "setAccessibleDescription",
        "setButtonText",
    }
)
#: Qt classes whose constructor's string arguments are shown.
QT_CONSTRUCTORS = frozenset(
    {
        "QLabel",
        "QPushButton",
        "QCheckBox",
        "QRadioButton",
        "QGroupBox",
        "QAction",
        "QMenu",
        "QToolButton",
        "QCommandLinkButton",
        "QMessageBox",
    }
)
#: UI functions and which of their positional arguments are shown (``None``: all of them).
UI_FUNCTIONS: dict[str, Optional[slice]] = {
    "hint_label": slice(1, 2),
    "hint_with_details": slice(1, 3),
    "rich_tooltip": slice(0, 1),
    "showInfo": None,
    "showWarning": None,
    "showCritical": None,
    "showText": None,
    "askUser": None,
    "askUserDialog": None,
    "tooltip": None,
    "show_tooltip": None,
    "getText": None,
    "getOnlyText": None,
}
#: Keyword arguments of any sink that are shown.
UI_KEYWORDS = frozenset({"text", "title", "msg", "prompt", "label", "message"})
_MSGBOX_STATICS = frozenset({"question", "information", "warning", "critical", "about"})
#: Dict keys (Python, under ``gui/`` and ``plugins/``) and JS object keys whose value is shown.
UI_DICT_KEYS = frozenset(
    {
        "error",
        "message",
        "status",
        "reason",
        "label",
        "title",
        "hint",
        "text",
        "tip",
        "blurb",
    }
)
_GRADER_STATUS_SHOWN = ("label", "state", "reason")


#: Files whose strings are deliberately never translated (CONVENTIONS, "i18n"), with why.
EXEMPT_FILES = {
    # The loopback HTTP service the clippers call: its messages are read by the clipper's
    # own code and UI, which has its own language — not by an Omnia window.
    "plugins/general/word_lookup/server/listener.py": "loopback responses",
    "plugins/general/word_lookup/server/handler.py": "loopback responses",
}


class PythonScanner(ast.NodeVisitor):
    """One Python file: its pairs, its broken pairs, its bare strings at UI sinks."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.file = rel(path)
        self.source = path.read_text(encoding="utf-8")
        self.keep = {
            number
            for number, line in enumerate(self.source.splitlines(), 1)
            if KEEP in line
        }
        self.result = Inventory()
        self._depth = 0
        self._aliases: dict[str, str] = {}
        self._modules: set[str] = set()
        self._ui_dicts = self.file.startswith(("gui/", "plugins/"))
        #: Calls a ``localize_buttons(…)`` / ``.setText(…)`` around them already relabels.
        self._localized: set[int] = set()

    def scan(self) -> Inventory:
        tree = ast.parse(self.source, filename=str(self.path))
        self._read_imports(tree)
        self.visit(tree)
        return self.result

    # -- imports --------------------------------------------------------------------------
    def _read_imports(self, tree: ast.AST) -> None:
        """Which local names are ``Text``/``t``/``tr``, and which are the i18n module."""
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module == "omnia.core.language.i18n"
            ):
                for alias in node.names:
                    self._aliases[alias.asname or alias.name] = alias.name
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module == "omnia.core.language"
            ):
                for alias in node.names:
                    if alias.name == "i18n":
                        self._modules.add(alias.asname or alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "omnia.core.language.i18n" and alias.asname:
                        self._modules.add(alias.asname)

    def _i18n_name(self, func: ast.expr) -> str:
        if isinstance(func, ast.Name):
            return self._aliases.get(func.id, "")
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id in self._modules
        ):
            return func.attr
        return ""

    # -- traversal ------------------------------------------------------------------------
    def _in_function(self, node: ast.AST) -> None:
        self._depth += 1
        self.generic_visit(node)
        self._depth -= 1

    visit_FunctionDef = _in_function  # noqa: N815
    visit_AsyncFunctionDef = _in_function  # noqa: N815
    visit_Lambda = _in_function  # noqa: N815

    def visit_Call(self, node: ast.Call) -> None:
        name = self._i18n_name(node.func)
        if name in ("Text", "t"):
            self._pair(node, name)
        elif name != "tr":
            for expr in self._shown_arguments(node):
                self._bare(expr, node.lineno)
        self._standard_buttons(node)
        self.generic_visit(node)

    def _standard_buttons(self, node: ast.Call) -> None:
        """A Qt standard button is labelled in ANKI's language unless Omnia relabels it.

        ``QDialogButtonBox(<StandardButton…>)`` must be wrapped in ``localize_buttons(…)``
        (``gui/shell/kit/widgets.py``); ``QMessageBox.addButton(<StandardButton>)`` must be followed by
        ``.setText(…)``. The wrapper and the setter are visited first, so each marks the call
        it covers.
        """
        func = node.func
        callee = func.id if isinstance(func, ast.Name) else ""
        if callee == "localize_buttons" or (
            isinstance(func, ast.Attribute) and func.attr == "setText"
        ):
            inner = (
                node.args[0] if callee and node.args else getattr(func, "value", None)
            )
            if isinstance(inner, ast.Call):
                self._localized.add(id(inner))
            return
        builds_box = callee == "QDialogButtonBox"
        adds_one = isinstance(func, ast.Attribute) and func.attr == "addButton"
        if not (builds_box or adds_one) or id(node) in self._localized:
            return
        standard = any("StandardButton" in ast.unparse(arg) for arg in node.args[:1])
        if standard and not self._kept(node, node.lineno):
            self._find(
                node.lineno,
                "standard button labelled in Anki's language (localize_buttons / setText)",
                ast.unparse(node.args[0])[:60],
            )

    def visit_Dict(self, node: ast.Dict) -> None:
        if self._ui_dicts:
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value in UI_DICT_KEYS:
                    self._bare(value, node.lineno)
        self.generic_visit(node)

    # -- pairs ----------------------------------------------------------------------------
    def _pair(self, node: ast.Call, name: str) -> None:
        line = node.lineno
        keep = self._kept(node, line)
        if name == "t" and self._depth == 0 and not keep:
            self._find(line, "t() runs at import time — use Text(...)")
        keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        en_node = node.args[0] if node.args else keywords.get("en")
        vi_node = node.args[1] if len(node.args) > 1 else keywords.get("vi")
        en = self._literal(en_node, line, "English", keep)
        if en is None:
            return
        vi = self._literal(vi_node, line, "Vietnamese", keep)
        if vi is None:
            return
        if not vi.strip():
            if not keep:
                self._find(line, "pair without Vietnamese", en)
            return
        self.result.pairs.append(Pair(self.file, line, en, vi, keep))

    def _literal(
        self, node: Optional[ast.expr], line: int, half: str, keep: bool
    ) -> Optional[str]:
        """The string literal ``node`` is, or None (with a finding unless kept)."""
        if node is None:
            if half == "Vietnamese":
                return ""
            message = "pair without English"
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        elif isinstance(node, ast.JoinedStr):
            message = (
                f"f-string {half} in a pair — write {{placeholders}} and pass them"
            )
        else:
            message = f"{half} of a pair is not a literal"
        if not keep:
            self._find(line, message)
        return None

    # -- sinks ----------------------------------------------------------------------------
    def _shown_arguments(self, node: ast.Call) -> list[ast.expr]:
        """The arguments of ``node`` that reach the screen, when ``node`` is a UI sink."""
        func = node.func
        name = (
            func.attr
            if isinstance(func, ast.Attribute)
            else func.id if isinstance(func, ast.Name) else ""
        )
        shown_kw = [kw.value for kw in node.keywords if kw.arg in UI_KEYWORDS]
        if isinstance(func, ast.Attribute) and name in QT_SETTERS:
            return [*node.args, *shown_kw]
        if (
            name in _MSGBOX_STATICS
            and isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id == "QMessageBox"
        ):
            return [*node.args[1:], *shown_kw]
        if name in UI_FUNCTIONS:
            span = UI_FUNCTIONS[name]
            return [*(node.args if span is None else node.args[span]), *shown_kw]
        if isinstance(func, ast.Name) and name in QT_CONSTRUCTORS:
            return [*node.args, *shown_kw]
        if name == "GraderStatus":
            return [
                *node.args[2:5],
                *(kw.value for kw in node.keywords if kw.arg in _GRADER_STATUS_SHOWN),
            ]
        if name == "ProviderError":
            return [
                *node.args[:1],
                *(kw.value for kw in node.keywords if kw.arg == "message"),
            ]
        return []

    def _bare(self, expr: ast.expr, line: int) -> None:
        for literal, text in _literals(expr):
            if not is_human(text) or self._kept(literal, line):
                continue
            kind = "f-string" if isinstance(literal, ast.JoinedStr) else "literal"
            self._find(literal.lineno, f"bare {kind} shown to the user", text)

    def _kept(self, node: ast.AST, line: int) -> bool:
        first = getattr(node, "lineno", line)
        last = getattr(node, "end_lineno", None) or first
        return line in self.keep or any(n in self.keep for n in range(first, last + 1))

    def _find(self, line: int, message: str, text: str = "") -> None:
        self.result.findings.append(Finding(self.file, line, message, text))


def _literals(expr: ast.expr) -> Iterator[tuple[ast.expr, str]]:
    """Every string literal that ``expr`` would put on screen as it is (not via a pair)."""
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        yield expr, expr.value
    elif isinstance(expr, ast.JoinedStr):
        yield expr, "".join(
            part.value if isinstance(part, ast.Constant) else "{}"
            for part in expr.values
        )
    elif isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Mod)):
        yield from _literals(expr.left)
        if isinstance(expr.op, ast.Add):
            yield from _literals(expr.right)
    elif isinstance(expr, ast.IfExp):
        yield from _literals(expr.body)
        yield from _literals(expr.orelse)
    elif isinstance(expr, ast.BoolOp):
        for value in expr.values:
            yield from _literals(value)
    elif isinstance(expr, (ast.List, ast.Tuple)):
        for element in expr.elts:
            yield from _literals(element)
    elif (
        isinstance(expr, ast.Call)
        and isinstance(expr.func, ast.Attribute)
        and expr.func.attr == "format"
        and isinstance(expr.func.value, ast.Constant)
    ):
        yield from _literals(expr.func.value)


# --- JavaScript ---------------------------------------------------------------------------


@dataclass
class _Token:
    kind: str  # "str" | "ident" | "punct" | "num"
    value: str
    line: int


_REGEX_AFTER_WORDS = frozenset(
    {"return", "typeof", "case", "in", "of", "new", "delete", "void", "throw", "else"}
)
_PUNCT = re.compile(
    r">>>=|\.\.\.|===|!==|\*\*=|<<=|>>=|>>>|=>|&&|\|\||\?\?|\?\.|[-+*/%&|^!=<>]=|\+\+|--|<<|>>|[{}()\[\];,.<>+\-*/%&|^!~?:=]"
)
_IDENT = re.compile(r"[A-Za-z_$][\w$]*")
_NUMBER = re.compile(r"\d[\w.]*")


def js_tokens(source: str) -> list[_Token]:
    """``source`` as tokens: strings (template parts with ``{}`` for each ``${…}``), names,
    numbers and punctuation. Comments and regex literals are dropped."""
    tokens: list[_Token] = []
    _JsLexer(source, tokens).run(0, inside_template=False)
    return tokens


class _JsLexer:
    def __init__(self, source: str, tokens: list[_Token]) -> None:
        self.s = source
        self.tokens = tokens

    def line(self, i: int) -> int:
        return self.s.count("\n", 0, i) + 1

    def _regex_allowed(self) -> bool:
        if not self.tokens:
            return True
        last = self.tokens[-1]
        if last.kind == "punct":
            return last.value not in (")", "]", "}")
        return last.kind == "ident" and last.value in _REGEX_AFTER_WORDS

    def run(self, i: int, *, inside_template: bool) -> int:
        """Lex from ``i``; inside a ``${…}`` stop at its closing brace and return after it."""
        s, depth = self.s, 0
        while i < len(s):
            c = s[i]
            if c in " \t\r\n":
                i += 1
            elif s.startswith("//", i):
                i = s.find("\n", i)
                i = len(s) if i < 0 else i
            elif s.startswith("/*", i):
                end = s.find("*/", i + 2)
                i = len(s) if end < 0 else end + 2
            elif c in "'\"":
                i = self._string(i, c)
            elif c == "`":
                i = self._template(i)
            elif c == "/" and self._regex_allowed():
                i = self._regex(i)
            elif inside_template and c == "}" and depth == 0:
                return i + 1
            else:
                match = _IDENT.match(s, i) or _NUMBER.match(s, i) or _PUNCT.match(s, i)
                if match is None:
                    i += 1
                    continue
                text = match.group(0)
                kind = (
                    "ident"
                    if _IDENT.fullmatch(text)
                    else "num" if text[0].isdigit() else "punct"
                )
                if inside_template and text == "{":
                    depth += 1
                elif inside_template and text == "}":
                    depth -= 1
                self.tokens.append(_Token(kind, text, self.line(i)))
                i = match.end()
        return i

    def _string(self, i: int, quote: str) -> int:
        start, j, out = i, i + 1, []
        while j < len(self.s) and self.s[j] != quote:
            if self.s[j] == "\\" and j + 1 < len(self.s):
                width = {"u": 6, "x": 4}.get(self.s[j + 1], 2)
                out.append(_unescape(self.s[j : j + width]))
                j += width
                continue
            out.append(self.s[j])
            j += 1
        self.tokens.append(_Token("str", "".join(out), self.line(start)))
        return j + 1

    def _template(self, i: int) -> int:
        start, j, out = i, i + 1, []
        index = len(self.tokens)
        while j < len(self.s) and self.s[j] != "`":
            if self.s[j] == "\\":
                out.append(self.s[j + 1 : j + 2])
                j += 2
            elif self.s.startswith("${", j):
                out.append("{}")
                j = self.run(j + 2, inside_template=True)
            else:
                out.append(self.s[j])
                j += 1
        self.tokens.insert(index, _Token("str", "".join(out), self.line(start)))
        return j + 1

    def _regex(self, i: int) -> int:
        j, in_class = i + 1, False
        while j < len(self.s) and self.s[j] != "\n":
            c = self.s[j]
            if c == "\\":
                j += 2
                continue
            if c == "[":
                in_class = True
            elif c == "]":
                in_class = False
            elif c == "/" and not in_class:
                break
            j += 1
        j += 1
        while j < len(self.s) and self.s[j].isalpha():
            j += 1
        self.tokens.append(_Token("num", "/regex/", self.line(i)))
        return j


def _unescape(escape: str) -> str:
    if escape[1:2] in ("u", "x"):
        try:
            return chr(int(escape[2:], 16))
        except ValueError:
            return escape[1:]
    return {"\\n": "\n", "\\t": "\t"}.get(escape, escape[1:])


_JS_PROPS = frozenset(
    {
        "textContent",
        "innerText",
        "innerHTML",
        "outerHTML",
        "title",
        "placeholder",
        "alt",
    }
)
_JS_ATTRS = frozenset({"title", "placeholder", "aria-label", "alt"})
#: DOM helpers and the argument index that is shown.
_JS_HELPERS = {"el": 2}
_MARKUP_TEXT = re.compile(r">([^<>]+)<")
_MARKUP_ATTR = re.compile(
    r"""\b(?:title|placeholder|aria-label|alt)\s*=\s*["']([^"']+)["']"""
)


_COMPARISONS = frozenset({"===", "!==", "==", "!="})
_OPENERS = frozenset({"(", "[", ",", "=", "return", ":", "?", "{", "||", "&&", "+"})
#: Calls whose string arguments are selectors, names, keys, log lines or data — never shown.
_NOT_UI_CALLS = frozenset(
    {
        "querySelector",
        "querySelectorAll",
        "getElementById",
        "getElementsByClassName",
        "closest",
        "matches",
        "addEventListener",
        "removeEventListener",
        "createElement",
        "createElementNS",
        "getAttribute",
        "hasAttribute",
        "removeAttribute",
        "setProperty",
        "removeProperty",
        "getPropertyValue",
        "toggle",
        "add",
        "remove",
        "contains",
        "log",
        "warn",
        "error",
        "info",
        "debug",
        "send",
        "pycmd",
        "postMessage",
        "parse",
        "stringify",
        "split",
        "replace",
        "replaceAll",
        "match",
        "test",
        "indexOf",
        "includes",
        "startsWith",
        "endsWith",
        "join",
        "Error",
        "TypeError",
        "RangeError",
        "dispatchEvent",
        "Event",
        "CustomEvent",
        "RegExp",
        "has",
        "get",
        "delete",
        "toLocaleString",
        "toLocaleDateString",
        "toLocaleTimeString",
        "NumberFormat",
        "DateTimeFormat",
        "execCommand",
        "setAttribute",
        "setAttributeNS",
    }
)
#: Assignments whose value is styling, identity or data — never shown.
_NOT_UI_PROPS = frozenset(
    {"style", "className", "id", "type", "dataset", "cssText", "href", "src", "key"}
)


@dataclass
class _Frame:
    callee: str
    args: list[list[_Token]] = field(default_factory=lambda: [[]])


class JsScanner:
    """One JS file: ``t(en, vi)`` pairs and bare strings at its UI sinks."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.file = rel(path)
        source = path.read_text(encoding="utf-8")
        self.keep = {
            number for number, line in enumerate(source.splitlines(), 1) if KEEP in line
        }
        self.tokens = js_tokens(source)
        self.result = Inventory()

    def scan(self) -> Inventory:
        stack: list[_Frame] = []
        statement: list[_Token] = []
        for index, token in enumerate(self.tokens):
            if token.kind == "punct" and token.value in ("(", "[", "{"):
                callee = ""
                if (
                    token.value == "("
                    and index
                    and self.tokens[index - 1].kind == "ident"
                ):
                    before = self.tokens[index - 2].value if index > 1 else ""
                    name = self.tokens[index - 1].value
                    if before == "function":
                        name = ""  # a declaration's parameters, not a call
                    callee = f".{name}" if before in (".", "?.") else name
                if stack:
                    stack[-1].args[-1].append(token)
                stack.append(_Frame(callee if token.value == "(" else token.value))
            elif token.kind == "punct" and token.value in (")", "]", "}"):
                if stack:
                    frame = stack.pop()
                    if frame.callee == "t":
                        self._pair(frame, token.line)
                    if stack:
                        stack[-1].args[-1].append(token)
            elif token.kind == "punct" and token.value == "," and stack:
                stack[-1].args.append([])
            else:
                if stack:
                    stack[-1].args[-1].append(token)
                if token.kind == "str" and not any(f.callee == "t" for f in stack):
                    self._check(token, stack, statement, index)
            if token.kind == "punct" and token.value in (";", "{", "}"):
                statement = []
            else:
                statement.append(token)
        return self.result

    def _pair(self, frame: _Frame, line: int) -> None:
        args = [arg for arg in frame.args if arg]
        first = args[0][0] if args and args[0] else None
        line = first.line if first else line
        keep = line in self.keep
        if len(args) >= 2 and keep:
            values = [arg[0].value if arg else "" for arg in args[:2]]
            self.result.pairs.append(Pair(self.file, line, *values, keep=True))
            return
        if keep:
            return
        if len(args) < 2:
            self._find(line, "t() without Vietnamese", first.value if first else "")
            return
        en, vi = args[0], args[1]
        if len(en) != 1 or en[0].kind != "str" or len(vi) != 1 or vi[0].kind != "str":
            self._find(line, "t() arguments must be two string literals")
            return
        if not vi[0].value.strip():
            self._find(line, "t() without Vietnamese", en[0].value)
            return
        self.result.pairs.append(Pair(self.file, line, en[0].value, vi[0].value))

    def _check(
        self, token: _Token, stack: list[_Frame], statement: list[_Token], index: int
    ) -> None:
        if token.line in self.keep:
            return
        if self._at_sink(token, stack, statement, index) and is_human(
            token.value, lower_words=True
        ):
            self._find(token.line, "bare string shown to the user", token.value)
            return
        for text in _MARKUP_TEXT.findall(token.value) + _MARKUP_ATTR.findall(
            token.value
        ):
            if is_human(text):
                self._find(token.line, "bare text inside markup", text.strip())
                return
        if token.value == "use strict":
            return
        if is_human(token.value) and not self._not_shown(
            token, stack, statement, index
        ):
            self._find(
                token.line, "bare string (pair it, or `// i18n: keep`)", token.value
            )

    def _not_shown(
        self, token: _Token, stack: list[_Frame], statement: list[_Token], index: int
    ) -> bool:
        """Whether a wordy literal is plainly NOT for the screen: a key, a comparison, a
        selector, a log line, a style, an op name. Everything else in a page bundle is.
        """
        previous = self.tokens[index - 1].value if index else ""
        following = self.tokens[index + 1].value if index + 1 < len(self.tokens) else ""
        if following in (":", "in") or previous == "case":
            return True
        if previous in _COMPARISONS or following in _COMPARISONS:
            return True
        if (
            previous == "["
            and index > 1
            and self.tokens[index - 2].value not in _OPENERS
        ):
            return True
        if stack and stack[-1].callee.lstrip(".") in _NOT_UI_CALLS:
            return True
        return any(
            statement[i].value == "." and statement[i + 1].value in _NOT_UI_PROPS
            for i in range(len(statement) - 1)
        )

    def _at_sink(
        self, token: _Token, stack: list[_Frame], statement: list[_Token], index: int
    ) -> bool:
        frame = stack[-1] if stack else None
        if frame is not None:
            name = frame.callee.lstrip(".")
            position = len(frame.args) - 1
            if name in ("confirm", "alert"):
                return True
            if name in _JS_HELPERS and position == _JS_HELPERS[name]:
                return True
            if name == "setAttribute" and position == 1:
                first = frame.args[0]
                return bool(first) and first[0].value in _JS_ATTRS
        previous = self.tokens[index - 1] if index else None
        before = self.tokens[index - 2] if index > 1 else None
        if (
            previous is not None
            and previous.value == ":"
            and before is not None
            and before.value in UI_DICT_KEYS
        ):
            return True
        for i in range(len(statement) - 1):
            if (
                statement[i].value == "."
                and statement[i + 1].value in _JS_PROPS
                and i + 2 < len(statement)
                and statement[i + 2].value in ("=", "+=")
            ):
                return True
        return False

    def _find(self, line: int, message: str, text: str = "") -> None:
        self.result.findings.append(Finding(self.file, line, message, text))


# --- HTML ---------------------------------------------------------------------------------

_VOID = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "wbr",
    }
)
_HTML_ATTRS = ("title", "placeholder", "aria-label", "alt")
_FORMAT_FIELD = re.compile(r"^\{[a-z_]+\}$")


class HtmlScanner(HTMLParser):
    """One HTML template: text and labelling attributes need their ``data-vi…`` twins."""

    def __init__(self, path: Path) -> None:
        super().__init__(convert_charrefs=True)
        self.path = path
        self.file = rel(path)
        self.source = path.read_text(encoding="utf-8")
        self.keep = {
            number
            for number, line in enumerate(self.source.splitlines(), 1)
            if KEEP in line
        }
        self.result = Inventory()
        self._stack: list[tuple[str, dict[str, str]]] = []

    def scan(self) -> Inventory:
        self.feed(self.source)
        self.close()
        return self.result

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        values = {name: value or "" for name, value in attrs}
        self._attributes(values)
        if tag not in _VOID:
            self._stack.append((tag, values))

    def handle_startendtag(
        self, tag: str, attrs: list[tuple[str, Optional[str]]]
    ) -> None:
        self._attributes({name: value or "" for name, value in attrs})

    def handle_endtag(self, tag: str) -> None:
        for depth in range(len(self._stack) - 1, -1, -1):
            if self._stack[depth][0] == tag:
                del self._stack[depth:]
                return

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text or _FORMAT_FIELD.match(text) or not self._stack:
            return
        if self._stack[-1][0] in ("script", "style"):
            return
        line = self.getpos()[0]
        if not is_human(text) or self._kept(line, data):
            return
        attrs = self._stack[-1][1]
        if attrs.get("data-vi"):
            self.result.pairs.append(Pair(self.file, line, text, attrs["data-vi"]))
        elif not any(a.get("data-vi-html") for _tag, a in self._stack):
            self.result.findings.append(
                Finding(self.file, line, "static text without data-vi", text)
            )

    def _attributes(self, attrs: dict[str, str]) -> None:
        line = self.getpos()[0]
        for name in _HTML_ATTRS:
            value = attrs.get(name, "")
            if not is_human(value) or self._kept(line, ""):
                continue
            vi = attrs.get(f"data-vi-{name}", "")
            if vi:
                self.result.pairs.append(Pair(self.file, line, value, vi))
            else:
                self.result.findings.append(
                    Finding(self.file, line, f"{name}= without data-vi-{name}", value)
                )

    def _kept(self, line: int, data: str) -> bool:
        lines = range(line, line + data.count("\n") + 1)
        return any(number in self.keep for number in lines)


# --- the registry -------------------------------------------------------------------------

#: Plugins whose generic form is drawn nowhere. Word Lookup is always on (no card, so no
#: Configure…) and no category action opens it: its options live in Smart Notes' per-clipper
#: "Lookup…" dialog. The Sample Library is always on and never listed: its section is its
#: install record, and each sample's pane draws the sample's features, not this form. Every
#: other form is checked, an always-on plugin's included — Grading Status' opens from the
#: Grading category's button — so a new one is checked until it is listed here on purpose.
_FORM_DRAWN_NOWHERE = frozenset({"word_lookup", "sample_library"})


class RegistryScanner:
    """What the settings page draws from declarations rather than from literals at a sink."""

    def __init__(self) -> None:
        self.result = Inventory()

    def scan(self) -> Inventory:
        import omnia.plugins  # noqa: F401  (registration side effect)
        from omnia.core.registry import COMPONENT_REGISTRY

        for plugin_cls in COMPONENT_REGISTRY.values():
            self._plugin(plugin_cls)
        self._sample_features()
        self._settings_tables()
        return self.result

    def _sample_features(self) -> None:
        """Each sample feature's description and the fields the Sample Library draws."""
        from omnia.core.components.config.schema import schema_from_model
        from omnia.plugins.samples.sample_library.features import (
            SAMPLE_FEATURE_REGISTRY,
        )

        for feature in SAMPLE_FEATURE_REGISTRY.values():
            where, line = _source_of(feature)
            for attr in ("description", "usage"):
                self._value(
                    getattr(feature, attr), where, line, f"{feature.__name__}.{attr}"
                )
            for model in (feature.config_model, feature.note_type_model):
                model_file, at = _source_of(model)
                lines = (SRC / model_file).read_text(encoding="utf-8").splitlines()
                for config_field in schema_from_model(model):
                    self._field(
                        config_field, model_file, _line_of(lines, config_field.key, at)
                    )

    def _plugin(self, plugin_cls: type) -> None:
        where, line = _source_of(plugin_cls)
        for attr in ("description", "usage", "tooltip"):
            self._value(
                getattr(plugin_cls, attr, ""),
                where,
                line,
                f"{plugin_cls.__name__}.{attr}",
            )
        plugin = plugin_cls()
        if plugin.has_custom_config_dialog() or plugin.id in _FORM_DRAWN_NOWHERE:
            return
        model = plugin.config_model
        model_file, _ = _source_of(model) if model is not None else (where, line)
        lines = (SRC / model_file).read_text(encoding="utf-8").splitlines()
        fields = plugin.config_schema()
        # A track's band toggles are drawn as segments (the band's own label), never as rows.
        toggles = {
            band.key
            for config_field in fields
            if config_field.bands is not None
            for band in config_field.bands.bands
        }
        for config_field in fields:
            at = _line_of(lines, config_field.key, line)
            self._field(
                config_field, model_file, at, toggle=config_field.key in toggles
            )

    def _field(
        self, config_field: Any, where: str, line: int, *, toggle: bool = False
    ) -> None:
        name = config_field.key
        self._value(config_field.help, where, line, f"{name} help")
        if toggle:
            return
        self._value(config_field.label, where, line, f"{name} label", always=True)
        self._value(config_field.section, where, line, f"{name} section", always=True)
        if config_field.kind == "choice" and config_field.bands is None:
            labels = getattr(config_field, "choice_labels", None) or {}
            for choice in config_field.choices:
                if _needs_label(choice):
                    self._value(
                        labels.get(choice, choice),
                        where,
                        line,
                        f"{name} choice {choice!r}",
                        always=True,
                    )
        bands = config_field.bands
        if bands is not None:
            self._value(bands.title, where, line, f"{name} bands title", always=True)
            self._value(bands.off_label, where, line, f"{name} bands off label")
            for band in bands.bands:
                self._value(band.label, where, line, f"{name} band {band.key}")
        if config_field.blank_label:
            self._value(config_field.blank_label, where, line, f"{name} blank label")
        # A note-type map draws each entry's own rows, so they are counted like the form's.
        if config_field.entry_fields:
            lines = (SRC / where).read_text(encoding="utf-8").splitlines()
            for entry in config_field.entry_fields:
                self._field(entry, where, _line_of(lines, entry.key, line))

    def _settings_tables(self) -> None:
        import omnia.gui.shell.settings.categories as settings_categories
        import omnia.gui.shell.settings.page.entries as settings_entries

        categories = rel(Path(settings_categories.__file__))
        lines = (SRC / categories).read_text(encoding="utf-8").splitlines()
        styles = {
            **settings_categories.CATEGORY_STYLES,
            "(default)": settings_categories.DEFAULT_CATEGORY_STYLE,
        }
        for name, style in styles.items():
            at = _line_of(lines, f'"{name}"', 1)
            if name != "(default)":
                self._value(
                    getattr(style, "title", "") or name,
                    categories,
                    at,
                    f"category {name} title",
                    always=True,
                )
            self._value(style.blurb, categories, at, f"category {name} blurb")
        page = rel(Path(settings_entries.__file__))
        page_lines = (SRC / page).read_text(encoding="utf-8").splitlines()
        # A settings pane's look: its title is a `t()` pair in the code; its blurb is here.
        for name, look in (
            ("AI_SETTINGS", settings_entries.AI_SETTINGS),
            ("SECTIONS", settings_entries.SECTIONS),
        ):
            at = _line_of(page_lines, f"{name} = PaneLook(", 1)
            self._value(look.blurb, page, at, f"pane {name} blurb")
        for pane in settings_entries.OMNIA_PANES:
            at = _line_of(page_lines, f'id="{pane.id}"', 1)
            self._value(pane.label, page, at, f"pane {pane.id} label", always=True)
            self._value(pane.look.blurb, page, at, f"pane {pane.id} blurb")

    def _value(
        self, value: Any, where: str, line: int, what: str, *, always: bool = False
    ) -> None:
        """Record ``value`` as a pair, or as bare when it is words without Vietnamese.

        ``always``: a label is shown whatever it looks like, so a plain one-word label still
        needs its pair (``is_human`` would let ``"ratio"`` through as a code).
        """
        from omnia.core.language.i18n import Text

        if not isinstance(value, str) or not value.strip():
            return
        if isinstance(value, Text) and value.vi.strip():
            self.result.pairs.append(Pair(where, line, str(value), value.vi))
            return
        if is_human(value, lower_words=always):
            self.result.findings.append(
                Finding(where, line, f"{what} has no Vietnamese", str(value))
            )


def _model_ids() -> frozenset[str]:
    """Model ids offered as choices that are also plain English words (``small``, ``base``).

    Ids, not protected terms: as terms the glossary would demand "small" stay English inside
    every Vietnamese sentence that says "small". A choice that IS one needs no label.

    Empty since the local engines whose sizes were ever such words (faster_whisper's ``small``,
    ``base``…) moved into omnia-infer (ADR-071, §5.1); every remaining model id is a name
    (``whisper-1``, ``gpt-4o-mini-tts``) rather than a plain English word.
    """
    return frozenset()


def _needs_label(choice: str) -> bool:
    """Whether a stored choice reads as words (``semi_auto``) rather than an id (``gpt-4o``)."""
    if not choice or any(c.isdigit() for c in choice) or "/" in choice:
        return False
    if choice in _model_ids():
        return False
    return bool(_LETTERS.search(strip_protected(choice.replace("_", " "))))


def _source_of(obj: Any) -> tuple[str, int]:
    try:
        return (
            rel(Path(inspect.getsourcefile(obj) or "")),
            inspect.getsourcelines(obj)[1],
        )
    except (OSError, TypeError, ValueError):
        return "omnia", 1


def _line_of(lines: list[str], needle: str, default: int) -> int:
    pattern = re.compile(rf"^\s*{re.escape(needle)}\s*[:=]")
    for number, line in enumerate(lines, 1):
        if pattern.match(line):
            return number
    return default


# --- command line -------------------------------------------------------------------------


def _main(argv: Iterable[str]) -> int:
    args = list(argv)
    inventory = Inventory.build()
    pending = Pending.load()
    print(coverage_table(coverage(inventory, pending)))
    for target in args:
        print(f"\n# {target}")
        for finding in inventory.findings:
            if area_of(finding.file) == target or fnmatch.fnmatchcase(
                finding.file, target
            ):
                print(finding)
    return 0


if __name__ == "__main__":  # pragma: no cover - a developer tool
    sys.path.insert(0, str(SRC.parent))
    sys.path.insert(0, str(REPO))
    import tests.conftest  # noqa: F401  (installs the aqt/anki stubs before omnia is imported)

    raise SystemExit(_main(sys.argv[1:]))

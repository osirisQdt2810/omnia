"""Source cut into functions, classes, rules and sections, each cited ``path:symbol``."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.sources import CodeChunker

_PYTHON = '''"""Folds the graders in priority order."""

_PRIORITY = 40


class OverdueGuard:
    """Lowers a late grade."""

    priority = 40
    yields_to_measured = True

    def on_enable(self, ctx):
        ctx.ease.add_transformer("overdue_guard", self.fold, priority=_PRIORITY)

    def fold(self, card, ease):
        return min(ease, 2)


def trace_ease(entries, requested):
    return requested
'''


def _pieces(path: str, text: str) -> dict[str, str]:
    return {p.symbol: p.text for p in CodeChunker().pieces(path, text)}


class TestPython:
    def test_a_module_its_classes_methods_and_functions_are_pieces(self):
        pieces = _pieces("plugins/og/__init__.py", _PYTHON)

        assert set(pieces) == {
            "__init__",
            "OverdueGuard",
            "OverdueGuard.on_enable",
            "OverdueGuard.fold",
            "trace_ease",
        }

    def test_the_module_piece_holds_its_docstring_and_constants_not_imports(self):
        module = _pieces("x/og.py", "import os\n" + _PYTHON)["og"]

        assert "priority order" in module and "_PRIORITY = 40" in module
        assert "import os" not in module

    def test_a_class_piece_holds_its_attributes_and_signatures_not_bodies(self):
        cls = _pieces("x/og.py", _PYTHON)["OverdueGuard"]

        assert "yields_to_measured = True" in cls
        assert "def fold(self, card, ease): ..." in cls
        assert "min(ease, 2)" not in cls

    def test_a_piece_starts_on_its_line(self):
        lines = {p.symbol: p.line for p in CodeChunker().pieces("x/og.py", _PYTHON)}

        assert (
            lines["trace_ease"]
            == _PYTHON.splitlines().index("def trace_ease(entries, requested):") + 1
        )

    def test_a_file_that_does_not_parse_is_read_as_text(self):
        assert _pieces("x/broken.py", "def (:\n  nope") == {"broken": "def (:\n  nope"}

    def test_a_long_piece_is_cut_at_a_line_and_continued(self):
        body = "\n".join(f"    x{i} = {i}" for i in range(400))
        pieces = CodeChunker().pieces("x/big.py", f"def big():\n{body}\n")
        names = [p.symbol for p in pieces if p.symbol.startswith("big")]

        assert names[:3] == ["big", "big (2)", "big (3)"]
        assert all(len(p.text) <= CodeChunker.MAX_CHARS for p in pieces)


class TestOtherKinds:
    def test_javascript_is_cut_where_functions_start(self):
        js = (
            "const STATE = {};\n"
            "function onChunk(payload) {\n  return payload;\n}\n"
            "  const drawReply = function (answer) {\n    return answer;\n  };\n"
            "window.omniaAssistant = function () {};\n"
        )

        assert list(_pieces("gui/a/web/01-thread.js", js)) == [
            "01-thread",
            "onChunk",
            "drawReply",
            "window.omniaAssistant",
        ]

    def test_css_rules_are_named_by_their_first_selector(self):
        css = "/* draft */\n.as-draft { color: grey; }\n.as-q { padding: 4px; }\n"

        assert list(_pieces("gui/a.css", css)) == [".as-draft"]

    def test_markdown_is_one_piece_per_section(self):
        md = "# omnia-infer\n\n## Install\n\nRun it.\n\n## Ports\n\nPort 8000.\n"

        assert _pieces("omnia-infer/README.md", md) == {
            "Install": "Run it.",
            "Ports": "Port 8000.",
        }

    def test_other_files_are_not_read(self):
        assert CodeChunker().pieces("x/data.json", "{}") == []

"""The field preview result: readable text, in its own row under the toolbar.

A field value and a model's output are HTML, and the preview showed that markup raw
(``<ul><li>…``, an ``<!--omnia:…-->`` marker). ``readableText`` in ``web/04-modal.js`` turns
them into the text a person would see, by string work alone, so no markup from a model can
create an element. The footer result has a row of its own (``#sn-preview``) instead of
sharing the toolbar's flex line, where a short result (an audio line) wrapped in beside the
buttons. The functions are cut out of the shipped scripts and run in node on the shared fake
DOM; layout cannot be measured there, so the row's placement is read from ``page.html`` and
its width rule from ``page.css``.
"""

from __future__ import annotations

import json
from html.parser import HTMLParser

import pytest

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.shell.kit.assets import read_asset

_DOM = """
const footer = make(document.body, "footer", {class: "sn-footer"});
const left = make(footer, "div", {class: "sn-footer-left"});
make(left, "button", {id: "sn-create"});
const msgEl = make(left, "span", {id: "sn-msg", class: "sn-msg"});
const previewEl = make(footer, "div", {id: "sn-preview", class: "sn-preview-row"});
previewEl.hidden = true;
make(footer, "div", {class: "sn-footer-right"});
const modal = {hidden: true};
const modalPreview = {disabled: false};
const modalResult = make(document.body, "div", {id: "sn-modal-result"});
let modalRow = null;
function setModalMsg() {}
function esc(value) { return String(value); }
function t(en, vi, args) {
  return en.replace(/\\{(\\w+)\\}/g, function (whole, key) { return args[key]; });
}
function imageResultNode(payload) { return document.createElement("div"); }
const created = [];
const realCreate = document.createElement;
document.createElement = function (tag) { created.push(tag); return realCreate(tag); };
"""


def _cut(name: str, start: str, end: str = "\n  }\n") -> str:
    script = read_asset(html_module.__file__, "web", name)
    begin = script.index(start)
    return script[begin : script.index(end, begin) + len(end)]


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(
        _DOM,
        _cut("01-bridge.js", "  function setMsg("),
        _cut(
            "04-modal.js",
            "  // The few named entities",
            "\n    return wrap;\n  }\n",
        ),
        _cut("04-modal.js", "  window.__snPreviewResult = ", "\n  };\n"),
        *steps,
    )


def _readable(run_in_page, markup: str) -> str:
    (text,) = _run(run_in_page, f"out.push(readableText({json.dumps(markup)}));")
    return text


def _preview(run_in_page, payload: dict) -> dict:
    (shown,) = _run(
        run_in_page,
        f"window.__snPreviewResult('Meaning', {json.dumps(payload)});",
        """out.push({
          text: previewEl.textContent,
          hidden: previewEl.hidden,
          msg: msgEl.textContent,
          tags: previewEl.all().map(function (n) { return n.tagName; }),
          created: created,
          values: previewEl.querySelectorAll(".sn-preview-input-value")
            .map(function (n) { return n.textContent; }),
          output: previewEl.querySelector(".sn-preview-output").textContent,
        });""",
    )
    return shown


class TestReadableText:
    def test_a_bullet_list_becomes_bullet_lines(self, run_in_page):
        text = _readable(
            run_in_page,
            "<ul><li>referee a match: judge it</li>\n<li>a referee: the judge</li></ul>",
        )

        assert text == "• referee a match: judge it\n• a referee: the judge"

    def test_an_ordered_list_is_numbered(self, run_in_page):
        text = _readable(run_in_page, "Senses:<ol><li>one</li><li>two</li></ol>After")

        assert text == "Senses:\n1. one\n2. two\nAfter"

    def test_each_ordered_list_counts_from_one(self, run_in_page):
        text = _readable(run_in_page, "<ol><li>a</li></ol><ol><li>b</li></ol>")

        assert text == "1. a\n1. b"

    def test_a_comment_is_stripped(self, run_in_page):
        assert _readable(run_in_page, "<!--omnia:d3872a-->nghi ngờ") == "nghi ngờ"

    @pytest.mark.parametrize(
        ("markup", "text"),
        [
            ("one<br>two<br/>three", "one\ntwo\nthree"),
            ("<div>one</div><div>two</div>", "one\ntwo"),
            ("<p>one</p><p>two</p>", "one\ntwo"),
            # Anki's own empty line between two lines is a blank line.
            ("<div>one</div><div><br></div><div>two</div>", "one\n\ntwo"),
            # Two lists in a row are not a blank line apart.
            ("<ul><li>a</li></ul><ul><li>b</li></ul>", "• a\n• b"),
        ],
    )
    def test_br_and_block_ends_become_newlines(self, run_in_page, markup, text):
        assert _readable(run_in_page, markup) == text

    def test_other_tags_go_and_entities_are_decoded(self, run_in_page):
        text = _readable(
            run_in_page,
            "<b>caf&eacute;</b> &amp; <i>t&#234;a</i>&nbsp;&lt;b&gt; &#x1F600;",
        )

        # An unknown named entity stays as written; markup spelled with entities is TEXT.
        assert text == "caf&eacute; & têa <b> \U0001f600"

    def test_whitespace_is_trimmed_and_blank_runs_collapse(self, run_in_page):
        text = _readable(
            run_in_page, "  <br>one  <br><br><br><br>  two \n\n\n\n three  "
        )

        assert text == "one\n\ntwo\n\nthree"

    def test_plain_model_text_keeps_its_lines(self, run_in_page):
        assert _readable(run_in_page, "line one\nline two") == "line one\nline two"

    def test_a_huge_run_of_blank_text_does_not_hang(self, run_in_page):
        # A field or a model output with a huge run of whitespace that is NOT immediately
        # next to a recognized tag (a giant pasted blank-line block, say): an unbounded `\s*`
        # next to the tag alternation made this O(n^2) — the greedy scan had to re-walk the
        # whole run from every one of its positions before giving up — ~16s for 200KB alone,
        # scaling quadratically from there. This asserts it stays fast enough to finish well
        # inside `run_in_page`'s own 60s subprocess timeout, with the leading run still
        # trimmed away correctly.
        text = _readable(run_in_page, " " * 1_000_000 + "end<br>final")

        assert text == "end\nfinal"


class TestTheFooterPreview:
    def test_output_and_inputs_show_as_readable_text(self, run_in_page):
        shown = _preview(
            run_in_page,
            {
                "kind": "text",
                "text": "<ul><li>first</li><li>second</li></ul>",
                "inputs": [
                    {"field": "Word", "value": "<!--omnia:d3872a-->nghi ngờ"},
                    {"field": "Picture", "value": '<img src="cat.jpg">'},
                    {"field": "Note", "value": ""},
                ],
            },
        )

        assert shown["output"] == "• first\n• second"
        assert shown["values"] == ["nghi ngờ", "(no text)", "(empty)"]

    def test_no_element_is_created_from_the_models_markup(self, run_in_page):
        shown = _preview(
            run_in_page,
            {
                "kind": "text",
                "text": '<img src=x onerror="pycmd(1)"><script>pycmd(2)</script><b>bold</b>',
                "inputs": [{"field": "Word", "value": "<iframe src=x></iframe>word"}],
            },
        )

        assert set(shown["created"]) <= {"div", "span"}
        assert set(shown["tags"]) <= {"DIV", "SPAN"}
        assert shown["output"] == "pycmd(2)bold"

    def test_the_result_takes_the_preview_row_not_the_toolbar_line(self, run_in_page):
        shown = _preview(
            run_in_page,
            {"kind": "tts", "message": "Audio preview played.", "inputs": []},
        )

        assert shown["hidden"] is False
        assert shown["msg"] == ""
        assert shown["text"] == "🔊 Audio preview played."

    def test_the_next_footer_message_clears_the_preview_row(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "window.__snPreviewResult('Meaning', {kind: 'text', text: 'hi', inputs: []});",
            "setMsg('Saved.', false);",
            "out.push({hidden: previewEl.hidden, text: previewEl.textContent, "
            "msg: msgEl.innerHTML});",
        )

        assert state == {"hidden": True, "text": "", "msg": "Saved."}


class _Footer(HTMLParser):
    """The direct children of ``footer.sn-footer`` in ``page.html``, as (id, class)."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.footer_depth: int | None = None
        self.children: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag in {"input", "img", "br"}:
            return
        attrs = dict(attrs)
        self.depth += 1
        if tag == "footer" and "sn-footer" in (attrs.get("class") or ""):
            self.footer_depth = self.depth
        elif self.footer_depth is not None and self.depth == self.footer_depth + 1:
            self.children.append((attrs.get("id") or "", attrs.get("class") or ""))

    def handle_endtag(self, tag):
        if self.footer_depth == self.depth and tag == "footer":
            self.footer_depth = None
        self.depth -= 1


class TestThePreviewRowLayout:
    def test_it_is_its_own_footer_row_between_the_toolbar_and_cancel_save(self):
        parser = _Footer()
        parser.feed(read_asset(html_module.__file__, "web", "page.html"))

        assert parser.children == [
            ("", "sn-footer-left"),
            ("sn-preview", "sn-preview-row"),
            ("", "sn-footer-right"),
        ]

    def test_it_spans_the_full_width_of_the_footer(self):
        css = read_asset(html_module.__file__, "web", "page.css")
        rule = css[css.index(".sn-preview-row {") :]
        rule = rule[: rule.index("}")]

        assert "flex: 0 0 100%" in rule

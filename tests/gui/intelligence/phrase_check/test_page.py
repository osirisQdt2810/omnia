"""The page under Phrase Check's form: its document, its ops, and its script run in node."""

from __future__ import annotations

import json

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.intelligence.providers.presets import AIChoice  # noqa: E402
from omnia.gui.intelligence.phrase_check import page as page_module  # noqa: E402
from omnia.gui.intelligence.phrase_check.page import (  # noqa: E402
    PhraseCheckPage,
    build_phrase_check_html,
)
from omnia.gui.shell.kit.assets import read_asset, with_i18n, with_sender  # noqa: E402
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.intelligence.phrase_check.wording.correction import (  # noqa: E402
    parse,
)
from omnia.plugins.intelligence.phrase_check.wording.payload import (  # noqa: E402
    as_payload,
)


def _host(pushed=None):
    return FrameHost(
        eval_js=(pushed.append if pushed is not None else lambda js: None),
        set_html=lambda html: None,
        parent_widget=lambda: None,
    )


class TestThePage:
    def test_it_offers_every_op_the_script_sends(self, config_repo):
        page = PhraseCheckPage(config_repo, _host(), model=lambda: (AIChoice(), {}))
        script = read_asset(page_module.__file__, "web", "page.js")

        for op in page.ops():
            assert f'"{op}"' in script

    def test_the_document_bakes_its_payload_in(self):
        html = build_phrase_check_html(
            {"rules": [], "noteTypes": ["Basic"], "model": "m</script>"}, dark=True
        )

        assert "omnia-dark" in html and "window.__PC" in html
        assert "m</script>" not in html  # baked JSON cannot end the script early

    def test_shown_pushes_the_rules_and_the_model_again(self, config_repo, monkeypatch):
        monkeypatch.setattr(
            page_module.CollectionNoteTypes,
            "note_types",
            staticmethod(lambda: ["Basic"]),
        )
        pushed: list = []
        page = PhraseCheckPage(
            config_repo, _host(pushed), model=lambda: (AIChoice("acme", "m"), {})
        )

        page.shown()

        assert "phraseCheckPage.update" in pushed[0] and '"acme \\u00b7 m"' in pushed[0]


_SKELETON = """
const ids = ["pc-input", "pc-run", "pc-model", "pc-msg", "pc-out", "pc-rule-list",
  "pc-rule-empty", "pc-editor", "pc-add-row", "pc-note-type", "pc-source", "pc-dest",
  "pc-write", "pc-when", "pc-rule-msg", "pc-add", "pc-cancel", "pc-save"];
ids.forEach(function (id) {
  const node = document.createElement(id.indexOf("note-type") > 0 || id === "pc-source" ||
    id === "pc-dest" ? "select" : "div");
  node.id = id;
  document.body.appendChild(node);
});
// A select's value is its selected option's, as the browser reads it.
["pc-note-type", "pc-source", "pc-dest"].forEach(function (id) {
  Object.defineProperty(document.getElementById(id), "value", {
    get: function () {
      const options = this.children;
      const chosen = options.filter(function (o) { return o.selected; })[0] || options[0];
      return chosen ? chosen.value : "";
    },
  });
});
Node.prototype.focus = function () {};
Node.prototype.remove = function () { if (this.parentNode) { this.parentNode.removeChild(this); } };
window.__PC = %(payload)s;
const replies = %(replies)s;
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function $(id) { return document.getElementById(id); }
function click(id) { ($(id).handlers.click || []).forEach(function (fn) { fn({}); }); }
"""


def _run(run_in_page, payload, replies, *steps):
    harness = _SKELETON % {
        "payload": json.dumps(payload),
        "replies": json.dumps(replies),
    }
    script = with_i18n(with_sender(read_asset(page_module.__file__, "web", "page.js")))
    return run_in_page(harness, script, *steps)


_PAYLOAD = {
    "rules": [],
    "noteTypes": ["Basic"],
    "writes": [{"value": "corrected", "label": "Corrected text"}],
    "whenFilled": [{"value": "skip", "label": "Skip"}],
    "model": "m1",
}


class TestTheScript:
    def test_a_check_draws_each_fix_and_the_marked_rewrite(self, run_in_page):
        answer = as_payload(
            parse(
                {
                    "rewritten": "I have a cat.",
                    "fixes": [{"before": "has", "after": "have", "why": "Agreement."}],
                },
                original="I has a cat.",
            )
        )
        out = _run(
            run_in_page,
            _PAYLOAD,
            {"check": {"started": True, "model": "m2"}},
            '$("pc-input").value = "I has a cat.";',
            'click("pc-run");',
            "const token = sent[0].data.token;",
            "out.push($('pc-run').disabled);",
            f"window.phraseCheckPage.checked(token, {{result: {json.dumps(answer)}}});",
            "out.push($('pc-run').disabled);",
            "out.push($('pc-out').querySelectorAll('.pc-fix').length);",
            "out.push($('pc-out').querySelector('.pc-new').textContent);",
            "out.push($('pc-model').textContent);",
        )

        assert out == [True, False, 1, "have ", "m2"]

    def test_an_answer_to_an_older_run_is_dropped(self, run_in_page):
        out = _run(
            run_in_page,
            _PAYLOAD,
            {"check": {"started": True}},
            '$("pc-input").value = "x"; click("pc-run");',
            "window.phraseCheckPage.checked(-1, {error: 'old'});",
            "out.push($('pc-msg').textContent);",
        )

        assert out == ["Checking…"]

    def test_saving_a_rule_sends_the_editor_and_draws_the_list(self, run_in_page):
        saved_rule = {
            "index": 0,
            "note_type": "Basic",
            "source_field": "Sentence",
            "dest_field": "Fixed",
            "write": "corrected",
            "when_filled": "skip",
            "writeLabel": "Corrected text",
            "whenLabel": "Skip",
            "problem": "",
        }
        out = _run(
            run_in_page,
            _PAYLOAD,
            {
                "fields": {"fields": ["Sentence", "Fixed"]},
                "save_rule": {"saved": True, "payload": {"rules": [saved_rule]}},
            },
            'click("pc-add");',
            'click("pc-save");',
            "const save = sent.filter(function (e) { return e.op === 'save_rule'; })[0];",
            "out.push([save.data.source_field, save.data.dest_field, save.data.write]);",
            "out.push($('pc-rule-list').querySelectorAll('.pc-rule').length);",
            "out.push($('pc-editor').hidden);",
        )

        assert out == [["Sentence", "Fixed", "corrected"], 1, True]

    def test_a_refused_rule_says_why_and_stays_open(self, run_in_page):
        out = _run(
            run_in_page,
            _PAYLOAD,
            {"fields": {"fields": ["A"]}, "save_rule": {"error": "must differ"}},
            'click("pc-add"); click("pc-save");',
            "out.push($('pc-rule-msg').textContent);",
            "out.push($('pc-editor').hidden);",
        )

        assert out == ["must differ", False]

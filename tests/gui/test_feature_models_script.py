"""The Model section (gui/web/feature-models.js), run in node on the fake DOM.

One row per kind of AI work, each in the shared two-source control with Omnia's default first;
each change handed to the page's ``save`` as ``{kind, provider, model}``; a refused change drawn
again from what is stored, with the reason; Remote with no endpoint yet never mistaken for a
choice of Omnia's default.
"""

from __future__ import annotations

import json

from omnia.gui.assets import feature_models, model_source

_LABELS = {
    "source": "Source",
    "builtin": "Builtin",
    "remote": "Remote",
    "inherit": "Omnia’s default",
    "engine": "Engine",
    "endpoint": "Endpoint",
    "model": "Model",
    "model_default": "(default)",
    "no_endpoint": "No endpoint yet",
    "kept": "{model} (saved)",
}
_STT = {
    "builtin": [
        {
            "id": "faster_whisper",
            "label": "builtin::faster_whisper",
            "models": [
                {"value": "small.en", "label": "small.en"},
                {"value": "medium.en", "label": "medium.en"},
            ],
        }
    ],
    "remote": [],
    "inherit": {"label": "Omnia’s default — builtin::faster_whisper · small.en"},
}
_TEXT = {
    "builtin": [],
    "remote": [{"id": "gemini", "label": "remote::gemini", "models": []}],
    "inherit": {"label": "Omnia’s default — remote::gemini"},
}
_PAYLOAD = {
    "owner": "voice_answer",
    "heading": "Model",
    "intro": "Which model does each kind of AI work here.",
    "saved": "Saved",
    "labels": _LABELS,
    "needs": [
        {
            "kind": "stt",
            "label": "Speech recognition",
            "purpose": "Turns your spoken answer into text.",
            "value": {"provider": "", "model": ""},
            "sources": _STT,
        },
        {
            "kind": "text",
            "label": "Text",
            "purpose": "Writes the AI feedback.",
            "value": {"provider": "gemini", "model": "flash"},
            "sources": _TEXT,
        },
    ],
}

_PAGE = """
const sent = [];
let answer = {};
function draw(payload) {
  const section = omniaFeatureModels(payload, function (choice, done) {
    sent.push(choice);
    done(answer);
  });
  document.body.appendChild(section.element);
  return section;
}
function row(section, kind) {
  return section.element.querySelector('.omnia-fm-need[data-kind="' + kind + '"]');
}
function shown(node) {
  return node.querySelectorAll("select").map(function (sel) {
    return sel.children.filter(function (o) { return o.selected; })
      .map(function (o) { return o.textContent; })[0];
  });
}
function pick(section, kind, index, value) {
  const sel = row(section, kind).querySelectorAll("select")[index];
  sel.value = value;
  fire(sel, "change");
}
function status(section) {
  const node = section.element.querySelector(".omnia-fm-status");
  return [node.textContent, node.className];
}
"""
_PAGE += f"const PAYLOAD = {json.dumps(_PAYLOAD)};\n"


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], feature_models()[1], *steps)


class TestWhatItDraws:
    def test_a_heading_a_line_and_one_row_per_need_on_its_value(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            "const s = draw(PAYLOAD);"
            "out.push({head: s.element.querySelector('h3').textContent,"
            " intro: s.element.querySelector('.omnia-fm-intro').textContent,"
            " kinds: s.element.querySelectorAll('.omnia-fm-kind')"
            ".map(function (k) { return k.textContent; }),"
            " purpose: row(s, 'stt').querySelector('.omnia-fm-purpose').textContent,"
            " stt: shown(row(s, 'stt')), text: shown(row(s, 'text')),"
            " inherit: row(s, 'stt').querySelector('.omnia-ms-inherit').textContent});",
        )

        assert drawn == {
            "head": "Model",
            "intro": "Which model does each kind of AI work here.",
            "kinds": ["Speech recognition", "Text"],
            "purpose": "Turns your spoken answer into text.",
            "stt": ["Omnia’s default"],
            # The stored model stays on offer in a select; nothing is typed.
            "text": ["Remote", "remote::gemini", "flash (saved)"],
            "inherit": "Omnia’s default — builtin::faster_whisper · small.en",
        }


class TestSaving:
    def test_each_change_is_saved_as_kind_provider_and_model(self, run_in_page):
        (result,) = _run(
            run_in_page,
            "const s = draw(PAYLOAD);"
            "pick(s, 'stt', 0, 'builtin'); pick(s, 'stt', 2, 'medium.en');"
            "out.push({sent: sent, status: status(s)});",
        )

        assert result["sent"] == [
            {"kind": "stt", "provider": "faster_whisper", "model": "small.en"},
            {"kind": "stt", "provider": "faster_whisper", "model": "medium.en"},
        ]
        assert result["status"] == ["Saved", "omnia-fm-status"]

    def test_omnias_default_is_saved_as_the_blank_pair(self, run_in_page):
        (result,) = _run(
            run_in_page,
            "const s = draw(PAYLOAD); pick(s, 'text', 0, 'inherit'); out.push(sent);",
        )

        assert result == [{"kind": "text", "provider": "", "model": ""}]

    def test_remote_with_no_endpoint_yet_saves_nothing(self, run_in_page):
        # A blank pair under Remote is no choice at all, not Omnia's default.
        (result,) = _run(
            run_in_page,
            "const s = draw(PAYLOAD); pick(s, 'stt', 0, 'remote');"
            "out.push({sent: sent, engine: shown(row(s, 'stt'))});",
        )

        assert result == {"sent": [], "engine": ["Remote", "No endpoint yet"]}

    def test_a_refused_choice_is_drawn_again_as_stored_and_says_why(self, run_in_page):
        stored = json.loads(json.dumps(_PAYLOAD))
        (result,) = _run(
            run_in_page,
            f"answer = {{error: 'not on this computer', models: {json.dumps(stored)}}};"
            "const s = draw(PAYLOAD); pick(s, 'stt', 0, 'builtin');"
            "out.push({stt: shown(row(s, 'stt')), status: status(s)});",
        )

        assert result == {
            "stt": ["Omnia’s default"],
            "status": ["not on this computer", "omnia-fm-status omnia-fm-error"],
        }

    def test_update_draws_it_again_from_a_payload_read_anew(self, run_in_page):
        fresh = json.loads(json.dumps(_PAYLOAD))
        fresh["needs"][0]["sources"]["inherit"]["label"] = "Omnia’s default — remote::x"
        (label,) = _run(
            run_in_page,
            f"const s = draw(PAYLOAD); s.update({json.dumps(fresh)});"
            "out.push(row(s, 'stt').querySelector('.omnia-ms-inherit').textContent);",
        )

        assert label == "Omnia’s default — remote::x"

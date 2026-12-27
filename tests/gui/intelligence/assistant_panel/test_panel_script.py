"""The panel's page script, run in node: chips, keys, the selection, the answer as it comes."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.intelligence.assistant_panel.page import PanelView

_DOM = """
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) { this.children = []; this._text = String(v); },
  get: function () { return this._text; },
});
Node.prototype.focus = function () { document.activeElement = this; };
Node.prototype.blur = function () { document.activeElement = document.body; };
const qa = make(document.body, "div", {id: "qa"});
const word = make(qa, "span", {}, "tough");
let selected = {node: null, text: ""};
window.getSelection = function () {
  return {anchorNode: selected.node, toString: function () { return selected.text; }};
};
const sent = [];
const replies = {};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function ops() { return sent.map(function (e) { return e.op; }); }
function data(op) { return sent.filter(function (e) { return e.op === op; }).pop().data; }
function drawer() { return document.getElementById("omnia-ask-drawer"); }
function at(cls) { return drawer().querySelector("." + cls); }
function all(cls) { return drawer().querySelectorAll("." + cls); }
function panel() { return window.omniaAssistantPanel; }
function selectWord(text) {
  selected = {node: word, text: text};
  document.dispatchEvent({type: "selectionchange"});
}
"""

_ASKS = [
    {"id": "a", "name": "Compare", "text": "…", "selection": False, "problem": ""},
    {"id": "b", "name": "Explain", "text": "…", "selection": True, "problem": ""},
    {"id": "c", "name": "Old", "text": "…", "selection": False, "problem": "No field"},
]
_REPLY = {
    "kind": "answer",
    "html": "<p>Hi</p>",
    "message": "",
    "notes": ["own"],
    "citations": [
        {
            "kind": "guide",
            "label": "Auto Flip",
            "number": "1",
            "facts": False,
            "ref": {"path": "p", "section": 1},
        }
    ],
    "setup": False,
    "footer": "openai · gpt",
}


@pytest.fixture
def run(run_in_page):
    def _run(*steps: str, **payload):
        ran: list[str] = []
        view = PanelView(ran.append, lambda: 380)
        view.open({"asks": _ASKS, "fields": ["Notes"], "thread": [], **payload})
        return run_in_page(_DOM, ran[0], *steps)

    return _run


class TestTheChips:
    def test_they_are_numbered_and_dimmed_when_they_cannot_be_asked(self, run):
        (chips,) = run(
            "out.push(all('omnia-ask-chip').map(function (c) {"
            "  return [c.textContent, c.getAttribute('aria-disabled')]; }));"
        )

        assert chips == [["1Compare", "false"], ["2Explain", "true"], ["3Old", "true"]]

    def test_a_digit_presses_one_but_types_in_the_box(self, run):
        asked, typed = run(
            "fire(at('omnia-ask-input'), 'keydown', {key: '1'}); out.push(ops());"
            "fire(drawer(), 'keydown', {key: '1'}); out.push(data('ask'));"
        )

        assert "ask" not in asked and typed == {"id": "a", "selection": ""}

    def test_one_with_a_problem_says_it_and_asks_nothing(self, run):
        status, asked = run(
            "fire(drawer(), 'keydown', {key: '3'});"
            "out.push(at('omnia-ask-status').textContent); out.push(ops());"
        )

        assert status == "No field" and "ask" not in asked

    def test_a_shortcut_opens_it_asked(self, run):
        (asked,) = run("out.push(data('ask').id);", run="a")

        assert asked == "a"


class TestTheSelection:
    def test_it_is_shown_and_goes_with_one_question(self, run):
        shown, chip, asked, after = run(
            "selectWord(' tough \\n one ');"
            "out.push([at('omnia-ask-selection').hidden,"
            "          at('omnia-ask-selected').textContent]);"
            "out.push(all('omnia-ask-chip')[1].getAttribute('aria-disabled'));"
            "fire(drawer(), 'keydown', {key: '2'}); out.push(data('ask'));"
            "out.push(at('omnia-ask-selection').hidden);"
        )

        assert shown == [False, "tough one"] and chip == "false"
        assert asked == {"id": "b", "selection": "tough one"} and after is True

    def test_a_click_in_the_panel_leaves_it(self, run):
        (kept,) = run(
            "selectWord('tough'); selected = {node: at('omnia-ask-input'), text: ''};"
            "document.dispatchEvent({type: 'selectionchange'});"
            "out.push(at('omnia-ask-selected').textContent);"
        )

        assert kept == "tough"


class TestAnAnswer:
    _ASK = (
        "replies.send = {request: 4}; at('omnia-ask-input').value = 'why?';"
        "fire(at('omnia-ask-input'), 'keydown', {key: 'Enter'});"
    )

    def test_it_is_drafted_as_words_then_drawn(self, run):
        draft, busy, body, sources, note = run(
            self._ASK,
            "panel().chunk({request: 4, text: '<b>x</b> [S1]'});"
            "out.push(at('omnia-ask-draft').textContent);"
            "out.push(at('omnia-ask-send').textContent);"
            f"panel().final({{request: 4, turn: 0, reply: {json.dumps(_REPLY)}}});"
            "out.push(at('omnia-ask-body').innerHTML);"
            "fire(at('omnia-ask-source'), 'click'); out.push(data('source'));"
            "out.push(at('omnia-ask-note').textContent);",
        )

        assert draft == "<b>x</b>" and busy == "Stop"
        assert body == "<p>Hi</p>" and note == "own"
        assert sources == {"ref": {"path": "p", "section": 1}}

    def test_another_requests_event_is_not_drawn(self, run):
        (draft,) = run(
            self._ASK,
            "panel().chunk({request: 3, text: 'late'});"
            "out.push(at('omnia-ask-draft').textContent);",
        )

        assert draft == ""

    def test_send_is_stop_while_it_comes(self, run):
        (asked,) = run(
            self._ASK, "fire(at('omnia-ask-send'), 'click'); out.push(ops());"
        )

        assert asked.count("send") == 1 and asked[-1] == "stop"

    def test_enter_meanwhile_says_to_wait_and_keeps_what_is_typed(self, run):
        asked, typed, status = run(
            self._ASK,
            "at('omnia-ask-input').value = 'and then?';"
            "fire(at('omnia-ask-input'), 'keydown', {key: 'Enter'}); out.push(ops());"
            "out.push(at('omnia-ask-input').value);"
            "out.push(at('omnia-ask-status').textContent);",
        )

        assert asked.count("send") == 1 and "stop" not in asked
        assert typed == "and then?" and status.startswith("Wait for the answer")

    def test_ask_again_in_a_conversation_leaves_it_there(self, run):
        thread = [{"question": "first", "reply": _REPLY}]
        kept = {
            "reply": _REPLY,
            "turn": 1,
            "remembered": True,
            "question": "Compare",
            "again": {"op": "ask", "data": {"id": "a", "again": True}},
        }
        (questions,) = run(
            f"replies.ask = {json.dumps(kept)}; fire(drawer(), 'keydown', {{key: '1'}});"
            "replies.ask = {request: 9};"
            "fire(at('omnia-ask-kept').querySelector('button'), 'click');"
            "out.push(all('omnia-ask-q').map(function (q) { return q.textContent; }));",
            thread=thread,
        )

        assert questions == ["first", "Compare", "Compare"]

    def test_one_refused_goes_back_in_the_box(self, run):
        box, turns, status = run(
            "replies.send = {error: 'No model'}; at('omnia-ask-input').value = 'why?';"
            "fire(at('omnia-ask-send'), 'click');"
            "out.push(at('omnia-ask-input').value); out.push(all('omnia-ask-turn').length);"
            "out.push(at('omnia-ask-status').textContent);"
        )

        assert box == "why?" and turns == 0 and status == "No model"

    def test_one_from_before_offers_to_ask_again(self, run):
        again = {"op": "ask", "data": {"id": "a", "selection": "", "again": True}}
        kept = {
            "reply": _REPLY,
            "turn": 0,
            "remembered": True,
            "question": "Compare",
            "again": again,
        }
        asked, turns = run(
            f"replies.ask = {json.dumps(kept)}; fire(drawer(), 'keydown', {{key: '1'}});"
            "replies.ask = {request: 9};"
            "fire(at('omnia-ask-kept').querySelector('button'), 'click');"
            "out.push(data('ask')); out.push(all('omnia-ask-turn').length);"
        )

        assert asked == again["data"] and turns == 1

    def test_it_is_saved_in_the_field_picked(self, run):
        (saved,) = run(
            self._ASK,
            f"panel().final({{request: 4, turn: 0, reply: {json.dumps(_REPLY)}}});"
            "at('omnia-ask-select').value = 'Notes';"
            "fire(all('omnia-ask-btn')[1], 'click'); out.push(data('save'));",
        )

        assert saved == {"turn": 0, "field": "Notes", "mode": "replace"}


class TestThePanelItself:
    def test_its_thread_is_drawn_again_when_it_opens(self, run):
        (questions,) = run(
            "out.push(all('omnia-ask-q').map(function (q) { return q.textContent; }));",
            thread=[{"question": "why?", "reply": _REPLY}],
        )

        assert questions == ["why?"]

    def test_esc_asks_to_close_and_no_key_reaches_the_card(self, run):
        closed, reached = run(
            "let reached = 0;"
            "document.addEventListener('keydown', function () { reached += 1; });"
            "fire(drawer(), 'keydown', {key: 'Escape'}); out.push(ops().pop());"
            "fire(drawer(), 'keydown', {key: 'x'}); out.push(reached);"
        )

        assert closed == "close" and reached == 0

    def test_removed_it_leaves_nothing(self, run):
        (left,) = run(
            "panel().remove(); out.push([!!drawer(), typeof window.omniaAssistantPanel]);"
        )

        assert left == [False, "undefined"]


class TestATalk:
    """The panel on a talk about the card, not on questions."""

    _TALK = {
        "asks": [
            {**_ASKS[0], "name": "A hint", "act": False},
            {**_ASKS[0], "id": "1", "name": "Play the line", "act": True},
        ],
        "fields": [],
        "talk": {"opening": "Why is he late?", "better": "Better:"},
        "labels": {"title": "Chat about it", "placeholder": "Speak"},
    }

    def test_its_question_stands_there_under_its_own_title(self, run):
        title, opening, placeholder, icons = run(
            "out.push(at('omnia-ask-title').textContent);"
            "out.push(at('omnia-ask-opening').textContent);"
            "out.push(at('omnia-ask-input').placeholder);"
            "out.push(all('omnia-ask-icon').map(function (b) { return b.textContent; }));",
            **self._TALK,
        )

        assert (title, opening) == ("Chat about it", "Why is he late?")
        assert placeholder == "Speak" and "⚙" not in icons

    def test_a_button_that_acts_leaves_no_turn(self, run):
        turns, asked = run(
            "fire(drawer(), 'keydown', {key: '2'});"
            "out.push(all('omnia-ask-turn').length); out.push(data('ask'));",
            **self._TALK,
        )

        assert turns == 0 and asked == {"id": "1"}

    def test_what_is_spoken_is_said_at_once_but_not_over_what_was_typed(self, run):
        sent, kept = run(
            "panel().mic({phase: 'idle', done: true, text: 'He sleeps.'});"
            "out.push(data('send').text); panel().final({request: 9, reply: {}});"
            "at('omnia-ask-input').value = 'I think';"
            "panel().mic({phase: 'idle', done: true, text: 'he sleeps.'});"
            "out.push(at('omnia-ask-input').value);",
            **self._TALK,
        )

        assert sent == "He sleeps." and kept == "I think he sleeps."

    def test_a_question_by_voice_is_still_read_before_it_is_sent(self, run):
        (asked,) = run(
            "panel().mic({phase: 'idle', done: true, text: 'why'}); out.push(ops());"
        )

        assert "send" not in asked

"""The shipped page script (``shadowing/web/microphone.js``), run in node over the fake page."""

from __future__ import annotations

import json

import omnia.gui.samples.sample.movie_listening.shadowing as page
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.line_microphone import (
    LABELS,
)

_JS = read_asset(page.__file__, "web", "microphone.js")
_PAGE = """
var CustomEvent = function (type, init) { return {type: type, detail: init.detail}; };
var sent = [], reply = {ok: true}, heard = [];
pycmd = function (msg, cb) {
  sent.push(JSON.parse(msg.slice("omnia:".length)));
  if (cb) { cb(reply); }
};
function ops() { return sent.map(function (m) { return m.op; }); }
["movie:hello", "movie:pause", "movie:language"].forEach(function (name) {
  document.addEventListener(name, function () { heard.push(name); });
});
var slot = make(document.body, "div", {class: "omnia-slot", "data-omnia": "shadowing"});
function line(on, text) {
  document.dispatchEvent({type: "movie:line", detail: {on: on, index: 0, text: text}});
}
function mic() { return slot.querySelector(".omnia-shadow-mic"); }
"""


def _start(**more) -> str:
    start = {
        "card_id": 5,
        "labels": {key: str(text) for key, text in LABELS.items()},
        "lang": "en",
        "voice": True,
        "auto": False,
        **more,
    }
    return f"window.omniaShadowing.start({json.dumps(start)});"


class TestTheMicrophone:
    def test_it_asks_the_card_for_its_line_and_draws_a_button(self, run_in_page):
        events, button = run_in_page(
            _PAGE,
            _JS,
            _start(),
            'line(true, "Go on"); out.push(heard, mic().textContent);',
        )

        assert events == ["movie:language", "movie:hello"] and "Say it" in button

    def test_no_line_no_button(self, run_in_page):
        (shown,) = run_in_page(
            _PAGE,
            _JS,
            _start(),
            'line(true, "Go"); line(false, ""); out.push(slot.textContent);',
        )

        assert shown == ""

    def test_a_press_stops_the_film_and_sends_the_line_then_ends_it(self, run_in_page):
        paused, first, ops = run_in_page(
            _PAGE,
            _JS,
            _start(),
            """line(true, "Go on"); fire(mic(), "click");
               out.push(heard.indexOf("movie:pause") >= 0, sent[0]);
               fire(mic(), "click"); out.push(ops());""",
        )

        assert paused and first["data"] == {"card_id": 5, "text": "Go on"}
        assert ops == ["listen", "stop"]

    def test_the_words_heard_are_drawn_as_text(self, run_in_page):
        words, missed, score = run_in_page(
            _PAGE,
            _JS,
            _start(),
            """line(true, "Go <b>on</b>");
               window.omniaShadowing.heard({done: true, text: "go", percent: 50, words: [
                 {text: "Go", ok: true, heard: ""}, {text: "<b>on</b>", ok: false, heard: "un"}]});
               out.push(slot.querySelector(".omnia-shadow-words").textContent,
                 slot.querySelector(".omnia-shadow-miss").textContent,
                 slot.querySelector(".omnia-shadow-score").textContent);""",
        )

        assert words == "Go <b>on</b>" and missed == "<b>on</b>" and score == "50%"

    def test_another_line_drops_the_one_being_heard(self, run_in_page):
        (ops,) = run_in_page(
            _PAGE,
            _JS,
            _start(),
            'line(true, "a"); fire(mic(), "click"); line(true, "b"); out.push(ops());',
        )

        assert ops == ["listen", "cancel"]

    def test_it_opens_by_itself_only_when_told_to(self, run_in_page):
        turn = 'line(true, "a"); document.dispatchEvent({type: "movie:turn"}); out.push(ops());'

        assert run_in_page(_PAGE, _JS, _start(), turn) == [[]]
        assert run_in_page(_PAGE, _JS, _start(auto=True), turn) == [["listen"]]

    def test_with_voice_answer_off_it_says_so(self, run_in_page):
        said, button = run_in_page(
            _PAGE,
            _JS,
            _start(voice=False),
            'line(true, "a"); out.push(slot.textContent, mic());',
        )

        assert "Voice Answer" in said and button is None

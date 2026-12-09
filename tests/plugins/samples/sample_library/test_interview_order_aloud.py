"""Interview Speaking's Order card, answered aloud: the letters said in order tap the beats."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.learning_quiz_page import (
    PRELUDE,
    CardTemplate,
    PageScript,
)

_BEATS = ["the situation", "what I did", "the result"]
_FIELDS = {
    "ID": "IV-ORD-1",
    "Section": "Behavioural",
    "Prompt": "Tell me about a hard deadline.",
    "Options": " || ".join(_BEATS),  # in their right order, as the sample stores them
    "OrderCard": "x",
    "Card": "Order",  # Anki fills in the card's template name; the body shows under it
}
#: What the template writes with innerHTML: a beat's place and its words, as two spans. The
#: shuffle is pinned (Math.random), so the beats are shown in one known order; and ``IV``,
#: the template's own helpers on ``window``, is a global as it is in a browser.
_PAGE = """
Math.random = function () { return 0; };
// In a browser a property of window is a global; the template reads it bare.
Object.defineProperty(globalThis, "IV", {get: function () { return window.IV; }});
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (html) {
    var self = this;
    self.children = [];
    (html.match(/<span[^>]*>[^<]*<\\/span>/g) || []).forEach(function (span) {
      var cls = /class="([^"]*)"/.exec(span);
      make(self, "span", cls ? {class: cls[1]} : {}, span.replace(/<[^>]*>/g, ""));
    });
  },
});
Object.defineProperty(Node.prototype, "lastChild", {
  get: function () { return this.children[this.children.length - 1] || null; },
});
function beats() {
  return document.querySelectorAll(".opt").map(function (b) {
    return {mark: b.children[0].textContent, words: b.children[1].textContent,
            cls: b.className};
  });
}
"""


@pytest.fixture(scope="module")
def order_front() -> CardTemplate:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    (template,) = [t for t in sample.note_type["templates"] if t["name"] == "Order"]
    return CardTemplate(template["front"])


def _page(order_front: CardTemplate) -> str:
    return PageScript.side(order_front.render(_FIELDS))


class TestTheBeatsCanBeNamed:
    def test_a_beat_not_tapped_shows_its_letter(self, run_in_page, order_front):
        (drawn,) = run_in_page(PRELUDE, _PAGE, _page(order_front), "out.push(beats());")

        assert [beat["mark"] for beat in drawn] == ["A", "B", "C"]
        assert sorted(beat["words"] for beat in drawn) == sorted(_BEATS)

    def test_it_declares_an_order_of_the_beats_as_shown(self, run_in_page, order_front):
        drawn, said = run_in_page(
            PRELUDE, _PAGE, _page(order_front), "out.push(beats()); out.push(declared);"
        )

        assert said == [{"kind": "order", "options": [b["words"] for b in drawn]}]


class TestAnOrderSaidAloud:
    def test_the_right_order_said_is_scored_in_full(self, run_in_page, order_front):
        script = f"""
        var shown = beats().map(function (b) {{ return b.words; }});
        var right = {json.dumps(_BEATS)}.map(function (beat) {{ return shown.indexOf(beat); }});
        say({{understood: true, dont_know: false, sequence: right}});
        out.push(calls.slice());
        out.push(beats().map(function (b) {{ return b.mark; }}));
        """

        sent, marks = run_in_page(PRELUDE, _PAGE, _page(order_front), script)

        assert [m.split(":")[3:5] for m in sent if ":score:" in m] == [["3", "3"]]
        assert sorted(marks) == ["1", "2", "3"]

    def test_i_dont_know_shows_every_beats_right_place(self, run_in_page, order_front):
        sent, drawn = run_in_page(
            PRELUDE,
            _PAGE,
            _page(order_front),
            "say({understood: true, dont_know: true, sequence: []});"
            "out.push(calls.slice()); out.push(beats());",
        )

        assert [m.split(":")[3:5] for m in sent if ":score:" in m] == [["0", "3"]]
        assert {b["words"]: b["mark"] for b in drawn} == {
            beat: str(place) for place, beat in enumerate(_BEATS, 1)
        }

    def test_an_order_not_understood_taps_nothing(self, run_in_page, order_front):
        (sent,) = run_in_page(
            PRELUDE,
            _PAGE,
            _page(order_front),
            "say({understood: false, sequence: []}); out.push(calls.slice());",
        )

        assert sent == []


class TestTheCardOnScreen:
    _MASTERY = "window.omniaCard = {card_id: 9};"

    def test_it_declares_for_its_card(self, run_in_page, order_front):
        (said,) = run_in_page(
            PRELUDE, _PAGE, self._MASTERY, _page(order_front), "out.push(declared);"
        )

        assert said[0]["card_id"] == 9

    def test_an_answer_said_to_another_card_taps_nothing(
        self, run_in_page, order_front
    ):
        (sent,) = run_in_page(
            PRELUDE,
            _PAGE,
            self._MASTERY,
            _page(order_front),
            "say({card_id: 8, understood: true, dont_know: true, sequence: []});"
            "out.push(calls.slice());",
        )

        assert sent == []

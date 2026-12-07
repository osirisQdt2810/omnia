"""AnkiVocabulary's cards in a page: what their answer sides play, and what wordweb reports.

The templates are the shipped sample's, rendered as Anki renders them and run in node on
``tests/fake_dom.js``. The page's audio element records each file it is asked to play; a test
lets every clip end and every timer run, so a chain of clips plays through as in Anki.
"""

from __future__ import annotations

import json
import re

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

_QUIZ = {
    "syn": {"answer": "tough", "options": ["tough", "fragile", "noisy", "late"]},
    "ant": {"answer": "fragile", "options": ["fragile", "tough", "noisy", "late"]},
    "family": {
        "sentence": "Her ___ surprised everyone.",
        "answer": "resilience",
        "options": ["resilience", "resilient", "resiliently"],
    },
}
_FIELDS = {
    "Word": "resilient",
    "Word (audio)": "[sound:word.mp3]",
    "Word (audio filename)": "word.mp3",
    "Word (pattern)": "resilient to something",
    "Word (pattern audio filename)": "pattern.mp3",
    "Definition": "able to recover quickly",
    "Definition (audio filename)": "definition.mp3",
    "Meaning (vi)": "kiên cường",
    "Meaning (vi, audio filename)": "meaning-vi.mp3",
    "Example 1": "Children are often resilient.",
    "Example 1 (audio filename)": "example1.mp3",
    "Synonyms": "<ul><li>tough</li><li>hardy</li><li>sturdy</li><li>robust</li></ul>",
    "Antonyms": "<ul><li>weak</li><li>fragile</li></ul>",
    "Relation (synonym)": "tough",
    "Relation (synonym audio filename)": "relation-synonym.mp3",
    "Relation (antonym)": "fragile",
    "Relation (antonym audio filename)": "relation-antonym.mp3",
    "Relation (family)": "resilience",
    "Relation (family audio filename)": "relation-family.mp3",
    "Word (quiz)": json.dumps(_QUIZ),
}
_WORD_CLIPS = {"word.mp3", "pattern.mp3", "definition.mp3", "example1.mp3"}

#: The browser the templates need beyond ``fake_dom.js``: descendant and grouped selectors
#: (``#wwPanel .wwSyn``, ``.wwHead, .word``), localStorage, and an audio element that records
#: what it plays. ``playThrough()`` ends each clip and runs each timer until the page is quiet.
_PAGE = r"""
function matchesAll(node, selector) {
  return selector.split(",").some(function (one) {
    var parts = one.trim().split(/\s+/), i = parts.length - 1;
    if (!matches(node, parts[i])) { return false; }
    for (var n = node.parentNode; n && i > 0; n = n.parentNode) {
      if (n.tagName && matches(n, parts[i - 1])) { i--; }
    }
    return i === 0;
  });
}
Node.prototype.querySelectorAll = function (s) {
  return this.all().filter(function (n) { return n.tagName !== "#TEXT" && matchesAll(n, s); });
};
document.createTextNode = function (text) {
  var node = new Node("#text");
  node.textContent = text;
  return node;
};
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return this.textContent; },
  set: function (html) { this.textContent = String(html).replace(/<[^>]*>/g, ""); },
});
var store = store || {};  // a test's toggles may come first
var localStorage = {
  getItem: function (k) { return k in store ? store[k] : null; },
  setItem: function (k, v) { store[k] = String(v); },
};
var played = [];
Node.prototype.play = function () { played.push(this.src); this._playing = true; return null; };
Node.prototype.pause = function () {};
Node.prototype.load = function () {};
function playThrough() {
  var gaps = [];
  for (var i = 0; i < 200; i++) {
    var p = document.getElementById("dynPlayer");
    if (p && p._playing) {
      p._playing = false;
      if (p.onended) { p.onended({}); }
      continue;
    }
    if (!timers.length) { break; }
    gaps = gaps.concat(runTimers());
  }
  return gaps;
}
function scores() {
  return calls.filter(function (c) { return c.indexOf("omnia:word_mastery:score:") === 0; });
}
"""


@pytest.fixture(scope="module")
def cards() -> dict[str, tuple[CardTemplate, CardTemplate]]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    return {
        t["name"]: (CardTemplate(t["front"]), CardTemplate(t["back"]))
        for t in sample.note_type["templates"]
    }


def _toggles(pattern: bool = False, vi: bool = False, web: bool = False) -> str:
    on = {"omniaPatAudio": pattern, "omniaViAudio": vi, "omniaWebAudio": web}
    return f"var store = {json.dumps({k: str(int(v)) for k, v in on.items()})};"


def _flip(card: tuple[CardTemplate, CardTemplate], mastery: str = "") -> list[str]:
    """The page through both sides: the front, then the back rendered into it."""
    front, back = card
    return [
        PRELUDE,
        _PAGE,
        mastery,
        PageScript.side(front.render(_FIELDS)),
        "playThrough(); played = []; calls.length = 0;",
        PageScript.side(back.render(_FIELDS)),
    ]


def _slug(word: str) -> str:
    return "_ow-" + re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-") + ".mp3"


class TestWordwebBackPlaysOnlyThePattern:
    def test_with_pattern_on_the_back_plays_the_pattern(self, run_in_page, cards):
        (played,) = run_in_page(
            _toggles(pattern=True),
            *_flip(cards["wordweb"]),
            "playThrough(); out.push(played);",
        )

        assert played == ["pattern.mp3"]

    def test_with_pattern_off_the_back_plays_nothing(self, run_in_page, cards):
        (played,) = run_in_page(
            _toggles(),
            *_flip(cards["wordweb"]),
            "playThrough(); out.push(played);",
        )

        assert played == []

    def test_vi_still_follows_the_pattern(self, run_in_page, cards):
        played, gaps = run_in_page(
            _toggles(pattern=True, vi=True),
            *_flip(cards["wordweb"]),
            "var gaps = playThrough(); out.push(played); out.push(gaps);",
        )

        assert played == ["pattern.mp3", "meaning-vi.mp3"]
        assert 1000 in gaps

    def test_vi_alone_plays_without_the_pattern(self, run_in_page, cards):
        (played,) = run_in_page(
            _toggles(vi=True),
            *_flip(cards["wordweb"]),
            "playThrough(); out.push(played);",
        )

        assert played == ["meaning-vi.mp3"]

    @pytest.mark.parametrize("reps", range(6))
    def test_a_relation_button_plays_the_word_the_card_shows(
        self, run_in_page, cards, reps
    ):
        # The synonym and antonym rotate over the note's lists; their ▶ name the word shown.
        mastery = f"window.omniaMastery = {{card_id: 7, reps: {reps}, format: 'cued'}};"
        (shown,) = run_in_page(
            _toggles(),
            *_flip(cards["wordweb"], mastery),
            """
            out.push([".wwSyn", ".wwAnt"].map(function (slot) {
              var s = document.querySelector("#wwPanel " + slot);
              return [s.querySelector(".wwBlank").textContent,
                      s.querySelector(".wwPlay").getAttribute("data-file")];
            }));
            """,
        )

        for word, file in shown:
            expected = {
                "tough": {"relation-synonym.mp3", _slug("tough")},
                "fragile": {"relation-antonym.mp3", _slug("fragile")},
            }.get(word, {_slug(word)})
            assert file in expected, (word, file)


class TestWord2meanBackIsUnchanged:
    """The regression guard: word2mean's chain, and its 0.5 s beat before ≈/≠."""

    def test_pattern_replaces_the_word_then_the_web_after_a_beat(
        self, run_in_page, cards
    ):
        played, gaps, web = run_in_page(
            _toggles(pattern=True, web=True),
            *_flip(cards["word2mean"]),
            "var gaps = playThrough(); out.push(played); out.push(gaps);"
            "out.push(webFiles());",
        )

        # ≈/≠ read the synonym and antonym the card shows (rotated over the note's lists).
        assert len(web) == 2
        assert played == ["pattern.mp3", "definition.mp3", *web]
        assert 500 in gaps

    def test_with_pattern_off_the_word_comes_first(self, run_in_page, cards):
        (played,) = run_in_page(
            _toggles(),
            *_flip(cards["word2mean"]),
            "playThrough(); out.push(played);",
        )

        assert played == ["word.mp3", "definition.mp3"]


class TestMean2wordBackIsUnchanged:
    @pytest.mark.parametrize(
        ("pattern", "expected"),
        [(True, ["word.mp3", "pattern.mp3"]), (False, ["word.mp3"])],
    )
    def test_the_word_then_its_pattern(self, run_in_page, cards, pattern, expected):
        (played,) = run_in_page(
            _toggles(pattern=pattern),
            *_flip(cards["mean2word"]),
            "playThrough(); out.push(played);",
        )

        assert [f for f in played if f in _WORD_CLIPS] == expected


class TestWordwebSaysWhenItAsksNothing:
    """A showing with no scored task says so (0 of 0), so Grading Status stops waiting."""

    def _front(self, cards, mastery: str) -> list[str]:
        front, _ = cards["wordweb"]
        return [PRELUDE, _PAGE, mastery, PageScript.side(front.render(_FIELDS))]

    def test_a_hint_round_reports_nothing_asked(self, run_in_page, cards):
        mastery = "window.omniaMastery = {card_id: 42, format: 'cued'};"
        (sent,) = run_in_page(*self._front(cards, mastery), "out.push(scores());")

        assert sent == ["omnia:word_mastery:score:0:0:0:42"]

    def test_a_choice_round_reports_only_when_it_is_answered(self, run_in_page, cards):
        mastery = "window.omniaMastery = {card_id: 42, format: 'choice'};"
        before, after = run_in_page(
            *self._front(cards, mastery),
            """
            out.push(scores());
            document.querySelectorAll(".wwOpts").forEach(function (opts) {
              var right = opts.querySelectorAll(".wwOpt").filter(function (b) {
                return /tough|fragile|resilience$/.test(b.textContent) &&
                       !/resilient/.test(b.textContent.replace("resilience", ""));
              });
              if (right[0]) { fire(right[0], "click"); }
            });
            document.querySelectorAll(".wwCheck").forEach(function (b) { fire(b, "click"); });
            out.push(scores());
            """,
        )

        assert before == []
        assert len(after) == 1
        assert re.fullmatch(r"omnia:word_mastery:score:\d:3:\d+:42", after[0])

    def test_without_memory_stages_nothing_is_sent(self, run_in_page, cards):
        (sent,) = run_in_page(*self._front(cards, ""), "out.push(scores());")

        assert sent == []

    def test_the_back_never_reports(self, run_in_page, cards):
        mastery = "window.omniaMastery = {card_id: 42, format: 'cued'};"
        (sent,) = run_in_page(*_flip(cards["wordweb"], mastery), "out.push(scores());")

        assert sent == []

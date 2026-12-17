"""AnkiVocabulary's cards in a page: what their answer sides play, and what wordweb reports.

The templates are the shipped sample's, rendered as Anki renders them and run in node on
``tests/fake_dom.js``. The page's audio element records each file it is asked to play; a test
lets every clip end and every timer run, so a chain of clips plays through as in Anki.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.language.notes import AudioTag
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


def _audio(name: str) -> str:
    """An audio field as 1.8.0 stores it: an HTML5 element (ADR-102)."""
    return AudioTag.html5(name)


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
    "Word (audio)": _audio("word.mp3"),
    "Word (pattern)": "resilient to something",
    "Word (pattern audio)": _audio("pattern.mp3"),
    "Definition": "able to recover quickly",
    "Definition (audio)": _audio("definition.mp3"),
    "Meaning (vi)": "kiên cường",
    "Meaning (vi, audio)": _audio("meaning-vi.mp3"),
    "Example 1": "Children are often resilient.",
    "Example 1 (audio)": _audio("example1.mp3"),
    "Synonyms": "<ul><li>tough</li><li>hardy</li><li>sturdy</li><li>robust</li></ul>",
    "Antonyms": "<ul><li>weak</li><li>fragile</li></ul>",
    "Relation (synonym audio)": _audio("relation-synonym.mp3"),
    "Relation (antonym audio)": _audio("relation-antonym.mp3"),
    "Relation (family)": "resilience",
    "Relation (family audio)": _audio("relation-family.mp3"),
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
// The silent lead-in (a data: URI) is not a clip; it still has to end before the clip starts.
Node.prototype.play = function () {
  if (String(this.src).indexOf("data:") !== 0) { played.push(this.src); }
  this._playing = true;
  return null;
};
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
  return calls.filter(function (c) { return c.indexOf("omnia:answer:quiz:") === 0; });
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
        mastery = f"window.omniaCard = {{card_id: 7, reps: {reps}, format: 'cued'}};"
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
        mastery = "window.omniaCard = {card_id: 42, format: 'cued'};"
        (sent,) = run_in_page(*self._front(cards, mastery), "out.push(scores());")

        assert sent == ["omnia:answer:quiz:0:0:0:42"]

    def test_it_asks_its_own_cue_round_whatever_omnia_says(self, run_in_page, cards):
        # 1.2.0: the template reads no Memory Stages state; wordweb keeps its own cue round.
        card = "window.omniaCard = {card_id: 42, format: 'choice'};"
        (sent,) = run_in_page(*self._front(cards, card), "out.push(scores());")

        assert sent == ["omnia:answer:quiz:0:0:0:42"]

    def test_without_memory_stages_nothing_is_sent(self, run_in_page, cards):
        (sent,) = run_in_page(*self._front(cards, ""), "out.push(scores());")

        assert sent == []

    def test_the_back_never_reports(self, run_in_page, cards):
        mastery = "window.omniaCard = {card_id: 42, format: 'cued'};"
        (sent,) = run_in_page(*_flip(cards["wordweb"], mastery), "out.push(scores());")

        assert sent == []


class TestTheChipWordFavoursCloserWords:
    """The ≈ / ≠ word is a draw over the list, weight (2/3)^index, the same on every side."""

    _FIVE = "<ul><li>tough</li><li>hardy</li><li>sturdy</li><li>robust</li><li>firm</li></ul>"

    @pytest.fixture(scope="class")
    def sides(self) -> list[CardTemplate]:
        """Every side that defines ``omniaRelPick``, each to be run in a page of its own."""
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        found = [
            CardTemplate(t[side])
            for t in sample.note_type["templates"]
            for side in ("front", "back")
            if "window.omniaRelPick = " in t[side]
        ]
        assert len(found) >= 2
        return found

    @staticmethod
    def _picks(run_in_page, side, kind, reps, **fields):
        """``omniaRelPick(kind).word`` (or null) for each review count in ``reps``."""
        page = side.render({**_FIELDS, **fields})
        (words,) = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 7, reps: 0};",
            PageScript.side(page),
            f"""
            out.push({json.dumps(list(reps))}.map(function (r) {{
              window.omniaCard.reps = r;
              var p = window.omniaRelPick({json.dumps(kind)});
              return p ? p.word : null;
            }}));
            """,
        )
        return words

    def test_a_new_card_shows_the_closest_word(self, run_in_page, sides):
        for side in sides:
            assert self._picks(run_in_page, side, "syn", [0], Synonyms=self._FIVE) == [
                "tough"
            ]
            assert self._picks(run_in_page, side, "ant", [0]) == ["weak"]

    def test_closer_words_come_up_more_often(self, run_in_page, sides):
        words = self._picks(
            run_in_page, sides[0], "syn", range(1, 2001), Synonyms=self._FIVE
        )
        share = [
            words.count(w) / len(words)
            for w in ("tough", "hardy", "sturdy", "robust", "firm")
        ]

        assert share == sorted(share, reverse=True) and share[-1] > 0, share

    def test_a_word_shown_often_comes_up_less_than_decay_alone(
        self, run_in_page, sides
    ):
        # decay alone gives five words 38 / 26 / 17 / 11 / 8 %; the repeat penalty evens them out a little
        decay_only = [0.38, 0.26, 0.17, 0.11, 0.08]
        words = self._picks(
            run_in_page, sides[0], "syn", range(1, 2001), Synonyms=self._FIVE
        )
        share = [
            words.count(w) / len(words)
            for w in ("tough", "hardy", "sturdy", "robust", "firm")
        ]

        assert share[0] < decay_only[0] - 0.01, share
        assert share[-1] > decay_only[-1], share
        assert max(share) - min(share) < decay_only[0] - decay_only[-1], share

    def test_every_side_picks_the_same_word(self, run_in_page, sides):
        reps = range(30)
        for kind in ("syn", "ant"):
            picked = [
                self._picks(run_in_page, side, kind, reps, Synonyms=self._FIVE)
                for side in sides
            ]
            assert all(p == picked[0] for p in picked), kind

    def test_one_word_is_always_that_word(self, run_in_page, sides):
        words = self._picks(
            run_in_page, sides[0], "ant", range(40), Antonyms="<ul><li>weak</li></ul>"
        )

        assert words == ["weak"] * 40

    def test_an_empty_list_gives_nothing(self, run_in_page, sides):
        assert self._picks(run_in_page, sides[0], "ant", [0, 3], Antonyms="") == [
            None,
            None,
        ]

    def test_the_quiz_answer_is_always_one_of_the_right_answers(
        self, run_in_page, sides
    ):
        page = sides[0].render({**_FIELDS, "Synonyms": self._FIVE})
        (ok,) = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 7, reps: 0};",
            PageScript.side(page),
            """
            var ok = true;
            for (var r = 0; r < 60; r++) {
              window.omniaCard.reps = r;
              var p = window.omniaRelPick("syn");
              ok = ok && p.answers.indexOf(p.word) >= 0 && p.answers.length <= 4;
            }
            out.push(ok);
            """,
        )

        assert ok

    def test_the_decay_and_repeat_are_constants_alike_on_every_side(self, sides):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        walks = {
            re.search(r"function omniaRelWalk.*?\n    }\n", t[side], re.S).group(0)
            for t in sample.note_type["templates"]
            for side in ("front", "back")
            if "function omniaRelWalk" in t[side]
        }
        (walk,) = walks
        assert "var DECAY = 1 / 2, REPEAT = 0.05;" in walk


#: The table API the list scripts use beyond ``fake_dom.js``, and ``rows(sel)``: each row's cells.
_TABLES = r"""
Node.prototype.insertRow = function () { return make(this, "tr", {}); };
Node.prototype.insertCell = function () { return make(this, "td", {}); };
Node.prototype.replaceWith = function (other) {
  this.parentNode.insertBefore(other, this);
  this.parentNode.removeChild(this);
};
function rows(sel) {
  var table = document.querySelectorAll(sel)[0];
  if (!table) { return null; }
  return table.children.map(function (tr) {
    return tr.children.map(function (td) { return td.textContent; });
  });
}
"""


class TestTheListTableReadsEveryItem:
    """The explained Synonyms list becomes a table (word | IPA | vi | why), item by item."""

    _LIST = (
        "<ul><li>keep (ˈkip) (giữ (lời hứa)): used with promises</li>"
        "<li>hold (ˈhoʊld) (nắm: giữ chặt): firmer</li>"
        "<li>retain (rɪˈteɪn): more formal</li>"
        "<li>odd (ˈɑd: an unclosed bracket</li></ul>"
    )

    def _page(self, cards, synonyms: str) -> list[str]:
        mastery = "window.omniaCard = {card_id: 7, reps: 0};"
        fields = {**_FIELDS, "Synonyms": synonyms}
        front, back = cards["word2mean"]
        return [
            PRELUDE,
            _PAGE,
            _TABLES,
            mastery,
            PageScript.side(front.render(fields)),
            PageScript.side(back.render(fields)),
        ]

    def test_nested_parens_a_colon_and_a_missing_gloss_each_read(
        self, run_in_page, cards
    ):
        (table,) = run_in_page(
            *self._page(cards, self._LIST), 'out.push(rows(".synExplained .synTable"));'
        )

        assert table[0] == ["keep/ˈkip/", "giữ (lời hứa)", "used with promises"]
        assert table[1] == ["hold/ˈhoʊld/", "nắm: giữ chặt", "firmer"]
        assert table[2] == ["retain/rɪˈteɪn/", "", "more formal"]
        # an item of another shape stays as a plain row instead of undoing the table
        assert table[3] == ["odd (ˈɑd: an unclosed bracket"]

    def test_a_list_of_bare_words_stays_a_list(self, run_in_page, cards):
        bare = "<ul><li>tough</li><li>hardy</li></ul>"
        (table,) = run_in_page(
            *self._page(cards, bare), 'out.push(rows(".synExplained .synTable"));'
        )

        assert table is None

    def test_the_chip_reads_a_nested_gloss(self, run_in_page, cards):
        (pick,) = run_in_page(
            *self._page(cards, self._LIST),
            'var p = window.omniaRelPick("syn"); out.push([p.word, p.vi]);',
        )

        assert pick == ["keep", "giữ (lời hứa)"]


class TestTheFamilyAndPhraseTables:
    """word2mean / mean2word backs: the word family top-left and the phrasal verbs as tables."""

    _FAMILY = (
        "<ul><li>Noun: evocation (ˌɛvəˈkeɪʃən) (sự gợi nhớ, sự gợi hồn)</li>"
        "<li>Verb: evoke (ɪˈvoʊk)</li>"
        "<li>Related: reevoke (gợi lại)</li>"
        "<li>Related: evocable (ɪˈvoʊkəbəl) (có thể gợi (lên))</li>"
        "<li>Adjective: evocative (ɪˈvɑkətɪv (gợi cảm</li></ul>"
    )
    _PHRASES = (
        "<ul><li>foul up + So: làm hỏng So</li>"
        "<li>call (up) to mind: nhớ lại (một điều)</li>"
        "<li>bring back</li></ul>"
    )

    def _run(self, run_in_page, cards, card, check, **fields):
        _, back = cards[card]
        page = back.render({**_FIELDS, **fields})
        (result,) = run_in_page(PRELUDE, _PAGE, _TABLES, PageScript.side(page), check)
        return result

    @pytest.mark.parametrize("card", ["word2mean", "mean2word"])
    def test_the_family_reads_labels_ipa_and_glosses(self, run_in_page, cards, card):
        table = self._run(
            run_in_page,
            cards,
            card,
            'out.push(rows(".famSide .famTable"));',
            **{"Word (family)": self._FAMILY},
        )

        assert table == [
            ["noun", "evocation/ˌɛvəˈkeɪʃən/", "sự gợi nhớ, sự gợi hồn"],
            ["verb", "evoke/ɪˈvoʊk/", ""],  # no gloss
            ["related", "reevoke", "gợi lại"],  # no IPA
            ["evocable/ɪˈvoʊkəbəl/", "có thể gợi (lên)"],  # under the same pill
            ["Adjective: evocative (ɪˈvɑkətɪv (gợi cảm"],  # unclosed: a plain row
        ]

    def test_a_run_of_one_label_shares_one_pill(self, run_in_page, cards):
        spans = self._run(
            run_in_page,
            cards,
            "word2mean",
            """
            var t = document.querySelectorAll(".famSide .famTable")[0];
            out.push(t.children.map(function (tr) {
              var p = tr.children.filter(function (td) { return td.className === "p"; })[0];
              return p ? p.rowSpan : 0;
            }));
            """,
            **{"Word (family)": self._FAMILY},
        )

        assert spans == [1, 1, 2, 0, 0]

    def test_several_words_on_one_label_are_one_row_each(self, run_in_page, cards):
        table = self._run(
            run_in_page,
            cards,
            "word2mean",
            'out.push(rows(".famSide .famTable"));',
            **{"Word (family)": "<ul><li>Related: reevoke (gợi lại), evoker</li></ul>"},
        )

        assert table == [["related", "reevoke", "gợi lại"], ["evoker", ""]]

    def test_plain_lines_read_like_list_items(self, run_in_page, cards):
        table = self._run(
            run_in_page,
            cards,
            "word2mean",
            'out.push(rows(".famSide .famTable"));',
            **{
                "Word (family)": "<div>Noun: evocation (sự gợi nhớ)</div>Verb: evoke<br>"
            },
        )

        assert table == [["noun", "evocation", "sự gợi nhớ"], ["verb", "evoke", ""]]

    @pytest.mark.parametrize("card", ["word2mean", "mean2word"])
    def test_the_phrasal_verbs_read_phrase_and_meaning(self, run_in_page, cards, card):
        table = self._run(
            run_in_page,
            cards,
            card,
            'out.push(rows(".pvList .pvTable"));',
            **{"Phrasal Verb": self._PHRASES},
        )

        assert table == [
            ["foul up + So", "làm hỏng So"],
            ["call (up) to mind", "nhớ lại (một điều)"],
            ["bring back", ""],
        ]

    def test_an_empty_field_shows_no_block(self, run_in_page, cards):
        boxes = self._run(
            run_in_page,
            cards,
            "word2mean",
            'out.push([".famSide", ".pvList"].map(function (s) {'
            "  return document.querySelectorAll(s).length; }));",
            **{"Word (family)": "", "Phrasal Verb": ""},
        )

        assert boxes == [0, 0]

    def test_an_itemless_list_hides_its_box(self, run_in_page, cards):
        hidden = self._run(
            run_in_page,
            cards,
            "word2mean",
            'out.push([".famSide", ".pvList"].map(function (s) {'
            "  return document.querySelectorAll(s)[0].style.display; }));",
            **{"Word (family)": "<ul>\n</ul>", "Phrasal Verb": "<ul> </ul>"},
        )

        assert hidden == ["none", "none"]

    def test_the_note_sits_bottom_right_after_the_phrasal_verbs(self):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        backs = {t["name"]: t["back"] for t in sample.note_type["templates"]}
        for card in ("word2mean", "mean2word"):
            back = backs[card]
            right = back[back.index('class="egCol rightEg"') :]
            assert right.index("pvList") < right.index("noteRight"), card
            left = back[: back.index('class="centerCol"')]
            assert "synSide" in left and "noteBox" not in left, card

    def test_synonyms_face_the_antonyms_and_the_family_sits_under_example_1(self):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        backs = {t["name"]: t["back"] for t in sample.note_type["templates"]}
        for card in ("word2mean", "mean2word"):
            back = backs[card]
            left = back[: back.index('class="centerCol"')]
            right = back[
                back.index('class="sideBlock rightBlock"') : back.index("egGrid")
            ]
            assert 'class="sideBlock leftBlock"' in left, card
            assert 'class="sideCell synCell"' in left and "famSide" not in left, card
            assert 'class="sideCell antCell"' in right, card
            assert "therasus sideBox synSide synExplained" in left, card
            assert "therasus sideBox antSide" in right, card
            low_left = back[
                back.index('class="egCol leftEg"') : back.index('class="egCol midEg"')
            ]
            assert low_left.index("Example 1") < low_left.index("famSide"), card
            assert "synExplained" not in low_left, card

    def test_the_synonym_and_antonym_boxes_are_a_matched_light_pair(self):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        css = sample.note_type["css"]
        # each box its chip's hue; one rule gives both the same light tone in day and night
        assert ".v3 .therasus.synSide{ --pairHue: 212; }" in css
        assert ".v3 .therasus.antSide{ --pairHue: 0; }" in css
        pair = css[css.index(".v3 .therasus.synSide, .v3 .therasus.antSide,") :]
        rule = pair[: pair.index("}")]
        assert (
            ".nightMode .v3 .therasus.synSide, .nightMode .v3 .therasus.antSide{"
            in rule
        )
        assert "background-color: hsl(var(--pairHue), 85%, 95%)" in rule
        assert "color: black" in rule


#: An app that refuses to play until the learner taps (``play()`` rejects at once).
_BLOCKING = r"""
var blocked = true;
var pagePlay = Node.prototype.play;
Node.prototype.play = function () {
  if (blocked) { return {catch: function (cb) { cb({name: "NotAllowedError"}); }}; }
  return pagePlay.call(this);
};
"""


def _front(card: tuple[CardTemplate, CardTemplate], *after: str) -> list[str]:
    """A front side in the page, with no Omnia script and no ``pycmd`` call checked."""
    return [PRELUDE, _PAGE, PageScript.side(card[0].render(_FIELDS)), *after]


class TestTheCardsPlayTheirOwnAudio:
    """1.8.0 (ADR-102): every side plays the ``<audio>`` its fields hold, with no ``[sound:]``."""

    def test_no_side_reads_a_filename_or_the_text_of_an_audio_field(self):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        for template in sample.note_type["templates"]:
            for source in (template["front"], template["back"]):
                assert "filename" not in source, template["name"]
                assert not re.search(r"\{\{text:[^}]*audio\)\}\}", source)
                assert "[sound:" not in source

    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("word2mean", ["word.mp3"]),
            ("wordweb", ["word.mp3"]),
            ("mean2word", ["definition.mp3", "meaning-vi.mp3"]),
        ],
    )
    def test_each_front_plays_by_itself(self, run_in_page, cards, name, expected):
        (played,) = run_in_page(
            *_front(cards[name], "playThrough(); out.push(played);")
        )

        assert played == expected

    def test_replay_plays_the_side_again_and_a_double_trigger_once(
        self, run_in_page, cards
    ):
        again, double = run_in_page(
            *_front(
                cards["word2mean"],
                """
                playThrough(); played = [];
                window.omniaReplay(); playThrough(); out.push(played); played = [];
                clock += 1000;
                window.omniaReplay(); window.omniaReplay(); playThrough(); out.push(played);
                """,
            )
        )

        assert again == ["word.mp3"]
        assert double == ["word.mp3"]

    def test_r_replays_but_not_while_typing(self, run_in_page, cards):
        on_card, typing = run_in_page(
            *_front(
                cards["word2mean"],
                """
                playThrough(); played = []; clock += 1000;
                key("r"); playThrough(); out.push(played); played = []; clock += 1000;
                var box = make(document.body, "input", {});
                key("R", box); playThrough(); out.push(played);
                """,
            )
        )

        assert on_card == ["word.mp3"]
        assert typing == []

    def test_a_blocked_start_marks_the_button_and_the_first_tap_plays(
        self, run_in_page, cards
    ):
        marked, after_tap = run_in_page(
            PRELUDE,
            _PAGE,
            _BLOCKING,
            PageScript.side(cards["word2mean"][0].render(_FIELDS)),
            """
            out.push(document.getElementById("bWord").classList.contains("avTap"));
            blocked = false; played = []; clock += 1000;
            fire(document.body, "pointerdown");
            playThrough(); out.push(played);
            """,
        )

        assert marked is True
        assert after_tap == ["word.mp3"]

    def test_a_silent_lead_in_comes_first_only_after_a_pause(self, run_in_page, cards):
        soon, later = run_in_page(
            *_front(
                cards["word2mean"],
                """
                playThrough();
                var starts = [], realPlay = Node.prototype.play;
                Node.prototype.play = function () {
                  starts.push(String(this.src).slice(0, 5)); return realPlay.call(this);
                };
                clock += 1000; window.omniaReplay(); playThrough(); out.push(starts);
                starts = []; clock += 6000; window.omniaReplay(); playThrough();
                out.push(starts);
                """,
            )
        )

        assert soon == ["word."]
        assert later == ["data:", "word."]

    def test_a_back_audio_swap_makes_word2mean_play_example_1(self, run_in_page, cards):
        # Memory Stages swaps Definition (audio) -> Example 1 (audio) in the template text.
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        (source,) = [
            t["back"] for t in sample.note_type["templates"] if t["name"] == "word2mean"
        ]
        front = cards["word2mean"][0]
        swapped = CardTemplate(
            source.replace("{{Definition (audio)}}", "{{Example 1 (audio)}}")
        )
        (played,) = run_in_page(
            _toggles(),
            *_flip((front, swapped)),
            "playThrough(); out.push(played);",
        )

        assert played == ["word.mp3", "example1.mp3"]

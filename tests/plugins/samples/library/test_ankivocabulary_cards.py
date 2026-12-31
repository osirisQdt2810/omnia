"""AnkiVocabulary's cards in a page: what their answer sides play, and what wordweb reports.

The templates are the shipped sample's, rendered as Anki renders them and run in node on
``tests/fake_dom.js``. The page's audio element records each file it is asked to play; a test
lets every clip end and every timer run, so a chain of clips plays through as in Anki.
"""

from __future__ import annotations

import json
import re
from typing import ClassVar

import pytest

from omnia.core.intelligence.speech.word_sound import WordSoundName
from omnia.core.language.notes import AudioTag
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.learning_quiz_page import (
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
    return f"_omnia_tts_{word.lower()}.mp3"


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

    def test_a_pause_separates_the_word_from_its_definition(self, run_in_page, cards):
        front, back = cards["word2mean"]
        played, scheduled = run_in_page(
            _toggles(),
            PRELUDE,
            _PAGE,
            PageScript.side(front.render(_FIELDS)),
            "playThrough(); played = [];",
            # each timer the back sets, with the clip that had just played
            "var scheduled = [], pageTimeout = setTimeout;"
            "setTimeout = function (fn, ms) {"
            "  scheduled.push([ms, played[played.length - 1] || null]);"
            "  return pageTimeout(fn, ms); };",
            PageScript.side(back.render(_FIELDS)),
            "playThrough(); out.push(played); out.push(scheduled);",
        )

        assert played == ["word.mp3", "definition.mp3"]
        assert [500, "word.mp3"] in scheduled


class TestWord2meanClipToggles:
    """Definition, E.g1 and E.g2 are on/off toggles like Pattern; the autoplay skips an off clip."""

    @staticmethod
    def _store(**clips: bool) -> str:
        return (
            "var store = "
            + json.dumps(
                {f"omniaAudio:{clip}": str(int(on)) for clip, on in clips.items()}
            )
            + ";"
        )

    @staticmethod
    def _swapped(cards, target: str) -> tuple[CardTemplate, CardTemplate]:
        """word2mean with Memory Stages' back audio swap: Definition (audio) -> ``target``."""
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        (source,) = [
            t["back"] for t in sample.note_type["templates"] if t["name"] == "word2mean"
        ]
        swapped = source.replace("{{Definition (audio)}}", "{{" + target + "}}")
        swapped = swapped.replace("{{#Definition (audio)}}", "{{#" + target + "}}")
        swapped = swapped.replace("{{/Definition (audio)}}", "{{/" + target + "}}")
        return cards["word2mean"][0], CardTemplate(swapped)

    def test_each_clip_has_a_toggle_and_a_key_of_its_own(self, cards):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        (source,) = [
            t["back"] for t in sample.note_type["templates"] if t["name"] == "word2mean"
        ]
        for button, clip in (("bDef", "def"), ("bEg1", "ex1"), ("bEg2", "ex2")):
            markup = re.search(rf'<button[^>]*id="{button}"[^>]*>', source)
            assert markup is not None, button
            assert f'data-clip="{clip}"' in markup.group(0)
            assert 'onclick="toggleClip(this);"' in markup.group(0)
        assert 'localStorage.getItem("omniaAudio:" + clip)' in source
        assert 'localStorage.setItem("omniaAudio:" + clip' in source

    def test_every_clip_starts_on(self, run_in_page, cards):
        front, back = cards["word2mean"]
        fields = {**_FIELDS, "Example 2 (audio)": _audio("example2.mp3")}
        (pressed,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(front.render(fields)),
            PageScript.side(back.render(fields)),
            "out.push(['bDef', 'bEg1', 'bEg2'].map(function (id) {"
            "  var b = document.getElementById(id);"
            "  return b.classList.contains('on') && b.getAttribute('aria-pressed') === 'true'; }));",
        )

        assert pressed == [True, True, True]

    def test_an_off_definition_is_skipped_and_the_chain_goes_on(
        self, run_in_page, cards
    ):
        played, web = run_in_page(
            self._store(**{"def": False}),
            "store.omniaWebAudio = '1';",
            *_flip(cards["word2mean"]),
            "playThrough(); out.push(played); out.push(webFiles());",
        )

        assert len(web) == 2
        assert played == ["word.mp3", *web]

    @pytest.mark.parametrize(
        ("target", "clip", "file"),
        [
            ("Example 1 (audio)", "ex1", "example1.mp3"),
            ("Example 2 (audio)", "ex2", "example2.mp3"),
        ],
    )
    def test_a_swapped_in_example_follows_its_own_toggle(
        self, run_in_page, cards, target, clip, file
    ):
        fields = {**_FIELDS, "Example 2 (audio)": _audio("example2.mp3")}
        front, back = self._swapped(cards, target)
        results = []
        for store in (
            self._store(**{"def": False, clip: True}),
            self._store(**{clip: False}),
        ):
            (played,) = run_in_page(
                store,
                PRELUDE,
                _PAGE,
                PageScript.side(front.render(fields)),
                "playThrough(); played = [];",
                PageScript.side(back.render(fields)),
                "playThrough(); out.push(played);",
            )
            results.append(played)

        assert results == [["word.mp3", file], ["word.mp3"]]

    def test_switching_a_clip_on_plays_it_once_and_remembers_it(
        self, run_in_page, cards
    ):
        played, stored, on = run_in_page(
            self._store(**{"def": False}),
            *_flip(cards["word2mean"]),
            "playThrough(); played = [];"
            "toggleClip(document.getElementById('bDef')); playThrough();"
            "out.push(played); out.push(store['omniaAudio:def']);"
            "out.push(document.getElementById('bDef').classList.contains('on'));",
        )

        assert played == ["definition.mp3"]
        assert (stored, on) == ("1", True)


class TestWord2meanSynonymAndAntonymToggles:
    """1.8.5: ≈ and ≠ are two clip toggles, each read in the autoplay only while it is on."""

    #: A new card: each chip shows its list's closest word, read from its shared audio file.
    _NEW_CARD = "window.omniaCard = {card_id: 7, reps: 0};"
    _SYN, _ANT = _slug("tough"), _slug("weak")
    _PRESSED = (
        "out.push(['bSyn', 'bAnt'].map(function (id) {"
        "  var b = document.getElementById(id);"
        "  return b.classList.contains('on') && b.getAttribute('aria-pressed') === 'true'; }));"
    )

    @staticmethod
    def _store(**keys: str) -> str:
        return f"var store = {json.dumps(keys)};"

    def test_each_has_a_button_and_a_key_of_its_own(self, cards):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        (source,) = [
            t["back"] for t in sample.note_type["templates"] if t["name"] == "word2mean"
        ]
        for button, clip, sign in (("bSyn", "syn", "≈"), ("bAnt", "ant", "≠")):
            markup = re.search(rf'<button[^>]*id="{button}"[^>]*>([^<]*)<', source)
            assert markup is not None, button
            assert f'data-clip="{clip}"' in markup.group(0)
            assert 'onclick="toggleClip(this);"' in markup.group(0)
            assert markup.group(1) == sign
        assert 'id="bWeb"' not in source and "≈≠<" not in source

    @pytest.mark.parametrize(
        ("syn", "ant"), [(True, True), (True, False), (False, True), (False, False)]
    )
    def test_the_chain_reads_only_the_parts_switched_on(
        self, run_in_page, cards, syn, ant
    ):
        store = {"omniaAudio:syn": str(int(syn)), "omniaAudio:ant": str(int(ant))}
        played, gaps = run_in_page(
            self._store(omniaViAudio="1", **store),
            *_flip(cards["word2mean"], self._NEW_CARD),
            "var gaps = playThrough(); out.push(played); out.push(gaps);",
        )

        web = [self._SYN] * syn + [self._ANT] * ant
        assert played == ["word.mp3", "definition.mp3", *web, "meaning-vi.mp3"]
        assert 1000 in gaps  # the Vietnamese meaning still waits for the last clip

    def test_switching_one_on_plays_its_word_once_and_leaves_the_other(
        self, run_in_page, cards
    ):
        played, stored, pressed = run_in_page(
            _toggles(),
            *_flip(cards["word2mean"], self._NEW_CARD),
            "playThrough(); played = [];"
            "toggleClip(document.getElementById('bAnt')); playThrough();"
            "out.push(played); out.push(store);",
            self._PRESSED,
        )

        assert played == [self._ANT]
        assert stored["omniaAudio:ant"] == "1" and "omniaAudio:syn" not in stored
        assert pressed == [False, True]

    def test_switching_one_off_keeps_the_other_in_the_chain(self, run_in_page, cards):
        played, pressed = run_in_page(
            _toggles(web=True),
            *_flip(cards["word2mean"], self._NEW_CARD),
            "playThrough(); played = [];"
            "toggleClip(document.getElementById('bSyn'));"
            "window.omniaReplay(); playThrough(); out.push(played);",
            self._PRESSED,
        )

        assert played == ["word.mp3", "definition.mp3", self._ANT]
        assert pressed == [False, True]

    @pytest.mark.parametrize(("old", "on"), [("1", True), ("0", False), (None, False)])
    def test_each_starts_as_the_one_switch_was(self, run_in_page, cards, old, on):
        store = {} if old is None else {"omniaWebAudio": old}
        (pressed,) = run_in_page(
            self._store(**store),
            *_flip(cards["word2mean"], self._NEW_CARD),
            self._PRESSED,
        )

        assert pressed == [on, on]

    def test_its_own_key_wins_over_the_one_switch(self, run_in_page, cards):
        played, pressed = run_in_page(
            self._store(omniaWebAudio="1", **{"omniaAudio:ant": "0"}),
            *_flip(cards["word2mean"], self._NEW_CARD),
            "playThrough(); out.push(played);",
            self._PRESSED,
        )

        assert played == ["word.mp3", "definition.mp3", self._SYN]
        assert pressed == [True, False]

    def test_without_local_storage_each_keeps_its_state_on_the_window(
        self, run_in_page, cards
    ):
        front, back = cards["word2mean"]
        played, kept, pressed = run_in_page(
            PRELUDE,
            _PAGE,
            self._NEW_CARD,
            "localStorage = {getItem: function () { throw new Error('blocked'); },"
            "                setItem: function () { throw new Error('blocked'); }};"
            "window.omniaWebOn = true;",
            PageScript.side(front.render(_FIELDS)),
            "playThrough(); played = [];",
            PageScript.side(back.render(_FIELDS)),
            "playThrough(); played = [];"
            "toggleClip(document.getElementById('bSyn'));"
            "window.omniaReplay(); playThrough(); out.push(played);"
            "out.push(window.omniaAudio);",
            self._PRESSED,
        )

        assert played == ["word.mp3", "definition.mp3", self._ANT]
        assert kept == {"syn": "0"}
        assert pressed == [False, True]


class TestMean2wordFrontShowsTheMeaningBelowTheDefinition:
    """1.13.0: the question shows the Vietnamese meaning below the definition and reads it
    about half a second after the definition, on the side's own player."""

    @staticmethod
    def _source() -> str:
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        (front,) = (
            t["front"]
            for t in sample.note_type["templates"]
            if t["name"] == "mean2word"
        )
        return front

    def test_its_template_puts_the_meaning_below_the_definition(self):
        front = self._source()

        assert "GAP_BEFORE_VI_MS: 500" in front
        assert front.index('class="definition"') < front.index(
            '<div class="nghia">{{edit:Meaning (vi)}}</div>'
        )
        assert "hint:Meaning (vi)" not in front

    def test_the_rendered_front_shows_the_meaning_after_the_definition(
        self, run_in_page, cards
    ):
        (shown,) = run_in_page(
            *_front(
                cards["mean2word"],
                "out.push(document.querySelectorAll('.definition, .nghia')"
                ".map(function (n) { return n.className + ':' + n.textContent.trim(); }));",
            )
        )

        assert shown == ["definition:able to recover quickly", "nghia:kiên cường"]

    def test_an_empty_meaning_draws_nothing(self, run_in_page, cards):
        fields = {**_FIELDS, "Meaning (vi)": "", "Meaning (vi, audio)": ""}
        shown, played = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(cards["mean2word"][0].render(fields)),
            "out.push(document.querySelectorAll('.nghia').length);"
            "playThrough(); out.push(played);",
        )

        assert shown == 0
        assert played == ["definition.mp3"]

    def test_the_meaning_is_read_after_the_definition_with_the_gap(
        self, run_in_page, cards
    ):
        played, gaps, again = run_in_page(
            *_front(
                cards["mean2word"],
                "var gaps = playThrough(); out.push(played); out.push(gaps);"
                "played = []; clock += 1000;"
                "window.omniaReplay(); playThrough(); out.push(played);",
            )
        )

        assert played == ["definition.mp3", "meaning-vi.mp3"]
        assert 500 in gaps
        assert again == ["definition.mp3", "meaning-vi.mp3"]

    def test_example_1_swapped_in_keeps_the_meaning_after_it(self, run_in_page, cards):
        # Memory Stages' front swap: Definition -> Example 1, with its audio. Example 1 says
        # the word, so (no cloze version) it is not read; the meaning still follows.
        swapped = self._source().replace("{{edit:Definition}}", "{{edit:Example 1}}")
        swapped = swapped.replace("Definition (audio)", "Example 1 (audio)")
        shown, played = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(CardTemplate(swapped).render(_FIELDS)),
            "out.push(document.querySelectorAll('.definition, .nghia')"
            ".map(function (n) { return n.textContent.trim(); }));"
            "playThrough(); out.push(played);",
        )

        assert shown == ["Children are often resilient.", "kiên cường"]
        assert played == ["meaning-vi.mp3"]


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
    """The ≈ / ≠ word is a draw over the list, weight DECAY^index, the same on every side."""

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

    def test_the_draw_matches_its_odds_over_2000_reviews(self, run_in_page, sides):
        # The chip a card shows at review r, for r = 1..2000, against the chance the template
        # gave each word at that review (CFG.DECAY^i / (1 + CFG.REPEAT * shown_i), normalised):
        # a biased seed or replay would pull the counts away from the summed chances.
        page = sides[0].render({**_FIELDS, "Synonyms": self._FIVE})
        (seen,) = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 7, reps: 0};",
            PageScript.side(page),
            """
            var words = ["tough", "hardy", "sturdy", "robust", "firm"], n = 2000;
            var drawn = [0, 0, 0, 0, 0], expected = [0, 0, 0, 0, 0], ok = true;
            for (var r = 1; r <= n; r++) {
              window.omniaCard.reps = r;
              var p = window.omniaRelPick("syn"), sum = 0;
              drawn[words.indexOf(p.word)]++;
              p.odds.forEach(function (o, i) { expected[i] += o.p; sum += o.p; });
              var marked = p.odds.filter(function (o) { return o.drawn; });
              ok = ok && Math.abs(sum - 1) < 1e-9 && marked.length === 1 && marked[0].word === p.word;
            }
            out.push({drawn: drawn.map(function (c) { return c / n; }),
                      expected: expected.map(function (e) { return e / n; }), ok: ok});
            """,
        )

        print("chip draw over 2000 reviews:", seen)
        assert seen["ok"]
        for got, want in zip(seen["drawn"], seen["expected"], strict=True):
            assert abs(got - want) < 0.03, seen
        # the shown penalty keeps building: over 2000 reviews the closest word settles near
        # a third, not at the 52 % a fresh list would give it
        assert 0.30 < seen["drawn"][0] < 0.42, seen

    def test_a_new_card_gives_the_closest_word_every_chance(self, run_in_page, sides):
        page = sides[0].render({**_FIELDS, "Synonyms": self._FIVE})
        (odds,) = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 7, reps: 0};",
            PageScript.side(page),
            'out.push(window.omniaRelPick("syn").odds);',
        )

        assert [(o["word"], o["p"], o["shown"], o["drawn"]) for o in odds] == [
            ("tough", 1, 0, True),
            ("hardy", 0, 0, False),
            ("sturdy", 0, 0, False),
            ("robust", 0, 0, False),
            ("firm", 0, 0, False),
        ]

    def test_the_decay_and_repeat_are_settings_alike_on_every_side(self, sides):
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        sources = [
            t[side]
            for t in sample.note_type["templates"]
            for side in ("front", "back")
            if "function omniaRelWalk" in t[side]
        ]
        walks = {
            re.search(r"function omniaRelWalk.*?\n    }\n", source, re.S).group(0)
            for source in sources
        }
        (walk,) = walks
        assert "Math.pow(CFG.DECAY, i) / (1 + CFG.REPEAT * shown[i])" in walk
        for source in sources:
            settings = _Settings.of(source).values
            assert (settings["DECAY"], settings["REPEAT"]) == ("1 / 2", "0.025")


class _Settings:
    """A side's one Settings block (``var CFG = {...}``) and the source around it."""

    BEGIN = "/* ===== Settings: edit these to tune this card ===== */"
    END = "/* ===== end of settings ===== */"
    _ENTRY = re.compile(r"^\s*([A-Z_]+): (.+?),?\s+// \S", re.M)

    def __init__(self, block: str, rest: str) -> None:
        self.values = dict(self._ENTRY.findall(block))
        self.rest = rest

    @classmethod
    def of(cls, source: str) -> _Settings:
        start, end = source.index(cls.BEGIN), source.index(cls.END)
        return cls(source[start:end], source[:start] + source[end:])


class TestTheChipOddsTip:
    """The ⓘ after a ≈ / ≠ word's Vietnamese: every word's chance this review, on hover or tap."""

    _FIVE = TestTheChipWordFavoursCloserWords._FIVE
    _READ = """
    function tipOf(sel) {
      var host = document.querySelector(sel);
      var btn = host && host.querySelector(".oddsI");
      if (!btn) { return null; }
      return {
        rows: btn.querySelectorAll(".oddsW").map(function (c) { return c.textContent; }),
        drawn: btn.querySelectorAll(".oddsW.drawn").map(function (c) { return c.textContent; }),
        cells: btn.querySelectorAll(".oddsP").map(function (c) { return c.textContent; }),
        head: btn.querySelector(".oddsHead").textContent,
      };
    }
    """

    def _page(self, cards, name: str, side: int, after: str) -> list[str]:
        fields = {**_FIELDS, "Synonyms": self._FIVE}
        return [
            PRELUDE,
            _PAGE,
            self._READ,
            "window.omniaCard = {card_id: 7, reps: 6};",
            PageScript.side(cards[name][side].render(fields)),
            after,
        ]

    @pytest.mark.parametrize("name", ["word2mean", "mean2word"])
    def test_the_back_lists_every_word_and_marks_the_one_shown(
        self, run_in_page, cards, name
    ):
        tip, shown = run_in_page(
            *self._page(
                cards,
                name,
                1,
                'out.push(tipOf("#webLine .wlSyn i"));'
                'out.push(document.querySelector("#webLine .wlSyn .wlW").getAttribute("data-w"));',
            )
        )

        assert tip["rows"] == ["tough", "hardy", "sturdy", "robust", "firm"]
        assert tip["drawn"] == [shown]
        assert tip["head"] == "≈ chance of each word (this review)"
        assert sum(int(c.rstrip("%")) for c in tip["cells"]) in range(98, 103)

    def test_a_tap_opens_it_and_never_reaches_the_chip(self, run_in_page, cards):
        opened, closed, reached = run_in_page(
            *self._page(
                cards,
                "word2mean",
                1,
                """
                var reached = 0;
                document.getElementById("webLine").addEventListener("click", function () { reached++; });
                var tip = document.querySelector("#webLine .wlSyn .oddsI");
                fire(tip, "click"); out.push(tip.classList.contains("open"));
                fire(tip, "click"); out.push(tip.classList.contains("open"));
                out.push(reached);
                """,
            )
        )

        assert (opened, closed, reached) == (True, False, 0)

    def test_wordweb_shows_it_on_the_back_only(self, run_in_page, cards):
        front, back = (
            run_in_page(
                *self._page(
                    cards, "wordweb", side, 'out.push(tipOf("#wwPanel .wwSyn .wwVi"));'
                )
            )[0]
            for side in (0, 1)
        )

        assert front is None
        assert back is not None and len(back["drawn"]) == 1


class TestEachSideHasOneSettingsBlock:
    """Every tunable number of a side sits in one Settings block at the top of its first script."""

    #: The former tunables, as they were written before 1.8.3.
    _FORMER = re.compile(
        r"\b(?:var|let|const)\s+(?:DECAY|REPEAT|WEB_GAP_MS|VI_DELAY_MS|HINT_DELAY_SECONDS"
        r"|AV_LEAD_IN_MS|AV_IDLE_MS|AV_REPLAY_GAP_MS|GAP_\w+)\b"
    )
    #: The one timer left a literal: the Note box folds once focus has left it (not a tunable).
    _LITERAL_TIMERS = {"setTimeout(fold, 80)"}

    @pytest.fixture(scope="class")
    def sources(self) -> dict[str, str]:
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        return {
            f"{t['name']} {side}": t[side]
            for t in sample.note_type["templates"]
            for side in ("front", "back")
        }

    def test_one_block_opens_the_first_script(self, sources):
        for name, source in sources.items():
            assert source.count(_Settings.BEGIN) == 1, name
            assert source.count(_Settings.END) == 1, name
            first = re.search(r"<script>(.*?)</script>", source, re.S)
            assert first is not None, name
            assert first.group(1).strip().startswith(_Settings.BEGIN), name
            assert "var CFG = {" in first.group(1), name
            assert "{{" not in first.group(1), name

    def test_no_former_tunable_is_left_outside_it(self, sources):
        for name, source in sources.items():
            rest = _Settings.of(source).rest
            assert not self._FORMER.search(rest), (name, self._FORMER.search(rest))
            timers = re.findall(r"setTimeout\([^;]*?,\s*\d+\s*\)", rest)
            assert set(timers) <= self._LITERAL_TIMERS, (name, timers)
            assert "? 900 : 2200" not in rest, name

    def test_each_side_defines_exactly_the_settings_it_uses(self, sources):
        for name, source in sources.items():
            settings = _Settings.of(source)
            used = set(re.findall(r"\bCFG\.([A-Z_]+)", settings.rest))
            assert used == set(settings.values), name

    def test_the_timings_keep_their_values(self, sources):
        word2mean = _Settings.of(sources["word2mean back"]).values
        assert {
            k: word2mean[k] for k in ("GAP_AFTER_WORD_MS", "GAP_BEFORE_WEB_MS")
        } == {
            "GAP_AFTER_WORD_MS": "500",
            "GAP_BEFORE_WEB_MS": "500",
        }
        assert word2mean["GAP_BETWEEN_WEB_MS"] == "300"
        assert word2mean["VI_DELAY_MS"] == "1000"
        assert word2mean["HINT_DELAY_SECONDS"] == "2"
        for name, source in sources.items():
            values = _Settings.of(source).values
            assert (
                values["AV_LEAD_IN_MS"],
                values["AV_IDLE_MS"],
                values["AV_REPLAY_GAP_MS"],
            ) == ("300", "5000", "300"), name


#: The table API the list scripts use beyond ``fake_dom.js``, and ``rows(sel)``: each row's cells.
_TABLES = r"""
Node.prototype.insertRow = function () { return make(this, "tr", {}); };
Node.prototype.insertCell = function () { return make(this, "td", {}); };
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

    def test_a_sound_in_plain_letters_is_not_taken_for_the_meaning(
        self, run_in_page, cards
    ):
        table = self._run(
            run_in_page,
            cards,
            "word2mean",
            'out.push(rows(".famSide .famTable"));',
            **{
                "Word (family)": "<ul><li>Noun: creek (krik) (con lạch; suối)</li>"
                "<li>Verb: map (vẽ bản đồ)</li></ul>"
            },
        )

        assert table == [
            ["noun", "creek/krik/", "con lạch; suối"],
            ["verb", "map", "vẽ bản đồ"],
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

    def test_a_relation_rows_ipa_reads_well_but_stays_under_its_word(self):
        """1.8.6: the IPA under a synonym/antonym/family/phrasal-verb word, one shared rule."""
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        css = sample.note_type["css"]
        rule = css[css.index(".synTable .ipaSmall{") :]
        rule = rule[: rule.index("}")]
        size = float(rule.split("font-size:")[1].split("%")[0])
        assert (
            90 <= size < 100
        )  # larger than the old 85 %, still under the word's 100 %
        assert "font-weight: 500" in rule  # heavier than regular, under the word's bold
        assert ".synTable td.w{ font-weight: 700;" in css
        # night mode lifts the IPA's opacity (from .75) for a dim screen
        assert ".nightMode .synTable .ipaSmall{ opacity: .9; }" in css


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
            # 1.10.0: wordweb's front plays the definition (its Audio button, the word).
            ("wordweb", ["definition.mp3"]),
            # 1.13.0: the Vietnamese meaning follows the definition again.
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


#: Intervals a test runs by hand, the clock moving 100 ms each run; a player is paused unless
#: it plays.
_INTERVALS = """
Object.defineProperty(Node.prototype, "paused", { get: function () { return !this._playing; } });
var intervals = [];
setInterval = function (fn) { intervals.push(fn); return intervals.length; };
clearInterval = function (id) { intervals[id - 1] = null; };
function tickIntervals(times) {
  for (var i = 0; i < times; i++) {
    clock += 100;
    intervals.slice().forEach(function (fn) { if (fn) { fn(); } });
  }
}
function starts() {
  return calls.filter(function (c) { return c.indexOf('"op":"start"') >= 0; })
    .map(function (c) { return JSON.parse(c.slice("omnia:".length)); });
}
"""


class TestWordwebByVoice:
    """1.10.0: the front plays the definition; with Omnia's Wordweb by voice the page tells
    Omnia its blanks once the definition is over, and marks each as it is heard (ADR-124).
    """

    _CARD = "window.omniaCard = {card_id: 7, reps: 0, format: 'cued'};"

    def test_its_blanks_go_to_omnia_once_the_definition_has_played(
        self, run_in_page, cards
    ):
        before, after = run_in_page(
            PRELUDE,
            _PAGE,
            _INTERVALS,
            self._CARD,
            PageScript.side(cards["wordweb"][0].render(_FIELDS)),
            "fire(document.body, 'omnia-wordweb', {detail: {card_id: 7}});",
            "tickIntervals(3); out.push(starts());",
            "playThrough(); tickIntervals(10); out.push(starts());",
        )

        # Still playing the definition: nothing is asked over it.
        assert before == []
        ((sent,),) = (after,)
        assert (sent["plugin"], sent["data"]["card_id"]) == ("wordweb_voice", 7)
        assert sent["data"]["blanks"] == [
            {"kind": "syn", "answer": "tough"},
            {"kind": "ant", "answer": "weak"},
            {"kind": "fam", "answer": "resilience"},
        ]

    def test_a_blank_is_marked_as_it_is_heard(self, run_in_page, cards):
        (marked,) = run_in_page(
            PRELUDE,
            _PAGE,
            _INTERVALS,
            self._CARD,
            PageScript.side(cards["wordweb"][0].render(_FIELDS)),
            "window.wwVoice.mark('ant', 'ask', '');"
            "var asked = document.querySelector('.wwAnt').classList.contains('active');"
            "window.wwVoice.mark('ant', 'wrong', 'heard “strong”');"
            "var slot = document.querySelector('.wwAnt');"
            "window.wwVoice.status('≈ 100% · ≠ 0%');"
            "out.push({asked: asked, wrong: slot.classList.contains('wrong'),"
            " word: slot.querySelector('.wwBlank').textContent,"
            " heard: slot.querySelector('.wwHeard').textContent,"
            " status: document.getElementById('wwStatus').textContent});",
        )

        assert marked == {
            "asked": True,
            "wrong": True,
            "word": "weak",
            "heard": "heard “strong”",
            "status": "≈ 100% · ≠ 0%",
        }

    def test_without_omnia_nothing_is_sent(self, run_in_page, cards):
        (sent,) = run_in_page(
            PRELUDE,
            _PAGE,
            _INTERVALS,
            PageScript.side(cards["wordweb"][0].render(_FIELDS)),
            "playThrough(); tickIntervals(10); out.push(starts());",
        )

        assert sent == []


#: Omnia answering "say this word" with ``REPLY``, and a tap on the nth speaker of a box.
_OMNIA_SAYS = """
var asked = [];
pycmd = function (msg, cb) {
  if (msg.indexOf('"word_sound"') < 0) { if (cb) { cb(null); } return; }
  asked.push(JSON.parse(msg.slice(6)).data.text);
  if (cb) { cb(REPLY); }
};
function speakers(box) { return document.querySelectorAll(box + " .sayWord"); }
function tap(box, n) { fire(speakers(box)[n || 0], "click"); playThrough(); }
function ready(text, file) {
  windowListeners.filter(function (l) { return l.type === "omnia:word-sound"; })
    .forEach(function (l) { l.fn({ detail: { text: text, file: file } }); });
  playThrough();
}
"""


class TestTheWordsSpeakers:
    """Every listed word on a back has a speaker that plays the word's one file."""

    _LISTS: ClassVar[dict[str, str]] = {
        "Synonyms": "<ul><li>tough (tʌf) (dai): firm</li><li>Hang in there (bám trụ)</li></ul>",
        "Antonyms": "<ul><li>weak</li><li>fragile</li></ul>",
        "Word (family)": "<ul><li>Noun: resilience (rɪˈzɪliəns) (sự bền bỉ)</li></ul>",
        "Phrasal Verb": "<ul><li>bounce (right) back + from So/Sth: hồi phục</li></ul>",
    }

    def _run(self, run_in_page, cards, card, check, reply="{ file: 'made.mp3' }"):
        back = cards[card][1].render({**_FIELDS, **self._LISTS})
        (result,) = run_in_page(
            PRELUDE,
            _PAGE,
            _TABLES,
            _OMNIA_SAYS.replace("REPLY", reply),
            PageScript.side(back),
            "playThrough(); played = [];",
            check,
        )
        return result

    @pytest.mark.parametrize("card", ["word2mean", "mean2word", "wordweb"])
    def test_a_tap_says_the_word_and_nothing_else_of_its_row(
        self, run_in_page, cards, card
    ):
        asked = self._run(
            run_in_page,
            cards,
            card,
            """
            tap(".synSide", 0); tap(".synSide", 1); tap(".antSide", 1);
            tap(".wfBox"); tap(".pvBox"); out.push([asked, played.length]);
            """,
        )

        assert asked == [
            [
                "tough",
                "Hang in there",
                "fragile",
                "resilience",
                "bounce right back from someone or something",
            ],
            5,
        ]

    def test_a_sound_being_made_plays_once_it_is_ready(self, run_in_page, cards):
        played = self._run(
            run_in_page,
            cards,
            "word2mean",
            """
            tap(".synSide"); var waiting = played.length;
            ready("weak", "other.mp3"); ready("tough", "_omnia_tts_tough.mp3");
            ready("tough", "again.mp3"); out.push([waiting, played]);
            """,
            reply="{ file: '', making: true }",
        )

        assert played == [0, ["_omnia_tts_tough.mp3"]]

    def test_only_the_last_word_asked_for_plays(self, run_in_page, cards):
        played = self._run(
            run_in_page,
            cards,
            "word2mean",
            """
            tap(".synSide", 0); tap(".antSide", 0);
            ready("tough", "tough.mp3"); ready("weak", "weak.mp3"); out.push(played);
            """,
            reply="{ file: '', making: true }",
        )

        assert played == ["weak.mp3"]

    @pytest.mark.parametrize("answer", ["null", "false"])
    def test_without_omnia_the_file_itself_plays(self, run_in_page, cards, answer):
        played = self._run(
            run_in_page,
            cards,
            "word2mean",
            'tap(".synSide", 1); out.push(played);',
            reply=answer,
        )

        assert played == ["_omnia_tts_hang_in_there.mp3"]

    def test_an_app_without_pycmd_plays_the_file_itself(self, run_in_page, cards):
        played = self._run(
            run_in_page,
            cards,
            "word2mean",
            'pycmd = undefined; tap(".synSide", 0); out.push(played);',
        )

        assert played == ["_omnia_tts_tough.mp3"]


#: "Edit Field During Review": a box saves all it holds when it loses the focus. ``focused``
#: enters the box of a cell and ``left`` leaves it.
_EDITABLE = """
function html(node) {
  if (node.tagName === "#TEXT") { return node.textContent; }
  var tag = node.tagName.toLowerCase(), cls = node.className ? ' class="' + node.className + '"' : "";
  return "<" + tag + cls + ">" + node._text + node.children.map(html).join("") + "</" + tag + ">";
}
var saved = [];
document.querySelectorAll("[contenteditable]").forEach(function (box) {
  if (box.getAttribute("contenteditable") !== "true") { return; }
  box.addEventListener("blur", function () { saved.push(box.children.map(html).join("")); });
});
function box(cell) { return document.querySelector(cell + " [data-field]"); }
function says(cell) { return box(cell).querySelectorAll(".sayWord").length; }
function focused(cell) { document.activeElement = box(cell); fire(box(cell), "focus", {bubbles: false}); }
function left(cell) {
  document.activeElement = document.body; fire(box(cell), "blur", {bubbles: false}); runTimers();
}
"""


class TestASpeakerIsNeverSavedInAField:
    """The boxes are edited in place: what one saves holds no speaker."""

    _LIST = "<ul><li>weak</li><li>fragile</li></ul>"
    #: A field that holds a speaker of an earlier card.
    _HOLDS_ONE = (
        '<ul><li>weak<button class="sayWord making" type="button"></button></li>'
        "<li>fragile</li></ul>"
    )

    _CARDS = ("word2mean", "mean2word", "wordweb")

    @pytest.fixture(scope="class")
    def backs(self) -> dict[str, CardTemplate]:
        """Each back with its ``edit:`` fields in the boxes the add-on makes."""
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )
        assert sample.note_type is not None
        box = r'<div contenteditable="true" data-field="\1">{{\1}}</div>'
        return {
            t["name"]: CardTemplate(re.sub(r"\{\{edit:([^}]*)\}\}", box, t["back"]))
            for t in sample.note_type["templates"]
        }

    @staticmethod
    def _run(run_in_page, back: CardTemplate, check: str, *antonyms: str):
        """``check`` on the last of the cards holding ``antonyms``, drawn one after another."""
        sides = [
            PageScript.side(back.render({**_FIELDS, "Antonyms": field}))
            for field in antonyms
        ]
        (result,) = run_in_page(
            PRELUDE,
            _PAGE,
            _OMNIA_SAYS.replace("REPLY", "null"),
            *sides,
            _EDITABLE,
            "playThrough();",
            check,
        )
        return result

    @pytest.mark.parametrize("card", _CARDS)
    def test_a_box_left_as_it_was_saves_nothing_and_has_its_speakers_back(
        self, run_in_page, backs, card
    ):
        steps = self._run(
            run_in_page,
            backs[card],
            """
            var steps = [says(".antSide")];
            focused(".antSide"); steps.push(says(".antSide"));
            left(".antSide"); steps.push(says(".antSide"));
            tap(".antSide", 1);
            out.push([steps, saved, asked]);
            """,
            self._LIST,
        )

        assert steps == [[2, 0, 2], [], ["fragile"]]

    @pytest.mark.parametrize("card", _CARDS)
    def test_a_box_that_never_said_it_was_entered_saves_none_either(
        self, run_in_page, backs, card
    ):
        saved = self._run(
            run_in_page,
            backs[card],
            'left(".antSide"); out.push(saved);',
            self._LIST,
        )

        assert saved == [self._LIST]

    @pytest.mark.parametrize("card", _CARDS)
    def test_a_speaker_left_in_the_field_is_not_drawn_and_goes_at_the_save(
        self, run_in_page, backs, card
    ):
        drawn, saved = self._run(
            run_in_page,
            backs[card],
            """
            var drawn = says(".antSide"); focused(".antSide"); left(".antSide");
            out.push([drawn, saved]);
            """,
            self._HOLDS_ONE,
        )

        assert drawn == 2 and saved == [self._LIST]

    @pytest.mark.parametrize("card", _CARDS)
    def test_a_second_card_in_the_same_window_is_as_the_first(
        self, run_in_page, backs, card
    ):
        steps = self._run(
            run_in_page,
            backs[card],
            """
            var steps = [says(".antSide")];
            focused(".antSide"); left(".antSide"); steps.push(says(".antSide"));
            focused(".antSide"); left(".antSide"); steps.push(says(".antSide"));
            out.push([steps, saved]);
            """,
            "<ul><li>late</li></ul>",
            self._LIST,
        )

        assert steps == [[2, 2, 2], []]

    def test_an_edited_line_waits_for_the_next_drawing(self, run_in_page, backs):
        says = self._run(
            run_in_page,
            backs["mean2word"],
            """
            focused(".antSide");
            box(".antSide").querySelectorAll("li")[0].textContent = "feeble";
            left(".antSide"); tap(".antSide"); out.push([says(".antSide"), asked, saved]);
            """,
            self._LIST,
        )

        edited = self._LIST.replace("weak", "feeble")
        assert says == [1, ["fragile"], [edited]]

    def test_leaving_the_window_keeps_them_out_until_the_box_is_left(
        self, run_in_page, backs
    ):
        steps = self._run(
            run_in_page,
            backs["mean2word"],
            """
            focused(".antSide");
            fire(box(".antSide"), "blur", {bubbles: false}); runTimers();
            var away = says(".antSide");
            focused(".antSide"); left(".antSide"); out.push([away, says(".antSide")]);
            """,
            self._LIST,
        )

        assert steps == [0, 2]


class TestADrawnTableIsNeverSavedInAField:
    """A table is how a list looks: what is edited, and what is saved, is the list."""

    _BOXES: ClassVar[list[tuple[str, str, str]]] = [
        *(
            (card, ".synSide", "Synonyms")
            for card in ("word2mean", "mean2word", "wordweb")
        ),
        ("word2mean", ".famSide", "Word (family)"),
        ("word2mean", ".pvList", "Phrasal Verb"),
        ("mean2word", ".famSide", "Word (family)"),
        ("mean2word", ".pvList", "Phrasal Verb"),
    ]

    backs = TestASpeakerIsNeverSavedInAField.backs

    @staticmethod
    def _run(run_in_page, back: CardTemplate, box: str, check: str, **fields: str):
        values = {**_FIELDS, **TestTheWordsSpeakers._LISTS, **fields}
        return run_in_page(
            PRELUDE,
            _PAGE,
            _TABLES,
            PageScript.side(back.render(values)),
            _EDITABLE,
            f"""
            function tables() {{ return box("{box}").querySelectorAll("table").length; }}
            function lists() {{ return box("{box}").querySelectorAll("li").length; }}
            """,
            check.replace("BOX", f'"{box}"'),
        )

    @pytest.mark.parametrize(("card", "box", "field"), _BOXES)
    def test_entering_the_box_shows_the_list_and_leaving_it_saves_nothing(
        self, run_in_page, backs, card, box, field
    ):
        drawn, inside, after, saved = self._run(
            run_in_page,
            backs[card],
            box,
            """
            out.push([tables(), says(BOX)]);
            focused(BOX); out.push([tables(), lists() > 0]);
            left(BOX); out.push([tables(), says(BOX)]); out.push(saved);
            """,
        )

        assert drawn[0] == 1 and drawn[1] > 0
        assert inside == [0, True]
        assert after == drawn and saved == []

    @pytest.mark.parametrize(("card", "box", "field"), _BOXES)
    def test_an_edit_is_saved_as_the_list(self, run_in_page, backs, card, box, field):
        saved, tables = self._run(
            run_in_page,
            backs[card],
            box,
            """
            focused(BOX); box(BOX).querySelectorAll("li")[0].textContent = "mine (của tôi)";
            left(BOX); out.push(saved, tables());
            """,
        )

        first = re.sub(
            r"<li>.*?</li>",
            "<li>mine (của tôi)</li>",
            TestTheWordsSpeakers._LISTS[field],
            count=1,
        )
        assert saved == [first] and tables == 0

    @pytest.mark.parametrize(("card", "box", "field"), _BOXES)
    def test_a_box_that_never_said_it_was_entered_saves_the_list(
        self, run_in_page, backs, card, box, field
    ):
        (saved,) = self._run(
            run_in_page, backs[card], box, "left(BOX); out.push(saved);"
        )

        assert saved == [TestTheWordsSpeakers._LISTS[field]]

    def test_leaving_the_window_keeps_the_list_until_the_box_is_left(
        self, run_in_page, backs
    ):
        steps, saved = self._run(
            run_in_page,
            backs["word2mean"],
            ".synSide",
            """
            focused(BOX);
            fire(box(BOX), "blur", {bubbles: false}); runTimers();
            var away = tables();
            focused(BOX); left(BOX); out.push([away, tables()], saved);
            """,
        )

        assert steps == [0, 1] and saved == []


class TestAPhraseAsItIsSaid:
    """``So``, ``Sb`` and ``Sth`` are someone and something; the word so stays so."""

    _SAID: ClassVar[dict[str, str]] = {
        "foul up + So": "foul up someone",
        "depend on So/Sth": "depend on someone or something",
        "So/Sth": "someone or something",
        "give So Sth": "give someone something",
        "Let So down": "Let someone down",
        "take So's side": "take someone's side",
        "remind sb of sth": "remind someone of something",
        "Sb / Sth": "someone or something",
        "So far so good": "So far so good",
        "So Far So Good": "So Far So Good",
        "Not So Fast": "Not So Fast",
        "so far": "so far",
    }

    @pytest.mark.parametrize("card", ["word2mean", "mean2word", "wordweb"])
    def test_a_person_is_someone_and_so_is_so(self, run_in_page, cards, card):
        (said,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(cards[card][1].render(_FIELDS)),
            f"out.push({json.dumps(list(self._SAID))}.map(omniaPhrase));",
        )

        assert said == list(self._SAID.values())


class TestAWordsSoundHasOneName:
    """The cards name a word's file exactly as Omnia does (``WordSoundName``)."""

    _WORDS = (
        "Tough",
        "  hang  in there ",
        "bête noire",
        "e\u0302lan",
        "Dũng cảm",
        'either/or: a [b] <c> "d" e? f* g^ h\\\\i |j',
        "two's company, three's a crowd",
        "catch-22",
        "ộ" * 80,
        "a" * 200,
        "???",
        "",
        "\ufeffa\ufeffb\ufeff",
        "a\x85b\x85",
        "\x1ca\x1d\x1e b\x1f",
        "a\u00a0\u2003\u3000b",
        "a\x00b\x7f\u200bc",
    )

    @pytest.mark.parametrize("card", ["word2mean", "mean2word", "wordweb"])
    def test_the_same_name_as_omnias(self, run_in_page, cards, card):
        (names,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(cards[card][1].render(_FIELDS)),
            f"out.push({json.dumps(self._WORDS)}.map(omniaSoundName));",
        )

        assert names == [WordSoundName(word).file_name for word in self._WORDS]


class TestWhatVoiceAnswerHides:
    """The sample holds no mark of its own: its preset names blocks its backs do have."""

    @pytest.fixture(scope="class")
    def sample(self) -> SampleDocument:
        return SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / DOCUMENT_FILE
        )

    def test_no_template_is_marked_by_hand(self, sample):
        assert "data-omnia-field" not in json.dumps(sample.note_type["templates"])

    def test_the_preset_hides_each_line_with_its_field(self, sample):
        from omnia.core.language.notes.template_marks import TemplateMarks

        preset = sample.manifest["settings"]["voice_answer"]["cards"]["word2mean"]
        [card] = [t for t in sample.note_type["templates"] if t["name"] == "word2mean"]
        marks = TemplateMarks(card["back"], card["front"])
        hide_with = {s["field"]: s["hide_with"] for s in preset["done_items"]}
        marked = marks.marked(list(hide_with), hide_with)

        for field, sign in (("Synonyms", "≈"), ("Antonyms", "≠")):
            offered = {block.key: block.label for block in marks.blocks(field)}
            [key] = hide_with[field]
            assert offered[key] == sign
            assert f'data-omnia-field="{field}"' in marked
            assert f'data-omnia-field-also="{field}"' in marked

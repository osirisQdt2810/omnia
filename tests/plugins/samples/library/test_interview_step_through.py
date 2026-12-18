"""Interview Speaking 1.13.0: a long answer is asked one part at a time on the Ask front.

The Ask card walks the parts itself, with or without Omnia: → (or N, or Next part ›) reveals the
part on screen, plays its clip, and asks the next; Show all reveals every part. With Omnia the
page is handed each part's form (``window.omniaStep`` and an ``omnia-step`` event), asks it that
way, reports each part (``omnia:step_through:part``) and draws its score; Voice Answer's takes
(``omnia-voice``) answer a part, "next" closing it. Run in node on the shared fake DOM.
"""

from __future__ import annotations

import json

import pytest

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

PARTS = [
    "Without a cache, every read hits the database.",
    "The catch is staleness: a cached price can be old.",
    "That's why, at checkout, we read the price from the database.",
]
FIELDS = {
    "ID": "IV-CACHE-1",
    "Format": "speak",
    "Section": "System design",
    "Prompt": "Why put a cache in front of the catalogue?",
    "Answer": " ".join(PARTS),
    "Parts": " || ".join(PARTS),
    "KeyPhrases": "database || staleness",
    "Parts audio": "".join(
        f'<audio src="p{k}.mp3" preload="none"></audio>' for k in range(3)
    ),
}
#: The page's own helpers in a browser: globals on window; audio that records what played.
_PAGE = """
Object.defineProperty(globalThis, "IV", {get: function () { return window.IV; }});
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return this.textContent; },
  set: function (html) { this.textContent = String(html).replace(/<[^>]*>/g, ""); },
});
var played = [];
Node.prototype.play = function () { played.push(this.getAttribute("src")); return null; };
Node.prototype.pause = function () {};
function parts() {
  return document.querySelectorAll(".ivs-part").map(function (p) {
    return p.className.replace("ivs-part ", "").replace(" is-in", "");
  });
}
function dots() { return document.querySelectorAll(".ivs-dot").map(function (d) { return d.className; }); }
function text(sel) { var n = document.querySelector(sel); return n ? n.textContent : null; }
function sent(op) {
  return calls.filter(function (c) { return c.indexOf('"op":"' + op + '"') >= 0; })
    .map(function (c) { return JSON.parse(c.slice("omnia:".length)).data; });
}
"""


@pytest.fixture(scope="module")
def ask() -> tuple[CardTemplate, CardTemplate]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    (template,) = [t for t in sample.note_type["templates"] if t["name"] == "Ask"]
    return CardTemplate(template["front"]), CardTemplate(template["back"])


def _front(ask, **fields) -> str:
    return PageScript.side(ask[0].render({**FIELDS, **fields}))


def _omnia(forms, voice=False, graded=True, options=None):
    parts = []
    for k, (text, form) in enumerate(zip(PARTS, forms, strict=True)):
        part = {"text": text, "form": form, "words": len(text.split())}
        if form == "choice":
            part["options"] = options or [
                f"Wrong {k} a.",
                text.split(".")[0] + ".",
                "W b.",
                "W c.",
            ]
        if form == "cue":
            part["cue"] = "Cue " + str(k)
        parts.append(part)
    payload = {
        "card_id": 9,
        "side": "question",
        "graded": graded,
        "voice": voice,
        "until": ["next", "done"],
        "parts": parts,
        "labels": {"next": "Phần sau ›", "pick": "Câu nào mở đầu phần {n}?"},
    }
    return f"fire(document.body, 'omnia-step', {{detail: {json.dumps(payload)}}});"


class TestWithoutOmnia:
    def test_the_parts_wait_behind_dots_and_the_first_is_asked(self, run_in_page, ask):
        drawn, marks, counted = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            "out.push(parts()); out.push(dots()); out.push(text('.ivs-count'));",
        )

        assert drawn == ["is-now", "is-todo", "is-todo"]
        assert marks == ["ivs-dot now", "ivs-dot", "ivs-dot"]
        assert counted == "Part 1 of 3"

    def test_arrow_reveals_the_part_plays_its_clip_and_asks_the_next(
        self, run_in_page, ask
    ):
        drawn, shown, clips, sent_any = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            "key('ArrowRight'); out.push(parts());"
            "out.push(document.querySelector('.ivs-part').querySelector('.ivs-text').textContent);"
            "out.push(played); out.push(calls.length);",
        )

        assert drawn == ["is-done", "is-now", "is-todo"]
        assert shown == PARTS[0]
        assert clips == ["p0.mp3"]
        assert sent_any == 0  # nothing to report without Omnia

    def test_n_and_the_button_walk_on_to_the_end(self, run_in_page, ask):
        drawn, final, button = run_in_page(
            PRELUDE,
            _PAGE,
            "pycmd = undefined;",  # AnkiDroid, AnkiMobile: no pycmd at all
            _front(ask),
            "key('n'); document.querySelector('.ivs-next').handlers.click[0]({}); key('N');"
            "out.push(parts()); out.push(text('.ivs-final'));"
            "out.push(document.querySelector('.ivs-next').className);",
        )

        assert drawn == ["is-done"] * 3
        assert final.startswith("Every part is revealed")
        assert "hidden" in button  # no pycmd: the learner flips the card themself

    def test_show_all_reveals_every_part(self, run_in_page, ask):
        (drawn,) = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            "document.querySelector('.ivs-all').handlers.click[0]({}); out.push(parts());",
        )

        assert drawn == ["is-done"] * 3

    def test_a_short_answer_is_asked_whole(self, run_in_page, ask):
        (box,) = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask, Parts="", Answer="I want to own a product end to end."),
            "out.push(document.getElementById('iv-step').className);",
        )

        assert "hidden" in box

    def test_a_gap_card_is_never_stepped(self, run_in_page, ask):
        (box,) = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask, Format="cloze"),
            "out.push(document.getElementById('iv-step').className);",
        )

        assert "hidden" in box

    def test_a_long_answer_without_parts_waits_for_omnias_parts(self, run_in_page, ask):
        # The front never holds the Answer (nothing to give away): Omnia cuts it into groups
        # of sentences and hands the parts over; without Omnia it is asked whole.
        answer = " ".join(PARTS * 3)
        before, after = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask, Parts="", Answer=answer),
            "out.push(document.getElementById('iv-step').className);"
            + _omnia(["say", "say", "say"])
            + "out.push(parts());",
        )

        assert "hidden" in before
        assert after == ["is-now", "is-todo", "is-todo"]


class TestWithOmnia:
    def test_a_choice_per_part_reports_the_pick_and_draws_its_score(
        self, run_in_page, ask
    ):
        script = (
            _omnia(["choice", "choice", "choice"])
            + "out.push(document.querySelectorAll('.ivs-opt').length);"
            + "out.push(text('.ivs-next'));"
            + "ankiPycmd = function (msg, cb) { calls.push(msg); if (cb) cb({ok: true, "
            + "part: {k: 0, score: 1, percent: '100%', mark: 'ok', symbol: '✓'}, line: '① 100%', finished: false}); };"
            + "document.querySelectorAll('.ivs-opt')[1].handlers.click[0]({});"
            + "out.push(sent('part')); out.push(text('.ivs-mark')); out.push(text('.ivs-score'));"
        )
        count, label, reports, mark, score = run_in_page(
            PRELUDE, _PAGE, _front(ask), script
        )

        assert count == 4 and label == "Phần sau ›"
        assert reports == [{"kind": "choice", "option": 1, "card_id": 9, "k": 0}]
        assert (mark, score) == ("✓", "100%")

    def test_a_typed_part_is_reported_on_enter_once(self, run_in_page, ask):
        script = (
            _omnia(["type", "type", "type"])
            + "var box = document.querySelector('.ivs-input'); box.value = 'reads hit the db';"
            + "box.handlers.input[0]({});"
            + "window.ivStep.enter(); window.ivStep.enter();"
            + "out.push(sent('part')); out.push(parts());"
        )
        reports, drawn = run_in_page(PRELUDE, _PAGE, _front(ask), script)

        assert reports == [
            {"kind": "typed", "text": "reads hit the db", "card_id": 9, "k": 0}
        ]
        assert drawn == [
            "is-done",
            "is-now",
            "is-todo",
        ]  # the second Enter came too soon

    def test_a_cue_shows_its_hint_and_a_box(self, run_in_page, ask):
        cue, boxes = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            _omnia(["cue", "cue", "cue"])
            + "out.push(text('.ivs-cue-text')); out.push(document.querySelectorAll('.ivs-input').length);",
        )

        assert (cue, boxes) == ("Cue 0", 1)

    def test_voice_takes_build_the_part_until_next_closes_it(self, run_in_page, ask):
        script = (
            _omnia(["say", "say", "say"], voice=True)
            + "say({card_id: 9, kind: 'text', understood: false, partial: true, answer: 'without a cache', latency_s: 1.2});"
            + "out.push(parts()); out.push(text('.ivs-heard'));"
            + "say({card_id: 9, kind: 'text', understood: true, answer: 'reads hit the database'});"
            + "out.push(sent('part')); out.push(parts()); out.push(declared.map(function (d) { return d.kind; }));"
        )
        before, heard, reports, after, kinds = run_in_page(
            PRELUDE, _PAGE, _front(ask), script
        )

        assert before == ["is-now", "is-todo", "is-todo"]
        assert heard == "“without a cache”"
        assert reports == [
            {
                "kind": "said",
                "text": "without a cache reads hit the database",
                "latency_s": 1.2,
                "card_id": 9,
                "k": 0,
            }
        ]
        assert after == ["is-done", "is-now", "is-todo"]
        assert kinds == ["text", "text"]  # each part declares what answers it

    def test_said_without_the_microphone_is_not_scored(self, run_in_page, ask):
        (reports,) = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            _omnia(["say", "say", "say"], voice=True)
            + "key('ArrowRight'); out.push(sent('part'));",
        )

        assert reports == [{"kind": "self", "card_id": 9, "k": 0}]

    def test_the_final_score_shows_after_the_last_part(self, run_in_page, ask):
        script = (
            _omnia(["say", "say", "say"])
            + "ankiPycmd = function (msg, cb) { calls.push(msg); var d = JSON.parse(msg.slice(6)).data;"
            + " if (cb) cb({ok: true, part: {k: d.k, score: null, percent: '–', mark: '', symbol: ''},"
            + " finished: d.k === 2, final: d.k === 2 ? {words: '① 100% · ② 0% · ③ 90% → 64% · Hard'} : null}); };"
            + "key('n'); key('n'); key('n');"
            + "out.push(text('.ivs-final')); out.push(text('.ivs-next'));"
        )
        final, button = run_in_page(PRELUDE, _PAGE, _front(ask), script)

        assert final == "① 100% · ② 0% · ③ 90% → 64% · Hard"
        assert button == "Show the whole answer"

    def test_show_all_tells_omnia_to_close_the_walk(self, run_in_page, ask):
        (closed,) = run_in_page(
            PRELUDE,
            _PAGE,
            _front(ask),
            _omnia(["say", "say", "say"])
            + "document.querySelector('.ivs-all').handlers.click[0]({});"
            "out.push(sent('finish'));",
        )

        assert closed == [{}]


def _back(ask, **fields) -> str:
    rendered = ask[1].render(
        {
            **FIELDS,
            "FollowUps": "Why five minutes? || What if the db is down?",
            "Source": "Talk notes",
            **fields,
        }
    )
    return PageScript.side(rendered)


_ANSWER = {
    "card_id": 9,
    "side": "answer",
    "graded": True,
    "parts": [
        {
            "text": PARTS[0],
            "k": 0,
            "kind": "said",
            "score": 1.0,
            "percent": "100%",
            "mark": "ok",
            "symbol": "✓",
            "heard": "reads hit the database",
            "phrases": [{"phrase": "database", "said": True}],
        },
        {
            "text": PARTS[1],
            "k": 1,
            "kind": "skipped",
            "score": 0.0,
            "percent": "0%",
            "mark": "miss",
            "symbol": "✗",
            "heard": "",
            "phrases": [{"phrase": "staleness", "said": False}],
        },
        {
            "text": PARTS[2],
            "k": 2,
            "kind": "self",
            "score": None,
            "percent": "–",
            "mark": "",
            "symbol": "",
            "heard": "",
            "phrases": [],
        },
    ],
    "final": {"words": "① 100% · ② 0% → 50% · Hard"},
    "labels": {},
}


class TestTheBack:
    def test_without_omnia_one_flowing_answer_part_by_part(self, run_in_page, ask):
        answer, segments, keys, said, source, follow = run_in_page(
            PRELUDE,
            _PAGE,
            _back(ask),
            "out.push(document.getElementById('iv-answer').className);"
            "out.push(document.querySelectorAll('.ivs-seg').map(function (s) { return s.querySelector('.ivs-num').textContent + s.querySelector('.ivs-seg-text').textContent; }));"
            "out.push(document.querySelectorAll('.ivs-key').map(function (k) { return k.textContent; }));"
            "out.push(document.getElementById('ivs-said').className);"
            "out.push(document.getElementById('ivs-source').className);"
            "out.push([document.getElementById('iv-fu-btn').getAttribute('data-count'), document.querySelectorAll('.ivs-fu').length]);",
        )

        assert "hidden" in answer
        assert segments == [f"{b}{t}" for b, t in zip("①②③", PARTS, strict=True)]
        assert keys == ["database", "staleness", "database"]
        assert "hidden" in said and "hidden" not in source
        assert follow == ["2", 2]

    def test_with_omnia_each_part_its_mark_its_phrases_and_what_was_said(
        self, run_in_page, ask
    ):
        script = (
            f"fire(document.body, 'omnia-step', {{detail: {json.dumps(_ANSWER)}}});"
            "out.push(document.getElementById('ivs-label').textContent);"
            "out.push(document.getElementById('ivs-flow').querySelectorAll('.ivs-mark').map(function (m) { return m.textContent; }));"
            "out.push(document.querySelectorAll('.ivs-key').map(function (k) { return k.className; }));"
            "out.push(document.querySelectorAll('.ivs-said-item').map(function (i) { return i.textContent; }));"
        )
        label, marks, keys, said = run_in_page(PRELUDE, _PAGE, _back(ask), script)

        assert label == "① 100% · ② 0% → 50% · Hard"
        assert marks == ["✓", "✗"]
        assert keys == ["ivs-key said", "ivs-key missed"]
        assert said == [
            "①“reads hit the database”100%",
            "②(skipped)0%",
            "③(not scored)",
        ]

    def test_a_short_answers_back_is_as_before(self, run_in_page, ask):
        answer, step = run_in_page(
            PRELUDE,
            _PAGE,
            _back(ask, Parts="", Answer="I want to own a product end to end."),
            "out.push(document.getElementById('iv-answer').className);"
            "out.push(document.getElementById('iv-step-back').className);",
        )

        assert "hidden" not in answer and "hidden" in step


class TestShadowPartByPart:
    @pytest.fixture(scope="class")
    def shadow(self) -> CardTemplate:
        sample = SampleDocument.read(
            REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
        )
        (template,) = [
            t for t in sample.note_type["templates"] if t["name"] == "Shadow"
        ]
        return CardTemplate(template["front"])

    def test_a_play_button_per_part_and_n_plays_the_next(self, run_in_page, shadow):
        fields = {**FIELDS, "Answer audio": "[sound:whole.mp3]"}
        chips, clips = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(shadow.render(fields)),
            "document.querySelectorAll('.ivs-chip')[1].handlers.click[0]({}); key('n');"
            "out.push(document.querySelectorAll('.ivs-chip').map(function (c) { return c.textContent; }));"
            "out.push(played);",
        )

        assert chips == ["① ▶", "② ▶", "③ ▶"]
        assert clips == ["p1.mp3", "p2.mp3"]

    def test_without_parts_audio_nothing_more(self, run_in_page, shadow):
        fields = {**FIELDS, "Answer audio": "[sound:whole.mp3]", "Parts audio": ""}
        (row,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(shadow.render(fields)),
            "out.push(document.getElementById('iv-shadow-parts').className);",
        )

        assert "hidden" in row

"""The IELTS Speaking templates' own scripts, run in node on the shared fake page, and its setup.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: listening, keys, taps, Omnia's Step-through payloads
(``omnia-step``) and Voice Answer's takes (``omnia-voice``), a flip (the back rendered into the
same page, which keeps what the front left on ``window``). ``played`` records what the shared
player was asked to play; ``calls`` every ``pycmd`` but Voice Answer's declarations
(``declared``); the timers run only when a test runs them, and ``clock`` is the page's time.
The engine is Interview Speaking's, reused by declaration: Step-through and Conversation View
read the fields the manifest names, and the walk keeps Step-through's page contract. Skips
without node.
"""

from __future__ import annotations

import json
import logging
import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page

_SAMPLE = IeltsSample("ielts-speaking")
_CARD = 4545


def _clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


#: A Part 1 question: an answer short enough to be asked whole. Demo text, never shipped.
_P1 = {
    "ID": "S1-901",
    "Kind": "question",
    "Part": "1",
    "Topic": "weekend-plans",
    "Prompt": "Do you usually plan your weekends?",
    "Idea": "Loosely: one fixed thing, the rest open",
    "KeyPhrases": "I tend to || leave the rest open || that way",
    "Answer": "Not in detail. I tend to fix one thing, like a swim on Saturday morning, and "
    "leave the rest open. That way the weekend still feels like a break.",
    "FollowUps": "What did you do last weekend?",
    "Prompt audio": _clips("ielts-q1q1q1q1q1q1.mp3"),
    "Answer audio": _clips("ielts-m1m1m1m1m1m1.mp3"),
    "VI": "Gloss",
    "Source": "original",
    "Tags": "topic::speaking::p1::weekend-plans band::7.5",
}
_PARTS = [
    "The place I'd like to describe is a small reading room at the top of our library.",
    "I go there most Sunday afternoons, usually for two or three hours.",
    "Mostly I read, but sometimes I just sit by the window and plan the week.",
    "It relaxes me because nobody expects anything from me there.",
    "So it's a modest place, but it gives me back a lot of energy.",
]
_PART_CLIPS = [f"ielts-p{k}p{k}p{k}p{k}p{k}p{k}.mp3" for k in range(5)]
#: A Part 2 card: its Ask, Shadow and Talk cards; its parts each have a clip.
_P2 = {
    "ID": "S2-place-91",
    "Kind": "question",
    "Part": "2",
    "Topic": "place",
    "Prompt": "Describe a place where you like to relax",
    "Bullets": "where it is || how often you go there || what you do there || and explain "
    "why it relaxes you",
    "Idea": "A quiet reading room at the library",
    "KeyPhrases": "the place I'd like to describe || nobody expects anything from me || "
    "gives me back",
    "Answer": " ".join(_PARTS),
    "Parts": " || ".join(_PARTS),
    "RunCues": "reading room || Sundays || read, plan || nobody expects || energy",
    "FollowUps": "Do many people go there? || Would you take a friend there?",
    "Prompt audio": _clips("ielts-q2q2q2q2q2q2.mp3"),
    "Answer audio": _clips("ielts-m2m2m2m2m2m2.mp3"),
    "Parts audio": _clips(*_PART_CLIPS),
    "VI": "Gloss",
    "Source": "original",
    "Tags": "topic::speaking::p2::place thread::quiet-places thread-step::01 band::7.5",
}
#: A Part 3 question of the same thread.
_P3 = {
    "ID": "S3-place-91-1",
    "Kind": "question",
    "Part": "3",
    "Topic": "quiet-places",
    "Prompt": "Why do some people find it hard to relax?",
    "Idea": "Phones keep work close",
    "KeyPhrases": "the main reason is || to some extent || switch off",
    "Answer": "The main reason is that work follows us home. To some extent it's habit. "
    "Few people really switch off.",
    "Parts": "The main reason is that work follows us home. || To some extent it's habit. "
    "|| Few people really switch off.",
    "FollowUps": "Do cities make it harder to relax?",
    "Source": "original",
    "Tags": "topic::speaking::p3::quiet-places thread::quiet-places thread-step::02",
}
_QUESTIONS = [
    "P1: Where do you live at the moment?",
    "P1: Do you like cooking?",
    "P2: Describe a park you enjoy visiting · where it is · how often you go · and "
    "explain why you enjoy it",
    "P3: Should cities have more parks?",
    "P3: Who should pay for public gardens?",
]
_RUBRIC = (
    "Fluency and coherence :: speaks at length, some hesitation :: speaks at length with "
    "ease :: fluent, rare repetition || Lexical resource :: enough words :: some less common "
    "words :: a wide, precise range || Grammatical range and accuracy :: simple and complex "
    "forms :: many error-free sentences :: most sentences error-free || Pronunciation :: "
    "understood with some effort :: easy to understand :: easy to follow throughout"
)
_EXAM_CLIPS = [f"ielts-x{k}x{k}x{k}x{k}x{k}x{k}.mp3" for k in range(5)]
#: An exam note: one whole test, the examiner's clip for each question.
_EXAM = {
    "ID": "SX-91",
    "Kind": "exam",
    "FollowUps": " || ".join(_QUESTIONS),
    "Prompt audio": _clips(*_EXAM_CLIPS),
    "ExamCard": "14",
    "Test": "SX-91",
    "Rubric": _RUBRIC,
    "Source": "original",
    "Tags": "topic::speaking",
}
#: A whole test of twelve questions, as an exam note carries them: five Part 1, the Part 2
#: card, six Part 3. Demo text, never shipped.
_TEST_QUESTIONS = [
    *(
        f"P1: {q}"
        for q in (
            "Where do you live at the moment?",
            "Do you like cooking?",
            "How often do you cook?",
            "Did you cook as a child?",
            "Would you like to learn to cook better?",
        )
    ),
    "P2: Describe a meal you enjoyed · where you had it · who you were with · "
    "and explain why you enjoyed it",
    *(
        f"P3: {q}"
        for q in (
            "Why do people eat out more today?",
            "Is fast food a problem?",
            "Should schools teach cooking?",
            "How have family meals changed?",
            "Will people cook less in future?",
            "Who should decide what children eat?",
        )
    ),
]
#: Its band-8 model, one part per question, in the same order.
_MODELS = [f"Model {k}: I'd say it depends, to be honest." for k in range(12)]
_MODELS[0] = "I live in a small flat on the edge of town, which suits me."
_MODELS[5] = "The meal I'd like to describe was a picnic by a lake last summer."
_MODELS[11] = "On balance, I'd argue that parents should have the final say."
_MODEL_CLIPS = [f"ielts-a{k:02d}a{k:02d}a{k:02d}.mp3" for k in range(12)]
_MODEL_PHRASES = ["on the edge of", "The meal I'd like to describe", "On balance"]
#: An exam note with its model answers.
_EXAM_MODELS = {
    **_EXAM,
    "ID": "SX-92",
    "Test": "SX-92",
    "FollowUps": " || ".join(_TEST_QUESTIONS),
    "Prompt audio": "",
    "Parts": " || ".join(_MODELS),
    "Parts audio": _clips(*_MODEL_CLIPS),
    "KeyPhrases": " || ".join(_MODEL_PHRASES),
}

#: The shared player's media element, made to record what it is asked to play.
_PLAYER = f"var CARD = {_CARD};" + """
var played = [], playing = null;
Node.prototype.play = function () { played.push(this.src); return playing; };
Node.prototype.pause = function () {};
Node.prototype.load = function () {};
function player() { return document.getElementById("dynPlayer"); }
function clipsPlayed() {
  return played.filter(function (src) { return src.indexOf("data:") !== 0; });
}
function hidden(id) { return document.getElementById(id).classList.contains("ie-hide"); }
function steps() {
  return document.querySelectorAll(".ie-step").map(function (s) {
    return s.className.replace("ie-step ", "");
  });
}
function sent(op) {
  return calls.filter(function (c) { return c.indexOf('"op":"' + op + '"') >= 0; })
    .map(function (c) { return JSON.parse(c.slice("omnia:".length)).data; });
}
function step(payload) { fire(document.body, "omnia-step", {detail: payload}); }
"""
_NO_OMNIA = "pycmd = undefined;"


def _card(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD}, reps: {reps}}};"


def _replying(reply: dict) -> str:
    """A pycmd that records the call and answers every message with ``reply``."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); "
        f"if (cb) {{ cb({json.dumps(reply)}); }} }};"
    )


def _note(fields: dict[str, str]) -> dict[str, str]:
    """``fields`` as a whole note of the note type (every other field empty)."""
    return {name: fields.get(name, "") for name in _SAMPLE.note_type["fields"]}


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, True, fields)


def _asked(forms: list[str], voice: bool = False) -> dict:
    """Step-through's question payload for the Part 2 card, each part in its form."""
    from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.page import (
        StepPage,
    )

    parts = []
    for k, (text, form) in enumerate(zip(_PARTS, forms, strict=True)):
        part = {"text": text, "form": form, "words": len(text.split())}
        if form == "choice":
            part["options"] = ["Another part.", text, "A third part.", "A fourth part."]
        if form == "cue":
            part["cue"] = f"cue {k}"
        parts.append(part)
    return {
        "card_id": _CARD,
        "side": "question",
        "graded": True,
        "voice": voice,
        "until": ["next", "done"],
        "parts": parts,
        "labels": StepPage.labels(word="next"),
    }


def _scored(marks: list[str]) -> dict:
    """Step-through's answer payload for the Part 2 card: each part's mark, as it scored."""
    symbols = {"ok": "✓", "half": "◐", "miss": "✗"}
    return {
        "card_id": _CARD,
        "side": "answer",
        "graded": True,
        "parts": [
            {
                "text": text,
                "k": k,
                "kind": "said",
                "score": 1.0 if mark == "ok" else 0.5 if mark == "half" else 0.0,
                "percent": (
                    "100%" if mark == "ok" else "50%" if mark == "half" else "0%"
                ),
                "mark": mark,
                "symbol": symbols[mark],
                "heard": f"heard {k}" if mark != "miss" else "",
                "phrases": (
                    [{"phrase": "the place I'd like to describe", "said": True}]
                    if k == 0
                    else (
                        [{"phrase": "nobody expects anything from me", "said": False}]
                        if k == 3
                        else []
                    )
                ),
            }
            for k, (text, mark) in enumerate(zip(_PARTS, marks, strict=True))
        ],
        "final": {"words": "① 100% · ② 50% → 64% · Hard"},
        "labels": {"you_said": "What you said"},
    }


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


def _sample():
    from omnia.plugins.samples.library.catalog import SampleCatalog

    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-speaking")


class TestAskFront:
    def test_the_examiner_asks_and_the_answer_stays_hidden(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P1),
            """
            var card = document.getElementById("ie-card");
            var timers = runTimers();
            player().onended();
            out.push({question: text("#ie-question"), topic: text("#ie-topic"),
                      timers: timers, clips: clipsPlayed(), band: text("#ie-band"),
                      ai: !hidden("ie-ai"), steps: hidden("ie-step"),
                      slot: !!document.querySelector(".ie-top .omnia-slot"),
                      card: card.textContent});
            """,
        )

        assert state["question"] == _P1["Prompt"]
        assert state["topic"] == "weekend plans"
        assert state["timers"] == [300]
        assert state["clips"] == ["ielts-q1q1q1q1q1q1.mp3"]
        assert state["band"] == "band 7.5" and state["ai"]
        assert state["steps"] and state["slot"]
        # Neither the model nor its key phrases are on the front.
        assert "tend to" not in state["card"] and "Saturday" not in state["card"]

    def test_a_part_2_card_lists_what_you_should_say(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            'out.push(all("#ie-bullets li"));',
        )

        assert state == [
            "where it is",
            "how often you go there",
            "what you do there",
            "and explain why it relaxes you",
        ]

    def test_r_and_play_ask_it_again(self):
        (state,) = run_page(
            _PLAYER,
            _front("Ask", _P1),
            """
            key("r");
            player().onended();
            var first = clipsPlayed();
            played = [];
            clock += 1000;
            fire(document.getElementById("ie-play"), "click");
            out.push({first: first, again: played});
            """,
        )

        assert state == {
            "first": ["ielts-q1q1q1q1q1q1.mp3"],
            "again": ["ielts-q1q1q1q1q1q1.mp3"],
        }

    def test_a_question_with_no_examiner_audio_has_no_play_button(self):
        (state,) = run_page(
            _PLAYER,
            _front("Ask", {**_P1, "Prompt audio": ""}),
            'runTimers(); out.push({play: hidden("ie-play"), played: played});',
        )

        assert state == {"play": True, "played": []}

    def test_memory_stages_asks_it_so_the_template_reports_no_quiz(self):
        front, back = _SAMPLE.templates["Ask"]

        assert not reports_quiz(front + back)
        assert "{{KeyPhrases}}" not in front and "{{Answer}}" not in front
        assert 'data-omnia-step="1"' in front


class TestAskWithoutOmnia:
    def test_an_answer_with_parts_is_asked_one_part_at_a_time(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Ask", _P2),
            """
            var before = {steps: steps(), count: text(".ie-step-count"),
                          hint: text(".ie-step.ie-now .ie-step-hint"), how: text("#ie-how"),
                          shown: !hidden("ie-step")};
            key("ArrowRight");
            player().onended();
            out.push({before: before, after: steps(), clips: clipsPlayed(),
                      revealed: text(".ie-step.ie-did .ie-step-said-model"),
                      next: text(".ie-step.ie-now .ie-step-hint"), calls: calls.length});
            """,
        )

        assert state["before"] == {
            "steps": ["ie-now", "ie-todo", "ie-todo", "ie-todo", "ie-todo"],
            "count": "Part 1 of 5",
            "hint": "Say part 1 aloud, then press → or N.",
            "how": "Answer each part, then press → or N for the next.",
            "shown": True,
        }
        assert state["after"] == ["ie-did", "ie-now", "ie-todo", "ie-todo", "ie-todo"]
        # The part revealed plays its clip; nothing is reported without Omnia.
        assert state["clips"] == [_PART_CLIPS[0]]
        assert state["revealed"] == _PARTS[0]
        assert state["next"] == "Say part 2 aloud, then press → or N."
        assert state["calls"] == 0

    def test_show_all_reveals_the_rest_and_says_to_flip(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Ask", _P2),
            """
            fire(document.querySelector(".ie-step-all"), "click");
            out.push({steps: steps(), final: text(".ie-step-final"),
                      next: hidden("ie-step") ? null :
                        document.querySelector(".ie-step-next").className});
            """,
        )

        assert state["steps"] == ["ie-did"] * 5
        assert state["final"] == (
            "Every part is revealed. Flip the card to see the whole answer."
        )
        assert "ie-hide" in state["next"]

    def test_a_short_answer_with_no_parts_is_asked_whole(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Ask", _P1),
            'out.push({steps: hidden("ie-step"), how: text("#ie-how")});',
        )

        assert state == {
            "steps": True,
            "how": "Answer aloud in your own words, then flip.",
        }


class TestAskWithStepThrough:
    def test_with_omnia_it_waits_for_step_through_to_hand_it_the_parts(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            'out.push(hidden("ie-step"));',
        )

        assert state is True

    def test_each_part_is_asked_in_its_form_and_reported(self):
        payload = _asked(["choice", "cue", "type", "say", "say"])
        reply = {
            "ok": True,
            "part": {"k": 0, "symbol": "✓", "mark": "ok", "percent": "100%"},
        }
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            _replying(reply),
            f"step({json.dumps(payload)});",
            """
            var options = all(".ie-step.ie-now .ie-choice");
            fire(document.querySelectorAll(".ie-step.ie-now .ie-choice")[1], "click");
            var first = {mark: text(".ie-step.ie-did .ie-mark"),
                         score: text(".ie-step.ie-did .ie-score"),
                         cue: text(".ie-step.ie-now .ie-step-cue")};
            var box = document.querySelector(".ie-step.ie-now .ie-step-input");
            box.value = "I go most Sundays";
            fire(box, "input");
            window.ivStep.enter();
            out.push({options: options, first: first, reports: sent("part"),
                      typing: !!document.querySelector(".ie-step.ie-now .ie-step-input"),
                      declared: declared});
            """,
        )

        assert state["options"] == [
            "AAnother part.",
            "B" + _PARTS[0],
            "CA third part.",
            "DA fourth part.",
        ]
        assert state["first"] == {"mark": "✓", "score": "100%", "cue": "Cuecue 1"}
        assert state["reports"] == [
            {"kind": "choice", "option": 1, "card_id": _CARD, "k": 0},
            {"kind": "typed", "text": "I go most Sundays", "card_id": _CARD, "k": 1},
        ]
        assert state["typing"]
        # Voice Answer is off in this payload: nothing is declared to it.
        assert state["declared"] == []

    def test_a_spoken_part_is_kept_until_next_closes_it(self):
        payload = _asked(["say"] * 5, voice=True)
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            f"step({json.dumps(payload)});",
            """
            say({card_id: CARD, understood: false, partial: true, answer: "a reading room",
                 latency_s: 1.5});
            var heard = text(".ie-step.ie-now .ie-step-heard");
            say({card_id: CARD, understood: true, answer: "at the library"});
            out.push({heard: heard, reports: sent("part"), steps: steps(),
                      declared: declared.map(function (d) { return d.until; })});
            """,
        )

        assert state["heard"] == "Heard so far: “a reading room”"
        assert state["reports"] == [
            {
                "kind": "said",
                "text": "a reading room at the library",
                "latency_s": 1.5,
                "card_id": _CARD,
                "k": 0,
            }
        ]
        assert state["steps"][:2] == ["ie-did", "ie-now"]
        assert state["declared"][:2] == [["next", "done"], ["next", "done"]]

    def test_step_throughs_enter_hook_asks_the_next_part(self):
        from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.page import (
            ENTER_JS,
        )

        payload = _asked(["say"] * 5)
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            f"step({json.dumps(payload)});",
            ENTER_JS,
            "out.push(steps());",
        )

        assert state == ["ie-did", "ie-now", "ie-todo", "ie-todo", "ie-todo"]

    def test_after_the_last_part_next_turns_the_card_over(self):
        payload = _asked(["say"] * 5)
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            f"step({json.dumps(payload)});",
            """
            for (var i = 0; i < 5; i++) { clock += 1000; window.ivStep.enter(); }
            var finished = text(".ie-step-next");
            clock += 1000;
            window.ivStep.enter();
            runTimers();
            out.push({finished: finished, flipped: calls.indexOf("ans") >= 0});
            """,
        )

        assert state == {"finished": "Show the whole answer", "flipped": True}

    def test_a_payload_for_another_card_is_ignored(self):
        payload = {**_asked(["say"] * 5), "card_id": _CARD + 1}
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Ask", _P2),
            f"step({json.dumps(payload)});",
            'out.push(hidden("ie-step"));',
        )

        assert state is True


class TestAskBack:
    def test_a_part_2_model_is_drawn_part_by_part_with_its_phrases(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Ask", _P2),
            """
            var buttons = document.querySelectorAll("#ie-model .ie-play-part");
            fire(buttons[2], "click");
            player().onended();
            out.push({nums: all("#ie-model .ie-num"), marked: all("mark.ie-keyphrase"),
                      chips: all("#ie-phrases .ie-phrase"), clips: clipsPlayed(),
                      idea: text(".ie-idea"), next: all("#ie-followups li"),
                      verdict: hidden("ie-verdict")});
            """,
        )

        assert state["nums"] == ["①", "②", "③", "④", "⑤"]
        assert state["marked"] == [
            "The place I'd like to describe",
            "nobody expects anything from me",
            "gives me back",
        ]
        assert state["chips"] == [
            "the place I'd like to describe",
            "nobody expects anything from me",
            "gives me back",
        ]
        # Its parts played on the front: the back plays one only when asked.
        assert state["clips"] == [_PART_CLIPS[2]]
        assert state["idea"] == _P2["Idea"]
        assert state["next"] == [
            "Do many people go there?",
            "Would you take a friend there?",
        ]
        assert state["verdict"]

    def test_a_part_1_model_plays_once_by_itself(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Ask", _P1),
            """
            player().onended();
            out.push({clips: clipsPlayed(), nums: all("#ie-model .ie-num"),
                      model: text("#ie-model")});
            """,
        )

        assert state["clips"] == ["ielts-m1m1m1m1m1m1.mp3"]
        assert state["nums"] == []
        assert state["model"] == _P1["Answer"]

    def test_step_throughs_scores_mark_each_part_and_what_was_said(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Ask", _P2),
            f"step({json.dumps(_scored(['ok', 'half', 'ok', 'miss', 'ok']))});",
            """
            out.push({marks: all("#ie-model .ie-mark"), said: all("mark.ie-said"),
                      missed: all("mark.ie-missed"), verdict: text("#ie-verdict"),
                      shown: !hidden("ie-verdict"), list: all(".ie-said-item"),
                      open: !hidden("ie-said"), kept: all("mark.ie-keyphrase")});
            """,
        )

        assert state["marks"] == ["✓", "◐", "✓", "✗", "✓"]
        assert state["said"] == ["The place I'd like to describe"]
        assert state["missed"] == ["nobody expects anything from me"]
        # A part without phrases in the payload keeps its marks as drawn.
        assert state["kept"] == ["gives me back"]
        assert state["verdict"] == "① 100% · ② 50% → 64% · Hard" and state["shown"]
        assert state["list"][0] == "①“heard 0”100%"
        assert state["list"][3] == "④(skipped)0%"
        assert state["open"]


class TestShadow:
    def test_a_part_1_answer_plays_whole_with_its_text_blurred(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Shadow", _P1),
            """
            var blurred = document.getElementById("ie-text").classList.contains("ie-blur");
            var timers = runTimers();
            player().onended();
            fire(document.getElementById("ie-show"), "click");
            out.push({blurred: blurred, timers: timers, clips: clipsPlayed(),
                      after: document.getElementById("ie-text").classList.contains("ie-blur"),
                      steps: hidden("ie-step")});
            """,
        )

        assert state["blurred"] and not state["after"]
        assert state["timers"] == [300]
        assert state["clips"] == ["ielts-m1m1m1m1m1m1.mp3"]
        assert state["steps"]

    def test_without_omnia_a_part_2_answer_is_shadowed_part_by_part(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Shadow", _P2),
            """
            runTimers();
            player().onended();
            var first = {clips: clipsPlayed(), steps: steps(),
                         blurred: document.querySelector(".ie-step.ie-now .ie-step-text")
                           .classList.contains("ie-blur"),
                         hint: text(".ie-step.ie-now .ie-step-hint"), whole: hidden("ie-text"),
                         how: text("#ie-how")};
            key("n");
            out.push({first: first, clips: clipsPlayed(), steps: steps(),
                      revealed: text(".ie-step.ie-did .ie-step-said-model")});
            """,
        )

        # Each part plays first; you say it after it; N reveals it and plays the next.
        assert state["first"] == {
            "clips": [_PART_CLIPS[0]],
            "steps": ["ie-now", "ie-todo", "ie-todo", "ie-todo", "ie-todo"],
            "blurred": True,
            "hint": "Say part 1 after it, then press → or N.",
            "whole": True,
            "how": "Say each part after its clip, then press → or N for the next.",
        }
        assert state["clips"] == [_PART_CLIPS[0], _PART_CLIPS[1]]
        assert state["steps"][:2] == ["ie-did", "ie-now"]
        assert state["revealed"] == _PARTS[0]

    def test_with_step_through_each_part_is_said_after_its_clip_and_reported(self):
        payload = _asked(["say"] * 5, voice=True)
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Shadow", _P2),
            f"step({json.dumps(payload)});",
            """
            player().onended();
            var first = clipsPlayed();
            say({card_id: CARD, understood: true, answer: "a small reading room"});
            out.push({first: first, clips: clipsPlayed(), reports: sent("part"),
                      declared: declared.map(function (d) { return d.kind; })});
            runTimers();
            out.push(Object.assign(out.pop(), {whole: clipsPlayed().length}));
            """,
        )

        assert state["first"] == [_PART_CLIPS[0]]
        assert state["clips"] == [_PART_CLIPS[0], _PART_CLIPS[1]]
        assert state["reports"] == [
            {"kind": "said", "text": "a small reading room", "card_id": _CARD, "k": 0}
        ]
        assert state["declared"][:2] == ["text", "text"]
        # The walk owns the card: the whole model does not start after it.
        assert state["whole"] == 2

    def test_the_back_shows_the_model_with_its_marks(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Shadow", _P2),
            f"step({json.dumps(_scored(['ok', 'ok', 'half', 'ok', 'ok']))});",
            """
            fire(document.getElementById("ie-play"), "click");
            player().onended();
            out.push({marks: all("#ie-model .ie-mark"), clips: clipsPlayed(),
                      verdict: text("#ie-verdict")});
            """,
        )

        assert state["marks"] == ["✓", "✓", "◐", "✓", "✓"]
        assert state["clips"] == ["ielts-m2m2m2m2m2m2.mp3"]
        assert state["verdict"] == "① 100% · ② 50% → 64% · Hard"

    def test_voice_answer_and_step_through_grade_it_so_it_reports_no_quiz(self):
        front, back = _SAMPLE.templates["Shadow"]

        assert not reports_quiz(front + back)
        assert 'data-omnia-step="1"' in front


class TestTalkFront:
    def test_a_minute_to_prepare_then_two_minutes_to_talk(self):
        (state,) = run_page(
            _card(reps=5),
            _PLAYER,
            _front("Talk", _P2),
            """
            var before = {clock: text("#ie-clock"), phase: text("#ie-phase"),
                          bullets: all("#ie-bullets li").length,
                          cues: !!document.getElementById("ie-cues-fold").open};
            clock += 20000;
            fire(document.getElementById("ie-go"), "click");
            out.push({before: before, clock: text("#ie-clock"), phase: text("#ie-phase"),
                      go: hidden("ie-go"), status: text("#ie-status"),
                      bar: document.getElementById("ie-fill").className,
                      kept: window.__ieLast.talk});
            """,
        )

        assert state["before"] == {
            "clock": "Prepare 1:00",
            "phase": "Prepare",
            "bullets": 4,
            "cues": False,
        }
        assert state["clock"] == "Talk 2:00"
        assert state["phase"] == "Talk" and state["go"]
        assert state["status"] == (
            "Record it with Voice Answer's 🎤; press it again when you stop"
        )
        assert state["bar"] == "ie-fill ie-keep"
        # The talk's start is kept for the back, which says how long you talked.
        assert state["kept"] == 120000

    def test_the_bar_is_amber_until_ninety_seconds_and_green_from_105(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Talk", _P2),
            """
            fire(document.getElementById("ie-go"), "click");
            var bar = document.getElementById("ie-fill"), seen = [];
            [30, 95, 110].forEach(function (s) {
              clock = 100000 + s * 1000;
              runTimers();
              seen.push([bar.className, bar.style.width]);
            });
            out.push(seen);
            """,
        )

        assert state == [
            ["ie-fill ie-keep", "25.0%"],
            ["ie-fill", "79.2%"],
            ["ie-fill ie-enough", "91.7%"],
        ]

    def test_the_minute_ends_by_itself_and_enter_ends_it_early(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Talk", _P2),
            """
            clock += 61000;
            for (var i = 0; i < 3; i++) { runTimers(); }
            var byItself = text("#ie-phase");
            out.push(byItself);
            """,
            _front("Talk", _P2),
            """
            var used = key("Enter");
            out.push({first: out.pop(), enter: used, phase: text("#ie-phase")});
            """,
        )

        assert state == {"first": "Talk", "enter": True, "phase": "Talk"}

    def test_the_run_cues_open_on_the_first_reviews(self):
        early, later, none = run_page(
            _card(reps=1),
            _PLAYER,
            _front("Talk", _P2),
            """
            out.push({open: document.getElementById("ie-cues-fold").open,
                      cues: all("#ie-cues li")});
            """,
            _card(reps=3),
            _front("Talk", _P2),
            'out.push(!!document.getElementById("ie-cues-fold").open);',
            _front("Talk", {**_P2, "RunCues": ""}),
            'out.push(hidden("ie-cues-fold"));',
        )

        assert early["open"] and len(early["cues"]) == 5
        assert later is False
        assert none is True

    def test_without_omnia_it_says_to_talk_aloud_and_flip(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Talk", _P2),
            """
            fire(document.getElementById("ie-go"), "click");
            out.push(text("#ie-status"));
            """,
        )

        assert state == "Talk aloud; flip the card when you stop"


class TestTalkBack:
    @pytest.mark.parametrize(
        ("seconds", "verdict", "tone"),
        [
            (45, "Talked 0:45: under a minute", "ie-wrong"),
            (90, "Talked 1:30: keep going longer", "ie-none"),
            (115, "Talked 1:55", "ie-good"),
        ],
    )
    def test_it_says_how_long_you_talked(self, seconds, verdict, tone):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Talk", _P2),
            f"""
            fire(document.getElementById("ie-go"), "click");
            clock += {seconds * 1000};
            """,
            _back("Talk", _P2),
            """
            out.push({verdict: text("#ie-verdict"),
                      tone: document.getElementById("ie-verdict").className});
            """,
        )

        assert state["verdict"] == verdict
        assert tone in state["tone"]

    def test_one_rounding_off_question_the_same_on_a_redraw(self):
        chunks = [_PLAYER]
        for reps in [4, 4, *range(12)]:
            chunks += [_card(reps), _back("Talk", _P2), 'out.push(text("#ie-round"));']
        first, again, *every = run_page(*chunks)

        asks = _P2["FollowUps"].split(" || ")
        assert first == again and first in asks
        # Over the reviews, each of them comes up.
        assert set(every) == set(asks)

    def test_the_model_plays_part_by_part(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Talk", _P2),
            """
            fire(document.getElementById("ie-play"), "click");
            player().onended();
            for (var i = 0; i < 4; i++) { player().onended(); }
            out.push({clips: clipsPlayed(), nums: all("#ie-model .ie-num").length,
                      alone: text("#ie-verdict")});
            """,
        )

        assert state["clips"] == _PART_CLIPS
        assert state["nums"] == 5
        assert state["alone"] == (
            "Grade it by the clock: how long you talked, and whether you covered every "
            "point"
        )


#: The Exam's page helpers: the dots of the parts, the question shown.
_SITTING = """
function dots() {
  return document.querySelectorAll(".ie-pdot").map(function (d) {
    return d.className.replace("ie-pdot", "").trim() || "-";
  });
}
function asked() {
  return hidden("ie-question") ? text("#ie-cue") : text("#ie-question");
}
"""


class TestExamFront:
    def test_the_examiner_asks_each_part_1_question_in_turn(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            var before = {parts: all(".ie-prog-part"), dots: dots(), clock: text("#ie-clock"),
                          problem: hidden("ie-problem")};
            runTimers();
            player().onended();
            player().onended();
            var first = {asked: asked(), phase: text("#ie-phase"), clips: clipsPlayed(),
                         turn: text("#ie-turn"), dots: dots(), next: text("#ie-next")};
            key("ArrowRight");
            player().onended();
            out.push({before: before, first: first, second: asked(), clips: clipsPlayed(),
                      dots: dots(), reported: calls.length});
            """,
        )

        assert state["before"] == {
            "parts": ["Part 1", "Part 2", "Part 3"],
            "dots": ["-"] * 5,
            "clock": "⏱ 14:00",
            "problem": True,
        }
        assert state["first"] == {
            "asked": "Where do you live at the moment?",
            "phase": "Part 1: the examiner asks",
            "clips": [_EXAM_CLIPS[0]],
            "turn": "⏱ 0:30",
            "dots": ["ie-now", "-", "-", "-", "-"],
            "next": "Next ▸",
        }
        assert state["second"] == "Do you like cooking?"
        assert state["clips"] == _EXAM_CLIPS[:2]
        assert state["dots"] == ["ie-did", "ie-now", "-", "-", "-"]
        assert state["reported"] == 0

    def test_part_2_gives_a_minute_to_prepare_then_two_to_talk(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            runTimers();
            key("ArrowRight");
            key("ArrowRight");
            // Soon after the first question's clip: no wake-up silence before this one.
            player().onended();
            var card = {cue: asked(), points: all("#ie-points li"), phase: text("#ie-phase"),
                        turn: text("#ie-turn"), next: text("#ie-next"),
                        question: hidden("ie-question")};
            key("Enter");
            var talk = {turn: text("#ie-turn"), next: text("#ie-next")};
            clock += 121000;
            for (var i = 0; i < 3; i++) { runTimers(); }
            out.push({card: card, talk: talk, after: asked(), phase: text("#ie-phase")});
            """,
        )

        assert state["card"] == {
            "cue": "Describe a park you enjoy visiting",
            "points": [
                "where it is",
                "how often you go",
                "and explain why you enjoy it",
            ],
            "phase": "Part 2: your talk",
            "turn": "Prepare 1:00",
            "next": "Start talking ▸",
            "question": True,
        }
        assert state["talk"] == {"turn": "Talk 2:00", "next": "Next ▸"}
        # The examiner stops the talk at two minutes and moves on to Part 3.
        assert state["after"] == "Should cities have more parks?"
        assert state["phase"] == "Part 3: the examiner asks"

    def test_the_page_says_when_each_answer_starts_and_ends(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            """
            var heard = [];
            document.addEventListener("ielts:answer", function (ev) {
              var d = ev.detail;
              heard.push([d.on ? "on" : "off", d.index, d.part]);
              if (d.on) { heard.push(d.question); }
            });
            """,
            _front("Exam", _EXAM),
            """
            runTimers();
            var asking = heard.length;
            player().onended(); player().onended();
            key("ArrowRight"); player().onended();
            key("ArrowRight"); player().onended();
            var preparing = heard.length;
            key("Enter");
            key("ArrowRight"); player().onended();
            key("ArrowRight"); player().onended();
            key("ArrowRight");
            out.push({asking: asking, preparing: preparing, heard: heard,
                      reported: calls.filter(function (c) { return c.indexOf("omnia:") === 0; })});
            """,
        )

        # Nothing while the examiner speaks; preparing Part 2 is not an answer.
        assert state["asking"] == 0 and state["preparing"] == 6
        spans = [e for e in state["heard"] if isinstance(e, list)]
        assert spans == [
            [edge, index, part]
            for index, part in enumerate([1, 1, 2, 3, 3])
            for edge in ("on", "off")
        ]
        assert state["heard"][1] == "Where do you live at the moment?"
        assert "Describe a park you enjoy visiting" in state["heard"][7]
        assert state["reported"] == []

    def test_a_question_asked_again_before_it_ends_still_gets_its_answer(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            """
            var heard = [];
            document.addEventListener("ielts:answer", function (ev) {
              heard.push([ev.detail.on, ev.detail.index]);
            });
            """,
            _front("Exam", _EXAM),
            """
            runTimers();
            fire(document.getElementById("ie-repeat"), "click");
            var asking = heard.length;
            player().onended();
            out.push({asking: asking, heard: heard, turn: document.getElementById("ie-turn").textContent});
            """,
        )

        assert state["asking"] == 0
        assert state["heard"] == [[True, 0]]
        assert state["turn"].startswith("⏱")

    def test_after_the_last_question_it_is_handed_in_and_turned_over(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            runTimers();
            var labels = [];
            for (var i = 0; i < 6; i++) { labels.push(text("#ie-next")); key("ArrowRight"); }
            var result = text("#ie-result");
            var waits = runTimers();
            out.push({labels: labels, result: result, waits: waits, enter: key("Enter"),
                      flipped: calls.indexOf("ans") >= 0, quiz: calls.filter(function (c) {
                        return c.indexOf("quiz") >= 0; }), kept: window.__ieLast.given});
            """,
        )

        assert state["labels"] == [
            "Next ▸",
            "Next ▸",
            "Start talking ▸",
            "Next ▸",
            "Next ▸",
            "Finish ▸",
        ]
        assert state["result"] == "Asked 5 of 5 · 0:00"
        assert 800 in state["waits"] and state["flipped"]
        # Handed in, Enter is Anki's again: it turns the card over.
        assert state["enter"] is False
        assert state["quiz"] == []
        assert state["kept"] == {"asked": 5, "of": 5}

    def test_ask_again_repeats_the_question(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            runTimers();
            player().onended();
            player().onended();
            played = [];
            clock += 1000;
            fire(document.getElementById("ie-repeat"), "click");
            out.push(played);
            """,
        )

        assert state == [_EXAM_CLIPS[0]]

    def test_audio_that_does_not_match_the_questions_is_not_played(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", {**_EXAM, "Prompt audio": _clips(*_EXAM_CLIPS[:3])}),
            """
            runTimers();
            out.push({problem: text("#ie-problem"), played: played, asked: asked(),
                      repeat: hidden("ie-repeat"), turn: text("#ie-turn")});
            """,
        )

        assert state["problem"] == (
            "Prompt audio does not match the questions: make it again with Smart Notes. "
            "Until then, read each question."
        )
        assert state["played"] == [] and state["repeat"]
        assert state["asked"] == "Where do you live at the moment?"
        assert state["turn"] == "⏱ 0:30"

    def test_without_omnia_im_done_says_to_flip(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            var label = text("#ie-finish");
            runTimers();
            fire(document.getElementById("ie-finish"), "click");
            out.push({label: label, how: text("#ie-how"), result: text("#ie-result")});
            """,
        )

        assert state == {
            "label": "I'm done",
            "how": "Flip the card to rate yourself on the four criteria",
            "result": "Asked 1 of 5 · 0:00",
        }


_RATE = """
function rate(bands) {
  var rows = document.querySelectorAll(".ie-crit");
  bands.forEach(function (band, r) {
    var cells = rows[r].querySelectorAll(".ie-cell");
    fire(cells[[6, 7, 8].indexOf(band)], "click");
  });
}
"""


class TestExamBack:
    def _sat(self, *after: str) -> dict:
        (state,) = run_page(
            _card(),
            _PLAYER,
            _SITTING,
            _front("Exam", _EXAM),
            """
            runTimers();
            clock += 600000;
            for (var i = 0; i < 6; i++) { key("ArrowRight"); }
            calls = [];
            """,
            _back("Exam", _EXAM),
            _RATE,
            *after,
        )
        return state

    def test_it_shows_how_far_the_test_got_and_the_criteria_to_rate(self):
        state = self._sat("""
            out.push({verdict: text("#ie-verdict"), names: all(".ie-crit-name"),
                      cells: all(".ie-crit")[0], asked: all("#ie-asked li"),
                      buttons: document.querySelectorAll("#ie-asked .ie-play-part").length});
            """)

        assert state["verdict"] == "Asked 5 of 5 · 10:00"
        assert state["names"] == [
            "Fluency and coherence",
            "Lexical resource",
            "Grammatical range and accuracy",
            "Pronunciation",
        ]
        assert state["cells"].startswith("Fluency and coherence6speaks at length")
        assert state["asked"][2].startswith(
            "P2Describe a park you enjoy visiting · where it is"
        )
        assert state["buttons"] == 5

    @pytest.mark.parametrize(
        ("bands", "share"),
        [
            ([8, 8, 7, 7], 100),
            ([7, 7, 7, 7], 80),
            ([7, 7, 6, 6], 60),
        ],
    )
    def test_the_mean_against_the_target_is_reported_in_hundredths(self, bands, share):
        state = self._sat(
            f"rate({json.dumps(bands)}); out.push({{calls: calls, mean: text('#ie-mean')}});"
        )

        (report,) = state["calls"]
        score = _score(report)
        assert (score.correct, score.total) == (share, 100)
        assert state["mean"].startswith("Mean band ")

    def test_a_back_shown_alone_still_rates_with_the_four_criteria(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _back("Exam", {**_EXAM, "Rubric": ""}),
            _RATE,
            """
            rate([7, 7, 7, 7]);
            out.push({verdict: text("#ie-verdict"), names: all(".ie-crit-name"),
                      grade: text("#ie-grade")});
            """,
        )

        assert (
            state["verdict"] == "Not sat here: rate how you spoke against the criteria"
        )
        assert state["names"] == [
            "Fluency and coherence",
            "Lexical resource",
            "Grammatical range and accuracy",
            "Pronunciation",
        ]
        assert state["grade"].startswith("Grade yourself: Good at your target")

    def test_the_ai_estimate_has_a_place_on_each_side(self):
        front, back = _SAMPLE.templates["Exam"]
        slot = 'class="omnia-slot" data-omnia="band_estimate"'
        assert front.count(slot) == 1 and back.count(slot) == 1
        assert back.index('id="ie-grade"') < back.index(slot)

    def test_the_exam_reports_its_own_score(self):
        front, back = _SAMPLE.templates["Exam"]

        assert reports_quiz(front + back)


class TestExamBackModelAnswers:
    """After the rubric, a fold with each examiner line and its part of the band-8 model."""

    _READ = """
        var models = document.getElementById("ie-models");
        var html = document.getElementById("ie-exam").innerHTML;
        out.push({
          asked: all("#ie-models .ie-model-q"), labels: all("#ie-models .ie-model-q .ie-num"),
          texts: all("#ie-models .ie-part-text"), badges: all("#ie-models .ie-part .ie-num"),
          marked: all("#ie-models mark.ie-keyphrase"),
          plays: document.querySelectorAll("#ie-models .ie-play-part").length,
          after: html.indexOf('id="ie-rubric"') < html.indexOf('id="ie-models"') &&
            html.indexOf('id="ie-models"') < html.indexOf('id="ie-asked"'),
          folded: models ? !models.parentNode.open : null});
        """

    def test_each_question_is_followed_by_its_model_with_the_phrases_marked(self):
        drawn, played = run_page(
            _card(),
            _PLAYER,
            _back("Exam", _note(_EXAM_MODELS)),
            self._READ,
            """
            fire(document.querySelectorAll("#ie-models .ie-play-part")[5], "click");
            player().onended();
            out.push(clipsPlayed());
            """,
        )

        assert len(drawn["asked"]) == 12
        assert drawn["labels"] == ["P1"] * 5 + ["P2"] + ["P3"] * 6
        assert drawn["asked"][0] == "P1Where do you live at the moment?"
        assert drawn["asked"][5] == (
            "P2Describe a meal you enjoyed · where you had it · who you were with · "
            "and explain why you enjoyed it"
        )
        assert drawn["texts"] == _MODELS
        assert drawn["badges"] == []  # the examiner line labels each part
        assert drawn["marked"] == [
            "on the edge of",
            "The meal I'd like to describe",
            "On balance",
        ]
        assert drawn["plays"] == 12
        assert drawn["after"] and drawn["folded"]
        assert played == [_MODEL_CLIPS[5]]

    def test_parts_that_do_not_pair_with_the_questions_are_shown_as_they_are(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _back(
                "Exam",
                _note(
                    {
                        **_EXAM_MODELS,
                        "Parts": " || ".join(_MODELS[:3]),
                        "Parts audio": _clips(*_MODEL_CLIPS[:3]),
                    }
                ),
            ),
            self._READ,
        )

        assert state["asked"] == []
        assert state["texts"] == _MODELS[:3]
        assert state["badges"] == ["①", "②", "③"]
        assert state["marked"] == ["on the edge of"]
        assert state["plays"] == 3

    def test_parts_audio_that_does_not_match_the_parts_is_not_offered(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back(
                "Exam",
                _note({**_EXAM_MODELS, "Parts audio": _clips(*_MODEL_CLIPS[:5])}),
            ),
            self._READ,
        )

        assert len(state["texts"]) == 12
        assert state["plays"] == 0

    def test_a_note_without_a_model_has_no_fold(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _back("Exam", _note(_EXAM)),
            'out.push(document.getElementById("ie-models"));',
        )

        assert state is None


class TestTheSpeakingBlocks:
    """Speaking's own blocks, copied byte for byte like the shared ones."""

    def test_every_side_reads_the_fields_the_same_way(self):
        assert _SAMPLE.block("ielts-speaking")
        assert len(_SAMPLE.copies("ielts-speaking")) == 8

    def test_the_walk_is_on_the_two_fronts_that_step_through(self):
        assert sorted(_SAMPLE.copies("ielts-step")) == ["Ask front", "Shadow front"]
        for side, source in _SAMPLE.sides().items():
            assert ('data-omnia-step="1"' in source) is (
                side in _SAMPLE.copies("ielts-step")
            )

    def test_no_block_names_a_quiz_of_its_own(self):
        for name in ("ielts-speaking", "ielts-step"):
            assert "omnia:answer:quiz" not in _SAMPLE.block(name)

    def test_no_card_reads_a_question_paper(self):
        for name in ("ielts-markup", "ielts-paper", "ielts-paper-css"):
            assert _SAMPLE.copies(name) == {}, name

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    def test_every_side_keeps_conversation_views_slot_in_its_top_row(self):
        for side, source in _SAMPLE.sides().items():
            if side != "css":
                top = re.search(r'<div class="ie-top">(.*?)</div>', source, re.S)
                assert top and top.group(1).rstrip().endswith(
                    '<span class="omnia-slot" data-omnia="thread_view"></span>'
                ), side


class TestWhichNotesGetWhichCards:
    def _made(self, fields: dict[str, str]) -> list[str]:
        return [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, fields)]

    def test_a_part_1_question_gets_ask_and_shadow(self):
        assert self._made(_P1) == ["Ask", "Shadow"]

    def test_a_part_2_card_gets_ask_shadow_and_talk(self):
        assert self._made(_P2) == ["Ask", "Shadow", "Talk"]

    def test_shadow_waits_for_the_answer_audio(self):
        assert self._made(_P3) == ["Ask"]
        assert self._made({**_P2, "Answer audio": ""}) == ["Ask", "Talk"]

    def test_an_exam_note_gets_only_its_exam_card(self):
        assert self._made(_EXAM) == ["Exam"]

    def test_the_fields_are_the_frozen_twenty_one(self):
        assert _SAMPLE.note_type["fields"] == [
            "ID",
            "Kind",
            "Part",
            "Topic",
            "Prompt",
            "Bullets",
            "Idea",
            "KeyPhrases",
            "Answer",
            "Parts",
            "RunCues",
            "FollowUps",
            "Prompt audio",
            "Answer audio",
            "Parts audio",
            "ExamCard",
            "Test",
            "Rubric",
            "VI",
            "Source",
            "Verified",
        ]
        assert _SAMPLE.note_type["sort_field"] == "ID"


def _setup():
    from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
    from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
    from tests.plugins.samples.library.library_fakes import FakeRepo

    sample = _sample()
    repo = FakeRepo()
    assert NoteTypeEntryLink(repo, "memory_stage").write(
        sample.note_type.name, sample.manifest.memory_stage
    )
    return (
        MemoryStageSettings(**repo.raw_section("memory_stage"))
        .note_type_map()
        .setup(sample.note_type.name, [t.name for t in sample.note_type.templates], [])
    )


class TestTheMemoryStagesEntry:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    def test_ask_asks_the_key_phrases_from_other_questions_of_its_part(self):
        from omnia.plugins.reviewing.memory_stage.quiz.hints import HintStyle

        setup = _setup()
        ask = setup.templates["Ask"]

        assert [t for t, spec in setup.templates.items() if spec.asks] == ["Ask"]
        assert ask.answer_field == "KeyPhrases"
        assert (ask.group_field, ask.distinct_field) == ("Part", "Topic")
        assert ask.choices_field == ""
        assert ask.cue_style == HintStyle.FILL_BLANKS.value

    def test_shadow_opens_after_ask_and_talk_after_shadow(self):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        assert dict(UnlockChain.of(_setup().templates).after) == {
            "Shadow": "Ask",
            "Talk": "Shadow",
        }

    def test_memory_stages_own_check_finds_nothing_wrong(self):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )

        sample = _sample()
        model = NoteTypeModel(
            sample.note_type.name,
            tuple(sample.note_type.fields),
            tuple(
                TemplateFront(t.name, t.front, t.back)
                for t in sample.note_type.templates
            ),
        )
        notes = [_note(_P1), _note(_P2), _note(_P3)]

        assert SetupChecks(model, _setup()).run() == []
        assert SetupChecks(model, _setup(), notes).run() == []

    def test_its_cards_open_at_ten_days_and_85_percent_ten_notes_a_day(self):
        setup = _setup()

        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85
        assert setup.daily_unlock_cap == 10


class TestTheFeaturePresets:
    """ADR-129: what Install presets for the note type and its cards, read back with each
    feature's own model."""

    _CARDS = ("Ask", "Shadow", "Talk", "Exam")

    @staticmethod
    def _settings(section):
        import omnia.plugins  # noqa: F401  (registers every feature)
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.core.registry import get_registered
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = _sample()
        repo = FakeRepo()
        assert NoteTypeScopeLink(repo, section, lambda _name: 77).write(
            sample.note_type.name, sample.manifest.settings.by_section[section]
        )
        model = get_registered()[section].config_model
        return NoteTypeSettings(model, repo.sections[section])

    def _on(self, section) -> list[str]:
        settings = self._settings(section)
        return [card for card in self._CARDS if settings.enabled_for(77, card)]

    def test_it_presets_four_features(self):
        presets = _sample().manifest.settings.by_section

        assert list(presets) == [
            "answer_grading",
            "voice_answer",
            "auto_flip",
            "audio_speed",
        ]

    def test_the_exam_is_graded_against_the_target_band(self):
        settings = self._settings("answer_grading")

        exam = settings.for_note_type(77, "Exam")
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.95, 0.79)
        assert exam.choice_slow_seconds == 0
        assert self._on("answer_grading") == list(self._CARDS)

    @pytest.mark.parametrize(
        ("bands", "grade"),
        [([8, 7, 8, 7], "Good"), ([7, 7, 7, 7], "Hard"), ([7, 7, 6, 6], "Again")],
    )
    def test_at_the_target_good_half_a_band_under_hard_lower_again(self, bands, grade):
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands

        mean = sum(bands) / len(bands)
        share = round(max(0.0, min(1.0, (mean - 5) / 2.5)) * 100) / 100
        bands_of = ChoiceBands.from_settings(
            self._settings("answer_grading").for_note_type(77, "Exam")
        )

        assert str(EASE_NAMES[bands_of.ease_for(share)]) == grade

    @pytest.mark.parametrize("ratio", [0.0, 0.3, 0.7, 1.0])
    def test_on_ask_the_typed_comparison_never_grades_a_pick_still_does(self, ratio):
        # Memory Stages adds a box to Ask (its answer field is KeyPhrases) and Voice Answer
        # types the whole spoken answer into it: compared letter by letter with the key
        # phrases it would grade a right answer low. With every Typing band off on Ask, only
        # Voice Answer's grade of the key phrases said counts, whatever the grading order.
        from omnia.core.reviewer.answer_events import CHOICE
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands
        from omnia.plugins.grading.answer_grading.scoring.comparison import (
            GradingBands,
        )

        settings = self._settings("answer_grading")
        ask = settings.for_note_type(77, "Ask")
        pick = ChoiceBands.from_settings(ask).grade(AnswerEvent(1, CHOICE, 1, 1, 2000))

        assert GradingBands.from_settings(ask).ease_for(ratio) is None
        assert str(EASE_NAMES[pick]) == "Good"
        for card in ("Shadow", "Talk", "Exam"):
            typed = GradingBands.from_settings(settings.for_note_type(77, card))
            assert typed.ease_for(ratio) is not None, card

    def test_voice_answer_hears_ask_shadow_and_talk_never_the_exam(self):
        settings = self._settings("voice_answer")
        ask, shadow, talk = (
            settings.for_note_type(77, card) for card in ("Ask", "Shadow", "Talk")
        )

        assert self._on("voice_answer") == ["Ask", "Shadow", "Talk"]
        assert (ask.answer_fields, ask.key_phrases_field) == ("Answer", "KeyPhrases")
        assert (shadow.answer_fields, shadow.key_phrases_field) == ("Answer", "")
        assert (talk.answer_fields, talk.key_phrases_field) == ("Answer", "KeyPhrases")
        # Hands-free where the card speaks first; a manual take for Part 2's silent minute.
        assert [s.mode for s in (ask, shadow, talk)] == ["auto", "auto", "manual"]
        for scope in (ask, shadow, talk):
            assert scope.grade_from_coverage and scope.say_verdict
            assert scope.move_on_when_right

    def test_auto_flip_moves_on_from_ask_and_shadow_only(self):
        settings = self._settings("auto_flip")

        assert self._on("auto_flip") == ["Ask", "Shadow"]
        assert settings.for_note_type(77, "Ask").mode == "semi_auto"

    def test_audio_speed_leaves_the_exam_at_the_tests_speed(self):
        assert self._on("audio_speed") == ["Ask", "Shadow", "Talk"]


class TestTheSampleFeatures:
    """Interview Speaking's engine, reused by declaration (ADR-040): Conversation View and
    Step-through read this note type's fields as the manifest names them."""

    @staticmethod
    def _declared(feature_id: str):
        (decl,) = [d for d in _sample().manifest.features if d.feature_id == feature_id]
        return decl

    def test_both_are_declared_on_by_default_with_real_fields(self):
        from omnia.core.components.config.schema import schema_from_model
        from omnia.plugins.samples.sample import SAMPLE_FEATURE_REGISTRY

        fields = set(_SAMPLE.note_type["fields"])
        for feature_id in ("thread_view", "step_through"):
            decl = self._declared(feature_id)
            feature = SAMPLE_FEATURE_REGISTRY[feature_id]
            kinds = {f.key: f.kind for f in schema_from_model(feature.note_type_model)}
            assert decl.default_on
            assert set(decl.note_type) <= set(kinds)
            assert set(decl.note_type.values()) <= fields
            feature.note_type_model(**decl.note_type)

    def test_an_installed_copy_gets_both_entries(self):
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from omnia.plugins.samples.sample import SAMPLE_FEATURE_REGISTRY
        from omnia.plugins.samples.sample.declarations import FeatureDeclarations
        from tests.plugins.samples.library.library_fakes import FakeRepo

        declarations = FeatureDeclarations(
            SampleCatalog(REPO_ROOT / "docs" / "samples"),
            FakeRepo(),
            ["IELTS Speaking"],
        )
        for feature_id in ("thread_view", "step_through"):
            declared = declarations.declared(SAMPLE_FEATURE_REGISTRY[feature_id])
            assert dict(declared["IELTS Speaking"].note_type) == dict(
                self._declared(feature_id).note_type
            )

    def test_step_through_steps_an_answer_with_parts_and_asks_a_short_one_whole(self):
        from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
            AnswerParts,
        )

        entry = self._declared("step_through").note_type

        def parts(fields):
            return AnswerParts.of(
                fields.get(entry["parts_field"], ""),
                fields.get(entry["answer_field"], ""),
                fields.get(entry["key_phrases_field"], ""),
            )

        # A Part 1 answer over 40 words, with no Parts, is not cut into sentence groups: its
        # Ask stays Memory Stages' key-phrase choice and its Shadow plays it whole.
        long_p1 = {**_P1, "Answer": _P1["Answer"] + " " + _P1["Answer"]}
        assert not parts(_note(long_p1)).stepped
        stepped = parts(_note(_P2))
        assert [p.text for p in stepped.parts] == _PARTS
        assert stepped.parts[0].key_phrases == ("the place I'd like to describe",)

    def test_conversation_view_reads_an_exam_as_a_mock_with_its_rubric(self):
        from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
            SourcePicker,
        )
        from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
            ThreadSpec,
        )

        class _Entry:
            pass

        entry = _Entry()
        for key, value in self._declared("thread_view").note_type.items():
            setattr(entry, key, value)
        spec = ThreadSpec().with_fields(entry)
        exam = spec.read(1, ["topic::speaking"], _note(_EXAM))
        part3 = spec.read(2, _P3["Tags"].split(), _note(_P3))

        assert exam.mock and len(exam.rubric) == 4 and len(exam.follow_ups) == 5
        assert exam.has_conversation and SourcePicker().for_note(exam) is not None
        assert part3.thread == "quiet-places" and part3.step == 2
        assert len(part3.parts) == 3


class TestTheDialogueAudioCopy:
    """C4L: a sample's tool cannot be borrowed from another, so Speaking ships Listening's
    ``dialogue-audio`` byte for byte (installed side by side, the same file is left alone), and
    its Prompt audio row speaks an Exam's questions, or a question, in the examiner's voice.
    """

    @pytest.fixture(scope="class")
    def tool(self, tmp_path_factory):
        from omnia.plugins.intelligence.smart_notes.engine.tools import (
            register_tool,
            unregister_tool,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
            UserToolLoader,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
            UserToolSource,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
            UserToolStore,
        )

        loader = UserToolLoader(UserToolStore(tmp_path_factory.mktemp("tools")))
        compiled = loader.compile_tool(
            UserToolSource.parse("dialogue-audio", _sample().tools["dialogue-audio"])
        )
        register_tool(compiled.name)(compiled)
        yield compiled
        unregister_tool(compiled.name)

    @pytest.fixture(scope="class")
    def rules(self):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesNoteTypeConfig,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )

        config = SmartNotesNoteTypeConfig.parse_obj(_sample().smart_notes_entry)
        assert config.note_type == "IELTS Speaking"
        return {
            rule.target_field: rule
            for rule in (
                compile_field_rule(f, config.base_field) for f in config.fields
            )
        }

    def test_the_tool_is_listenings_byte_for_byte(self):
        from omnia.plugins.samples.library.catalog import SampleCatalog

        listening = SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-listening")

        assert _sample().tools == {"dialogue-audio": listening.tools["dialogue-audio"]}

    def test_each_audio_field_has_its_row(self, rules):
        rows = {row["field"]: row for row in _sample().smart_notes_entry["fields"]}

        assert list(rows) == ["Prompt audio", "Answer audio", "Parts audio"]
        assert [t["params"] for t in rows["Prompt audio"]["tools"]] == [
            {
                "mode": "labelled",
                "provider": "edge_tts",
                "source_field": "FollowUps",
                "when_field": "ExamCard",
            },
            {"mode": "labelled", "provider": "edge_tts", "source_field": "Prompt"},
        ]
        for field in ("Answer audio", "Parts audio"):
            assert rows[field]["type"] == "tts" and rows[field]["audio_tag"] == "html5"
            assert rows[field]["voice"] == "en-GB-HollieNeural"
        assert rows["Parts audio"]["audio_split"] == "items"
        assert not any(row["overwrite"] for row in rows.values())

    def test_no_rule_names_a_missing_field_and_only_the_models_wait(self, rules):
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            blocking_prerequisites,
            rule_prerequisites,
        )

        fields = set(_SAMPLE.note_type["fields"])
        for rule in rules.values():
            named = {rule.target_field, *(n for n, _k in rule_prerequisites(rule))}
            assert named <= fields, rule.target_field
        assert {f: sorted(blocking_prerequisites(r)) for f, r in rules.items()} == {
            "Prompt audio": [],
            "Answer audio": ["Answer"],
            "Parts audio": ["Parts"],
        }

    def test_the_answer_and_parts_rows_are_meant_for_the_notes_that_have_them(self):
        rows = {row["field"]: row for row in _sample().smart_notes_entry["fields"]}

        assert {field: row.get("applies_when") for field, row in rows.items()} == {
            "Prompt audio": None,
            "Answer audio": "Answer",
            "Parts audio": "Parts",
        }

    @pytest.mark.parametrize(
        ("fields", "made"),
        [
            (_EXAM, ["Prompt audio"]),
            (_EXAM_MODELS, ["Prompt audio", "Parts audio"]),
            (_P1, ["Prompt audio", "Answer audio"]),
            (_P2, ["Prompt audio", "Answer audio", "Parts audio"]),
        ],
    )
    def test_a_note_gets_the_audio_it_has_words_for_and_is_blocked_on_none(
        self, tool, rules, fields, made
    ):
        from tests.plugins.samples.library.test_ielts_dialogue_audio import _gates

        note = dict.fromkeys(_SAMPLE.note_type["fields"], "")
        note.update({k: v for k, v in fields.items() if k in note and "audio" not in k})

        assert _gates(rules.values(), note) == (made, [])

    @pytest.mark.parametrize(
        ("fields", "said"),
        [
            (
                _EXAM,
                [
                    "Where do you live at the moment?",
                    "Do you like cooking?",
                    "Describe a park you enjoy visiting. where it is. how often you go. "
                    "and explain why you enjoy it",
                    "Should cities have more parks?",
                    "Who should pay for public gardens?",
                ],
            ),
            (_P2, ["Describe a place where you like to relax"]),
        ],
    )
    def test_the_examiner_asks_an_exams_questions_or_a_question(
        self, tool, rules, tmp_path, fields, said
    ):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolContext
        from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
            GenerationPipeline,
        )

        speech = _Speech()
        ctx = ToolContext(
            providers=_Providers(speech),
            detector=None,
            logger=logging.getLogger("test"),
            media_dir=lambda: str(tmp_path),
        )
        result = GenerationPipeline(ctx).run(rules["Prompt audio"], _note(fields))

        assert result.produced is not None
        assert result.produced.text.count("<audio ") == len(said)
        assert speech.said == [("en-GB-OliverNeural", text) for text in said]


class _Speech:
    """A TTS provider that records what it is asked to say."""

    audio_ext = "mp3"

    def __init__(self) -> None:
        self.said: list[tuple[str, str]] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.said.append((voice, text))
        return f"{voice}|{text}".encode()


class _Providers:
    def __init__(self, speech: _Speech) -> None:
        self.speech = speech

    def tts(self, *, provider="", voice="", model="", mode=""):
        return self.speech

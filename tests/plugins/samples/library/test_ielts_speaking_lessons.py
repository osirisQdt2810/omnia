"""IELTS Speaking's nine lesson cards, run in node on the shared fake page.

Ask, Shadow and Talk, one of each for Part 1, 2 and 3, all from two notes: a topic, and a card
with its discussion. What every lesson card does is in ``test_lesson_core.py``; here is what the
examiner's desk adds: the opening, answers with no key, the teacher's note, a strong answer said
again, the test's two clocks. Skips without node.
"""

from __future__ import annotations

import json

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.speaking_lesson import THEME, TOPIC

_SAMPLE = IeltsSample("ielts-speaking")
_CARDS = [f"{kind} {part}" for part in (1, 2, 3) for kind in ("Ask", "Shadow", "Talk")]

#: Play the learner on these cards: ``open()`` hears the opening and the first question out,
#: ``words(selector)`` is what a part of the card says, ``note(index, more)`` a teacher's note.
_PLAY = """
function words(selector) { var n = document.querySelector(selector); return n ? n.textContent.trim() : ""; }
function open() { hear(); pass(3000); hear(); }
function check(n) { pass(400); click(".lc-turn .lc-go"); pass(10); }
function type(text) {
  var box = document.querySelector(".lc-field");
  box.value = text;
  fire(box, "input");
}
function note(index, more) {
  tell(Object.assign({type: "note", index: index, heard: "I like jazz.", free: true, own: false,
    pending: false, right: true, ticks: [true, true, true], grade: "Good", percent: 100,
    note: {good: "Quick.", fix: "One detail more.", better: "I like jazz, **above all at night**.", error: ""}}, more));
}
function signs() { return all(".lc-check .lc-sign"); }
"""
#: Omnia, with a teacher who takes their time.
_TEACHER = """
omnia({
  begin: function () { return {ok: true, voice: true, auto: false, marks: []}; },
  answer: function (d) {
    var none = !d.text && !d.aloud;
    return {ok: true, mark: {index: d.index, right: false, heard: d.text, free: true, own: d.aloud,
      pending: !!d.text, ticks: none ? [false, false, false] : [], grade: none ? "Again" : "",
      percent: null, note: null}};
  }
});
"""


def _note(card: str) -> dict[str, str]:
    return TOPIC if card.endswith("1") else THEME


def _side(card: str, back: bool = False, **fields) -> str:
    note = {**_note(card), **fields}
    if back:
        front = CardTemplate(_SAMPLE.templates[card][0]).render(note)
        note["FrontSide"] = front
    return _SAMPLE.side(card, back, note)


def _run(card: str, steps: str, before: str = "", **fields) -> list:
    return run_page(LESSON_PAGE, _PLAY, before, _side(card, **fields), steps)


class TestTheFirstLook:
    """Rule 1: whoever opens a card knows what it is, who is there, what to do."""

    @pytest.mark.parametrize("card", _CARDS)
    def test_title_situation_task_opening_and_steps_are_there_at_once(self, card):
        (seen,) = _run(
            card,
            """out.push({kind: words(".lc-kind"), title: words("h1"), where: words(".lc-situation"),
              task: words(".lc-task"), said: words(".lc-said"), todo: all(".lc-todo li").length,
              left: words(".lc-paper"), problems: words(".lc-problems")});""",
        )
        kind, part = card.split()

        assert seen["kind"] == f"IELTS Speaking · Part {part} · {kind}"
        assert seen["title"].startswith(
            {"1": TOPIC["Title"], "2": THEME["Title"], "3": THEME["Title 3"]}[part]
        )
        assert len(seen["where"]) > 20 and "About" in seen["task"]
        assert len(seen["said"]) > 40 and seen["todo"] == 3
        assert (
            "You should say:" if part == "2" else "Where you are in the test"
        ) in seen["left"]
        assert seen["problems"] == ""

    @pytest.mark.parametrize(
        ("field", "said"),
        [
            ("Title", "The Title field is empty"),
            ("Context", "The Context field is empty"),
            ("Opening", "has no “## Ask 1”"),
        ],
    )
    def test_a_note_without_them_says_what_is_missing(self, field, said):
        (problems,) = _run("Ask 1", 'out.push(words(".lc-problems"));', **{field: ""})

        assert said in problems


class TestTheOpening:
    def test_every_sentence_then_a_silence_then_the_question(self):
        heard, soon, asked, begun = _run(
            "Ask 1",
            """hear();
            out.push(clips()); out.push(words(".lc-soon"));
            pass(3000); out.push(clips().slice(3)); out.push(words(".lc-question"));""",
        )

        assert heard == ["ielts-o0.mp3", "ielts-o1.mp3", "ielts-o2.mp3"]
        assert soon == "First question in 3"
        assert asked == ["ielts-q0.mp3"]
        assert begun == "What kind of music do you listen to?"

    def test_nothing_is_timed_or_heard_before_the_question_is_over(self):
        early, late = _run(
            "Ask 1",
            "hear(); pass(3000); out.push(ops()); hear(); out.push(ops());",
            _TEACHER,
        )

        assert "ask" not in early
        assert late[-1] == "ask" and late.count("ask") == 1

    def test_enter_skips_to_the_question(self):
        (played,) = _run(
            "Ask 1",
            "pass(500); tell({type: 'enter'}); hear(); out.push(clips());",
            _TEACHER,
        )

        assert played[-1] == "ielts-q0.mp3" and "ielts-o2.mp3" not in played

    @pytest.mark.parametrize(
        ("card", "clips"),
        [
            ("Shadow 1", ["ielts-o3.mp3", "ielts-o4.mp3"]),
            ("Talk 1", ["ielts-o5.mp3", "ielts-o6.mp3"]),
            ("Ask 3", ["ielts-p8.mp3", "ielts-p9.mp3"]),
            ("Talk 3", ["ielts-p12.mp3", "ielts-p13.mp3"]),
        ],
    )
    def test_each_card_says_its_own(self, card, clips):
        (heard,) = _run(card, "hear(); out.push(clips());")

        assert heard == clips

    def test_the_second_question_plays_alone(self):
        (played,) = _run(
            "Ask 1",
            """open(); type("I like jazz."); check(); played = [];
            pass(400); click(".lc-wide"); hear(); out.push(clips());""",
        )

        assert played == ["ielts-q1.mp3"]

    def test_with_no_audio_there_is_time_to_read_it(self):
        before, after, problems = _run(
            "Ask 1",
            """pass(7000); out.push(words(".lc-question"));
            pass(9000); out.push(words(".lc-question")); out.push(words(".lc-problems"));""",
            **{"Opening audio": "", "Question audio": "", "Model audio": ""},
        )

        assert before == "" and after == "What kind of music do you listen to?"
        assert problems.startswith("No audio yet (opening, question, model)")


class TestAsk:
    def test_the_shape_of_an_answer_and_phrases_help(self):
        shape, phrases, notes, waiting = _run(
            "Ask 2",
            """open(); out.push(words(".lc-shape")); out.push(all(".lc-phrases em"));
            out.push(all(".lc-small").filter(function (t) { return /Notes/.test(t); }));
            out.push(all(".lc-cue .lc-now"));""",
        )

        assert shape == "The point then A detail to picture then A link to the next"
        assert phrases == [
            "I'd like to tell you about",
            "it had been in the family for",
        ]
        assert notes == ["Notes to speak from: lamp · grandmother · green glass"]
        assert waiting == ["•what it was"]

    def test_omnia_is_told_what_was_asked_and_what_a_good_answer_does(self):
        (first,) = _run("Ask 1", "out.push(sent[0][1].ideas[0]);", _TEACHER)

        assert first["free"] and not first["words"] and first["answer"] == ""
        assert first["question"] == "What kind of music do you listen to?"
        assert first["role"].startswith("IELTS Speaking Part 1")
        assert first["checks"] == [
            "Answers the question first",
            "Adds a reason or a detail",
            "Two full sentences or more",
        ]

    def test_a_note_may_name_its_own_checks(self):
        ideas = TOPIC["Ideas"].replace("why: Two", "check: Names a song<br>why: Two")
        (checks,) = _run(
            "Ask 1", "out.push(sent[0][1].ideas[0].checks);", _TEACHER, Ideas=ideas
        )

        assert checks == ["Names a song"]

    def test_the_model_answer_never_waits_for_the_teacher(self):
        verdict, model, later, note = _run(
            "Ask 1",
            """open(); type("I like jazz."); check();
            out.push(words(".lc-outcome")); out.push(words(".lc-strong"));
            note(0); out.push(words(".lc-outcome"));
            out.push(all(".lc-note dt").concat(all(".lc-better strong")));""",
            _TEACHER,
        )

        assert verdict == "○ HeardYour teacher is reading it"
        assert model.startswith("A bit of everything, really.")
        assert later == "✓ Good answerGood · 3 of 3"
        assert note == ["Good", "Fix", "Better", "above all at night"]

    def test_a_note_that_comes_later_never_disturbs_the_next_answer(self):
        typed, sign = _run(
            "Ask 1",
            """open(); type("I like jazz."); check(); pass(400); click(".lc-wide"); hear();
            type("I play the");
            note(0, {grade: "Hard", right: false, ticks: [true, true, false]});
            out.push(document.querySelector(".lc-field").value);
            out.push(all(".lc-asked .lc-sign"));""",
            _TEACHER,
        )

        assert typed == "I play the" and sign == ["◐"]

    def test_with_no_omnia_the_learner_ticks_and_the_card_says_what_to_press(self):
        first, ticked, end = _run(
            "Ask 1",
            """open(); check(); out.push([words(".lc-outcome"), signs()]);
            click(".lc-check", 0); click(".lc-check", 1);
            out.push([words(".lc-outcome"), signs()]);
            for (var i = 0; i < 2; i++) {
              pass(400); click(".lc-wide"); hear(); type("I do, because."); check();
              [0, 1, 2].forEach(function (k) { click(".lc-check", k); });
            }
            pass(400); click(".lc-wide"); out.push(words(".lc-score"));""",
        )

        assert first == ["○ Compare, then tick what yours does", ["○", "○", "○"]]
        assert ticked == ["◐ Nearly thereHard · 2 of 3", ["✓", "✓", "✗"]]
        assert end == "2 of 3Hard: question 1The lowest question grades the card: Hard"

    def test_the_learners_tick_goes_to_omnia_on_either_side(self):
        (told,) = _run(
            "Ask 1",
            """open(); type("I like jazz."); check(); note(0); click(".lc-check", 2);
            out.push(sent.filter(function (s) { return s[0] === "tick"; })[0][1]);""",
            _TEACHER,
        )

        assert told == {"index": 0, "ticks": [True, True, False], "card_id": 77}

    def test_no_answer_in_time_gives_something_to_say_next_time(self):
        verdict, note = _run(
            "Ask 1",
            """open(); tell({type: "expire", index: 0}); pass(10);
            out.push(words(".lc-outcome")); out.push(words(".lc-note"));""",
            _TEACHER,
        )

        assert verdict == "✗ No answerAgain"
        assert note.startswith("TryBuy a second:") and "a bit of everything" in note

    def test_the_microphone_takes_the_boxs_place_and_gives_it_back(self):
        hears, word, closed, tip = _run(
            "Ask 1",
            """open(); tell({type: "listening", index: 0}); pass(13000);
            out.push(document.querySelectorAll(".lc-hears").length);
            out.push(words(".lc-meter-head"));
            tell({type: "deaf", index: 0}); out.push(document.querySelectorAll(".lc-hears").length);
            out.push(words(".lc-tip"));""",
            _TEACHER,
        )

        assert hears == 1 and word == "Listening. Good length0:13"
        assert closed == 0 and tip.startswith("The microphone is closed.")

    def test_speaking_starts_the_clock_and_checking_stops_it(self):
        first, checking = _run(
            "Ask 1",
            """open(); tell({type: "listening", index: 0}); pass(9000);
            tell({type: "speaking", index: 0}); pass(2000); out.push(words(".lc-meter-head"));
            tell({type: "checking", index: 0}); pass(2000); out.push(words(".lc-meter-head"));""",
            _TEACHER,
        )

        assert first == "Listening. Say a little more0:02"
        assert checking == "Checking0:02"

    def test_the_end_waits_for_the_last_note_but_not_for_long(self):
        play = """open();
            for (var i = 0; i < 3; i++) {
              type("I like jazz."); check(); if (i < 2) { note(i); pass(400); click(".lc-wide"); hear(); }
            }
            pass(400); click(".lc-wide"); out.push(ops().slice(-1)); """
        waits, after = _run(
            "Ask 1", play + "note(2); out.push(ops().slice(-2));", _TEACHER
        )
        assert waits == ["shown"] and after == ["finish", "ans"]

        waits, still, gone = _run(
            "Ask 1",
            play
            + "pass(4000); out.push(ops().slice(-1)); pass(1100); out.push(ops().slice(-2));",
            _TEACHER,
        )
        assert (waits, still) == (["shown"], ["shown"]) and gone == ["finish", "ans"]


class TestShadow:
    def test_the_answer_is_heard_first_and_read_while_it_is_said(self):
        played, hidden, read = _run(
            "Shadow 1",
            """hear(); pass(3000);
            var model = function () { return document.querySelectorAll(".lc-blur").length; };
            var before = model(); hear();
            out.push(clips().slice(2)); out.push([before, model()]);
            out.push(words(".lc-model-text"));""",
            _TEACHER,
        )

        assert played == ["ielts-q0.mp3", "ielts-m0.mp3"]
        assert hidden == [1, 0] and read.startswith("A bit of everything")

    def test_the_words_that_were_lost_are_marked(self):
        verdict, lost = _run(
            "Shadow 1",
            """open(); tell({type: "mark", index: 0, right: false, grade: "Hard", percent: 81, spoken: true,
              heard: "a bit of everything it depends on my mood calm while I cook and something loud when I run"});
            out.push(words(".lc-outcome")); out.push(all(".lc-lost"));""",
            _TEACHER,
        )

        assert verdict == "◐ Nearly thereHard · 19 of 21 words"
        assert lost == ["really.", "something"]

    def test_with_nobody_listening_the_learner_says_how_it_went(self):
        checks, sent = _run(
            "Shadow 2",
            """open(); check(); out.push(all(".lc-check").length);
            out.push(sent.filter(function (s) { return s[0] === "answer"; })[0][1].aloud);""",
            _TEACHER,
        )

        assert checks == 3 and sent is True


class TestTalkInPartsOneAndThree:
    def test_the_question_is_heard_never_written(self):
        first, shown, left = _run(
            "Talk 1",
            """open(); out.push(words(".lc-question"));
            out.push(document.querySelector(".lc-stage").textContent.indexOf("What kind of music"));
            out.push(all(".lc-asked li"));""",
        )

        assert first == "Your turn to answer" and shown == -1
        assert left == ["Question 1: listen", "Question 2", "Question 3"]

    def test_the_next_question_follows_at_once_and_all_notes_wait(self):
        stage, left, end, back = _run(
            "Talk 1",
            """open(); type("I like jazz."); check(); out.push(words(".lc-label"));
            out.push(all(".lc-asked li")); hear();
            type("I play."); check(); hear(); type("I go."); check();
            out.push(ops().slice(-1));
            note(0); note(1); note(2); out.push(ops().slice(-2));""",
            _TEACHER,
        )

        assert stage.startswith("Question 2 of 3")
        assert left[0] == "Question 1: answered"
        assert end == ["answer"] and back == ["finish", "ans"]


class TestTalkInPartTwo:
    _HEARS = """
    omnia({begin: function () { return {ok: true, voice: true, auto: false, marks: []}; }});
    """

    def test_a_minute_to_prepare_then_two_to_talk(self):
        first, notes, talk, urge, over = _run(
            "Talk 2",
            """hear(); pass(3000); out.push(words(".lc-big-time")); pass(59000);
            var box = document.querySelector(".lc-notes"); box.value = "lamp"; fire(box, "input");
            pass(1000); out.push(words(".lc-lines")); out.push(ops().slice(-1));
            pass(106000); out.push([words(".lc-big-time"), words(".lc-urge")]);
            pass(14000); out.push(sent.slice(-1));""",
            self._HEARS,
        )

        assert first == "1:00" and notes == "lamp"
        assert talk == ["hold"]
        assert urge == ["1:46", "Bring it to an end."]
        assert over == [["hold", {"index": 0, "on": False, "card_id": 77}]]

    def test_voice_answer_never_listens_to_it_by_itself(self):
        (ops,) = _run("Talk 2", "hear(); pass(70000); out.push(ops());", self._HEARS)

        assert "ask" not in ops

    def test_it_is_ticked_point_by_point(self):
        begin, verdict, points, follow = _run(
            "Talk 2",
            """hear(); pass(3000); out.push(sent[0][1].ideas[0].checks);
            pass(1000); click(".lc-wide"); pass(96000); click(".lc-live .lc-go");
            tell({type: "mark", index: 0, right: false, heard: "An old lamp.", free: true, own: false, spoken: true,
              pending: false, ticks: [true, true, true, false], grade: "Hard", percent: 75, note: null});
            out.push(words(".lc-outcome")); out.push(all(".lc-cue .lc-sign"));
            out.push(words(".lc-right-side"));""",
            self._HEARS,
        )

        assert begin == [
            "what it was",
            "how it broke",
            "how you repaired it",
            "and explain how you felt afterwards",
        ]
        assert verdict == "◐ 3 of 4 points coveredHard · 1:36 of 2:00"
        assert points == ["✓", "✓", "✓", "✗"]
        assert "Do you still use the lamp?" in follow

    def test_with_nobody_listening_the_learner_ticks_the_points(self):
        ear, verdict = _run(
            "Talk 2",
            """hear(); pass(4000); click(".lc-wide"); pass(5000); out.push(words(".lc-held"));
            click(".lc-live .lc-go"); pass(10); out.push(words(".lc-outcome"));""",
        )

        assert ear.startswith("Nobody is listening")
        assert verdict.startswith("○ Compare, then tick")

    def test_there_is_no_auto_switch(self):
        (hidden,) = _run(
            "Talk 2",
            """out.push(document.querySelectorAll(".lc-switch").map(function (b) {
              return b.textContent + (b.classList.contains("lc-hide") ? " hidden" : "");
            }));""",
            self._HEARS,
        )

        assert hidden == ["Voice", "Auto hidden"]


class TestTheWholeLesson:
    def test_before_the_end_what_is_open_stays_hidden(self):
        (seen,) = _run(
            "Ask 1",
            """open(); type("I like jazz."); check(); click(".lc-fullb");
            out.push(document.querySelector(".lc-whole").textContent);""",
        )

        assert "A bit of everything" in seen and "I like jazz." in seen
        assert "ukulele" not in seen and "Can you play" not in seen
        assert seen.count("Not answered yet") == 2

    def test_the_back_sets_each_answer_beside_a_better_one(self):
        score, whole = run_page(
            LESSON_PAGE,
            _PLAY,
            _side("Ask 1"),
            """open(); type("I like jazz."); check();
            [0, 1, 2].forEach(function (k) { click(".lc-check", k); });""",
            _side("Ask 1", back=True),
            'out.push(words(".lc-score")); out.push(words(".lc-whole"));',
        )

        assert score.startswith("1 of 3Not answered: question 2, question 3")
        assert "ukulele" in whole and "I like jazz." in whole


class TestPointingAtAQuestion:
    """Requirement of every lesson: pointing at an idea shows its lines, once they are earned."""

    def _peek(self, card: str, answer: str) -> str:
        (seen,) = _run(
            card,
            "open(); "
            + answer
            + """fire(document.querySelector(".lc-asked .lc-row"), "pointerenter", {pointerType: "mouse"});
            out.push(words(".lc-peek"));""",
        )
        return seen

    def test_the_strong_answer_once_it_was_answered(self):
        answered = 'type("I like jazz."); check(); '

        assert self._peek("Ask 1", answered).startswith("A bit of everything, really.")
        assert self._peek("Ask 1", "") == "Answer it first."

    def test_in_talk_not_before_the_end(self):
        answered = 'type("I like jazz."); check(); '

        assert self._peek("Talk 1", answered) == "The answers come at the end."


class TestHowToStudyThis:
    @pytest.mark.parametrize("card", _CARDS)
    def test_every_card_has_its_own_sections(self, card):
        (sections,) = _run(card, 'out.push(all("#lc-how h2"));')

        assert sections == [
            "What it trains",
            "How to do it",
            "If you miss it",
            "Away from the card",
            "Ready for the next step",
        ]

    def test_no_two_cards_say_the_same(self):
        texts = {
            _run(card, 'out.push(words("#lc-how"));')[0] for card in ("Ask 1", "Ask 2")
        }

        assert len(texts) == 2 and all(len(text) < 1100 for text in texts)

    def test_open_it_holds_everything_and_esc_closes_it(self):
        opened, closed, ops = _run(
            "Ask 1",
            """open(); click(".lc-info"); out.push(document.querySelectorAll(".lc-how").length);
            fire(document.body, "keydown", {key: "Escape"});
            out.push(document.querySelectorAll(".lc-how").length);
            out.push(sent.filter(function (s) { return s[0] === "reading"; }).map(function (s) { return s[1].on; }));""",
            _TEACHER,
        )

        assert (opened, closed, ops) == (1, 0, [True, False])

    def test_enter_closes_it_and_answers_nothing(self):
        (ops,) = _run(
            "Ask 1",
            """open(); click(".lc-info"); pass(400); tell({type: "enter"}); pass(400);
            out.push(ops().slice(-2));""",
            _TEACHER,
        )

        assert ops == ["reading", "reading"]


class TestTheTemplates:
    @pytest.mark.parametrize("card", _CARDS)
    def test_the_back_is_the_front_once_more(self, card):
        assert _SAMPLE.templates[card][1] == (
            '<div id="lc-back" hidden></div>\n{{FrontSide}}'
        )

    @pytest.mark.parametrize("card", _CARDS)
    def test_a_side_keeps_to_its_size(self, card):
        assert len(_SAMPLE.templates[card][0]) < 125_000

    def test_the_clocks_are_on_the_one_card_that_has_them(self):
        assert list(_SAMPLE.copies("lesson-talk")) == ["Talk 2 front"]

    def test_a_topic_makes_part_1_and_a_theme_parts_2_and_3(self):
        def made(note):
            return [c for c in _SAMPLE.templates if _SAMPLE.makes_card(c, note)]

        assert made(TOPIC) == _CARDS[:3]
        assert made(THEME) == _CARDS[3:]
        assert made({**THEME, "Ideas 3": ""}) == _CARDS[3:6]

    def test_the_old_cards_of_an_installed_note_type_stay_off_these_notes(self):
        # They were made from Prompt, Answer audio and Bullets, which a lesson leaves empty.
        for note in (TOPIC, THEME):
            assert not {"Prompt", "Answer audio", "Bullets"} & set(note)

    def test_the_notes_fill_only_fields_there_are(self):
        fields = {*_SAMPLE.note_type["fields"], "Tags"}

        assert set(TOPIC) | set(THEME) <= fields
        assert json.dumps(_SAMPLE.note_type["fields"][-13:]) == json.dumps(
            [
                "Title",
                "Context",
                "Cue",
                "Ideas",
                "Title 3",
                "Context 3",
                "Ideas 3",
                "Opening",
                "Opening audio",
                "Question audio",
                "Model audio",
                "Question audio 3",
                "Model audio 3",
            ]
        )

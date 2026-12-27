"""Interview Speaking's cards of a conversation, run in node on the shared fake page.

One note is a conversation: a card per question, answered part by part, then the whole of it in one
go. What every lesson card does is in ``test_lesson_core.py``; here is what the video call adds: who
asks, what was said before, each clip in its place, the parts of an answer with their facts, and a
whole conversation that keeps its notes for the end. Skips without node.
"""

from __future__ import annotations

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.interview_lesson import CALL, WITHOUT
from tests.plugins.samples.library.learning_quiz_page import CardTemplate

_SAMPLE = IeltsSample("interview-speaking")
_FULL = "Full conversation"

#: Play the learner: ``open()`` hears the lead-in and the question, ``say(words)`` hands in what is
#: typed, ``next()`` presses Next; ``words(selector)`` reads the card.
_PLAY = """
function words(selector) { var n = document.querySelector(selector); return n ? n.textContent.trim() : ""; }
function open() { hear(); pass(3000); hear(); }
function next() { pass(400); click(".lc-wide"); pass(10); hear(); }
function say(text) {
  var box = document.querySelector(".lc-field");
  box.value = text;
  fire(box, "input");
  pass(400);
  click(".lc-go");
  pass(10);
  hear();
}
function heard() { return clips().map(function (s) { return s.replace("call-", "").replace(".mp3", ""); }); }
"""
_OMNIA = """
omnia({
  begin: function () { return {ok: true, voice: false, auto: false, marks: [], teacher: true}; },
  answer: function (d) {
    return {ok: true, mark: {index: d.index, right: false, heard: d.text, free: true, own: false, pending: true,
      ticks: [], grade: "", percent: null, note: null}};
  },
  finish: function () { return {ok: true, line: ""}; }
});
"""


def _side(card: str, back: bool = False, **fields) -> str:
    note = {**CALL, **fields}
    if back:
        note["FrontSide"] = CardTemplate(_SAMPLE.templates[card][0]).render(note)
    return _SAMPLE.side(card, back, note)


def _run(card: str, steps: str, before: str = "", **fields) -> list:
    return run_page(LESSON_PAGE, _PLAY, before, _side(card, **fields), steps)


class TestWhichCardsANoteHas:
    def test_one_for_each_question_then_the_whole_of_it(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, CALL)]

        assert made == ["Question 1", "Question 2", "Question 3", "Question 4", _FULL]

    def test_a_single_question_is_not_asked_twice(self):
        one = {
            k: v
            for k, v in CALL.items()
            if k not in ("Question 2", "Question 3", "Question 4")
        }

        assert [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, one)] == [
            "Question 1"
        ]

    @pytest.mark.parametrize("n", WITHOUT)
    def test_one_emptied_in_the_middle_leaves_the_others_theirs(self, n):
        note = {**CALL, **WITHOUT[n]}
        kept = [f"Question {k}" for k in (1, 2, 3, 4) if k != n]

        assert [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, note)] == [
            *kept,
            _FULL,
        ]

    @pytest.mark.parametrize(
        "left",
        [*((n,) for n in range(2, 13)), (4, 7), (3, 12), tuple(range(2, 13))],
        ids=lambda left: "-".join(map(str, left)),
    )
    def test_the_whole_conversation_comes_whichever_are_left(self, left):
        """Anki's templates have no "any of": the card is written once a question, and a note
        shows the first of them it has, one time."""
        note = {k: v for k, v in CALL.items() if not k.startswith("Question ")}
        note |= {f"Question {n}": CALL["Question 2"] for n in (1, *left)}

        assert _SAMPLE.makes_card(_FULL, note)
        front = CardTemplate(_SAMPLE.templates[_FULL][0]).render(note)
        for once in ('id="lc"', 'id="lc-how"', 'id="iv-d-q1"', 'id="iv-d-q12"'):
            assert front.count(once) == 1, once

    def test_a_note_made_before_has_none_of_them(self):
        """Its Ask, Order, Shadow and Run cards stay with the installed copy."""
        old = {
            "ID": "OLD-1",
            "Section": "S",
            "Prompt": "Why?",
            "Back": "Because.",
            "FollowUps": "And?",
        }

        assert [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, old)] == []
        assert [
            t
            for t in _SAMPLE.templates
            if _SAMPLE.makes_card(t, {**old, "MockCard": "45"})
        ] == ["Mock"]


class TestTheFirstLook:
    """Rule 1: whoever opens a card knows what it is, who asks what, and what to do."""

    def test_a_question_in_the_middle_of_the_call(self):
        (seen,) = _run(
            "Question 2",
            """out.push({kind: words(".lc-kind"), title: words("h1"), where: words(".lc-situation"),
              task: words(".lc-task"), said: words(".lc-said"), todo: all(".lc-todo li").length, talk: all(".lc-talk b"),
              now: words(".lc-now b"), parts: all(".lc-parts li"), more: words(".lc-left-side .lc-small"),
              them: words(".lc-them span"), problems: words(".lc-problems")});""",
        )

        assert seen["kind"] == "Interview · Mobile apps · Question 2 of 4"
        assert seen["title"].startswith("Photos that vanish on the train")
        assert seen["where"].startswith("A video interview for a job")
        assert (
            seen["task"]
            == "Answer this question in three parts, one at a time. About 3 minutes."
        )
        assert seen["said"].startswith("Good. Say the numbers show that the phone")
        assert seen["talk"] == [
            "Maya, leads the app team",
            "Some photos never arrive. Where would you start?",
            "How would you get the photo through?",
        ]
        assert seen["now"] == "How would you get the photo through?"
        assert seen["parts"] == ["The headline", "The details", "What it costs"]
        assert seen["more"] == "Two more questions follow, each on a card of its own."
        assert (seen["them"], seen["todo"], seen["problems"]) == ("Maya", 3, "")

    @pytest.mark.parametrize(
        ("card", "said"),
        [
            ("Question 1", "Three more questions follow, each on a card of its own."),
            ("Question 3", "One more question follows, on a card of its own."),
            ("Question 4", ""),
        ],
    )
    def test_it_says_how_many_questions_are_left(self, card, said):
        (more,) = _run(card, 'out.push(words(".lc-left-side .lc-small"));')

        assert more == said

    def test_the_first_question_opens_with_the_greeting(self):
        said, kind = _run(
            "Question 1", 'out.push(words(".lc-said")); out.push(words(".lc-talk li"));'
        )

        assert said.startswith("Hi, thanks for joining.") and "never arrive." in said
        assert kind.startswith("Maya, leads the app team")

    def test_the_whole_conversation_names_no_question_yet(self):
        task, left = _run(
            _FULL, 'out.push(words(".lc-task")); out.push(words(".lc-left-side"));'
        )

        assert task.startswith(
            "Answer all four questions, one after another, as in the interview."
        )
        assert "Question 1Question 2Question 3Question 4" in left
        assert "Where would you start" not in left

    def test_no_code_name_is_on_any_card(self):
        for card in ("Question 1", _FULL):
            (seen,) = _run(card, 'out.push(document.getElementById("lc").textContent);')
            assert CALL["ID"] not in seen

    def test_what_was_said_before_is_a_strong_answer_and_is_called_one(self):
        """The learner's own answer is on the card of that question, not here."""
        row, peek = _run(
            "Question 2",
            """out.push(all(".lc-talk .lc-brief")[1]);
            click(".lc-talk .lc-row"); out.push(words(".lc-peek"));""",
        )

        assert row.startswith(
            "A strong answer: I'd first find out where the photo is lost"
        )
        assert peek.endswith("the one that loses photos.")

    @pytest.mark.parametrize(
        ("field", "value", "said"),
        [
            ("Title", "", "The Title field is empty"),
            ("Context", "", "The Context field is empty"),
            ("With", "", "The With field is empty"),
            ("Opening", "", "The Opening field is empty"),
            (
                "Question 1",
                "Where? <br>## A | b<br>say: c<br>fact: d",
                "Question 1 starts with label | the question",
            ),
            ("Question 1", "A | Where?", "Question 1 has no parts"),
            ("Question 1", "A | Where?<br>## B | c<br>fact: d", "“B” has no say: line"),
            ("Question 1", "A | Where?<br>## B | c<br>say: d", "“B” has no fact: line"),
            (
                "Question 3",
                "A | Where?<br>## B | c<br>say: d<br>fact: e",
                "Question 3 has no link: line",
            ),
            (
                "Model audio",
                CALL["Opening audio"],
                "Model audio has 3 clips for 7: clear it",
            ),
            ("Question audio", "", "No audio yet (Question audio)"),
        ],
    )
    def test_what_is_missing_is_said(self, field, value, said):
        (problems,) = _run(
            "Question 1", 'out.push(words(".lc-problems"));', **{field: value}
        )

        assert said in problems

    def test_an_emptied_question_is_no_question(self):
        kind, asked, before, heard = _run(
            "Question 4",
            """open(); out.push(words(".lc-kind")); out.push(words(".lc-question"));
            out.push(all(".lc-talk .lc-row b")); out.push(heard());""",
            **WITHOUT[3],
        )

        assert kind.endswith("Question 3 of 3")
        assert asked == "How do you know that it is better now?"
        assert before == [
            "Some photos never arrive. Where would you start?",
            "How would you get the photo through?",
        ]
        assert heard == ["q3", "q4"]

    @pytest.mark.parametrize("n", WITHOUT)
    def test_the_whole_conversation_asks_those_there_are(self, n):
        task, problems, left = _run(
            _FULL,
            """out.push(words(".lc-task")); out.push(words(".lc-problems")); open();
            say("a"); say("b"); out.push(words(".lc-left-side"));""",
            **WITHOUT[n],
        )

        assert task.startswith("Answer all three questions") and problems == ""
        assert "Question 3" in left and "Question 4" not in left

    def test_the_first_there_is_has_no_words_before_it(self):
        problems, lead = _run(
            "Question 2",
            'open(); out.push(words(".lc-problems")); out.push(all(".lc-asks .lc-lead"));',
            **{"Question 1": "", "Question audio": "", "Model audio": ""},
        )

        assert "link" not in problems and lead == []


class TestWhatIsHeard:
    """Each clip in its own place: the lead-in, a silence, the question; never an answer unasked."""

    def test_the_greeting_a_silence_then_the_first_question(self):
        before, soon, after = _run(
            "Question 1",
            """hear(); out.push(heard()); pass(100); out.push(words(".lc-soon"));
            pass(3000); out.push([heard(), words(".lc-question")]);""",
        )

        assert before == ["o0", "o1", "o2"] and soon == "The question in 3"
        assert after == [
            ["o0", "o1", "o2", "q0"],
            "Some photos never arrive. Where would you start?",
        ]

    def test_a_later_question_after_the_words_that_lead_to_it(self):
        heard, replay = _run(
            "Question 3",
            "open(); out.push(heard()); played.length = 0; click('.lc-disc'); hear(); out.push(heard());",
        )

        assert heard == replay == ["q3", "q4"]

    def test_those_words_stay_above_the_question_and_in_the_conversation(self):
        above, talk, back = _run(
            "Question 3",
            """open(); out.push(words(".lc-asks")); out.push(all(".lc-talk .lc-lead"));
            click(".lc-fullb"); out.push(all(".lc-pairs .lc-lead"));""",
        )

        second = (
            "Maya: Good. Say the numbers show that the phone gives up in the tunnel."
        )
        third = "Maya: Fine, the phone tries again. Now our answer gets lost, not the photo."
        assert above.startswith(third + "What happens when the same photo")
        assert talk == back == [second, third]

    def test_the_question_is_asked_once_whatever_the_part(self):
        (heard,) = _run(
            "Question 2",
            'open(); say("It keeps it."); played.length = 0; next(); out.push(heard());',
        )

        assert heard == []

    def test_hear_it_plays_that_part_of_the_strong_answer(self):
        (heard,) = _run(
            "Question 2",
            'open(); say("It keeps it."); next(); say("Pieces."); played.length = 0; click(".lc-hear"); out.push(heard());',
        )

        assert heard == ["m3"]

    def test_the_whole_conversation_goes_on_by_itself(self):
        (heard,) = _run(
            _FULL,
            'open(); say("First I look."); say("It keeps it."); out.push(heard());',
        )

        assert heard == ["o0", "o1", "o2", "q0", "q1", "q2", "q3", "q4"]

    def test_clips_that_do_not_match_are_never_played_in_the_wrong_place(self):
        heard, question = _run(
            "Question 2",
            "open(); pass(20000); out.push(heard()); out.push(words('.lc-question'));",
            **{"Question audio": CALL["Opening audio"]},
        )

        assert heard == [] and question == "How would you get the photo through?"

    def test_the_one_who_speaks_is_lit(self):
        lit = (
            'out.push(document.querySelector(".lc-them").classList.contains("lc-lit"));'
        )
        speaking, silent = _run("Question 1", f"pass(10); {lit} open(); {lit}")
        (you,) = _run(
            "Question 1",
            """open(); tell({type: "listening", index: 0});
            out.push(document.querySelector(".lc-you").classList.contains("lc-lit"));""",
            _OMNIA,
        )

        assert (speaking, silent, you) == (True, False, True)


class TestAnAnswerPartByPart:
    def test_a_part_says_what_it_is_about_and_never_what_to_say(self):
        (seen,) = _run("Question 2", 'open(); out.push(words(".lc-right-side"));')

        assert "Question 2 · Part 1 of 3" in seen
        assert "The headlineWhat does the phone do with the photo?" in seen
        assert "Maya wants to know: whether you plan for a line that breaks" in seen
        assert "Maya shares a screen" in seen
        assert "confirm" not in seen

    def test_its_facts_a_strong_answer_and_the_next_part(self):
        verdict, checks, model, left, then = _run(
            "Question 2",
            """open(); say("It keeps it.");
            out.push(words(".lc-outcome")); out.push(all(".lc-check")); out.push(words(".lc-model .lc-strong"));
            click(".lc-check", 0); click(".lc-check", 1); out.push(all(".lc-parts li")[0]);
            next(); out.push(words(".lc-right-side"));""",
        )

        assert verdict.startswith("○ Compare, then tick what yours does")
        assert checks == [
            "○The phone keeps the photo until it is confirmed",
            "○It tries again when the signal is back",
        ]
        assert model.startswith("The phone keeps the photo until we confirm it")
        assert left == "✓The headline"
        assert "Part 2 of 3" in then and "How does it try again?" in then

    def test_not_knowing_and_saying_it_aloud_are_two_answers(self):
        empty, unknown = _run(
            "Question 3",
            """open(); pass(400); click(".lc-go"); pass(10); out.push(words(".lc-outcome"));
            click(".lc-instead .lc-unsure", 1); pass(10); out.push(words(".lc-outcome"));""",
        )
        (aloud,) = _run(
            "Question 3",
            'open(); click(".lc-instead .lc-unsure", 0); out.push(words(".lc-outcome"));',
        )

        assert empty == "" and unknown.startswith("✗ No answer")
        assert aloud.startswith("○ Compare")

    def test_the_picture_of_the_answer_comes_with_its_last_part(self):
        pictures = 'out.push(all(".lc-right-side .lc-shares").length);'
        first, last = _run(
            "Question 2",
            f'open(); say("a"); {pictures} next(); say("b"); next(); say("c"); {pictures}',
        )

        assert (first, last) == (0, 1)

    def test_a_picture_opens_large_and_escape_closes_only_that(self):
        shown, closed = _run(
            "Question 2",
            """open(); fire(document.querySelector(".lc-figure"), "click"); pass(10);
            out.push(document.querySelectorAll(".lc-large").length);
            key("Escape"); pass(10); out.push([document.querySelectorAll(".lc-large").length, words(".lc-cue-line b")]);""",
        )

        assert shown == 1 and closed == [0, "The headline"]

    def test_what_omnia_is_told_of_a_part(self):
        (ideas,) = _run("Question 2", "out.push(sent[0][1].ideas);", _OMNIA)

        assert [i["label"] for i in ideas] == [
            "The headline",
            "The details",
            "What it costs",
        ]
        assert all(i["free"] and i["facts"] for i in ideas)
        assert ideas[1]["checks"] == ["Sends the photo in small pieces"]
        assert ideas[1]["full"].startswith("It sends small pieces, so a tunnel")
        asked = ideas[1]["question"]
        assert "Asked before: Some photos never arrive." in asked
        assert "Maya then says: Good. Say the numbers show" in asked
        assert "Maya asks: How would you get the photo through?" in asked
        assert (
            "Only this part of the answer: The details. How does it try again?" in asked
        )

    def test_the_words_in_the_box_are_there_when_it_is_drawn_again(self):
        facts = "window.omniaCard = {card_id: 77, reps: 0};"
        (seen,) = run_page(
            LESSON_PAGE,
            _PLAY,
            facts,
            _side("Question 2"),
            """open(); say("It keeps it."); next();
            var f = document.querySelector(".lc-field"); f.value = "It sends"; fire(f, "input"); played.length = 0;""",
            _side("Question 2"),
            'out.push([document.querySelector(".lc-field").value, words(".lc-label"), heard()]);',
        )

        assert seen[0] == "It sends" and seen[2] == []


class TestTheBackOfAQuestion:
    _ANSWERED = 'open(); say("It keeps it."); next(); say("Pieces."); next(); click(".lc-instead .lc-unsure", 1); pass(10);'

    def _back(
        self, steps: str, card: str = "Question 2", answers: str = _ANSWERED
    ) -> list:
        return run_page(
            LESSON_PAGE, _PLAY, _side(card), answers, _side(card, back=True), steps
        )

    def test_its_parts_then_what_comes_next_and_what_came_before(self):
        (rows,) = self._back('out.push(all(".lc-pairs"));')

        assert rows[0].startswith("Maya: Good. Say the numbers show")
        assert "tunnel.How would you get the photo through?" in rows[0]
        assert (
            rows[1].startswith("○The headlineIt keeps it.")
            and "A strong answer" in rows[1]
        )
        assert rows[3].startswith("✗What it costsNo answer")
        assert rows[5] == "What was said before"
        assert rows[6].startswith("MayaHi, thanks for joining.")
        assert rows[7].startswith("Some photos never arrive.") and len(rows) == 8

    def test_what_she_may_ask_next(self):
        (rows,) = self._back('out.push(all(".lc-follow li"));', "Question 1", "open();")

        assert rows == [
            "What if only some phones lose photos?",
            "Who else would you ask?",
        ]

    def test_the_score_names_the_part(self):
        (score,) = self._back('out.push(words(".lc-score"));')

        assert score.startswith("Again:") and "What it costs" in score


class TestTheWholeConversation:
    """All the questions in one go: heard only, and nothing said of an answer before the end."""

    def test_the_question_is_not_written_down(self):
        (seen,) = _run(
            _FULL, 'open(); out.push(words(".lc-right-side") + words(".lc-left-side"));'
        )

        assert "the question is not written down" in seen
        assert "Where would you start" not in seen and "headline" not in seen

    def test_it_can_be_shown_once_it_was_heard(self):
        offered = """out.push(document.querySelector(".lc-asks .lc-pill").className.indexOf("lc-hide") < 0);"""
        while_said, after, seen = _run(
            _FULL,
            f"""hear(); pass(3000); {offered} hear(); {offered}
            click(".lc-asks .lc-pill"); out.push(words(".lc-asks"));""",
        )

        assert (while_said, after) == (False, True)
        assert seen == "Some photos never arrive. Where would you start?"

    def test_it_is_written_down_when_the_card_is_drawn_again(self):
        facts = "window.omniaCard = {card_id: 78, reps: 0};"
        seen, then = run_page(
            LESSON_PAGE,
            _PLAY,
            facts,
            _side(_FULL),
            'open(); say("a");',
            _side(_FULL),
            """played.length = 0; out.push([words(".lc-asks"), heard()]);
            say("b"); out.push(words(".lc-asks"));""",
        )

        assert seen[0].endswith("How would you get the photo through?")
        assert seen[1] == []
        assert then.startswith("Your turn to answer")  # heard, so not written down

    @pytest.mark.parametrize(
        "silence",
        [
            'var p = document.getElementById("dynPlayer"); p.onerror(); p.onerror(); hear();',
            "pass(5000);",
        ],
        ids=["its file is gone", "the sound never starts"],
    )
    def test_it_is_written_down_when_it_is_not_heard(self, silence):
        (seen,) = _run(
            _FULL,
            f"""open(); document.querySelector(".lc-field").value = "a"; pass(400); click(".lc-go"); pass(10);
            if (heard().slice(-1)[0] !== "q1") document.getElementById("dynPlayer").onended();
            {silence} out.push(words(".lc-asks"));""",
        )

        assert seen.startswith("Maya: Good. Say the numbers show")

    def test_with_no_audio_it_is_read(self):
        (seen,) = _run(
            _FULL,
            'open(); pass(60000); out.push(words(".lc-question"));',
            **{"Question audio": ""},
        )

        assert seen == "Some photos never arrive. Where would you start?"

    def test_an_answer_is_followed_by_the_next_question_at_once(self):
        (seen,) = _run(
            _FULL,
            'open(); say("I look first."); out.push([words(".lc-label"), all(".lc-check").length, words(".lc-talk .lc-row")]);',
        )

        assert seen[1:] == [0, "Some photos never arrive. Where would you start?"]

    def test_a_question_is_judged_by_the_facts_of_all_its_parts(self):
        (ideas,) = _run(_FULL, "out.push(sent[0][1].ideas);", _OMNIA)

        assert len(ideas) == 4
        assert (
            ideas[1]["checks"][0] == "The phone keeps the photo until it is confirmed"
        )
        assert len(ideas[1]["checks"]) == 5
        assert ideas[1]["full"].endswith("stop after a day and tell the user.")

    def test_at_the_end_every_answer_stands_beside_a_strong_one(self):
        answers = 'open(); say("a"); say("b"); say("c"); say("d");'
        rows, score = run_page(
            LESSON_PAGE,
            _PLAY,
            _side(_FULL),
            answers,
            _side(_FULL, back=True),
            'out.push(all(".lc-pairs")); out.push(words(".lc-score"));',
        )

        assert len(rows) == 5 and rows[2].startswith("Maya: Good. Say the numbers")
        assert "tunnel.○How would you get the photo through?b" in rows[2]
        assert "The phone keeps the photo until we confirm it" in rows[2]
        assert score.startswith("Not graded yet:")


class TestTheTemplates:
    def test_the_back_is_the_front_once_more_and_a_side_keeps_to_its_size(self):
        for name, (front, back) in _SAMPLE.templates.items():
            if name == "Mock":
                continue
            assert back == '<div id="lc-back" hidden></div>\n{{FrontSide}}'
            # The whole conversation's opening is written once a question.
            assert len(front) < (148_000 if name == _FULL else 140_000), name

    def test_the_whole_conversation_is_the_same_whichever_question_opens_it(self):
        front = _SAMPLE.templates[_FULL][0]
        opened = {
            front.split(f"{{{{#Question {n}}}}}\n")[1].split(f"{{{{/Question {n}}}}}")[
                0
            ]
            for n in range(2, 13)
        }

        assert len(opened) == 1 and 'id="lc"' in opened.pop()

    def test_each_has_its_own_words_on_how_to_study_it(self):
        for card, words in (
            ("Question 5", "one part at a time"),
            (_FULL, "every answer given in one go"),
        ):
            front = _SAMPLE.templates[card][0]
            how = front[front.index('id="lc-how"') : front.index('class="lc-data"')]
            assert how.count("<h2>") == 5 and words in how

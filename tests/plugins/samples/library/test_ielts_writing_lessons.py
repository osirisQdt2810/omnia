"""IELTS Writing's eight lesson cards, run in node on the shared fake page.

Plan, Frame, Fix and Draft, one of each for Task 1 and Task 2, all from one note a question. What
every lesson card does is in ``test_lesson_core.py`` and what free answers do in
``test_ielts_speaking_lessons.py``; here is what the writing desk adds: the question always in
view, answers that are written, the teacher's pen on a weak sentence, what the page counts by
itself, the figure large. What a card drawn again keeps is in ``test_lesson_attempt.py``. Skips
without node.
"""

from __future__ import annotations

import json
from itertools import pairwise

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.writing_lesson import ESSAY, REPORT

_SAMPLE = IeltsSample("ielts-writing")
_KINDS = ("Plan", "Frame", "Fix", "Draft")
_CARDS = [f"{kind} {task}" for task in (1, 2) for kind in _KINDS]

#: Play the learner on these cards: ``open()`` hears the opening out, ``fill(text)`` writes in the
#: box, ``check()`` presses Check, ``next()`` goes on, ``note(index, more)`` is a teacher's note.
_PLAY = """
function words(selector) { var n = document.querySelector(selector); return n ? n.textContent.trim() : ""; }
function open() { hear(); pass(3000); }
function box() { return document.querySelector(".lc-field"); }
function fill(text) { box().value = text; fire(box(), "input"); }
function check() { pass(400); click(".lc-turn .lc-go"); pass(10); }
function next() { pass(400); click(".lc-wide"); }
function enter(more) { fire(box(), "keydown", Object.assign({key: "Enter"}, more)); pass(10); }
function note(index, more) {
  tell(Object.assign({type: "note", index: index, heard: "My words.", free: true, own: false,
    pending: false, right: true, ticks: [true, true, true], grade: "Good", percent: 100,
    note: {good: "Clear.", fix: "Name one place.", better: "My words, **in my own town**.", error: ""}}, more));
}
function signs() { return all(".lc-check .lc-sign"); }
function answers() { return sent.filter(function (s) { return s[0] === "answer"; }).map(function (s) { return s[1]; }); }
"""
#: Omnia, with a teacher who takes their time; Voice and Auto off, as they are installed.
_TEACHER = """
omnia({
  begin: function () { return {ok: true, voice: false, auto: false, teacher: true, marks: []}; },
  answer: function (d) {
    return {ok: true, mark: {index: d.index, right: false, heard: d.text, free: true, own: false,
      pending: !!d.text, ticks: d.text ? [] : [false, false, false], grade: d.text ? "" : "Again",
      percent: null, note: null}};
  }
});
"""


def _note(card: str) -> dict[str, str]:
    return REPORT if card.endswith("1") else ESSAY


def _side(card: str, back: bool = False, **fields) -> str:
    note = {**_note(card), **fields}
    if back:
        note["FrontSide"] = CardTemplate(_SAMPLE.templates[card][0]).render(note)
    return _SAMPLE.side(card, back, note)


def _run(card: str, steps: str, before: str = "", **fields) -> list:
    return run_page(LESSON_PAGE, _PLAY, before, _side(card, **fields), steps)


class TestTheFirstLook:
    """Rule 1: whoever opens a card knows what it is, what is asked, what to do."""

    @pytest.mark.parametrize("card", _CARDS)
    def test_the_card_says_it_all_at_once(self, card):
        (seen,) = _run(
            card,
            """out.push({kind: words(".lc-kind"), title: words("h1"), where: words(".lc-situation"),
              task: words(".lc-task"), said: words(".lc-said"), todo: all(".lc-todo li").length,
              sheet: words(".lc-sheet-of-task"), parts: all(".lc-parts li"),
              problems: words(".lc-problems")});""",
        )
        kind, task = card.split()
        note = _note(card)

        assert seen["kind"] == f"IELTS Writing · Task {task} · {kind}"
        assert seen["title"].startswith(note["Title"])
        # The note's own situation, then what this exercise makes of it.
        assert seen["where"].startswith(note["Context"])
        assert len(seen["where"]) > len(note["Context"]) + 30
        assert "About" in seen["task"] and "minutes" in seen["task"]
        assert len(seen["said"]) > 40 and seen["todo"] == 3
        for part in note["Prompt"].split(" || "):
            assert part in seen["sheet"]
        assert f"Writing Task {task}" in seen["sheet"]
        assert ("Visitors a year" in seen["sheet"]) is (task == "1")
        assert len(seen["parts"]) >= 2 and seen["problems"] == ""

    @pytest.mark.parametrize(
        ("card", "field", "value", "said"),
        [
            ("Plan 2", "Title", "", "The Title field is empty"),
            ("Plan 2", "Context", "", "The Context field is empty"),
            ("Plan 2", "Prompt", "", "The Prompt field is empty"),
            ("Plan 2", "Opening", "", "has no “## Plan 2”"),
            ("Plan 2", "Ideas", "## Body 1 | body", "“Body 1” has no plan: line"),
            ("Draft 2", "Ideas", "## Body 1 | body", "“Body 1” has no say: line"),
            ("Frame 2", "Sentences", "## A | body<br>say: b", "“A” has no frame: line"),
            ("Fix 2", "Sentences", "## A | body<br>weak: b", "“A” has no fix: line"),
            (
                "Draft 2",
                "Ideas",
                "## Body 1 | body<br>say: One, two, three.",
                "The parts add up to 3 words, and the task asks for at least 250",
            ),
            (
                "Fix 2",
                "Sentences",
                "## A | body<br>weak: It have.<br>fix: haves -&gt; has",
                "“A”: its weak: line does not say “haves”",
            ),
        ],
    )
    def test_a_note_that_lacks_something_says_what(self, card, field, value, said):
        (problems,) = _run(card, 'out.push(words(".lc-problems"));', **{field: value})

        assert said in problems

    def test_a_part_asked_to_be_shorter_counts_as_that_long(self):
        # words: is what the learner is told to write, whatever the teacher wrote.
        shorter = REPORT["Ideas"].replace("say: In 2010", "words: 20<br>say: In 2010")
        (problems,) = _run("Draft 1", 'out.push(words(".lc-problems"));', Ideas=shorter)

        assert "add up to 115 words" in problems and "at least 150" in problems


class TestTheOpening:
    def test_the_teacher_then_a_silence_then_the_first_part(self):
        heard, soon, question, focused = _run(
            "Plan 2",
            """hear(); out.push(clips()); out.push(words(".lc-soon"));
            pass(3000); out.push(words(".lc-question")); out.push(document.activeElement === box());""",
            _TEACHER,
        )

        assert heard == ["ielts-e0.mp3", "ielts-e1.mp3", "ielts-e2.mp3"]
        assert soon == "First paragraph in 3"
        assert question == "Introduction" and focused is True

    @pytest.mark.parametrize(
        ("card", "clips", "first"),
        [
            ("Frame 1", ["ielts-w3.mp3", "ielts-w4.mp3"], "First sentence in 3"),
            ("Fix 1", ["ielts-w5.mp3", "ielts-w6.mp3"], "First sentence in 3"),
            (
                "Draft 1",
                ["ielts-w7.mp3", "ielts-w8.mp3", "ielts-w9.mp3"],
                "First part in 3",
            ),
            ("Draft 2", ["ielts-e6.mp3", "ielts-e7.mp3"], "First paragraph in 3"),
        ],
    )
    def test_each_card_opens_with_its_own_words(self, card, clips, first):
        heard, soon = _run(
            card, 'hear(); out.push(clips()); out.push(words(".lc-soon"));'
        )

        assert heard == clips and soon == first

    def test_it_is_said_once_and_no_part_has_a_sound(self):
        played, asked = _run(
            "Plan 2",
            """open(); played = []; fill("topic, my view"); check(); next(); hear();
            click(".lc-parts .lc-row"); hear(); window.omniaReplay(); hear();
            out.push(clips()); out.push(ops().filter(function (o) { return o === "ask"; }).length);""",
            _TEACHER,
        )

        assert played == [] and asked == 2

    def test_enter_skips_it(self):
        (question,) = _run(
            "Plan 2",
            "pass(500); tell({type: 'enter'}); out.push(words('.lc-question'));",
            _TEACHER,
        )

        assert question == "Introduction"

    def test_with_no_audio_there_is_time_to_read_it(self):
        before, after, problems = _run(
            "Plan 2",
            """pass(8000); out.push(words(".lc-question")); pass(9000);
            out.push(words(".lc-question")); out.push(words(".lc-problems"));""",
            **{"Opening audio": ""},
        )

        assert (before, after) == ("", "Introduction")
        assert problems == "No audio yet (opening): make it with Smart Notes."


class TestTheQuestionStays:
    @pytest.mark.parametrize("card", _CARDS)
    def test_it_is_there_at_every_step_with_its_figure(self, card):
        seen = _run(
            card,
            """var sheet = function () { out.push(words(".lc-sheet-of-task")); };
            open(); sheet(); fill("My own words here."); check(); sheet(); next(); sheet();""",
            _TEACHER,
        )
        lead = _note(card)["Prompt"].split(" || ")[0]

        assert len(seen) == 3
        for sheet in seen:
            assert lead in sheet and ("Visitors a year" in sheet) is ("1" in card)

    def test_the_whole_view_shows_it_too_and_gives_the_figure_back(self):
        whole, again = _run(
            "Draft 1",
            """open(); fill("My own words here."); check(); click(".lc-fullb");
            out.push(document.querySelectorAll(".lc-pairs")[1].textContent);
            click(".lc-fullb"); out.push(words(".lc-sheet-of-task"));""",
        )

        assert "The line graph shows" in whole and "Visitors a year" in whole
        assert "Visitors a year" in again


class TestTheFigureLarge:
    _LARGE = 'document.querySelectorAll(".lc-large").length'

    def test_a_press_opens_it_over_the_card_and_esc_closes_only_that(self):
        opened, closed, kept, told = _run(
            "Draft 1",
            f"""open(); fill("Half a report"); click("#ie-d-figure");
            out.push([{self._LARGE}, words(".lc-large .lc-figure").indexOf("Visitors a year") >= 0]);
            var others = 0; document.addEventListener("keydown", function () {{ others += 1; }}, true);
            fire(document.body, "keydown", {{key: "Escape"}}); out.push([{self._LARGE}, others]);
            out.push([box().value, answers().length]);
            out.push(sent.filter(function (s) {{ return s[0] === "reading"; }}).map(function (s) {{ return s[1].on; }}));""",
            _TEACHER,
        )

        assert opened == [1, True] and closed == [0, 0]
        assert kept == ["Half a report", 0]
        assert told == [True, False], "nothing is timed or heard meanwhile"

    def test_its_button_does_the_same_and_one_thing_is_open_at_a_time(self):
        (large,) = _run(
            "Plan 1",
            f'open(); click(".lc-larger"); click(".lc-larger"); click(".lc-info"); out.push([{self._LARGE}, all(".lc-how").length]);',
        )

        assert large == [1, 1]

    def test_an_essay_has_no_figure_to_open(self):
        (found,) = _run("Plan 2", 'open(); out.push(all(".lc-larger").length);')

        assert found == 0


class TestAnswersAreWritten:
    def test_an_empty_box_is_never_an_answer_said_aloud(self):
        asked, verdict, given, tried = _run(
            "Plan 2",
            """open(); check(); out.push([words(".lc-turn .lc-go"), box().placeholder, answers().length]);
            check(); out.push(words(".lc-outcome")); out.push(answers()[0]); out.push(words(".lc-note"));""",
            _TEACHER,
        )

        assert asked == ["Skip", "No answer yet", 0]
        assert verdict == "✗ No answerAgain"
        assert given["aloud"] is False and given["text"] == ""
        assert tried.startswith("TryWrite three words")

    def test_neither_is_time_running_out_with_nothing_written(self):
        verdict, given = _run(
            "Plan 2",
            """open(); tell({type: "expire", index: 0, listened: false}); pass(10);
            out.push(words(".lc-outcome")); out.push(answers()[0].aloud);""",
            _TEACHER,
        )

        assert verdict == "✗ No answerAgain" and given is False

    def test_what_was_written_when_time_ran_out_is_handed_in(self):
        (given,) = _run(
            "Plan 2",
            """open(); fill("topic, my view"); tell({type: "expire", index: 0}); pass(10);
            out.push(answers()[0].text);""",
            _TEACHER,
        )

        assert given == "topic, my view"

    def test_enter_checks_a_sentence_and_shift_enter_does_not(self):
        (counts,) = _run(
            "Frame 2",
            """open(); fill("Admittedly, it is hard."); enter({shiftKey: true}); var c = [answers().length];
            pass(400); enter(); c.push(answers().length); out.push(c);""",
            _TEACHER,
        )

        assert counts == [0, 1]

    @pytest.mark.parametrize("key", ["ctrlKey", "metaKey"])
    def test_in_a_paragraph_enter_is_a_new_line_and_ctrl_enter_checks(self, key):
        (counts,) = _run(
            "Draft 2",
            """open(); fill("Cities change."); enter(); var c = [answers().length];
            pass(400); enter({KEY: true}); c.push(answers().length); out.push(c);""".replace(
                "KEY", key
            ),
            _TEACHER,
        )

        assert counts == [0, 1]

    def test_what_was_begun_is_still_there_after_looking_at_another_part(self):
        looked, back, count = _run(
            "Draft 2",
            """open(); fill("My first part."); check(); next(); fill("Admittedly, a ban");
            click(".lc-parts .lc-row"); out.push(words(".lc-label"));
            next(); out.push(box().value); out.push(words(".lc-written .lc-small"));""",
        )

        assert looked == "Paragraph 1 of 4 · Introduction"
        assert back == "Admittedly, a ban" and count.startswith("3 of about ")

    def test_draft_counts_its_words_and_shows_the_plan(self):
        before, after, plan = _run(
            "Draft 2",
            """open(); out.push(words(".lc-written .lc-small")); fill("Cities now close their centres.");
            out.push(words(".lc-written .lc-small")); out.push(all(".lc-right-side .lc-small").slice(0, 1));""",
        )

        assert before == "0 of about 40 words · Ctrl+Enter checks it"
        assert after.startswith("5 of about 40 words")
        assert plan == [
            "A plan to write from: Cities are shutting cars out; I think the gains are "
            "bigger than the losses."
        ]

    def test_paragraphs_are_shown_as_they_were_typed(self):
        given, mine, noted, back = run_page(
            LESSON_PAGE,
            _PLAY,
            _TEACHER,
            _side("Draft 2"),
            """open(); fill("  First  line.\\n\\n\\n\\nSecond line. "); check(); out.push(answers()[0].text);
            out.push([words(".lc-mine"), document.querySelector(".lc-mine").classList.contains("lc-lines")]);
            note(0, {heard: "First line.\\n\\nSecond line."}); out.push(words(".lc-mine"));""",
            _side("Draft 2", back=True),
            'out.push(words(".lc-mine"));',
        )

        assert given == noted == back == "First line.\n\nSecond line."
        assert mine == [given, True], "drawn line by line"

    def test_the_text_grows_at_the_left(self):
        (left,) = _run(
            "Draft 2",
            """open(); fill("My first part."); check(); next();
            out.push([all(".lc-so-far"), all(".lc-parts .lc-now")]);""",
        )

        assert left == [["My first part."], ["2 Body 1"]]


class TestVoiceAndAuto:
    def test_both_are_on_the_card_and_off(self):
        (switches,) = _run(
            "Draft 2",
            """out.push(document.querySelectorAll(".lc-switch").map(function (b) {
              return [b.textContent, b.getAttribute("aria-pressed"), b.classList.contains("lc-hide")]; }));""",
            _TEACHER,
        )

        assert switches == [["Voice", "false", False], ["Auto", "false", False]]

    def test_a_plan_said_aloud_counts_as_one_written(self):
        hears, meter, verdict, mine = _run(
            "Plan 2",
            """open(); tell({type: "listening", index: 0}); out.push(document.querySelectorAll(".lc-hears").length);
            tell({type: "speaking", index: 0}); out.push(words(".lc-meter-head"));
            tell({type: "mark", index: 0, right: false, heard: "gains are bigger", free: true, own: false,
              spoken: true, pending: true, ticks: [], grade: "", percent: null, note: null});
            out.push(words(".lc-outcome")); out.push(words(".lc-mine"));""",
            _TEACHER,
        )

        # No length is asked of it: a plan in ten words is no worse than one in thirty.
        assert hears == 1 and meter == "Listening0:00"
        assert verdict == "○ Handed inYour teacher is reading it"
        assert mine == "gains are bigger"

    def test_a_closed_microphone_asks_for_nothing_said(self):
        (tip,) = _run(
            "Plan 2",
            """open(); tell({type: "listening", index: 0}); tell({type: "deaf", index: 0});
            out.push(words(".lc-tip"));""",
            _TEACHER.replace("voice: false", "voice: true"),
        )

        assert tip == "The microphone is closed. Type your answer."


class TestWithTheMicrophoneInTheBoxsPlace:
    """Nothing the learner needs is only in the box: it is out of sight while it is heard."""

    _ON = 'document.querySelectorAll(".lc-switch")[0].getAttribute("aria-pressed")'
    _SEEN = """(function () { return document.querySelector(".lc-right-side").children.filter(function (n) {
      return !n.classList.contains("lc-hide") && !n.classList.contains("lc-turn"); }).map(function (n) { return n.textContent; }); })()"""

    @pytest.mark.parametrize(
        ("card", "said"),
        [
            ("Plan 1", "Say a few words, not whole sentences."),
            ("Frame 1", "Say the whole sentence."),
            ("Draft 1", "Say this part: about 20 words."),
            (
                "Fix 1",
                "Overall, the science museum is increased and the history museum is decreased.",
            ),
        ],
    )
    def test_what_the_box_says_is_above_it(self, card, said):
        off, on = (
            _run(
                card,
                f"open(); out.push({self._SEEN}); tell({{type: 'listening', index: 0}}); out.push({self._SEEN});",
                _TEACHER,
            )[0],
            _run(
                card,
                f"open(); tell({{type: 'listening', index: 0}}); out.push({self._SEEN});",
                _TEACHER.replace("voice: false", "voice: true"),
            )[0],
        )

        assert said not in off and said in on

    def test_the_sentence_is_said_corrected_and_the_switch_says_so_at_once(self):
        jobs = _run(
            "Fix 1",
            """open(); out.push(words(".lc-job")); click(".lc-switch", 0); out.push(words(".lc-job"));
            click(".lc-switch", 0); out.push(words(".lc-job"));""",
            _TEACHER.replace(
                "answer: function",
                '"switch": function (d) { return {ok: true, voice: d.on, auto: false}; }, answer: function',
            ),
        )

        typed = "Another student wrote this. Correct it, right in the box."
        assert jobs == [typed, "Another student wrote this. Say it corrected.", typed]


class TestWhatOmniaIsTold:
    @pytest.mark.parametrize(
        ("card", "role", "holds"),
        [
            ("Plan 1", "a plan in notes, not sentences", "60 against 160"),
            ("Frame 1", "one sentence", "more than tripling"),
            ("Fix 1", "correcting a sentence", "rised a lot"),
            ("Draft 1", "one part of the text", "160,000 people"),
        ],
    )
    def test_the_part_its_job_the_task_and_the_facts_of_a_figure_no_model_sees(
        self, card, role, holds
    ):
        (ideas,) = _run(card, "out.push(sent[0][1].ideas);", _TEACHER)

        for idea in ideas:
            assert idea["free"] and not idea["words"] and idea["answer"] == ""
            assert idea["role"] == f"IELTS Writing Task 1: {role}"
            assert len(idea["role"]) <= 60 and len(idea["question"]) < 1500
            assert "The line graph shows how many people" in idea["question"]
            assert "[[" not in idea["question"]
        assert any(holds in idea["question"] for idea in ideas)

    def test_each_role_has_its_three_checks(self):
        (one,) = _run(
            "Draft 1",
            "out.push(sent[0][1].ideas.map(function (i) { return i.checks; }));",
            _TEACHER,
        )
        (two,) = _run(
            "Draft 2",
            "out.push(sent[0][1].ideas.map(function (i) { return i.checks; }));",
            _TEACHER,
        )

        assert {len(checks) for checks in [*one, *two]} == {3}
        assert one[1] == [
            "Says it is the overall picture",
            "All the main features",
            "No figures",
        ]
        assert one[2] == one[3] and two[1] == two[2]
        assert two[0][1] == "Your answer is clear"

    def test_a_block_may_name_its_own_checks_and_fix_has_its_corrections(self):
        (own,) = _run("Frame 1", "out.push(sent[0][1].ideas[1].checks);", _TEACHER)
        (fixes,) = _run("Fix 1", "out.push(sent[0][1].ideas[0].checks);", _TEACHER)

        assert own == [
            "A verb of change",
            "How it changed",
            "Both figures with their years",
        ]
        assert fixes == [
            "is increased → grew: no “is” before a past verb",
            "and → whereas: it shows the contrast",
            "is decreased → declined",
        ]

    @pytest.mark.parametrize(
        ("label", "role"),
        [
            ("Introduction", 0),
            ("Overview", 1),
            ("Details 2", 2),
            ("The peak", 2),
            ("The peak | overview", 1),
        ],
    )
    def test_a_block_with_no_role_has_its_labels(self, label, role):
        ideas = f"## {label}<br>say: One."
        (checks,) = _run(
            "Draft 1",
            "out.push(sent[0][1].ideas[0].checks[2]);",
            _TEACHER,
            Ideas=ideas,
        )

        assert checks == ["Where and when", "No figures", "A linking word"][role]


class TestTheTeachersNote:
    def test_the_teachers_version_never_waits_for_the_note(self):
        verdict, model, later, rows, mine = _run(
            "Draft 2",
            """open(); fill("Cities change."); check(); out.push(words(".lc-outcome"));
            out.push(words(".lc-model .lc-strong")); note(0, {heard: "Cities change."});
            out.push(words(".lc-outcome")); out.push(all(".lc-note dt").concat(all(".lc-better strong")));
            out.push(words(".lc-mine"));""",
            _TEACHER,
        )

        assert verdict == "○ Handed inYour teacher is reading it"
        assert model.startswith("A growing number of cities no longer allow")
        assert later == "✓ Good answerGood · 3 of 3"
        assert rows == ["Good", "Fix", "Better", "in my own town"]
        assert mine == "Cities change.", "written, so no quotation marks"

    def test_plan_is_set_beside_the_teachers_plan(self):
        verdict, model, job = _run(
            "Plan 2",
            """open(); fill("topic, gains bigger"); check(); note(0); out.push(words(".lc-outcome"));
            out.push(words(".lc-model")); out.push(words(".lc-right-side"));""",
            _TEACHER,
        )

        assert verdict == "✓ A plan you can write fromGood · 3 of 3"
        assert model.startswith("The teacher’s plan Cities are shutting cars out")
        assert "This part’s job: Say what the question is about" in job

    def test_with_no_omnia_the_learner_ticks_and_the_card_says_what_to_press(self):
        first, ticked, end = _run(
            "Frame 2",
            """open(); fill("Although it is hard, I like it."); check();
            out.push([words(".lc-outcome"), signs()]); click(".lc-check", 0); click(".lc-check", 1);
            out.push([words(".lc-outcome"), signs()]); next();
            fill("Admittedly, some lose."); check(); [0, 1, 2].forEach(function (k) { click(".lc-check", k); });
            next(); out.push(words(".lc-score"));""",
        )

        assert first == ["○ Compare, then tick what yours does", ["○", "○", "○"]]
        assert ticked == ["◐ Nearly thereHard · 2 of 3", ["✓", "✓", "✗"]]
        assert end == "Hard:1 nearly there (A clear view) · 1 goodPress Hard"


class TestThePageCounts:
    """Facts nobody has to judge: with one of them the part is Hard at most, whoever ticks it."""

    _COPIED = "Nowadays more and more cities are closing their centres to private cars."

    def _facts(self, card: str, text: str, part: int = 0) -> list[str]:
        facts, given = _run(
            card,
            "open(); "
            + 'fill("x y z."); check(); next(); ' * part
            + f'fill({json.dumps(text)}); check(); out.push(all(".lc-fact")); '
            f"out.push(answers()[{part}]);",
            _TEACHER,
        )
        assert given["short"] is bool(facts)
        if facts:
            assert facts[-1].endswith("is Hard at most, whatever is ticked.")
        return facts[:-1]

    def test_words_copied_from_the_task(self):
        copied, short = self._facts(
            "Draft 2",
            self._COPIED,
        )

        assert copied == (
            "Copied from the task: “more and more cities are closing their centres to "
            "private cars”. Examiners do not count copied words."
        )
        assert short == "12 words. A part like this one has about 40."

    @pytest.mark.parametrize(
        ("tuning", "said"),
        [
            ("{}", [True, True]),
            ("{short: 0.2}", [True, False]),
            ("{copied: 1}", [False, True]),
        ],
    )
    def test_how_much_is_copied_or_short_is_the_note_types_to_say(self, tuning, said):
        (facts,) = _run(
            "Draft 2",
            f'open(); fill({json.dumps(self._COPIED)}); check(); out.push(all(".lc-fact"));',
            _TEACHER.replace("teacher: true,", f"teacher: true, tuning: {tuning},"),
        )

        text = " ".join(facts)
        assert ["Copied from the task" in text, "has about 40" in text] == said

    @pytest.mark.parametrize(
        "text",
        [
            # Names, years and a fixed phrase: nobody has other words for them.
            "The line graph shows how many people went to three different museums, year by year, "
            "over a period of fourteen years.",
            "More and more cities are closing their streets, and I think that it is right to do so.",
        ],
    )
    def test_a_run_that_is_less_than_most_of_it_is_left_alone(self, text):
        assert self._facts("Draft 1" if "graph" in text else "Draft 2", text)[:1] in (
            [],
            ["18 words. A part like this one has about 40."],
        )

    def test_not_those_the_teacher_keeps_too(self):
        """A place and its years cannot be said in other words."""
        text = (
            "The graph compares three museums in one city between 2010 and 2024, by the "
            "number of their visitors."
        )

        assert self._facts("Draft 1", text) == []

    def test_figures_in_an_overview_but_never_a_year(self):
        found = self._facts(
            "Draft 1",
            "Overall, from 2010 to 2024 science grew from 60,000 to 190,000, up 200%, "
            "while history fell and the toy museum hardly changed at all.",
            part=1,
        )

        assert found == [
            "Figures in it: 60,000, 190,000, 200%. Keep them for the details."
        ]

    @pytest.mark.parametrize(
        ("text", "figures"),
        [
            ("Of the 3 museums, 1 grew.", []),
            ("It fell by 3 million, or 5%.", ["3", "5%"]),
            ("In 2024, 25 were left.", ["25"]),
            (
                "People aged 18 to 25 spent most, the over-65s and the 65+ group least.",
                [],
            ),
            ("The 15-24 age group in all 12 countries lost.", []),
            ("The process has 12 stages over a 24-hour period, from 7:30 a.m.", []),
            ("The EU-27 and the G20 grew to 38 per cent.", ["38"]),
            ("Of the 160 seats, 45 were taken.", ["45"]),
        ],
    )
    def test_a_number_that_counts_things_is_no_figure(self, text, figures):
        (facts,) = _run(
            "Frame 1",
            f"""var idea = window.WritingLesson.read({{exercise: "frame", task: 1, card: "Frame 1"}}).ideas[0];
            out.push(window.WritingLesson.counted(idea, {json.dumps(text)}, "There are 160 seats.", "frame").facts);""",
        )

        assert facts == (
            [f"Figures in it: {', '.join(figures)}. Keep them for the details."]
            if figures
            else []
        )

    def test_the_checks_it_answers_are_told_with_it(self):
        copied, figures, neither = (
            _run(
                card,
                "open(); "
                + "fill('x y z.'); check(); next(); " * part
                + f"fill({json.dumps(text)}); check(); out.push(answers()[{part}].unmet);",
                _TEACHER,
            )[0]
            for card, part, text in (
                ("Draft 2", 0, self._COPIED),
                ("Draft 1", 1, "Overall, science rose to 190,000."),
                ("Draft 2", 0, "Cars are bad."),
            )
        )

        assert (copied, figures, neither) == ([0], [2], [])

    def test_the_learners_own_ticks_do_not_pass_it_either(self):
        verdicts = _run(
            "Draft 2",
            """open(); fill("Cars are bad."); check(); [0, 1, 2].forEach(function (k) { click(".lc-check", k); });
            out.push(words(".lc-outcome")); click(".lc-check", 0); click(".lc-check", 1); out.push(words(".lc-outcome"));""",
        )

        assert verdicts == [
            "◐ Nearly thereHard · 3 of 3",
            "✗ Not yetAgain · 1 of 3",
        ]

    def test_an_answer_said_aloud_is_counted_once_it_is_heard(self):
        said = """open(); tell({type: "mark", index: 0, right: false, heard: "Cars are bad.", free: true, own: false,
          spoken: true, pending: true, ticks: [], grade: "", percent: null, note: null});
          out.push(sent.filter(function (s) { return s[0] === "count"; }).map(function (s) { return s[1]; }));"""
        draft, plan = (_run(card, said, _TEACHER)[0] for card in ("Draft 2", "Plan 2"))

        assert draft == [{"card_id": 77, "index": 0, "short": True, "unmet": []}]
        assert plan == []

    def test_a_plan_is_not_counted(self):
        assert self._facts("Plan 2", "more and more cities are closing their") == []


class TestFix:
    def test_the_sentence_is_in_the_box_and_unchanged_is_no_answer(self):
        start, asked, verdict, given = _run(
            "Fix 1",
            """open(); out.push(box().value); check(); out.push([words(".lc-turn .lc-go"), answers().length]);
            check(); out.push(words(".lc-outcome")); out.push(answers()[0].text);""",
            _TEACHER,
        )

        assert start.startswith("Overall, the science museum is increased")
        assert asked == ["Skip: nothing changed", 0]
        assert verdict == "✗ Nothing changedAgain" and given == ""

    def test_the_pen_strikes_what_was_wrong_and_writes_what_is_right(self):
        gone, new, mine = _run(
            "Fix 1",
            """open(); fill("Overall, the science museum grew."); check(); note(0, {heard: "Overall, the science museum grew."});
            out.push(all(".lc-pen del")); out.push(all(".lc-pen ins")); out.push(words(".lc-mine"));""",
            _TEACHER,
        )

        assert gone == ["is increased", "and", "is decreased"]
        assert new == ["grew", "whereas", "declined"]
        assert mine == "Overall, the science museum grew."

    @pytest.mark.parametrize(
        ("weak", "fixes", "read", "checks"),
        [
            # Only the words that differ are struck.
            (
                "The museum rised a lot.",
                ["The museum -&gt; Visitor numbers at the museum"],
                "{The|Visitor numbers at the} museum rised a lot.",
                ["The museum → Visitor numbers at the museum"],
            ),
            # Two stretches of one mistake.
            (
                "It rose from 60 at 2010 to 190 at 2024.",
                ["at 2010 … at 2024 -&gt; in 2010 … in 2024"],
                "It rose from 60 {at|in} 2010 to 190 {at|in} 2024.",
                ["at 2010 … at 2024 → in 2010 … in 2024"],
            ),
            # A word is found whole, never inside another.
            (
                "That is at the top.",
                ["at -&gt; near"],
                "That is {at|near} the top.",
                ["at → near"],
            ),
            # The same word twice is corrected twice; an arrow of either kind.
            (
                "A visitor and a visitor.",
                ["visitor → guest", "visitor → friend | not twice"],
                "A {visitor|guest} and a {visitor|friend}.",
                ["visitor → guest", "visitor → friend: not twice"],
            ),
            # A word left out.
            ("They did went.", ["did went -&gt; went"], "They {did|} went.", None),
        ],
    )
    def test_where_the_pen_goes(self, weak, fixes, read, checks):
        (pen,) = _run(
            "Fix 1",
            """var idea = window.WritingLesson.read({exercise: "fix", task: 1, card: "Fix 1"}).ideas[0].pen;
            out.push({read: idea.pieces.map(function (p) { return p.text || "{" + p.del + "|" + p.ins + "}"; }).join(""),
              checks: idea.checks, lost: idea.lost});""",
            Sentences="<br>".join(
                ["## A | details", f"weak: {weak}", *(f"fix: {fix}" for fix in fixes)]
            ),
        )

        assert pen["lost"] == []
        if checks is None:
            assert pen["read"].replace("{did went|went}", "{did|} went") == read
        else:
            assert (pen["read"], pen["checks"]) == (read, checks)


class TestTheWholeText:
    def test_before_the_end_what_is_open_stays_hidden(self):
        (seen,) = _run(
            "Draft 2",
            """open(); fill("My first part."); check(); click(".lc-fullb");
            out.push(document.querySelector(".lc-whole").textContent);""",
        )

        assert "My first part." in seen and "A growing number of cities" in seen
        assert "Admittedly" not in seen and seen.count("Not answered yet") == 3

    def test_the_back_sets_each_part_beside_the_teachers_with_its_note(self):
        back = _side("Draft 2", back=True)
        score, total, own, other = run_page(
            LESSON_PAGE,
            _PLAY,
            _TEACHER,
            _side("Draft 2"),
            """open(); [0, 1, 2, 3].forEach(function (i) { fill("My words here."); check();
              note(i, i ? {} : {grade: "Hard", right: false, ticks: [true, true, false]}); next(); });""",
            back,
            """var rows = document.querySelectorAll(".lc-pairs");
            out.push(words(".lc-score")); out.push(rows[0].children[0].textContent);
            out.push([rows[1].children[0].textContent, rows[1].children[0].querySelectorAll(".lc-note dt").length]);
            out.push(rows[1].children[1].textContent);""",
        )

        assert score.startswith("Hard:1 nearly there (Introduction) · 3 good")
        assert score.endswith("The lowest paragraph grades the card")
        assert "Your essay has 12 words. The test asks for at least 250." in total
        assert own[1] == 2 and "Name one place." in own[0]
        assert "in my own town" in own[0] and "Name one place." not in other
        assert "A growing number of cities" in other

    def test_turned_over_early_it_keeps_what_was_begun(self):
        (body,) = run_page(
            LESSON_PAGE,
            _PLAY,
            _side("Draft 2"),
            'open(); fill("My first part."); check(); next(); fill("Admittedly, a ban");',
            _side("Draft 2", back=True),
            'out.push(document.querySelectorAll(".lc-pairs")[2].children[0].textContent);',
        )

        assert body == "Body 1Admittedly, a banBegun, not handed in"

    def test_pointing_at_a_part_shows_it_once_it_is_answered(self):
        early, late = _run(
            "Frame 1",
            """open(); var peek = function (n) { fire(n, "pointerenter", {pointerType: "mouse"}); out.push(words(".lc-peek")); };
            peek(document.querySelectorAll(".lc-parts li")[0]); fill("Overall, it grew."); check();
            peek(document.querySelector(".lc-parts .lc-row"));""",
        )

        assert early == "Answer it first."
        assert late.startswith("Overall, the science museum became the most popular")


class TestHowToStudyThis:
    @pytest.mark.parametrize("card", _CARDS)
    def test_every_card_has_its_own_five_sections(self, card):
        sections, text = _run(
            card, 'out.push(all("#lc-how h2")); out.push(words("#lc-how"));'
        )

        assert sections == [
            "What it trains",
            "How to do it",
            "If you miss it",
            "Away from the card",
            "Ready for the next step",
        ]
        assert len(text) < 1100

    def test_no_two_cards_say_the_same(self):
        texts = {_run(card, 'out.push(words("#lc-how"));')[0] for card in _CARDS}

        assert len(texts) == len(_CARDS)

    def test_esc_closes_it_and_leaves_the_box_as_it_was(self):
        (seen,) = _run(
            "Draft 2",
            """open(); fill("Half a para"); click(".lc-info"); fire(document.body, "keydown", {key: "Escape"});
            out.push([document.querySelectorAll(".lc-how").length, box().value, answers().length]);""",
            _TEACHER,
        )

        assert seen == [0, "Half a para", 0]


class TestTheTemplates:
    @pytest.mark.parametrize("card", _CARDS)
    def test_the_back_is_the_front_once_more_and_a_side_keeps_to_its_size(self, card):
        front, back = _SAMPLE.templates[card]

        assert back == '<div id="lc-back" hidden></div>\n{{FrontSide}}'
        assert len(front) < 144_000

    @pytest.mark.parametrize(("note", "task"), [(REPORT, 1), (ESSAY, 2)])
    def test_a_question_makes_the_four_cards_of_its_task(self, note, task):
        made = [c for c in _SAMPLE.templates if _SAMPLE.makes_card(c, note)]

        assert made == [f"{kind} {task}" for kind in _KINDS]

    def test_the_old_cards_of_an_installed_note_type_stay_off_these_notes(self):
        # They were made from Frame, Weak and Outline, which a lesson leaves empty.
        for note in (REPORT, ESSAY):
            assert not {"Frame", "Weak", "Outline", "ExamCard"} & set(note)
            assert set(note) <= {*_SAMPLE.note_type["fields"], "Tags"}


class TestWhatOpensWhat:
    @staticmethod
    def _setup():
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
        from tests.conftest import REPO_ROOT
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-writing")
        repo = FakeRepo()
        name = sample.note_type.name
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            name, sample.manifest.memory_stage
        )
        settings = MemoryStageSettings(**repo.raw_section("memory_stage"))
        templates = [t.name for t in sample.note_type.templates]
        return sample, settings.note_type_map().setup(name, templates, [])

    def test_each_exercise_opens_the_next_of_its_task(self):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        _sample, setup = self._setup()

        assert dict(UnlockChain.of(setup.templates).after) == {
            f"{later} {task}": f"{earlier} {task}"
            for task in (1, 2)
            for earlier, later in pairwise(_KINDS)
        }
        assert not any(spec.asks for spec in setup.templates.values())
        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85
        assert setup.daily_unlock_cap == 10

    def test_memory_stages_own_check_finds_nothing_wrong(self):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )

        sample, setup = self._setup()
        kind = sample.note_type
        model = NoteTypeModel(
            kind.name,
            tuple(kind.fields),
            tuple(TemplateFront(t.name, t.front, t.back) for t in kind.templates),
        )
        notes = [
            {name: note.get(name, "") for name in kind.fields}
            for note in (REPORT, ESSAY)
        ]

        assert SetupChecks(model, setup, notes).run() == []


class TestTheTeachersVoice:
    """The opening is the one thing said: a clip a sentence, in the teacher's voice."""

    @pytest.fixture(scope="class")
    def tool(self, tmp_path_factory):
        from tests.plugins.samples.library.test_ielts_speaking_cards import _compiled

        with _compiled("speaking-audio", tmp_path_factory) as compiled:
            yield compiled

    @staticmethod
    def _samples():
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from tests.conftest import REPO_ROOT

        catalog = SampleCatalog(REPO_ROOT / "docs" / "samples")
        return catalog.get("ielts-writing"), catalog.get("ielts-speaking")

    def test_the_tool_is_speakings_byte_for_byte(self):
        writing, speaking = self._samples()

        assert list(writing.tools) == ["speaking-audio"]
        assert writing.tools["speaking-audio"] == speaking.tools["speaking-audio"]

    @pytest.mark.parametrize("note", [REPORT, ESSAY], ids=["report", "essay"])
    def test_a_clip_for_each_sentence_and_one_voice(self, tool, note):
        writing, _speaking = self._samples()
        (row,) = writing.smart_notes_entry["fields"]
        said = tool.speech(row["tools"][0]["params"], note)

        assert row["field"] == "Opening audio" and row["applies_when"] == "Opening"
        assert len(said) == note["Opening audio"].count("<audio ")
        assert {voice for voice, _text in said} == {"en-GB-OliverNeural"}

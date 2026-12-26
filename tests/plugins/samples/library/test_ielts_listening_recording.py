"""An IELTS lesson's recording on its cards, first word to last (``recording.js``, ``listening.js``).

The narrator before the first idea, the silence and the ring after them, every idea from where the
last one ended, Dictation's sentence after its part, the whole conversation followed line by line;
and every form an audio field may have: a clip per line, one recording with its Cues, and what older
notes hold. Also our own exams, which a Script that opens with the narrator runs as the test does.
Run in node on the shared fake page; skips without node.
"""

from __future__ import annotations

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.listening_lesson import LESSON, clips

_SAMPLE = IeltsSample("ielts-listening")
#: The same lesson with its whole recording, as the shipped tool makes it: the situation, the task,
#: then every line, the linking ones too; and Dictation's own task before its sentences.
_WHOLE = {
    **LESSON,
    "Audio": clips("situation.mp3", "task.mp3", *(f"w{n}.mp3" for n in range(7))),
    "Echo audio": clips("write.mp3", "e0.mp3", "e1.mp3"),
}
#: A clip the learner recorded: no speech engine's.
_MINE = "ielts-private-told.mp3"
#: One recording of the same lesson, and when each of its lines starts.
_ONE = {
    **LESSON,
    "Audio": clips("whole.mp3"),
    "Cues": "n1@0 || n2@0:04 || 0.1@0:12 || 1.1@14.5 || 1.2@16 || 1s@17-18.5 || 2.1@22 || "
    "2.2@25 || 2s@26-28 || 2.3@30 || 3.1@32",
}

#: What was played, a clip made on the page (the silence, the ring) as its seconds.
_ORDER = """
function order() {
  return played.map(function (s) {
    return s.indexOf("data:") ? s : Math.round((atob(s.split(",")[1]).length - 44) / 800) / 10;
  }).filter(function (s) { return s !== 0.3; });   // the silence that wakes the headphones
}
function clipEnds() { document.getElementById("dynPlayer").onended(); }
function sounds() { fire(document.getElementById("dynPlayer"), "playing"); }
/* The clip cannot be played, at its own address nor from the root. */
function breaks() {
  document.getElementById("dynPlayer").onerror();
  document.getElementById("dynPlayer").onerror();
}
"""
#: Statements that write down which clips are given which sound (``dressed``), before the side runs.
_DRESSED = """
var dressed = [], sound = null;
Object.defineProperty(window, "LessonSound", {
  get: function () { return sound; },
  set: function (made) {
    made.dress = function (list) {
      dressed = list.map(function (one) { return [one.clip.file, one.how]; });
    };
    sound = made;
  },
});
"""


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    front = CardTemplate(_SAMPLE.templates[template][0]).render(fields)
    return _SAMPLE.side(template, True, {**fields, "FrontSide": front})


class TestTheNarratorOpensTheLesson:
    def test_situation_task_silence_ring_then_the_conversation_from_its_first_line(
        self,
    ):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            var at = [];
            function note() {
              var root = document.getElementById("lc").classList;
              at.push([text(".lc-who"), root.contains("lc-told-scene") ? "situation" :
                root.contains("lc-told-task") ? "task" : "", ops().length]);
            }
            clipEnds(); note();
            for (var i = 0; i < 5; i++) { clipEnds(); note(); }
            hear();
            out.push({order: order(), at: at, asked: ops()});
            """,
        )

        # The phone rings once: the note says that somebody phones. No time to read comes first.
        assert state["order"] == [
            "situation.mp3",
            "task.mp3",
            2.5,
            1.6,
            "w0.mp3",
            "w1.mp3",
            "w2.mp3",
        ]
        assert [(who, lit) for who, lit, _ops in state["at"]] == [
            ("Narrator", "situation"),
            ("Narrator", "task"),
            ("The recording starts now", ""),
            ("Phone", ""),
            ("Staff", ""),
            ("Staff", ""),
        ]
        # Omnia is asked to listen, or to count, only once the first idea has been heard.
        assert {ops for _who, _lit, ops in state["at"]} == {1}
        assert state["asked"] == ["begin", "ask"]

    def test_each_idea_starts_where_the_last_one_ended_and_the_last_line_is_heard(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            hear(); played = [];
            write("Lindqvist"); pass(500); click(".lc-go"); hear();
            var second = order(); played = [];
            click(".lc-tab", 2); hear();
            var third = order(); played = [];
            click(".lc-tab", 0); hear();
            out.push([second, third, order()]);
            """,
        )

        second, third, first_again = state
        assert second == ["w3.mp3", "w4.mp3"]
        # "Thursday suits me better" leads into Cost, so it is heard with it.
        assert third == ["w5.mp3", "w6.mp3"]
        # Back on the first idea in the same showing: from its first line, no narrator.
        assert first_again == ["w0.mp3", "w1.mp3", "w2.mp3"]

    @pytest.mark.parametrize(
        "skip", ['click(".lc-disc")', 'key("Enter")'], ids=["play control", "Enter"]
    )
    def test_the_play_control_or_enter_skips_to_the_conversation(self, skip):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            f"""
            clipEnds();
            fire(document.getElementById("dynPlayer"), "playing");
            pass(1000);
            var disc = document.querySelector(".lc-disc");
            var says = [disc.classList.contains("lc-skip"), disc.getAttribute("aria-label")];
            {skip};
            clipEnds();
            out.push({{order: order(), says: says, after: disc.classList.contains("lc-skip"),
                      lit: document.getElementById("lc").className, check: text(".lc-ask .lc-go")}});
            """,
        )

        assert state["says"] == [True, "Skip to the recording"]
        assert state["order"] == ["situation.mp3", 1.6, "w0.mp3"]
        assert not state["after"] and "lc-told" not in state["lit"]
        assert state["check"] == "Check"  # the press answered nothing

    def test_replayed_while_the_narrator_speaks_it_starts_over_and_later_it_does_not(
        self,
    ):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            clipEnds(); played = [];
            window.omniaReplay(); clipEnds();
            var early = order(); hear(); played = []; pass(1000);
            window.omniaReplay(); hear();
            out.push([early, order()]);
            """,
        )

        early, late = state
        assert early == ["situation.mp3", "task.mp3"]
        assert late == ["w0.mp3", "w1.mp3", "w2.mp3"]

    def test_the_notes_own_narrator_lines_count_and_a_scene_tag_wins_over_the_words(
        self,
    ):
        fields = {
            **_WHOLE,
            "Ideas": "narrator: You will hear a woman joining a class.<br>"
            + LESSON["Ideas"],
            "Audio": clips("told.mp3", *(f"w{n}.mp3" for n in range(7))),
            "Tags": "scene::room",
        }
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", fields),
            """
            clipEnds();
            var lit = document.getElementById("lc").className;
            hear();
            out.push([order(), lit, text(".lc-problems")]);
            """,
        )

        order, lit, problems = state
        assert order == ["told.mp3", 2.5, "w0.mp3", "w1.mp3", "w2.mp3"]  # no ring
        assert "lc-told-scene" in lit and problems == ""

    def test_the_idea_is_heard_from_when_the_conversation_starts(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            function hover() {
              var tab = document.querySelector(".lc-tab"), mouse = {pointerType: "mouse"};
              fire(tab, "pointerenter", mouse);
              var shown = text(".lc-peek");
              fire(tab, "pointerleave", mouse);
              return shown;
            }
            clipEnds(); sounds();
            var reading = hover();
            clipEnds(); clipEnds(); clipEnds(); sounds();
            out.push([reading, hover()]);
            """,
        )

        reading, talking = state
        assert reading == "Listen once first."
        assert "Bankside Sports Centre" in talking

    @pytest.mark.parametrize("told, hidden", [("told.mp3", False), (_MINE, True)])
    def test_a_narrator_made_by_a_speech_engine_is_said_so(self, told, hidden):
        """The learner's own recording of the talk does not hide who narrates it."""
        own = [f"ielts-private-w{n}.mp3" for n in range(7)]
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _back("Fill in", {**_WHOLE, "Audio": clips(told, told, *own)}),
            """
            out.push([document.getElementById("ie-ai").classList.contains("ie-hide")]);
            """,
        )

        assert state == [hidden]

    def test_an_idea_left_while_the_narrator_speaks_was_not_heard(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            var tab = document.querySelector(".lc-tab");
            clipEnds(); sounds();
            click(".lc-tab", 1); click(".lc-full");
            fire(tab, "pointerenter", {pointerType: "mouse"});
            out.push([text(".lc-peek")]);
            """,
        )

        assert state == ["Listen once first."]

    def test_on_the_back_a_line_is_found_without_the_narrator(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _back("Fill in", _WHOLE),
            """
            click(".lc-tab", 0); hear();
            var tab = order(); played = [];
            click(".lc-full"); played = [];
            click(".lc-part", 0); hear();
            var part = order(); played = [];
            click(".lc-disc"); hear();
            out.push([tab, part, order()]);
            """,
        )

        tab, part, whole = state
        assert tab == ["w0.mp3", "w1.mp3", "w2.mp3"]
        assert part == [f"w{n}.mp3" for n in range(7)]
        assert whole[:2] == ["situation.mp3", "task.mp3"] and whole[-1] == "w6.mp3"


class TestAClipThatCannotBePlayed:
    """One missing file never makes the lesson deaf: the next clip plays."""

    def test_the_narrators_are_passed_over_and_said_once(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            clipEnds(); breaks(); breaks();
            var asked = ops().length;
            hear();
            var first = order(), after = ops(); played = []; pass(1000);
            window.omniaReplay(); hear();
            var again = order(); played = []; pass(1000);
            click(".lc-full"); breaks(); breaks(); hear();
            out.push({first: first, asked: asked, after: after, again: again, whole: order(),
                      says: all(".lc-problems p")});
            """,
        )

        tried = ["situation.mp3", "/situation.mp3", "task.mp3", "/task.mp3", 2.5, 1.6]
        assert state["first"] == [*tried, "w0.mp3", "w1.mp3", "w2.mp3"]
        assert state["asked"] == 1 and state["after"] == ["begin", "ask"]
        assert state["again"] == ["w0.mp3", "w1.mp3", "w2.mp3"]
        assert state["whole"] == [*tried, *(f"w{n}.mp3" for n in range(7))]
        assert state["says"] == [
            "This audio cannot be played: situation.mp3",
            "This audio cannot be played: task.mp3",
        ]

    def test_the_line_with_the_answer_is_still_heard_before_it_is_asked(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _ORDER,
            _front("Fill in", _WHOLE),
            """
            for (var i = 0; i < 6; i++) clipEnds();
            var before = ops().length;
            breaks();
            out.push([order().slice(-3), before, ops(), (hear(), ops())]);
            """,
        )

        last, before, broken, heard = state
        assert last == ["w1.mp3", "/w1.mp3", "w2.mp3"]
        assert before == 1 and broken == ["begin"] and heard == ["begin", "ask"]


class TestWhoseVoiceIsDressed:
    """Which clip is given which sound; how it then sounds is ``sound.js``'s own."""

    def _dressed(self, card: str, fields: dict[str, str]) -> dict:
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _DRESSED,
            _front(card, fields),
            "pass(3000); hear(); out.push({dressed: dressed, order: order()});",
        )
        return state

    @pytest.mark.parametrize("card", ["Fill in", "Dictation"])
    def test_on_a_call_whoever_answers_it_and_nobody_else(self, card):
        # The staff speak first: they are at the other end. The narrator is in no list.
        assert self._dressed(card, _WHOLE)["dressed"] == [
            ["w0.mp3", "phone"],
            ["w1.mp3", "phone"],
            ["w2.mp3", ""],
            ["w3.mp3", ""],
            ["w4.mp3", "phone"],
            ["w5.mp3", ""],
            ["w6.mp3", "phone"],
        ]

    def test_in_a_room_everybody(self):
        dressed = self._dressed("Fill in", {**_WHOLE, "Tags": "scene::room"})["dressed"]

        assert [how for _file, how in dressed] == ["room"] * 7

    def test_in_our_own_exam_too_but_never_its_narrator(self):
        assert self._dressed("Exam", _EXAM)["dressed"] == [
            ["x3.mp3", "phone"],
            ["x4.mp3", ""],
        ]

    def test_an_older_notes_call_sounds_like_one_and_does_not_ring(self):
        # Its first lines have no sound: a ring would lead into the middle of the talk.
        state = self._dressed("Fill in", LESSON)

        assert state["order"] == ["ielts-a0.mp3", "ielts-a1.mp3"]
        assert [how for _file, how in state["dressed"]] == [
            "phone",
            "",
            "",
            "phone",
            "phone",
        ]

    def test_nor_does_it_ring_once_dictations_task_is_read_out(self):
        fields = {**LESSON, "Echo audio": _WHOLE["Echo audio"]}

        assert self._dressed("Dictation", fields)["order"] == [
            "write.mp3",
            2.5,
            "ielts-a0.mp3",
            "ielts-a1.mp3",
            1,
            "e0.mp3",
        ]

    def test_a_whole_talk_with_no_narrator_plays_whole(self):
        lines = clips(*(f"w{n}.mp3" for n in range(7)))
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", {**LESSON, "Audio": lines}),
            """
            pass(3000); hear();
            var first = order(); played = [];
            click(".lc-tab", 2); hear();
            out.push([first, order(), text(".lc-problems")]);
            """,
        )

        assert state == [["w0.mp3", "w1.mp3", "w2.mp3"], ["w5.mp3", "w6.mp3"], ""]


class TestDictationHearsTheConversationToo:
    def test_its_own_task_then_each_part_and_its_sentence_once_more(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Dictation", _WHOLE),
            """
            hear();
            var first = order(); played = [];
            click(".lc-disc"); hear();
            var again = order(); played = [];
            click(".lc-sentence", 1); hear();
            out.push([first, again, order(), text("#lc-task")]);
            """,
        )

        first, again, second, task = state
        # Fill in's task is not Dictation's: the sentences' own is read instead.
        assert first == [
            "situation.mp3",
            "write.mp3",
            2.5,
            1.6,
            "w0.mp3",
            "w1.mp3",
            "w2.mp3",
            1,
            "e0.mp3",
        ]
        assert again == ["e0.mp3"]  # what there is to write, as often as it takes
        # Cost has no sentence: its lines are heard with the last one that is asked.
        assert second == ["w3.mp3", "w4.mp3", "w5.mp3", "w6.mp3", 1, "e1.mp3"]
        assert task.startswith("Listen to the recording. After each part")

    @pytest.mark.parametrize(
        "echo", [("write.mp3",), ("write.mp3", "e0.mp3", "e1.mp3")], ids=len
    )
    def test_of_one_recording_the_narrators_fill_in_task_is_left_out(self, echo):
        fields = {**_ONE, "Echo audio": clips(*echo)}
        (order,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Dictation", fields),
            "hear(); out.push(order());",
        )

        assert order == [
            "whole.mp3#t=0,4",
            "write.mp3",
            2.5,
            1.6,
            "whole.mp3#t=12,22",
            1,
            "whole.mp3#t=17,18.5",
        ]


class TestTheFullConversation:
    _OPEN = 'click(".lc-full");'

    def test_it_plays_the_whole_recording_and_marks_the_line_being_said(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            self._OPEN,
            """
            var marked = [];
            for (var i = 0; i < 40 && document.getElementById("dynPlayer").onended; i++) {
              clipEnds();
              if (all(".lc-saying").length) marked.push(all(".lc-saying").join("|"));
            }
            out.push({order: order(), marked: marked, unheard: text(".lc-whole")});
            """,
        )

        assert state["order"][:3] == ["situation.mp3", "task.mp3", 2.5]
        assert [f"w{n}.mp3" for n in range(7)] == state["order"][4:]
        said = state["marked"]
        assert len(said) == 7 and "Bankside Sports Centre" in said[0]
        assert "suits me better" in said[5]
        assert "Thursday" not in said[5]  # not answered yet: hidden, heard or not
        assert "Listen once first." not in state["unheard"]

    def test_a_part_that_is_pressed_plays_on_from_there(self):
        (order,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _WHOLE),
            self._OPEN,
            'played = []; click(".lc-part", 1); hear(); out.push(order());',
        )

        assert order == ["w3.mp3", "w4.mp3", "w5.mp3", "w6.mp3"]

    def test_one_recording_plays_in_one_piece_after_the_narrator_and_is_followed(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _ONE),
            self._OPEN,
            """
            var media = document.getElementById("dynPlayer"), seen = [];
            media.duration = 36;
            clipEnds();
            [12.2, 16.5, 30.5, 33].forEach(function (t) {
              media.currentTime = t;
              fire(media, "timeupdate");
              seen.push(all(".lc-saying").join("|") + " / " + text(".lc-who"));
            });
            media.currentTime = 18;
            fire(media, "timeupdate");
            out.push({order: order(), seen: seen,
                      bar: document.querySelector(".lc-track i").style.width});
            """,
        )

        assert state["order"] == ["whole.mp3#t=0,12", "whole.mp3#t=12"]
        assert state["bar"] == "50%"  # 18 of the recording's 36 seconds
        assert [line.split(" / ")[1] for line in state["seen"]] == [
            "Staff",
            "Caller",
            "Caller",
            "Staff",
        ]
        assert "hello" in state["seen"][0] and "suits me" in state["seen"][2]


class TestOneRecordingWithACueForEachLine:
    def test_the_ideas_are_its_stretches_from_line_to_line(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Fill in", _ONE),
            """
            var media = document.getElementById("dynPlayer"), lit = [];
            clipEnds();
            [1, 5, 11].forEach(function (t) {
              media.currentTime = t;
              fire(media, "timeupdate");
              lit.push(document.getElementById("lc").className.replace(/.* /, ""));
            });
            hear(); var first = order(); played = [];
            click(".lc-tab", 1); hear(); click(".lc-tab", 2); hear();
            out.push([first, order(), lit, text(".lc-problems")]);
            """,
        )

        first, rest, lit, problems = state
        # The silence is in the recording, between the narrator and the first line.
        assert first == ["whole.mp3#t=0,12", "whole.mp3#t=12,22"]
        assert rest == ["whole.mp3#t=22,30", "whole.mp3#t=30"]
        assert lit == ["lc-told-scene", "lc-told-task", "lc-told-task"]
        assert problems == ""


#: An exam of our own: the narrator's three lines open its Script. Demo text, never shipped.
_EXAM = {
    "ID": "LX-90-1",
    "Kind": "exam",
    "Part": "1",
    "Title": "Booking a class",
    "Context": "A woman phones to book a class.",
    "Accent": "US",
    "Script": "N(f): You will hear a woman phoning. || N(f): First, look at question 1. || "
    "N(f): Now listen carefully. || A(m): Your name? || B(f): [Q1]Lindqvist.",
    "ExamCard": "8",
    "Sheet": "## 1 | form | Complete the form.<br>Name: {1}",
    "Answers": "Lindqvist",
    "Exam audio": clips(*(f"x{n}.mp3" for n in range(5))),
}


class TestOurOwnExam:
    _RUN = """
    clipEnds();
    var opening = [text("#ie-phase"), document.getElementById("ie-row").className,
                   document.getElementById("ie-exam").className];
    hear();
    var reading = text("#ie-phase"), opened = order();
    played = []; pass(30000); hear();
    out.push({opening: opening, opened: opened, reading: reading, order: order(),
              then: text("#ie-phase")});
    """

    def _run(self, fields: dict[str, str]) -> dict:
        (state,) = run_page(LESSON_PAGE, _ORDER, _front("Exam", fields), self._RUN)
        return state

    def test_the_narrator_then_the_time_to_read_then_now_listen_silence_and_the_talk(
        self,
    ):
        state = self._run(_EXAM)

        phase, situation, root = state["opening"]
        assert phase.startswith("The narrator") and "ie-hide" not in situation
        assert "ie-told" in root
        assert state["opened"] == ["x0.mp3", "x1.mp3"]
        assert state["reading"] == "Read the questions · 0:30"
        # One long ring, as in America.
        assert state["order"] == ["x2.mp3", 2.5, 2.1, "x3.mp3", "x4.mp3"]
        assert state["then"] == "Check your answers · 0:30"

    def test_one_recording_in_two_stretches_runs_the_same(self):
        state = self._run({**_EXAM, "Exam audio": clips("x.mp3#t=0,9", "x.mp3#t=9")})

        assert state["opened"] == ["x.mp3#t=0,9"]
        assert state["order"] == ["x.mp3#t=9"]

    def test_the_play_control_goes_on_to_the_questions_then_to_the_recording(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Exam", _EXAM),
            """
            clipEnds(); sounds(); pass(500);
            var first = text("#ie-play");
            click("#ie-play");
            var second = [text("#ie-play"), text("#ie-phase")];
            key("p");
            out.push([first, second, text("#ie-phase"), order()]);
            """,
        )

        assert state == [
            "Skip",
            ["▶ Play now", "Read the questions · 0:30"],
            "Listening: the recording plays once",
            ["x0.mp3", "x2.mp3"],
        ]

    def test_the_tap_that_lets_the_sound_start_does_not_skip_the_narrator(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            """
            var held = true, plays = Node.prototype.play;
            Node.prototype.play = function () {
              plays.call(this);
              return held ? {then: function (_, no) { no({name: "NotAllowedError"}); }} : null;
            };
            """,
            _front("Exam", _EXAM),
            """
            var marked = document.getElementById("ie-play").classList.contains("avTap");
            held = false;
            fire(document.body, "pointerdown");
            clipEnds(); sounds();
            click("#ie-play");
            var tapped = text("#ie-phase");
            pass(500); click("#ie-play");
            out.push([marked, tapped, text("#ie-phase")]);
            """,
        )

        marked, tapped, pressed = state
        assert marked and tapped.startswith("The narrator")
        assert pressed.startswith("Read the questions")

    def test_a_clip_that_is_missing_holds_nothing_back(self):
        (state,) = run_page(
            LESSON_PAGE,
            _ORDER,
            _front("Exam", _EXAM),
            """
            clipEnds(); breaks(); breaks();
            var reading = text("#ie-phase"), says = text("#ie-noaudio");
            var told = document.getElementById("ie-exam").classList.contains("ie-told");
            played = []; pass(30000);
            clipEnds(); clipEnds(); clipEnds(); clipEnds(); breaks(); hear();
            out.push([reading, says, told, order(), text("#ie-phase")]);
            """,
        )

        reading, says, told, order, then = state
        assert reading == "Read the questions · 0:30" and not told
        assert says == "This audio cannot be played: x1.mp3"
        assert order == ["x2.mp3", 2.5, 2.1, "x3.mp3", "/x3.mp3", "x4.mp3"]
        assert then == "Check your answers · 0:30"

    def test_an_exam_with_no_narrator_is_as_it_was(self):
        state = run_page(
            LESSON_PAGE,
            _ORDER,
            _front(
                "Exam",
                {
                    **_EXAM,
                    "Script": "A(m): Your name? || B(f): [Q1]Lindqvist.",
                    "Exam audio": clips("ielts-private-1.mp3"),
                },
            ),
            """
            var row = document.getElementById("ie-row").className, phase = text("#ie-phase");
            pass(30000); hear();
            out.push([phase, row, order()]);
            """,
        )

        assert state == [
            ["Read the questions · 0:30", "ie-row ie-hide", ["ielts-private-1.mp3"]]
        ]


#: Statements that push the clips each idea of the lesson plays.
_EACH_CLIPS = """
var heard = [];
for (var n = 0; n < 3; n++) {
  played = [];
  click(".lc-tab", n);
  hear();
  heard.push(clips());
}
out.push({heard: heard, problems: text(".lc-problems")});
"""


class TestTheAudioForms:
    """A field holds clips, or one recording whose Cues time the ideas."""

    def _heard(self, fields: dict[str, str], reps: int = 0) -> dict:
        (state,) = run_page(
            LESSON_PAGE,
            f"window.omniaCard = {{card_id: 4343, reps: {reps}}};",
            _front("Fill in", {**LESSON, **fields}),
            _EACH_CLIPS,
        )
        return state

    def test_one_recording_is_played_in_the_stretches_its_cues_time(self):
        state = self._heard(
            {
                "Audio": clips("part1.mp3"),
                "Cues": "1@00:03-00:08.5 || 1s@00:05-00:07 || 2@00:09-00:15 || 3@1:01-1:06",
            }
        )

        assert state["heard"] == [
            ["part1.mp3#t=3,8.5"],
            ["part1.mp3#t=9,15"],
            ["part1.mp3#t=61,66"],
        ]

    def test_dictation_takes_the_sentences_times_from_the_recording(self):
        fields = {
            **LESSON,
            "Audio": clips("part1.mp3"),
            "Cues": "1@3-8 || 1s@5-7 || 2@9-15 || 2s@11-14 || 3@61-66",
        }
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", fields),
            'pass(3000); hear(); click(".lc-sentence", 1); hear(); out.push(clips());',
        )

        # Each part, then its sentence; what follows the last sentence asked closes the second.
        assert state == [
            "part1.mp3#t=3,8",
            "part1.mp3#t=5,7",
            "part1.mp3#t=9,15",
            "part1.mp3#t=61,66",
            "part1.mp3#t=11,14",
        ]

    def test_one_clip_per_idea_reads_too(self):
        state = self._heard({"Audio": clips("i0.mp3", "i1.mp3", "i2.mp3")})

        assert state["heard"] == [["i0.mp3"], ["i1.mp3"], ["i2.mp3"]]

    def test_a_count_that_fits_neither_is_told_and_nothing_plays(self):
        state = self._heard({"Audio": clips("i0.mp3", "i1.mp3")})

        assert state["heard"] == [[], [], []]
        assert "It holds 2 clips for 9 lines" in state["problems"]

    def test_a_note_with_no_audio_says_to_make_it(self):
        state = self._heard({"Audio": ""})

        assert state["problems"] == "No audio yet: make it with Smart Notes."

    @pytest.mark.parametrize(
        ("reps", "first"),
        [(0, "a"), (2, "a"), (3, "a"), (4, "b"), (5, "c"), (6, "a")],
    )
    def test_after_three_showings_the_accents_take_turns(self, reps, first):
        fields = {
            f"Audio{suffix}": clips(*(f"{letter}{n}.mp3" for n in range(3)))
            for suffix, letter in (("", "a"), (" 2", "b"), (" 3", "c"))
        }

        assert self._heard(fields, reps)["heard"][0] == [f"{first}0.mp3"]

    def test_a_file_that_cannot_be_played_does_not_hold_the_idea_back(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _front("Fill in", LESSON),
            """
            pass(3000);
            var media = document.getElementById("dynPlayer");
            media.onended();              // the silence that wakes the headphones
            media.onerror(); media.onerror();
            var before = ops();
            media.onended();              // the next clip was heard
            out.push({before: before, after: ops(), says: text(".lc-problems"), clips: clips()});
            """,
        )

        assert state["clips"] == ["ielts-a0.mp3", "/ielts-a0.mp3", "ielts-a1.mp3"]
        assert state["before"] == ["begin"] and state["after"] == ["begin", "ask"]
        assert state["says"] == "This audio cannot be played: ielts-a0.mp3"

    def test_a_sound_blocked_until_a_tap_starts_with_it_and_plays_on(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", LESSON),
            """
            pass(3000);
            function icon() { return document.querySelector(".lc-disc").classList.contains("lc-on"); }
            var waiting = icon(), media = document.getElementById("dynPlayer");
            media.onended();
            fire(media, "playing");       // the tap let it sound
            var sounds = icon();
            click(".lc-disc");            // the same tap reaches the button
            var still = icon();
            pass(1000);
            click(".lc-disc");
            out.push([waiting, sounds, still, icon()]);
            """,
        )

        assert state == [False, True, True, False]

    def test_an_accent_not_made_yet_leaves_the_first(self):
        assert self._heard({}, reps=4)["heard"][0] == ["ielts-a0.mp3", "ielts-a1.mp3"]

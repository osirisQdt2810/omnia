"""The IELTS Speaking Exam's own script, run in node on the shared fake page, and what Install
sets up for the whole note type.

Each test of the Exam renders a side with an invented note's fields, as Anki would, builds it
under ``#qa``, runs its scripts, then plays the learner: listening, keys, taps, a flip (the back
rendered into the same page, which keeps what the front left on ``window``). ``played`` records
what the shared player was asked to play; ``calls`` every ``pycmd``; the timers run only when a
test runs them, and ``clock`` is the page's time. The nine lesson cards are in
``test_ielts_speaking_lessons.py``. Skips without node.
"""

from __future__ import annotations

import json
import logging
import re
from contextlib import contextmanager

import pytest

from omnia.core.intelligence.providers.tts.edge.more_voices import MORE_VOICES
from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page
from tests.plugins.samples.library.speaking_lesson import THEME, TOPIC

_SAMPLE = IeltsSample("ielts-speaking")
_CARD = 4545


def _clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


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


def _note(fields: dict[str, str]) -> dict[str, str]:
    """``fields`` as a whole note of the note type (every other field empty)."""
    return {name: fields.get(name, "") for name in _SAMPLE.note_type["fields"]}


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, True, fields)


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
    """The Exam's own script, on its two sides; the lesson cards' is in the shared blocks."""

    def test_both_sides_of_the_exam_read_the_fields_the_same_way(self):
        assert set(_SAMPLE.copies("ielts-speaking")) == {"Exam front", "Exam back"}

    def test_no_card_steps_through_an_answer_any_more(self):
        assert _SAMPLE.copies("ielts-step") == {}
        assert all("data-omnia-step" not in side for side in _SAMPLE.sides().values())

    def test_no_card_reads_a_question_paper(self):
        for name in ("ielts-markup", "ielts-paper", "ielts-paper-css"):
            assert _SAMPLE.copies(name) == {}, name

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    def test_the_exam_keeps_conversation_views_slot_in_its_top_row(self):
        for side in ("Exam front", "Exam back"):
            top = re.search(
                r'<div class="ie-top">(.*?)</div>', _SAMPLE.sides()[side], re.S
            )
            assert top and top.group(1).rstrip().endswith(
                '<span class="omnia-slot" data-omnia="thread_view"></span>'
            ), side

    def test_an_exam_note_gets_only_its_exam_card(self):
        assert [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)] == [
            "Exam"
        ]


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

    def test_no_card_is_asked_by_memory_stages(self):
        # A lesson card asks its own questions and tells Omnia of each answer.
        assert not any(spec.asks for spec in _setup().templates.values())

    def test_each_card_opens_the_next_and_part_3_waits_for_part_2(self):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        assert dict(UnlockChain.of(_setup().templates).after) == {
            "Shadow 1": "Ask 1",
            "Talk 1": "Shadow 1",
            "Shadow 2": "Ask 2",
            "Talk 2": "Shadow 2",
            "Ask 3": "Ask 2",
            "Shadow 3": "Ask 3",
            "Talk 3": "Shadow 3",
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
        notes = [_note(TOPIC), _note(THEME), _note(_EXAM)]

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

    _LESSONS = tuple(
        f"{card} {part}" for part in (1, 2, 3) for card in ("Ask", "Shadow", "Talk")
    )
    _CARDS = (*_LESSONS, "Exam")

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

    @pytest.mark.parametrize(
        ("card", "share", "grade"),
        [
            ("Ask 1", 1.0, "Good"),
            ("Ask 2", 2 / 3, "Hard"),
            ("Talk 3", 1 / 3, "Again"),
            ("Talk 2", 3 / 4, "Hard"),
            ("Shadow 1", 0.95, "Good"),
            ("Shadow 1", 0.8, "Hard"),
            ("Shadow 3", 0.6, "Again"),
        ],
    )
    def test_ticks_and_words_said_again_are_graded_by_each_cards_bands(
        self, card, share, grade
    ):
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands

        bands = ChoiceBands.from_settings(
            self._settings("answer_grading").for_note_type(77, card)
        )

        assert str(EASE_NAMES[bands.ease_for(share)]) == grade

    def test_voice_answer_hears_every_lesson_card_never_the_exam(self):
        settings = self._settings("voice_answer")

        assert self._on("voice_answer") == list(self._LESSONS)
        for card in self._LESSONS:
            scope = settings.for_note_type(77, card)
            # A thinking pause: longer than Omnia's own, and longer in Parts 2 and 3. The two-
            # minute talk has its own clock, so nothing but the card ends it.
            assert scope.mode == ("manual" if card == "Talk 2" else "auto")
            if card != "Talk 2":
                assert scope.start_timeout_seconds == 15
                assert scope.max_duration_seconds == 90
                patient = card in ("Ask 2", "Ask 3", "Talk 3")
                assert scope.end_silence_seconds == (3 if patient else 2)
            # No key to compare with: no spoken verdict, nothing said over, no early end.
            assert not scope.say_verdict and not scope.grade_from_coverage
            assert not scope.move_on_when_right and not scope.say_again_when_wrong

    def test_auto_flip_is_set_up_but_off_until_the_card_says_so(self):
        settings = self._settings("auto_flip")

        assert self._on("auto_flip") == []
        ask, shadow = (
            settings.for_note_type(77, card) for card in ("Ask 1", "Shadow 1")
        )
        assert (ask.delay_question_seconds, ask.delay_answer_seconds) == (90, 20)
        assert (shadow.delay_question_seconds, shadow.delay_answer_seconds) == (60, 10)

    def test_audio_speed_leaves_the_exam_at_the_tests_speed(self):
        assert self._on("audio_speed") == list(self._LESSONS)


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

    def test_the_lesson_and_its_teacher_are_on_when_it_is_installed(self):
        walk, teacher = map(self._declared, ("lesson_walk", "teacher_note"))
        assert walk.default_on and teacher.default_on
        # A Part 2 talk under half of its two minutes is short.
        assert dict(walk.note_type) == {"enabled": True, "short_share": 0.5}
        assert dict(teacher.note_type) == {"enabled": True}

    def test_conversation_view_reads_an_exam_as_a_mock_with_its_rubric(self):
        from omnia.plugins.samples.sample.shared_features.conversation_view.sources import (
            SourcePicker,
        )
        from omnia.plugins.samples.sample.shared_features.conversation_view.spec import (
            ThreadSpec,
        )

        class _Entry:
            pass

        entry = _Entry()
        for key, value in self._declared("thread_view").note_type.items():
            setattr(entry, key, value)
        spec = ThreadSpec().with_fields(entry)
        exam = spec.read(1, ["topic::speaking"], _note(_EXAM))

        assert exam.mock and len(exam.rubric) == 4 and len(exam.follow_ups) == 5
        assert exam.has_conversation and SourcePicker().for_note(exam) is not None


@contextmanager
def _compiled(name: str, folders):
    """The sample's tool ``name`` as an installed copy is loaded, registered meanwhile."""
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

    loader = UserToolLoader(UserToolStore(folders.mktemp("tools")))
    compiled = loader.compile_tool(UserToolSource.parse(name, _sample().tools[name]))
    register_tool(compiled.name)(compiled)
    yield compiled
    unregister_tool(compiled.name)


class TestTheDialogueAudioCopy:
    """C4L: a sample's tool cannot be borrowed from another, so Speaking ships Listening's
    ``dialogue-audio`` byte for byte (installed side by side, the same file is left alone), and
    its Prompt audio row speaks an Exam's questions, or a question, in the examiner's voice.
    """

    @pytest.fixture(scope="class")
    def tool(self, tmp_path_factory):
        with _compiled("dialogue-audio", tmp_path_factory) as compiled:
            yield compiled

    @pytest.fixture(scope="class")
    def lesson_tool(self, tmp_path_factory):
        with _compiled("speaking-audio", tmp_path_factory) as compiled:
            yield compiled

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

        assert list(_sample().tools) == ["dialogue-audio", "speaking-audio"]
        assert _sample().tools["dialogue-audio"] == listening.tools["dialogue-audio"]

    def test_the_exam_rows_speak_through_the_tools(self, rules):
        rows = {row["field"]: row for row in _sample().smart_notes_entry["fields"]}

        assert [t["params"] for t in rows["Prompt audio"]["tools"]] == [
            {
                "mode": "labelled",
                "provider": "edge_tts",
                "source_field": "FollowUps",
                "when_field": "ExamCard",
            },
        ]
        # By the lessons' tool: an update keeps the voice stored on a row, which would then be
        # the examiner's own; a tool's voice is an option of the tool.
        (parts,) = rows["Parts audio"]["tools"]
        assert parts["tool"] == "user:speaking-audio"
        assert (parts["params"]["mode"], parts["params"]["source_field"]) == (
            "parts",
            "Parts",
        )
        assert not any(row["overwrite"] for row in rows.values())

    def test_no_rule_names_a_missing_field_and_each_waits_for_its_words(self, rules):
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            blocking_prerequisites,
            rule_prerequisites,
        )

        fields = set(_SAMPLE.note_type["fields"])
        for rule in rules.values():
            named = {rule.target_field, *(n for n, _k in rule_prerequisites(rule))}
            assert named <= fields, rule.target_field
        assert {f: sorted(blocking_prerequisites(r)) for f, r in rules.items()} == {
            "Opening audio": ["Opening"],
            "Question audio": ["Ideas"],
            "Model audio": ["Ideas"],
            "Question audio 3": ["Ideas 3"],
            "Model audio 3": ["Ideas 3"],
            "Prompt audio": [],
            "Parts audio": ["Parts"],
        }

    @pytest.mark.parametrize(
        ("fields", "made"),
        [
            (_EXAM, ["Prompt audio"]),
            (_EXAM_MODELS, ["Prompt audio", "Parts audio"]),
            (TOPIC, ["Opening audio", "Question audio", "Model audio"]),
            (
                THEME,
                [
                    "Opening audio",
                    "Question audio",
                    "Model audio",
                    "Question audio 3",
                    "Model audio 3",
                ],
            ),
        ],
    )
    def test_a_note_gets_the_audio_it_has_words_for_and_is_blocked_on_none(
        self, tool, lesson_tool, rules, fields, made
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
        ],
    )
    def test_the_examiner_asks_an_exams_questions(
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
        assert speech.said == [(_EXAMINER, text) for text in said]


class TestTheLessonsVoices:
    """The lesson's audio: one clip for each thing the cards count, each in its own voice."""

    @pytest.fixture(scope="class")
    def tool(self, tmp_path_factory):
        with _compiled("speaking-audio", tmp_path_factory) as compiled:
            yield compiled

    def _said(self, tool, mode, source, fields) -> list[tuple[str, str]]:
        params = {"mode": mode, "source_field": source}
        return tool.speech(params, _note(fields))

    @pytest.mark.parametrize("fields", [TOPIC, THEME], ids=["topic", "theme"])
    def test_there_is_a_clip_for_each_line_the_cards_wait_for(self, tool, fields):
        rows = {
            row["field"]: row["tools"][0]["params"]
            for row in _sample().smart_notes_entry["fields"]
            if row["tools"][0]["tool"] == "user:speaking-audio"
        }

        for field, params in rows.items():
            if fields.get(params["source_field"]):
                said = tool.speech(params, _note(fields))
                assert len(said) == fields[field].count("<audio "), field

    def test_no_two_roles_of_a_card_have_one_voice_and_each_is_offered(self, tool):
        """A learner must never hear the examiner answer her own question."""
        lesson = tool.params_model()
        roles = {lesson.examiner, lesson.teacher, lesson.speaker}

        assert len(roles) == 3 and roles <= {voice.voice for voice in MORE_VOICES}
        # One examiner throughout: the Exam's is the lessons' (TestTheDialogueAudioCopy).
        assert lesson.examiner == _EXAMINER

    def test_an_exams_answers_are_the_strong_speakers_one_clip_a_part(self, tool):
        said = self._said(
            tool, "parts", "Parts", {"Parts": "I do. || <b>It</b> depends. ||"}
        )

        assert said == [
            ("en-US-AvaNeural", "I do."),
            ("en-US-AvaNeural", "It depends."),
        ]

    def test_after_an_update_the_voice_an_older_row_kept_is_not_used(
        self, tool, tmp_path
    ):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesSettings,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolContext
        from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
            GenerationPipeline,
        )
        from omnia.plugins.samples.library.install.smart_notes_entry import (
            SmartNotesEntryMerge,
        )

        old = {
            "field": "Parts audio",
            "type": "tts",
            "audio_split": "items",
            "audio_tag": "html5",
            "provider": "edge_tts",
            "voice": _EXAMINER,
            "tools": [{"tool": "ai", "params": {}}],
        }
        stored = {"note_types": [{"note_type": "Speaking", "fields": [old]}]}
        merge = SmartNotesEntryMerge(_sample().smart_notes_entry)
        settings = SmartNotesSettings.parse_obj(merge.merge(stored, "Speaking").blob)
        (row,) = [f for f in settings.note_types[0].fields if f.field == "Parts audio"]
        speech = _Speech()
        ctx = ToolContext(
            providers=_Providers(speech),
            detector=None,
            logger=logging.getLogger("test"),
            media_dir=lambda: str(tmp_path),
        )

        made = GenerationPipeline(ctx).run(
            compile_field_rule(row, ""), _note({"Parts": "I do. || It depends."})
        )

        assert row.voice == _EXAMINER
        assert made.produced.kind == "text"
        assert made.produced.text.count("<audio ") == 2
        assert {voice for voice, _text in speech.said} == {"en-US-AvaNeural"}

    def test_the_examiner_opens_and_the_teacher_opens_shadow(self, tool):
        said = self._said(tool, "openings", "Opening", TOPIC)

        assert said[0] == (_EXAMINER, "Good morning. I'm your examiner today.")
        assert [voice for voice, _text in said] == [
            *[_EXAMINER] * 3,
            *["en-GB-OliverNeural"] * 2,
            *[_EXAMINER] * 2,
        ]

    def test_a_question_comes_with_the_line_that_leads_to_it(self, tool):
        ideas = TOPIC["Ideas"].replace(
            "instrument?<br>", "instrument?<br>link: I see.<br>"
        )
        said = self._said(tool, "questions", "Ideas", {"Ideas": ideas})

        assert said[0] == (_EXAMINER, "What kind of music do you listen to?")
        assert said[1] == (_EXAMINER, "I see. Can you play an instrument?")

    def test_an_answer_is_said_without_its_marks(self, tool):
        said = self._said(tool, "answers", "Ideas", TOPIC)

        assert said[2][0] == "en-US-AvaNeural"
        assert said[2][1].startswith("I love them. There's nothing like hearing")
        assert not any("[" in text for _voice, text in said)

    @pytest.mark.parametrize(
        ("mode", "ideas"),
        [
            ("answers", "## A | One?<br>say: Yes.<br>## B | Two?"),
            ("questions", "## A | One?<br>## B<br>say: Yes."),
            ("songs", "## A | One?"),
        ],
    )
    def test_a_clip_that_would_be_missing_stops_the_row(self, tool, mode, ideas):
        from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError

        with pytest.raises(ToolError):
            self._said(tool, mode, "Ideas", {"Ideas": ideas})

    def test_the_same_words_are_made_once_for_every_note(self, tool, tmp_path):
        from omnia.plugins.intelligence.smart_notes.engine.tools import (
            ToolContext,
            ToolRequest,
        )

        speech = _Speech()
        ctx = ToolContext(
            providers=_Providers(speech),
            detector=None,
            logger=logging.getLogger("test"),
            media_dir=lambda: str(tmp_path),
        )
        request = ToolRequest(
            rule=None,
            params={"mode": "openings", "source_field": "Opening"},
            fields=_note(TOPIC),
        )

        made = tool().run(request, ctx)

        assert made.result.text.count("<audio ") == 7
        assert len(speech.said) == 5  # Talk 1 greets as Ask 1 does
        assert len(list(tmp_path.iterdir())) == 5
        assert all(
            re.fullmatch(r"ielts-[0-9a-f]{12}\.mp3", f.name) for f in tmp_path.iterdir()
        )


#: The examiner's voice, a woman's: she is drawn as one.
_EXAMINER = "en-GB-HollieNeural"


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

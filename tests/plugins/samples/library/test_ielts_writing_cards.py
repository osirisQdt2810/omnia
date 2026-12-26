"""IELTS Writing's Exam card, run in node on the shared fake page, and what Install presets.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: writing in the box, keys, taps, a flip (the back
rendered into the same page, which keeps what the front left on ``window``). ``calls`` records
every ``pycmd``; the timers run only when a test runs them, and ``clock`` is the page's time.
The Exam grades no free text: its back reports the learner's own ratings. The lesson cards are
in ``test_ielts_writing_lessons.py``. Skips without node.
"""

from __future__ import annotations

import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page

_SAMPLE = IeltsSample("ielts-writing")
_CARD = 4444
_CHART = '<svg viewBox="0 0 100 40"><text x="5" y="20">daily hires</text></svg>'
#: Notes of version 1, which keep the cards they have: a frame note and a model note.
_FRAME = {
    "ID": "W1-F-901",
    "Kind": "frame",
    "Task": "1",
    "Frame": "The number of [what] rose, from [A] to [B].",
    "Ask": "Bicycles hired per day in a town.",
    "Figure": _CHART,
    "Model": "The number of bicycles hired each day rose, from 300 to 900.",
    "Weak": "The bicycles hired is increase.",
    "Fixed": "The number of bicycles hired increased.",
    "Fixes": "is increase → increased (past tense)",
}
_MODEL = {
    "ID": "W1-M-91",
    "Kind": "model",
    "Task": "1",
    "Figure": _CHART,
    "Prompt": "The graph shows how many bicycles were hired per day in two towns.",
    "Outline": "Intro: what it shows || Overview: both rose",
    "Parts": "The graph compares two towns. || Overall, hiring rose in both.",
}
_RUBRIC = (
    "Task response :: answers part of the task :: answers all of it, a clear position :: "
    "a fully developed position || Coherence :: some linking :: clear paragraphs :: ideas "
    "flow with ease || Vocabulary :: enough words :: some less common words :: a wide, "
    "precise range || Grammar :: simple and some complex :: many error-free sentences :: "
    "most sentences error-free"
)
#: An exam note: its Exam card, a Task 2 with a short model and the rubric.
_EXAM = {
    "ID": "WX-90-2",
    "Kind": "exam",
    "Task": "2",
    "Type": "opinion",
    "Prompt": "Some people think every town should close its centre to private cars. To what "
    "extent do you agree or disagree? Write at least 250 words.",
    "Parts": "A first paragraph of the model. || A second paragraph of the model.",
    "ExamCard": "40",
    "Test": "WX-90",
    "Words": "250",
    "ModelBand": "8",
    "ModelNote": "A clear position, kept to the end.",
    "Rubric": _RUBRIC,
    "Source": "original",
    "Tags": "topic::writing::t2::opinion",
}


def _note(fields: dict[str, str]) -> dict[str, str]:
    """``fields`` as a whole note of the note type (every other field empty)."""
    return {name: fields.get(name, "") for name in _SAMPLE.note_type["fields"]}


def _words(n: int) -> str:
    return " ".join(f"word{i}" for i in range(n))


def _card(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD}, reps: {reps}}};"


def _replying(ease: int) -> str:
    """A pycmd that records the call and answers as Answer Grading does when it grades."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); "
        f"if (cb) {{ cb({{ok: true, ease: {ease}}}); }} }};"
    )


_NO_OMNIA = "pycmd = undefined;"
#: The learner at the writing box: typing into it, and keys pressed in it.
_BOX = """
function box() { return document.getElementById("ie-box"); }
function write(text) { var b = box(); b.value = text; fire(b, "input"); }
function press(k, extra) {
  var prevented = false;
  fire(box(), "keydown", Object.assign({key: k, preventDefault: function () {
    prevented = true; }}, extra || {}));
  return prevented;
}
function hidden(id) { return document.getElementById(id).classList.contains("ie-hide"); }
function reports() { return calls.filter(function (c) { return c !== "ans"; }); }
"""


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


def _scores(messages: list[str]) -> list[tuple[int, int]]:
    return [(s.correct, s.total) for s in map(_score, messages)]


def _sample():
    from omnia.plugins.samples.library.catalog import SampleCatalog

    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-writing")


class TestExamFront:
    def test_it_lays_out_the_task_and_the_answer_box_on_the_clock(self):
        (state,) = run_page(
            _card(),
            _front("Exam", _EXAM),
            """
            out.push({clock: text("#ie-clock"), words: text("#ie-words"),
                      finish: text("#ie-finish"), tabs: all(".ie-tab"),
                      on: document.getElementById("ie-exam").className,
                      left: text("#ie-left"), right: !!document.querySelector(
                        "#ie-right textarea"), card: text("#ie-exam"),
                      type: text("#ie-type")});
            """,
        )

        assert state["clock"] == "⏱ 40:00"
        assert state["words"] == "0 words · at least 250"
        assert state["finish"] == "Hand in ▸"
        assert state["tabs"] == ["Task", "Answer"]
        assert "ie-on-left" in state["on"]
        assert "close its centre to private cars" in state["left"]
        assert state["right"]
        assert "A first paragraph of the model" not in state["card"]
        assert state["type"] == "Opinion"

    def test_a_task_1_shows_its_chart_beside_the_box_with_its_own_numbers(self):
        task1 = {
            **_EXAM,
            "Task": "1",
            "Type": "bar",
            "ExamCard": "20",
            "Words": "150",
            "Figure": _CHART,
        }
        (state,) = run_page(
            _front("Exam", task1),
            """
            out.push({chart: document.querySelectorAll("#ie-left svg").length,
                      clock: text("#ie-clock"), words: text("#ie-words")});
            """,
        )

        assert state == {
            "chart": 1,
            "clock": "⏱ 20:00",
            "words": "0 words · at least 150",
        }

    def test_hand_in_keeps_the_answer_scores_nothing_and_turns_over(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            f"""
            write({_words(260)!r});
            clock += 37 * 60000 + 12000;
            fire(document.getElementById("ie-finish"), "click");
            out.push({{before: calls.slice(), result: text("#ie-result"),
                       locked: box().readOnly, kept: window.__ieLast.given.text.length,
                       flips: runTimers(), after: calls.slice()}});
            """,
        )

        assert state["before"] == []
        assert state["result"] == "260 words · handed in"
        assert state["locked"]
        assert state["kept"] == len(_words(260))
        assert 800 in state["flips"]
        assert state["after"] == ["ans"]

    def test_at_zero_the_answer_is_handed_in(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            """
            write("Too short.");
            clock += 40 * 60000;
            runTimers();
            out.push({result: text("#ie-result"), why: window.__ieLast.why,
                      flips: runTimers(), calls: calls.slice()});
            """,
        )

        assert state["result"] == "2 words · handed in"
        assert state["why"] == "time"
        assert state["calls"] == ["ans"]

    def test_without_omnia_you_hand_in_and_flip_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _BOX,
            _front("Exam", _EXAM),
            """
            var label = text("#ie-finish");
            write("An answer.");
            fire(document.getElementById("ie-finish"), "click");
            out.push({label: label, how: text("#ie-how"), timers: runTimers(),
                      calls: calls.slice()});
            """,
        )

        assert state["label"] == "Hand in"
        assert (
            state["how"]
            == "Flip for the model and the band rubric, then grade yourself"
        )
        assert 800 not in state["timers"]
        assert state["calls"] == []


#: Tap the band ``band`` of the rubric's row ``row``.
_RATE = """
function rate(row, band) {
  var cells = byClass("ie-crit")[row].querySelectorAll(".ie-cell");
  fire(cells.filter(function (c) { return c.querySelector("b").textContent === String(band);
  })[0], "click");
}
"""


class TestTheEstimatesPlace:
    def test_only_the_exams_back_has_one_under_the_learners_own_grade(self):
        slot = 'class="omnia-slot" data-omnia="band_estimate"'
        sides = [side for pair in _SAMPLE.templates.values() for side in pair]
        back = _SAMPLE.templates["Exam"][1]
        assert sum(side.count(slot) for side in sides) == back.count(slot) == 1
        assert back.index('id="ie-grade"') < back.index(slot)


class TestExamBack:
    def _sat(self, *after: str, ease: int = 2, words: int = 260) -> dict:
        (state,) = run_page(
            _card(),
            _replying(ease),
            _BOX,
            _RATE,
            _front("Exam", _EXAM),
            f"""
            write({_words(words)!r});
            clock += 37 * 60000 + 12000;
            fire(document.getElementById("ie-finish"), "click");
            calls = [];
            """,
            _back("Exam", _EXAM),
            *after,
        )
        return state

    def test_it_shows_your_answer_and_the_rubric_to_rate_it_by(self):
        state = self._sat("""
            out.push({verdict: text("#ie-verdict"),
                      tone: document.getElementById("ie-verdict").className,
                      yours: text("#ie-yours"), names: all(".ie-crit-name"),
                      bands: byClass("ie-crit")[0].querySelectorAll(".ie-cell b").map(
                        function (b) { return b.textContent; }),
                      says: byClass("ie-crit")[0].querySelectorAll(".ie-cell span").map(
                        function (s) { return s.textContent; }),
                      folds: all(".ie-fold summary"),
                      paragraphs: all("#ie-model .ie-par"), mean: text("#ie-mean"),
                      calls: calls.slice()});
            """)

        assert state["verdict"] == "260 words · 37:12"
        assert "ie-good" in state["tone"]
        assert state["yours"] == _words(260)
        assert state["names"] == ["Task response", "Coherence", "Vocabulary", "Grammar"]
        assert state["bands"] == ["6", "7", "8"]
        assert state["says"] == [
            "answers part of the task",
            "answers all of it, a clear position",
            "a fully developed position",
        ]
        assert state["folds"] == ["Your answer", "Model · band 8", "Task", "Source"]
        assert state["paragraphs"] == [
            "A first paragraph of the model.",
            "A second paragraph of the model.",
        ]
        assert state["mean"] == ""
        assert (
            state["calls"] == []
        )  # nothing is scored until every criterion has a band

    @pytest.mark.parametrize(
        ("bands", "mean", "share"),
        [
            ((8, 8, 8, 8), "8.0", 100),
            ((7, 8, 7, 8), "7.5", 100),
            ((7, 7, 8, 7), "7.25", 90),
            ((7, 7, 7, 7), "7.0", 80),
            ((6, 7, 7, 7), "6.75", 70),
            ((6, 6, 6, 6), "6.0", 40),
        ],
    )
    def test_the_mean_against_the_target_is_reported_in_hundredths(
        self, bands, mean, share
    ):
        state = self._sat(
            "".join(f"rate({row}, {band});" for row, band in enumerate(bands)),
            'out.push({mean: text("#ie-mean"), grade: text("#ie-grade"), '
            "calls: calls.slice()});",
        )

        (report,) = state["calls"]
        score = _score(report)
        assert (score.correct, score.total, score.card_id) == (share, 100, _CARD)
        assert score.elapsed_ms == 37 * 60000 + 12000
        assert state["mean"] == f"Mean band {mean} · your target 7.5"
        assert state["grade"] == "Omnia graded this card Hard"

    @pytest.mark.parametrize(
        ("target", "bands", "share"),
        [
            (6.5, (7, 6, 7, 6), 100),
            (6.5, (6, 6, 6, 6), 80),
            (8, (7, 7, 7, 7), 60),
            (5.5, (6, 6, 6, 6), 100),
        ],
    )
    def test_the_target_omnia_tells_is_the_one_it_is_measured_against(
        self, target, bands, share
    ):
        state = self._sat(
            f"window.omniaIelts = {{target: {target}}};"
            + "".join(f"rate({row}, {band});" for row, band in enumerate(bands)),
            'out.push({mean: text("#ie-mean"), calls: calls.slice()});',
        )

        assert _scores(state["calls"]) == [(share, 100)]
        assert state["mean"].endswith(f"your target {target}")

    def test_a_change_is_reported_again_and_a_band_tapped_twice_is_taken_back(self):
        state = self._sat("""
            rate(0, 7); rate(1, 7); rate(2, 7); rate(3, 7);
            rate(3, 8);
            rate(3, 8);
            out.push({mean: text("#ie-mean"), calls: calls.slice(),
                      picked: byClass("ie-picked").length});
            """)

        assert _scores(state["calls"]) == [(80, 100), (90, 100)]
        assert state["mean"] == ""
        assert state["picked"] == 3

    def test_an_answer_under_the_minimum_is_said(self):
        state = self._sat(
            'out.push({verdict: text("#ie-verdict"), '
            'tone: document.getElementById("ie-verdict").className});',
            words=200,
        )

        assert state["verdict"] == "200 words, under 250 · 37:12"
        assert "ie-wrong" in state["tone"]

    def test_turned_over_before_hand_in_it_keeps_what_was_written(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            'write("Half an answer."); clock += 60000;',
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), yours: text("#ie-yours"), '
            "calls: calls.slice()});",
        )

        assert state["verdict"] == "3 words, under 250 · 1:00"
        assert state["yours"] == "Half an answer."
        assert state["calls"] == []

    def test_a_back_shown_alone_still_rates_your_answer(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _RATE,
            _back("Exam", _EXAM),
            """
            rate(0, 8); rate(1, 7); rate(2, 8); rate(3, 7);
            out.push({verdict: text("#ie-verdict"),
                      fold: document.getElementById("ie-yours-fold").className,
                      calls: calls.slice(), grade: text("#ie-grade")});
            """,
        )

        assert (
            state["verdict"]
            == "Not written here: rate your own answer against the rubric"
        )
        assert "ie-hide" in state["fold"]
        assert _scores(state["calls"]) == [(100, 100)]
        assert state["grade"] == "Omnia graded this card Good"

    def test_with_no_rubric_it_rates_the_four_criteria(self):
        (state,) = run_page(
            _back("Exam", {**_EXAM, "Rubric": ""}),
            'out.push({names: all(".ie-crit-name"), cells: byClass("ie-cell").length});',
        )

        assert state == {
            "names": ["Task", "Coherence and cohesion", "Vocabulary", "Grammar"],
            "cells": 12,
        }

    def test_without_omnia_it_says_how_to_grade_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _RATE,
            _back("Exam", _EXAM),
            """
            rate(0, 7); rate(1, 7); rate(2, 7); rate(3, 7);
            out.push({grade: text("#ie-grade"), calls: calls.slice()});
            """,
        )

        assert state["grade"] == (
            "Grade yourself: Good at your target, Hard half a band under it, else Again"
        )
        assert state["calls"] == []


class TestTheWritingBlocks:
    """Writing's own block, copied byte for byte like the shared ones."""

    def test_both_sides_of_the_exam_carry_it_and_no_other_card(self):
        assert _SAMPLE.block("ielts-writing")
        assert list(_SAMPLE.copies("ielts-writing")) == ["Exam front", "Exam back"]

    def test_the_block_names_no_quiz_of_its_own(self):
        # A template names the quiz it reports (the kit's rule), never a shared block.
        assert "omnia:answer:quiz" not in _SAMPLE.block("ielts-writing")

    def test_no_card_reads_a_question_paper_and_the_exam_plays_nothing(self):
        for name in ("ielts-markup", "ielts-paper", "ielts-paper-css"):
            assert _SAMPLE.copies(name) == {}, name
        assert "dynPlayer" not in "".join(_SAMPLE.templates["Exam"])

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    def test_the_exam_reports_its_own_score_and_no_lesson_card_does(self):
        reporting = {
            name
            for name, (front, back) in _SAMPLE.templates.items()
            if reports_quiz(front + back)
        }

        assert reporting == {"Exam"}


class TestWhichNotesGetWhichCards:
    @pytest.mark.parametrize("note", [_FRAME, _MODEL], ids=["frame", "model"])
    def test_a_note_of_version_1_makes_none_of_the_new_cards(self, note):
        """Its own cards are made by templates an update leaves in the collection."""
        assert [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, note)] == []

    def test_an_exam_note_gets_only_its_exam_card(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)]

        assert made == ["Exam"]

    def test_the_first_twenty_six_fields_are_where_older_notes_have_them(self):
        fields = _SAMPLE.note_type["fields"]

        assert fields[0] == "ID" and fields[25] == "Verified"
        assert fields[26:] == [
            "Title",
            "Context",
            "Opening",
            "Opening audio",
            "Ideas",
            "Sentences",
        ]


class TestTheFeaturePresets:
    """ADR-129: what Install presets for the note type and its cards, read back with each
    feature's own model."""

    _LESSONS = tuple(
        f"{card} {task}"
        for task in (1, 2)
        for card in ("Plan", "Frame", "Fix", "Draft")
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

    def test_it_presets_answer_grading_and_switches_off_voice_and_flip(self):
        presets = _sample().manifest.settings.by_section

        assert list(presets) == ["answer_grading", "voice_answer", "auto_flip"]

    def test_no_writing_card_is_ever_slow_and_the_exam_has_its_marks(self):
        settings = self._settings("answer_grading")

        slow = {
            card: settings.for_note_type(77, card).choice_slow_seconds
            for card in self._CARDS
        }
        exam = settings.for_note_type(77, "Exam")
        assert slow == dict.fromkeys(self._CARDS, 0)
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.95, 0.79)
        for card in self._LESSONS:
            lesson = settings.for_note_type(77, card)
            assert (lesson.choice_good_from, lesson.choice_hard_from) == (0.8, 0.5)
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    @pytest.mark.parametrize(
        ("mean", "share", "grade"),
        [
            ("8.0", 100, "Good"),
            ("7.5", 100, "Good"),
            ("7.25", 90, "Hard"),
            ("7.0", 80, "Hard"),
            ("6.75", 70, "Again"),
        ],
    )
    def test_at_the_target_good_half_a_band_under_hard_lower_again(
        self, mean, share, grade
    ):
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands

        bands = ChoiceBands.from_settings(
            self._settings("answer_grading").for_note_type(77, "Exam")
        )

        assert str(EASE_NAMES[bands.ease_for(share / 100)]) == grade, mean

    def test_voice_answer_and_auto_flip_are_set_up_and_off_on_every_card(self):
        for section, key in (
            ("voice_answer", "end_silence_seconds"),
            ("auto_flip", "delay_question_seconds"),
        ):
            settings = self._settings(section)
            assert not any(settings.enabled_for(77, card) for card in self._CARDS)
            long = {"Draft 1": 300, "Draft 2": 480} if section == "auto_flip" else {}
            usual = {"voice_answer": 3.0, "auto_flip": 120}[section]
            assert {
                card: getattr(settings.for_note_type(77, card), key)
                for card in self._LESSONS
            } == {card: long.get(card, usual) for card in self._LESSONS}

    def test_the_switch_on_a_card_turns_it_on_for_that_card_alone(self):
        """What the card's Voice or Auto does, though the note type is off as a whole."""
        from types import SimpleNamespace

        for section in ("voice_answer", "auto_flip"):
            settings = self._settings(section)
            card = SimpleNamespace(
                note_type=lambda: {"id": 77}, template=lambda: {"name": "Plan 2"}
            )
            settings.adopt(settings.switched(card, True))
            on = {c for c in self._CARDS if settings.enabled_for(77, c)}
            assert on == {"Plan 2"}, section

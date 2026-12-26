"""Auto Flip on a card asked in steps: each step is timed as a card is, and its time turns the
step, never the card."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.components.config.note_types import OVERRIDES_KEY, CardSwitch
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE, AutoFlipPlugin
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from tests.core.reviewer.test_side import FakeSteps, steps  # noqa: F401 - a fixture
from tests.plugins.reviewing.auto_flip.test_auto_flip import (
    _fake_mw,
    _record_reviewer_eval,
)


class _Card:
    id = 7
    did = 1
    odid = 0

    def note_type(self) -> dict:
        return {"id": 42, "name": "Dialogues"}

    def template(self) -> dict:
        return {"name": "Card 1"}


class _Rig:
    def __init__(self, monkeypatch, asked: FakeSteps, *, active=True, **settings):
        self.card = _Card()
        self.schedule: list = []
        self.calls: list = []
        self.section = {
            "delay_question_seconds": 15,
            "delay_answer_seconds": 5,
            "wait_for_audio": False,
            **settings,
        }
        self.mw = _fake_mw(monkeypatch, self.schedule, self.calls, card=self.card)
        self.evals = _record_reviewer_eval(monkeypatch)
        monkeypatch.setattr(anki_compat, "card_side_av_text", lambda _c, _s: "")
        self.reading = ReadingPause()
        self.ctx = types.SimpleNamespace(
            plugin_id="auto_flip",
            reading=self.reading,
            ease=EasePipeline(),
            settings=AutoFlipSettings.parse_obj(self.section),
            config=types.SimpleNamespace(
                raw_section=lambda _id: self.section,
                update_section=lambda _id, values: self.section.update(values),
            ),
        )
        self.steps = asked
        # As an asker does: a turned step is on neither side until its page shows the next.
        asked.on_turn = lambda: asked.show(self.card, None)
        self.plugin = AutoFlipPlugin()
        self.plugin.id = "auto_flip"
        self.plugin.on_enable(self.ctx)
        if active:
            self.plugin._on_toggle(True)

    def live(self) -> list[int]:
        """The delays of the turn timers running (the ones that say the seconds aside)."""
        return [ms for ms, _cb, t in self.schedule if not t.stopped and ms > 1000]

    def time_up(self, ms: int) -> None:
        (due,) = [e for e in self.schedule if e[0] == ms and not e[2].stopped]
        due[1]()

    def close(self) -> None:
        self.plugin.on_disable(self.ctx)


@pytest.fixture
def rig(monkeypatch, gui_hooks, steps):  # noqa: F811
    made: list[_Rig] = []

    def make(**kw) -> _Rig:
        made.append(_Rig(monkeypatch, steps, **kw))
        return made[-1]

    yield make
    for each in made:
        each.close()


class TestAStepIsTimedAsACard:
    def test_the_question_is_not_timed_until_a_step_is_asked(self, rig, gui_hooks):
        r = rig()
        gui_hooks.reviewer_did_show_question.fire(r.card)

        assert r.live() == []

    def test_its_time_up_turns_the_step_and_never_the_card(self, rig):
        r = rig()
        r.steps.show(r.card, QUESTION)
        assert r.live() == [15_000]

        r.time_up(15_000)

        assert r.steps.turns == [None]
        assert "show_answer" not in r.calls
        assert r.live() == []

    def test_its_answer_is_timed_by_the_answers_delay_and_never_grades(self, rig):
        r = rig()
        r.steps.show(r.card, ANSWER)
        assert r.live() == [5000]

        r.time_up(5000)

        assert r.steps.turns == [None]
        assert ("answer", 3) not in r.calls

    def test_its_answer_is_timed_on_a_card_whose_learner_grades_it(self, rig):
        r = rig()
        r.plugin._leave_grade(r.card.id)

        r.steps.show(r.card, ANSWER)

        assert r.live() == [5000]

    def test_an_answer_given_first_stops_the_timer(self, rig):
        r = rig()
        r.steps.show(r.card, QUESTION)

        r.steps.show(r.card, None)

        assert r.live() == []

    def test_a_hold_on_the_question_does_not_stop_a_step(self, rig):
        # A voice listening holds an ordinary card's timer; on a step the first one done turns.
        r = rig()
        r.steps.show(r.card, QUESTION)

        services.lookup(RUNTIME_SERVICE).hold_question(7)

        assert r.live() == [15_000]

    @pytest.mark.parametrize(
        ("mode", "question", "answer"),
        [("semi_auto", [], [5000]), ("semi_auto_flip", [15_000], [])],
    )
    def test_the_cards_mode_says_which_side_turns(self, rig, mode, question, answer):
        r = rig(mode=mode)
        r.steps.show(r.card, QUESTION)
        assert r.live() == question
        r.steps.show(r.card, ANSWER)
        assert r.live() == answer

    def test_the_seconds_left_are_said_in_place_of_the_ring(self, rig):
        r = rig(delay_question_seconds=2.5)
        r.evals.clear()
        r.steps.show(r.card, QUESTION)
        assert r.steps.seconds == [3]
        assert not any("setInterval" in js for js in r.evals)

        r.time_up(500)
        r.time_up(1000)
        assert r.steps.seconds == [3, 2, 1]

        r.time_up(2500)
        assert r.steps.seconds == [3, 2, 1, 0]

    def test_the_cards_own_back_is_timed_and_graded_as_ever(self, rig, gui_hooks):
        r = rig()
        r.steps.right = True  # its steps are over: the reviewer shows the back
        r.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(r.card)

        r.time_up(5000)

        assert ("answer", 3) in r.calls


class TestWhatStopsAndStartsAStepAgain:
    def test_its_audio_played_again_starts_the_whole_delay_after_it(self, rig):
        r = rig(wait_for_audio=True)
        r.steps.show(r.card, QUESTION)
        r.plugin._audio.on_media_busy({}, None)
        assert r.live() == []

        r.plugin._audio.on_media_idle({}, None)

        assert r.live() == [15_000]

    def test_asked_while_its_audio_still_reads_as_playing_it_is_armed_once(self, rig):
        r = rig(wait_for_audio=True)
        r.plugin._audio.on_media_busy({}, None)
        r.steps.show(r.card, QUESTION)
        assert r.live() == []

        r.plugin._audio.on_media_idle({}, None)
        r.plugin._audio.on_media_idle({}, None)

        assert r.live() == [15_000]

    def test_the_session_pause_and_a_panel_read_over_the_card(self, rig):
        r = rig()
        r.steps.show(r.card, QUESTION)
        r.plugin._on_toggle(False)
        assert r.live() == []
        r.plugin._on_toggle(True)
        assert r.live() == [15_000]

        r.reading.hold("panel", 7)
        assert r.live() == []
        r.reading.release("panel")
        assert r.live() == [15_000]

    def test_enter_is_the_steps_and_leaves_the_timer_running(self, rig):
        r = rig()
        r.steps.show(r.card, QUESTION)
        passed: list = []

        r.plugin._controls.on_enter_key(None, lambda: passed.append(1))

        assert passed == [1] and r.live() == [15_000]

    def test_switched_off_nothing_follows_the_steps(self, rig):
        r = rig()
        r.plugin.on_disable(r.ctx)

        r.steps.show(r.card, QUESTION)

        assert r.live() == []
        assert CardSwitch.of("auto_flip") is None


class TestTheCardsOwnSwitch:
    def test_on_takes_it_out_of_the_session_pause(self, rig):
        r = rig(active=False)
        switch = CardSwitch.of("auto_flip")
        r.steps.show(r.card, QUESTION)
        assert not switch.is_on(r.card) and r.live() == []

        assert switch.set_on(r.card, True)

        assert r.live() == [15_000]
        assert OVERRIDES_KEY not in r.section  # it was on in its settings already

    def test_off_is_stored_for_the_template_and_stops_the_timer(self, rig):
        r = rig()
        switch = CardSwitch.of("auto_flip")
        r.steps.show(r.card, QUESTION)

        assert switch.set_on(r.card, False) is False

        assert r.live() == []
        stored = r.section[OVERRIDES_KEY]["42"]["cards"]["Card 1"]
        assert stored["enabled"] is False
        assert stored["values"]["delay_question_seconds"] == 15

        assert switch.set_on(r.card, True)
        assert r.live() == [15_000]

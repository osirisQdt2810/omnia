"""Study Path as a sample feature: its registration, its service's lifecycle and its sweeps."""

from __future__ import annotations

import logging
import types

import pytest

from omnia.core.components import services
from omnia.core.components.services import CardHolds
from omnia.core.registry import get_registered
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import SAMPLE_FEATURE_REGISTRY
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.study_path import (
    StudyPathFeature,
    StudyPathService,
)
from omnia.plugins.samples.sample.shared_features.study_path.config import (
    StudyPathNoteType,
    StudyPathSettings,
)
from omnia.plugins.samples.sample.shared_features.study_path.report import PathReport
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    OWNER,
    DailyBudget,
    PathPlan,
    Role,
)
from tests.plugins.samples.library.library_fakes import FakeRepo

_HOOKS = (
    "reviewer_did_answer_card",
    "state_did_change",
    "sync_did_finish",
    "day_did_change",
)


class _Anki:
    """The ``anki_compat`` calls the service makes, recorded (nothing runs on its own)."""

    def __init__(self, monkeypatch) -> None:
        self.hooks: dict[str, list] = {}
        self.timers: list = []
        self.tips: list = []
        self.background: list = []
        self.ops: list = []
        for name, fn in {
            "subscribe_hook": lambda hook, cb: self.hooks.setdefault(hook, []).append(
                cb
            ),
            "unsubscribe_hook": lambda hook, cb: self.hooks.get(hook, []).remove(cb),
            "single_shot": lambda ms, cb: self.timers.append((ms, cb)),
            "show_tooltip": lambda text, ms=None: self.tips.append((text, ms)),
            "run_in_background": lambda op, **kw: self.background.append((op, kw)),
            "run_collection_op": lambda op, **kw: self.ops.append((op, kw)),
            "undo_last_step": lambda col=None: 41,
            "card_note_type_name": lambda card: card.note_type_name,
            "card_template_name": lambda card: card.template_name,
        }.items():
            monkeypatch.setattr(anki_compat, name, fn)


@pytest.fixture
def anki(monkeypatch) -> _Anki:
    return _Anki(monkeypatch)


def _ctx(repo: FakeRepo | None = None):
    return types.SimpleNamespace(
        plugin_id="sample_library",
        log=logging.getLogger("omnia.test"),
        config=repo or FakeRepo(),
    )


def _scope(**settings) -> FeatureScope:
    return FeatureScope(
        StudyPathSettings(**settings),
        {
            "Learning Quiz": StudyPathNoteType(enabled=True, role="learn"),
            "Interview Speaking": StudyPathNoteType(
                enabled=True, role="practice", card_roles={"Mock": "mock"}
            ),
        },
        StudyPathNoteType(),
        home="interview-prep",
    )


@pytest.fixture
def service(anki):
    running = StudyPathService(_ctx(), _scope())
    running.start()
    yield running
    running.stop()


class TestRegistration:
    def test_is_a_sample_feature_not_a_plugin(self):
        assert SAMPLE_FEATURE_REGISTRY["study_path"] is StudyPathFeature
        assert "study_path" not in get_registered()

    def test_its_name_guide_and_models(self):
        cls = StudyPathFeature
        assert (cls.id, cls.name, cls.guide) == (
            "study_path",
            "Study Path",
            "study-path",
        )
        assert (cls.config_model, cls.note_type_model) == (
            StudyPathSettings,
            StudyPathNoteType,
        )


class TestLifecycle:
    def test_start_hooks_in_publishes_declares_its_hold_and_sweeps_later(
        self, service, anki
    ):
        assert {hook: len(cbs) for hook, cbs in anki.hooks.items()} == dict.fromkeys(
            _HOOKS, 1
        )
        assert StudyPathService.running() is service
        assert [mark.owner for mark in CardHolds.now().marks] == [OWNER]
        assert len(anki.timers) == 1  # the first sweep, once the window has settled

    def test_stop_leaves_no_trace_and_writes_nothing(self, anki):
        running = StudyPathService(_ctx(), _scope())
        running.start()

        running.stop()

        assert all(not cbs for cbs in anki.hooks.values())
        assert StudyPathService.running() is None
        assert CardHolds.now().marks == ()
        assert anki.ops == []  # a stop never lets a lock go

    def test_detach_stops_the_running_one(self, anki):
        StudyPathFeature().attach(_ctx(), _scope())

        StudyPathFeature().detach(_ctx())

        assert StudyPathService.running() is None and anki.ops == []


class TestSwitchedOff:
    def test_idle_tells_the_maps_and_looks_for_its_marks_later(self, anki):
        pushed: list = []
        services.provide(StudyPathService.LISTENERS + "t", pushed.append)
        try:
            StudyPathFeature().idle(_ctx())
        finally:
            services.revoke(StudyPathService.LISTENERS + "t")

        assert pushed == [{"state": "off", "fsrs": True}]
        assert len(anki.timers) == 1 and anki.ops == []

    def test_a_collection_with_marks_is_released_in_one_op(self, anki, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "main_window", lambda: types.SimpleNamespace(col=object())
        )
        StudyPathService.release_all()
        anki.timers[0][1]()

        _op, kw = anki.background[0]
        kw["on_success"](True)
        assert len(anki.ops) == 1

    def test_one_with_none_writes_nothing(self, anki, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "main_window", lambda: types.SimpleNamespace(col=object())
        )
        StudyPathService.release_all()
        anki.timers[0][1]()

        anki.background[0][1]["on_success"](False)
        assert anki.ops == []

    def test_on_again_meanwhile_releases_nothing(self, service, anki):
        StudyPathService.release_all()
        anki.timers[-1][1]()

        assert anki.background == []


def _card(note_type: str, template: str):
    return types.SimpleNamespace(note_type_name=note_type, template_name=template)


class TestTheAnswerHook:
    @pytest.mark.parametrize(
        ("note_type", "template", "sweeps"),
        [
            ("Learning Quiz", "Quiz", True),
            ("Interview Speaking", "Ask", True),
            ("Interview Speaking", "Mock", False),  # a mock opens nothing
            ("Basic", "Card 1", False),
        ],
    )
    def test_a_learn_or_practice_answer_asks_for_a_sweep(
        self, service, anki, note_type, template, sweeps
    ):
        before = len(anki.timers)

        anki.hooks["reviewer_did_answer_card"][0](
            object(), _card(note_type, template), 3
        )

        assert (len(anki.timers) > before) is sweeps


def _job(opened: bool, news=()):
    plan = PathPlan(released_notes={Role.PRACTICE: [1, 2]} if opened else {})
    return types.SimpleNamespace(
        plan=plan,
        budgets={Role.PRACTICE: DailyBudget(3, 200, 2)},
        report=PathReport({"state": "live"}),
        news=list(news),
    )


class TestASweepDone:
    def test_the_days_count_is_kept_and_the_toast_says_what_opened(self, anki):
        repo = FakeRepo({OWNER: {"unlock_counter": {"mock": {"day": 200, "count": 1}}}})
        running = StudyPathService(_ctx(repo), _scope())

        running._on_swept(_job(True, ["Practice open: rag (+2)"]))

        assert repo.sections[OWNER]["unlock_counter"] == {
            "mock": {"day": 200, "count": 1},
            "practice": {"day": 200, "count": 2},
        }
        ((text, ms),) = anki.tips
        assert "Study Path" in text and "Practice open: rag (+2)" in text and ms == 5000
        assert running.last_report().payload() == {"state": "live"}

    def test_no_toast_when_they_are_turned_off_or_nothing_opened(self, anki):
        repo = FakeRepo()
        StudyPathService(_ctx(repo), _scope(show_unlock_toasts=False))._on_swept(
            _job(True, ["x"])
        )
        StudyPathService(_ctx(repo), _scope())._on_swept(_job(False))

        assert anki.tips == []
        assert len(repo.writes) == 1  # only the sweep that opened something writes


class TestWhatConversationViewAsks:
    def test_note_states_come_from_the_last_map(self, anki):
        running = StudyPathService(_ctx(), _scope())
        assert running.note_states([1]) == {}

        running._reports[""] = PathReport(
            {"state": "live"}, notes={1: {"state": "new"}}
        )

        assert running.note_states([1, 2]) == {1: {"state": "new"}}

    def test_open_topic_opens_the_map_pane_on_the_topics_view(self, anki):

        opened: list = []
        services.provide(StudyPathService.SETTINGS, lambda *a: opened.append(a))
        try:
            running = StudyPathService(_ctx(), _scope())
            assert running.open_topic("llm::rag") is False  # no map yet
            running._reports[""] = PathReport({}, drawers={"llm::rag": {}})
            assert running.open_topic("other") is False
            assert running.open_topic("llm::rag") is True
        finally:
            services.revoke(StudyPathService.SETTINGS)

        assert opened == [
            (
                "sample:interview-prep",
                'window.studyPath && window.studyPath.focusTopic("llm::rag")',
            )
        ]

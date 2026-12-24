"""Study Path's service running two paths (ADR-128): Interview Prep's and a bundle's own."""

from __future__ import annotations

import logging
import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.study_path import StudyPathService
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
from omnia.plugins.samples.sample.shared_features.study_path.sweep import SweepRound
from tests.plugins.samples.library.library_fakes import FakeRepo
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    FakePathCollection,
)

_IELTS = StudyPathSettings(daily_mock_unlocks=2, mock_deck="2 Exam")


@pytest.fixture
def tips(monkeypatch) -> list:
    shown: list = []
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, ms=None: shown.append(str(text))
    )
    return shown


def _service(repo: FakeRepo | None = None, ielts: StudyPathSettings = _IELTS):
    scope = FeatureScope(
        StudyPathSettings(),
        {
            "Learning Quiz": StudyPathNoteType(enabled=True, role="learn"),
            "Interview Speaking": StudyPathNoteType(
                enabled=True, role="practice", card_roles={"Mock": "mock"}
            ),
            "IELTS Reading": StudyPathNoteType(
                enabled=True, role="learn", card_roles={"Exam": "mock"}
            ),
        },
        StudyPathNoteType(),
        bundles={"ielts": ielts},
        bundle_of={"IELTS Reading": "ielts"},
        home="interview-prep",
    )
    ctx = types.SimpleNamespace(
        plugin_id="sample_library",
        log=logging.getLogger("omnia.test"),
        config=repo or FakeRepo(),
    )
    return StudyPathService(ctx, scope)


def _job(report: dict, opened: bool = False, news=()):
    return types.SimpleNamespace(
        plan=PathPlan(released_notes={Role.MOCK: [7]} if opened else {}),
        budgets={Role.MOCK: DailyBudget(2, 200, 1)},
        report=PathReport(report),
        news=list(news),
    )


class TestEachPathsSweep:
    def test_one_round_sweeps_every_path_with_its_own_setup(self):
        swept = _service()._make_round()

        assert isinstance(swept, SweepRound)
        assert list(swept.jobs) == ["", "ielts"]
        default, ielts = (job._setup for job in swept.jobs.values())
        assert set(default.entries) == {"Learning Quiz", "Interview Speaking"}
        assert (default.mock_waits_on, ielts.mock_waits_on) == (
            Role.PRACTICE,
            Role.LEARN,
        )
        assert ielts.layout.stage_names[Role.MOCK] == "2 Exam"
        assert ielts.budgets[Role.MOCK].cap == 2

    def test_a_bundle_paths_count_is_read_from_its_own_entry(self):
        repo = FakeRepo(
            {
                OWNER: {
                    "unlock_counter": {"mock": {"day": 200, "count": 1}},
                    "unlock_counters": {"ielts": {"mock": {"day": 200, "count": 2}}},
                }
            }
        )

        swept = _service(repo)._make_round()

        assert swept.jobs[""]._setup.budgets[Role.MOCK] == DailyBudget(1, 200, 1)
        assert swept.jobs["ielts"]._setup.budgets[Role.MOCK] == DailyBudget(2, 200, 2)


class TestABundlePathWhereOneCardPractices:
    """ADR-128 (M1): a practice role anywhere in a bundle's path makes it three-stage, yet a
    topic nothing practices keeps its Mock cards on its lessons."""

    @staticmethod
    def _ielts_with_speaking() -> StudyPathService:
        scope = FeatureScope(
            StudyPathSettings(),
            {
                "IELTS Reading": StudyPathNoteType(
                    enabled=True, role="learn", card_roles={"Exam": "mock"}
                ),
                "IELTS Speaking": StudyPathNoteType(
                    enabled=True, role="learn", card_roles={"Drill": "practice"}
                ),
            },
            StudyPathNoteType(),
            bundles={"ielts": _IELTS},
            bundle_of={"IELTS Reading": "ielts", "IELTS Speaking": "ielts"},
        )
        ctx = types.SimpleNamespace(
            plugin_id="sample_library",
            log=logging.getLogger("omnia.test"),
            config=FakeRepo(),
        )
        return StudyPathService(ctx, scope)

    def test_a_reading_exam_with_no_lesson_secure_stays_locked(self):
        col = FakePathCollection()
        col.add_model("IELTS Reading", ["Gist", "Exam"])
        col.add_model("IELTS Speaking", ["Ask", "Drill"])
        for i in range(10):
            col.add(200 + i, 200 + i, "IELTS Reading", 0, tags="topic::reading::tfng")
        col.add(300, 300, "IELTS Reading", 1, tags="topic::reading::tfng", due=9)
        col.add(400, 400, "IELTS Speaking", 1, tags="topic::speaking::part1")
        swept = self._ielts_with_speaking()._make_round()

        swept.run(col)

        reading = swept.jobs["ielts"]
        assert reading._setup.mock_waits_on is Role.PRACTICE  # the path is three-stage
        assert 300 in reading.plan.lock and col.queue_of(300) == -1
        assert 300 not in reading.plan.release

    def test_only_a_bundle_path_falls_back(self):
        swept = _service()._make_round()

        assert [
            job._setup.mock_falls_back_to_lessons for job in swept.jobs.values()
        ] == [False, True]


class TestAPathsSweepDone:
    def test_a_bundle_path_keeps_its_count_apart_and_nothing_else_moves(self, tips):
        """Apart from its settings: Undo of a form save writes ``bundles`` back, and must not
        take the day's count with it."""
        repo = FakeRepo(
            {
                OWNER: {
                    "unlock_counter": {"mock": {"day": 199, "count": 1}},
                    "unlock_counters": {"other": {"mock": {"day": 199, "count": 3}}},
                    "bundles": {"ielts": {"learned_share": 0.8}},
                }
            }
        )
        service = _service(repo)

        service._on_swept(_job({"state": "live"}, opened=True), "ielts")

        stored = repo.sections[OWNER]
        assert stored["unlock_counter"] == {"mock": {"day": 199, "count": 1}}
        assert stored["unlock_counters"] == {
            "other": {"mock": {"day": 199, "count": 3}},
            "ielts": {"mock": {"day": 200, "count": 1}},
        }
        assert stored["bundles"] == {"ielts": {"learned_share": 0.8}}

    @pytest.mark.parametrize("stored", ["broken", {"ielts": "broken"}])
    def test_a_count_map_that_is_not_a_table_gives_way(self, tips, stored):
        repo = FakeRepo({OWNER: {"unlock_counters": stored}})

        _service(repo)._on_swept(_job({"state": "live"}, opened=True), "ielts")

        assert repo.sections[OWNER]["unlock_counters"]["ielts"] == {
            "mock": {"day": 200, "count": 1}
        }

    def test_each_map_is_pushed_naming_its_path(self, tips):
        pushed: list = []
        services.provide(StudyPathService.LISTENERS + "t", pushed.append)
        try:
            service = _service()
            service._on_swept(_job({"state": "live", "n": 1}), "")
            service._on_swept(_job({"state": "live", "n": 2}), "ielts")
        finally:
            services.revoke(StudyPathService.LISTENERS + "t")

        assert pushed == [
            {"state": "live", "n": 1, "path": ""},
            {"state": "live", "n": 2, "path": "ielts"},
        ]
        assert service.last_report().payload() == {"state": "live", "n": 1}
        assert service.last_report("ielts").payload() == {"state": "live", "n": 2}

    def test_one_toast_says_what_every_path_opened(self, tips):
        service = _service()
        swept = types.SimpleNamespace(
            jobs={
                "": _job({"state": "live"}, opened=True, news=["Mock ready: rag"]),
                "ielts": _job(
                    {"state": "live"}, opened=True, news=["Mock ready: tfng"]
                ),
            }
        )

        service._on_round(swept)

        assert "Mock ready: rag" in tips[-1] and "Mock ready: tfng" in tips[-1]
        service._on_round(types.SimpleNamespace(jobs={"ielts": swept.jobs["ielts"]}))
        assert "Mock ready: rag" not in tips[-1]  # a new round starts a new toast

    def test_a_path_with_its_toasts_off_says_nothing(self, tips):
        service = _service(ielts=StudyPathSettings(show_unlock_toasts=False))

        service._on_swept(_job({"state": "live"}, opened=True, news=["x"]), "ielts")

        assert tips == []


class TestWhatThePanesAsk:
    def test_a_path_it_does_not_run_is_off(self):
        service = _service()

        assert service.last_report("gone").payload() == {"state": "off", "fsrs": True}
        assert service.last_report("ielts") is None  # not swept yet

    def test_note_states_come_from_every_paths_map(self):
        service = _service()
        service._reports[""] = PathReport({}, notes={1: {"state": "new"}})
        service._reports["ielts"] = PathReport({}, notes={2: {"state": "locked"}})

        assert service.note_states([1, 2, 3]) == {
            1: {"state": "new"},
            2: {"state": "locked"},
        }

    def test_a_topic_opens_on_the_pane_of_the_path_whose_map_has_it(self):
        opened: list = []
        services.provide(StudyPathService.SETTINGS, lambda *a: opened.append(a))
        try:
            service = _service()
            service._reports[""] = PathReport({}, drawers={"llm::rag": {}})
            service._reports["ielts"] = PathReport({}, drawers={"reading::tfng": {}})
            assert service.open_topic("reading::tfng") is True
            assert service.open_topic("llm::rag") is True
            assert service.open_topic("nope") is False
        finally:
            services.revoke(StudyPathService.SETTINGS)

        assert [pane for pane, _script in opened] == [
            "sample:ielts",
            "sample:interview-prep",
        ]

    @pytest.mark.parametrize("op", ["preview", "apply"])
    def test_organise_on_a_path_it_does_not_run_says_so(self, op):
        service = _service()
        answers: list = []

        if op == "preview":
            service.preview_organise(answers.append, path="gone")
        else:
            service.apply_organise("a" * 40, answers.append, path="gone")

        ((answer,),) = [list(a.values()) for a in answers]
        assert "install the sample first" in answer

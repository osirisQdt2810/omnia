"""The Study path map's page: its document, its ops checked, its pushes, its listener."""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components import services  # noqa: E402
from omnia.core.system import anki_compat  # noqa: E402
from omnia.gui.samples.sample.shared_features.study_path.page import (  # noqa: E402
    StudyPathPage,
    build_study_path_html,
)
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.samples.sample.shared_features.study_path import (  # noqa: E402
    StudyPathService,
)
from omnia.plugins.samples.sample.shared_features.study_path.report import (  # noqa: E402
    PathReport,
)


class _Service:
    """What the page asks of the running feature, recorded."""

    def __init__(self, report=None) -> None:
        self.report = report
        self.calls: list = []

    def recheck(self) -> None:
        self.calls.append("recheck")

    def last_report(self):
        return self.report

    def preview_organise(self, done) -> None:
        self.calls.append("preview")
        done({"count": 0})

    def apply_organise(self, fingerprint, done) -> None:
        self.calls.append(("apply", fingerprint))
        done({"moved": True})


@pytest.fixture
def pushed() -> list:
    return []


@pytest.fixture
def page(pushed) -> StudyPathPage:
    host = FrameHost(
        eval_js=pushed.append, set_html=lambda _h: None, parent_widget=lambda: None
    )
    page = StudyPathPage(host)
    yield page
    page.close()


@pytest.fixture
def running(monkeypatch):
    def run(service):
        monkeypatch.setattr(
            StudyPathService, "running", classmethod(lambda _cls: service)
        )
        return service

    return run


_REPORT = PathReport({"state": "live", "fsrs": True}, {"llm::rag": {"key": "llm::rag"}})


class TestTheDocument:
    @pytest.mark.parametrize(
        ("dark", "theme"), [(True, "omnia-dark"), (False, "omnia-light")]
    )
    def test_builds_in_both_themes_on_the_tokens(self, dark, theme):
        document = build_study_path_html(dark=dark)

        assert f'<body class="{theme}">' in document
        assert 'data-hue="cyan"' in document
        assert "--accent" in document  # the tokens came first
        assert "function omniaSideDrawer" in document and "window.studyPath" in document
        assert "{css}" not in document and "{js}" not in document


class TestTheListener:
    def test_a_sweep_is_pushed_into_the_page_until_it_closes(self, page, pushed):
        StudyPathService.notify({"state": "live", "x": 1})

        (script,) = pushed
        assert script.startswith("window.studyPath && window.studyPath.update(")
        assert json.loads(script[script.index("(") + 1 : -1]) == {
            "state": "live",
            "x": 1,
        }

        page.close()
        StudyPathService.notify({"state": "live"})
        assert len(pushed) == 1
        assert services.provided(StudyPathService.LISTENERS) == {}


class TestRefresh:
    def test_off_when_the_feature_does_not_run(self, page, running):
        running(None)

        assert page.ops()["refresh"]({}) == {"state": "off", "fsrs": True}

    def test_the_last_map_and_a_recheck_on_demand(self, page, running):
        service = running(_Service(_REPORT))

        assert page.ops()["refresh"]({"recheck": True})["state"] == "live"
        assert service.calls == ["recheck"]

    def test_loading_before_the_first_sweep(self, page, running):
        running(_Service(None))

        assert page.ops()["refresh"]({}) == {"state": "loading"}


class TestSteps:
    def test_a_topic_of_the_map(self, page, running):
        running(_Service(_REPORT))

        assert page.ops()["steps"]({"topic": "llm::rag"}) == {"key": "llm::rag"}

    @pytest.mark.parametrize("topic", ["nope", 7, None])
    def test_anything_else_is_refused(self, page, running, topic):
        running(_Service(_REPORT))

        assert "error" in page.ops()["steps"]({"topic": topic})


class TestOrganise:
    def test_the_preview_is_pushed_when_ready(self, page, running, pushed):
        running(_Service(_REPORT))

        assert page.ops()["organise_preview"]({}) == {"pending": True}
        assert pushed[-1].startswith("window.studyPath && window.studyPath.organised(")

    def test_a_confirmed_fingerprint_moves(self, page, running, pushed):
        service = running(_Service(_REPORT))
        fingerprint = "a" * 40

        assert page.ops()["organise_apply"]({"fingerprint": fingerprint}) == {
            "pending": True
        }
        assert service.calls == [("apply", fingerprint)]
        assert "studyPath.moved(" in pushed[-1]

    @pytest.mark.parametrize("fingerprint", ["", "x" * 40, "a" * 39, None, 5])
    def test_a_bad_fingerprint_is_refused(self, page, running, fingerprint):
        service = running(_Service(_REPORT))

        assert "error" in page.ops()["organise_apply"]({"fingerprint": fingerprint})
        assert service.calls == []

    def test_off_says_so(self, page, running):
        running(None)

        assert "error" in page.ops()["organise_preview"]({})


class TestBrowse:
    def test_opens_browse_on_the_search(self, page, monkeypatch):
        opened: list = []
        monkeypatch.setattr(anki_compat, "open_browser", opened.append)

        assert page.ops()["open_browser"]({"query": "tag:topic::rag"}) == {"ok": True}
        assert opened == ["tag:topic::rag"]

    @pytest.mark.parametrize("query", ["", "   ", None, "x" * 700, ["a"]])
    def test_nothing_usable_opens_nothing(self, page, monkeypatch, query):
        monkeypatch.setattr(anki_compat, "open_browser", types.SimpleNamespace)

        assert "error" in page.ops()["open_browser"]({"query": query})


class _BundleService(_Service):
    """What a bundle's page asks of the running feature: its own path, by name."""

    def last_report(self, path=""):
        self.calls.append(("report", path))
        return self.report

    def preview_organise(self, done, path=""):
        self.calls.append(("preview", path))
        done({"count": 0})

    def apply_organise(self, fingerprint, done, path=""):
        self.calls.append(("apply", fingerprint, path))
        done({"moved": True})


@pytest.fixture
def bundle_page(pushed) -> StudyPathPage:
    host = FrameHost(
        eval_js=pushed.append, set_html=lambda _h: None, parent_widget=lambda: None
    )
    page = StudyPathPage(host, path="ielts")
    yield page
    page.close()


class TestABundlesPage:
    """ADR-128: a bundle with Study Path settings of its own has its own map."""

    def test_its_document_names_its_path(self):
        assert 'window.studyPathBundle = "ielts";' in build_study_path_html(
            dark=False, path="ielts"
        )
        assert 'window.studyPathBundle = "";' in build_study_path_html(dark=False)

    def test_it_asks_for_its_own_paths_map(self, bundle_page, running):
        service = running(_BundleService(_REPORT))

        assert bundle_page.ops()["refresh"]({})["state"] == "live"
        assert bundle_page.ops()["steps"]({"topic": "llm::rag"}) == {"key": "llm::rag"}
        bundle_page.ops()["organise_preview"]({})
        bundle_page.ops()["organise_apply"]({"fingerprint": "a" * 40})

        assert service.calls == [
            ("report", "ielts"),
            ("report", "ielts"),
            ("preview", "ielts"),
            ("apply", "a" * 40, "ielts"),
        ]

    def test_each_page_draws_only_its_own_paths_pushes(self, bundle_page, page, pushed):
        StudyPathService.notify({"state": "live", "path": "ielts"})
        StudyPathService.notify({"state": "live", "path": ""})
        StudyPathService.notify({"state": "off", "fsrs": True})

        drawn = [json.loads(s[s.index("(") + 1 : -1]) for s in pushed]
        assert sorted(json.dumps(d, sort_keys=True) for d in drawn) == sorted(
            json.dumps(d, sort_keys=True)
            for d in (
                {"state": "live", "path": "ielts"},
                {"state": "live", "path": ""},
                {"state": "off", "fsrs": True},
                {"state": "off", "fsrs": True},
            )
        )

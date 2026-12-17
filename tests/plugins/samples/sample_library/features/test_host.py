"""Starting and stopping the sample features: ``features/host`` (ADR-040)."""

from __future__ import annotations

import logging
import types

import pytest

from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.features import host as host_module
from omnia.plugins.samples.sample_library.features.host import SampleFeatureHost
from tests.plugins.samples.sample_library.features.feature_fakes import Echo
from tests.plugins.samples.sample_library.library_fakes import FakeRepo, write_sample


class _Broken(Echo):
    id = "broken"

    def attach(self, ctx, scope):
        raise RuntimeError("boom")

    def detach(self, ctx):
        raise RuntimeError("boom")


@pytest.fixture(autouse=True)
def features(monkeypatch):
    Echo.attached, Echo.detached = [], []
    registered = {"broken": _Broken, "echo": Echo}
    monkeypatch.setattr(host_module, "registered_sample_features", lambda: registered)
    return registered


@pytest.fixture
def catalog(tmp_path) -> SampleCatalog:
    features = {"echo": {}, "broken": {}}
    write_sample(tmp_path, "vocab", manifest={"features": features})
    return SampleCatalog(tmp_path)


def _ctx(repo=None):
    return types.SimpleNamespace(config=repo or FakeRepo(), web=object())


class TestStart:
    def test_attaches_each_feature_that_is_on_somewhere(self, catalog, caplog):
        host = SampleFeatureHost(lambda: catalog, lambda: ["Vocab"])
        with caplog.at_level(logging.ERROR):
            attached = host.start(_ctx())

        assert attached == ["echo"]
        assert [scope.applies_to("Vocab") for scope in Echo.attached] == [True]
        # The broken one is logged; it does not keep Echo off.
        assert "could not start broken" in caplog.text

    def test_a_feature_on_nowhere_is_not_attached(self, catalog):
        host = SampleFeatureHost(lambda: catalog, lambda: ["Basic"])
        assert host.start(_ctx()) == []
        assert Echo.attached == []

    def test_a_note_type_the_learner_switched_on_is_enough(self, catalog):
        repo = FakeRepo({"echo": {"note_types": {"Basic": {"enabled": True}}}})
        host = SampleFeatureHost(lambda: catalog, lambda: ["Basic"])

        assert "echo" in host.start(_ctx(repo))

    def test_settings_that_do_not_parse_leave_that_feature_off(self, catalog, caplog):
        repo = FakeRepo({"echo": {"prefix": {"not": "text"}}})
        host = SampleFeatureHost(lambda: catalog, lambda: ["Vocab"])
        with caplog.at_level(logging.ERROR):
            assert host.start(_ctx(repo)) == []
        assert "could not start echo" in caplog.text

    def test_unreadable_note_types_still_start_what_is_on_by_name(self, catalog):
        def closed():
            raise RuntimeError("collection closed")

        repo = FakeRepo({"echo": {"note_types": {"Basic": {"enabled": True}}}})
        host = SampleFeatureHost(lambda: catalog, closed)

        assert host.start(_ctx(repo)) == ["echo"]
        assert Echo.attached[0].applies_to("Basic")
        assert not Echo.attached[0].applies_to("Vocab")


class TestStop:
    def test_detaches_every_feature_even_one_never_attached(self, caplog):
        ctx = _ctx()
        with caplog.at_level(logging.ERROR):
            SampleFeatureHost.stop(ctx)
            SampleFeatureHost.stop(ctx)

        assert Echo.detached == [ctx, ctx]
        assert "could not stop broken" in caplog.text


class _Quiet(Echo):
    """Counts the times it was told it is on for no note type."""

    id = "quiet"
    idled: list = []

    def idle(self, ctx):
        _Quiet.idled.append(ctx)


class TestIdle:
    def test_a_feature_on_nowhere_is_told_so(self, catalog, monkeypatch):
        _Quiet.idled = []
        monkeypatch.setattr(
            host_module, "registered_sample_features", lambda: {"quiet": _Quiet}
        )
        host = SampleFeatureHost(lambda: catalog, lambda: ["Basic"])
        ctx = _ctx()

        assert host.start(ctx) == []
        assert _Quiet.idled == [ctx]

    def test_a_feature_that_is_on_is_never_idle(self, catalog, monkeypatch):
        _Quiet.idled = []
        monkeypatch.setattr(
            host_module, "registered_sample_features", lambda: {"quiet": _Quiet}
        )
        repo = FakeRepo({"quiet": {"note_types": {"Basic": {"enabled": True}}}})
        host = SampleFeatureHost(lambda: catalog, lambda: ["Basic"])

        assert host.start(_ctx(repo)) == ["quiet"]
        assert _Quiet.idled == []

    def test_a_stop_never_idles(self, monkeypatch):
        _Quiet.idled = []
        monkeypatch.setattr(
            host_module, "registered_sample_features", lambda: {"quiet": _Quiet}
        )

        SampleFeatureHost.stop(_ctx())

        assert _Quiet.idled == []

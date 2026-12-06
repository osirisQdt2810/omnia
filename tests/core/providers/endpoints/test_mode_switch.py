"""An endpoint asked to serve a chosen model in the mode the choice names (ADR-067).

A fake HTTP client stands for the server: ``/capabilities`` answers a report, ``PUT /setup``
records what was asked. No network.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.config.models import LLMSettings
from omnia.core.i18n import tr
from omnia.core.providers.endpoints.mode_switch import EndpointModeSwitch
from omnia.core.providers.errors import ProviderError


class _Server:
    """Answers ``GET /capabilities`` with ``report``; records each ``PUT /setup``."""

    def __init__(self, report: object, refusal: Exception | None = None) -> None:
        self.report = report
        self.refusal = refusal
        self.asked: list[tuple[str, str, object, dict]] = []

    def get_json(self, url, *, params=None, headers=None):
        self.asked.append(("GET", url, None, headers or {}))
        if isinstance(self.report, Exception):
            raise self.report
        return self.report

    def put_json(self, url, payload, *, headers=None):
        self.asked.append(("PUT", url, payload, headers or {}))
        if self.refusal is not None:
            raise self.refusal
        return {"job": {"id": "j1", "state": "fetching"}}

    def puts(self) -> list[object]:
        return [payload for method, _, payload, _ in self.asked if method == "PUT"]


def _switch(server: _Server, **endpoint) -> EndpointModeSwitch:
    llm = LLMSettings.parse_obj(
        {
            "custom": {
                "gpu": {
                    "base_url": "https://gpu.example/v1",
                    "api_key": "use",
                    **endpoint,
                }
            }
        }
    )
    return EndpointModeSwitch(llm, http=lambda: server)  # type: ignore[arg-type,return-value]


def _report(selection: dict, *, version: str = "0.5.0", **extra) -> dict:
    return {
        "version": version,
        "modes": {
            "cpu": {"supported": True},
            "gpu": {"supported": True},
        },
        "models": {
            "text": {"cpu": [{"id": "q"}], "gpu": [{"id": "q", "runs_on": "gpu"}]},
            "stt": {"cpu": [{"id": "w"}, {"id": "w2"}], "gpu": [{"id": "w"}]},
        },
        "selection": selection,
        "control": {"can_setup": True},
        **extra,
    }


_SERVED_ON_CPU = {
    "choices": {
        "text": {"model": "q", "mode": "cpu"},
        "stt": [{"model": "w2", "mode": "cpu"}],
    }
}


class TestServedThereAlready:
    def test_nothing_is_asked(self):
        server = _Server(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "cpu")

        assert answer.payload() == {"ensured": "ok", "message": ""}
        assert server.puts() == []

    @pytest.mark.parametrize("mode", ["", "tpu"])
    def test_a_choice_without_a_known_mode_asks_nothing(self, mode):
        server = _Server(_report(_SERVED_ON_CPU))

        assert _switch(server).ensure("custom:gpu", "text", "q", mode).state == "ok"
        assert server.asked == []

    def test_a_server_without_modes_has_nothing_to_do(self):
        server = _Server(ProviderError("HTTP 404 from x: {}", status_code=404))

        assert _switch(server).ensure("custom:gpu", "text", "q", "gpu").state == "ok"


class TestAnAdminKey:
    def test_the_server_is_asked_to_load_it_in_that_mode(self):
        server = _Server(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "loading"
        assert "loading q on GPU" in tr(answer.message)
        assert server.puts() == [{"text": {"model": "q", "mode": "gpu"}, "load": True}]

    def test_a_load_drops_the_model_lists_kept_from_before(self, monkeypatch):
        from omnia.core.providers.endpoints import EndpointModelLister

        forgotten: list[bool] = []
        monkeypatch.setattr(
            EndpointModelLister,
            "forget",
            classmethod(lambda cls: forgotten.append(True)),
        )

        _switch(_Server(_report(_SERVED_ON_CPU))).ensure(
            "custom:gpu", "text", "q", "gpu"
        )

        assert forgotten, "a list badging the old selection as served was kept"

    def test_nothing_to_load_keeps_the_model_lists(self, monkeypatch):
        from omnia.core.providers.endpoints import EndpointModelLister

        forgotten: list[bool] = []
        monkeypatch.setattr(
            EndpointModelLister,
            "forget",
            classmethod(lambda cls: forgotten.append(True)),
        )

        _switch(_Server(_report(_SERVED_ON_CPU))).ensure(
            "custom:gpu", "text", "q", "cpu"
        )

        assert forgotten == []

    def test_a_speech_model_joins_the_others_it_serves(self):
        server = _Server(_report(_SERVED_ON_CPU))

        _switch(server).ensure("custom:gpu", "stt", "w", "gpu")

        assert server.puts() == [
            {
                "stt": [{"model": "w", "mode": "gpu"}, {"model": "w2", "mode": "cpu"}],
                "load": True,
            }
        ]

    def test_it_asks_with_the_admin_key_when_the_card_has_one(self):
        server = _Server(_report(_SERVED_ON_CPU))

        _switch(server, admin_token="adm").ensure("custom:gpu", "text", "q", "gpu")

        assert {headers["Authorization"] for *_, headers in server.asked} == {
            "Bearer adm"
        }

    def test_a_refusal_says_the_servers_reason(self):
        from omnia.core.providers.endpoints.server_control import ServerRefusedError

        refused = ServerRefusedError(
            "not enough disk: need 2 GB", status_code=507, code="disk_full"
        )
        server = _Server(_report(_SERVED_ON_CPU), refusal=refused)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        # The refusal comes from ServerControl's own parsing of the error body.
        assert answer.state == "refused"
        assert "need 2 GB" in tr(answer.message)


class TestAKeyThatMayOnlyUseTheServer:
    def test_it_says_where_the_server_runs_it_never_falls_back(self):
        report = _report(_SERVED_ON_CPU, control={"can_setup": False})
        server = _Server(report)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == (
            "This server runs q on CPU; ask its admin or pick CPU."
        )
        assert server.puts() == []

    def test_a_model_it_does_not_serve_at_all_says_so(self):
        report = _report(_SERVED_ON_CPU, control={"can_setup": False})

        answer = _switch(_Server(report)).ensure("custom:gpu", "stt", "w", "cpu")

        assert answer.state == "refused"
        assert "does not serve w yet" in tr(answer.message)


class TestWhatTheServerCannotDo:
    def test_an_unsupported_mode_says_why(self):
        report = _report(
            _SERVED_ON_CPU,
            modes={
                "cpu": {"supported": True},
                "gpu": {"supported": False, "reason_code": "no_gpu", "reason": "x"},
            },
        )
        server = _Server(report)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == "This server cannot run GPU: No GPU was found."
        assert server.puts() == []

    def test_an_older_server_in_another_mode_is_switched_in_keys_not_here(self):
        report = _report({"mode": "cpu", "text": "q", "stt": []}, version="0.4.2")
        server = _Server(report)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert "one mode (CPU now" in tr(answer.message)
        assert server.puts() == []

    def test_an_older_server_in_that_mode_loads_the_model(self):
        report = _report({"mode": "gpu", "text": "", "stt": []}, version="0.4.2")
        server = _Server(report)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "loading"
        assert server.puts() == [{"load": True, "text": "q"}]

    def test_an_unreachable_server_says_so(self):
        server = _Server(ProviderError("connection refused"))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert "connection refused" in tr(answer.message)


def test_the_payload_is_json():
    answer = _switch(_Server(_report(_SERVED_ON_CPU))).ensure(
        "custom:gpu", "text", "q", "gpu"
    )

    assert json.loads(json.dumps(answer.payload()))["ensured"] == "loading"

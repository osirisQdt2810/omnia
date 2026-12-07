"""An endpoint asked to serve a chosen model in the mode the choice names (ADR-067).

A fake HTTP client stands for an omnia-infer 0.7: its machine, prepared models and selection
answer from a table, and ``PUT /admin/selection`` records what was asked. No network.
"""

from __future__ import annotations

import json
from urllib.parse import urlsplit

import pytest

from omnia.core.components.config.models import LLMSettings
from omnia.core.intelligence.providers.endpoints.mode_switch import EndpointModeSwitch
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import tr
from tests.core.system.native_runtimes.omnia_infer.report import samples


class _Server:
    """Answers the catalog's GETs from ``answers``; records each ``PUT /admin/selection``."""

    def __init__(self, answers: object, refusal: Exception | None = None) -> None:
        self.answers = answers
        self.refusal = refusal
        self.asked: list[tuple[str, str, object, dict]] = []

    def get_bytes(self, url, *, params=None, headers=None):
        self.asked.append(("GET", url, None, headers or {}))
        if isinstance(self.answers, Exception):
            raise self.answers
        path = urlsplit(url).path
        if path not in self.answers:
            raise ProviderError(
                f"HTTP 404 from {url}", status_code=404, body=b'{"detail": "Not Found"}'
            )
        return json.dumps(self.answers[path]).encode()

    def put_json(self, url, payload, *, headers=None):
        self.asked.append(("PUT", url, payload, headers or {}))
        if self.refusal is not None:
            raise self.refusal
        return {"id": "j1", "kind": "selection", "target": "", "state": "running"}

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


_BOTH = {
    "cpu": samples.mode(env="prepared", weights="present"),
    "gpu": samples.mode(env="prepared"),
}


def _report(selection: dict, *, machine: dict | None = None, **routes) -> dict:
    """The answers of an omnia-infer 0.7 serving ``selection``."""
    return {
        "/health": samples.HEALTH,
        "/admin/machine": machine or samples.MACHINE,
        "/admin/models": {
            "models": [
                samples.model("q", "text", "Q", 100, _BOTH),
                samples.model("w", "stt", "W", 100, _BOTH),
                samples.model(
                    "w2", "stt", "W2", 100, {"cpu": samples.mode(env="prepared")}
                ),
            ],
            "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
        },
        "/admin/selection": selection,
        **routes,
    }


_SERVED_ON_CPU = {
    "text": {"model": "q", "mode": "cpu"},
    "stt": [{"model": "w2", "mode": "cpu"}],
}


def _use_only(answers: dict) -> _Server:
    """A server that refuses this key the admin-only probe (a use-only key)."""

    class _UseOnly(_Server):
        def get_bytes(self, url, *, params=None, headers=None):
            if "diagnostics=true" in url:
                self.asked.append(("GET", url, None, headers or {}))
                body = b'{"error": {"message": "admin", "code": "forbidden"}}'
                raise ProviderError("HTTP 403 from x", status_code=403, body=body)
            return super().get_bytes(url, params=params, headers=headers)

    return _UseOnly(answers)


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

    def test_a_server_that_is_not_an_omnia_infer_has_nothing_to_do(self):
        server = _Server({})  # no /admin, and no omnia-infer /health either

        assert _switch(server).ensure("custom:gpu", "text", "q", "gpu").state == "ok"
        assert server.puts() == []


class TestAnAdminKey:
    def test_the_server_is_asked_to_load_it_in_that_mode(self):
        server = _Server(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "loading"
        assert "loading q on GPU" in tr(answer.message)
        (put,) = server.puts()
        assert put["text"]["model"] == "q" and put["text"]["mode"] == "gpu"
        assert put["load"] is True

    def test_a_load_drops_the_model_lists_kept_from_before(self, monkeypatch):
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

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
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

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

        (put,) = server.puts()
        assert [(c["model"], c["mode"]) for c in put["stt"]] == [
            ("w", "gpu"),
            ("w2", "cpu"),
        ]
        assert put["text"] is None  # every other kind is left as it is

    def test_a_model_not_prepared_here_says_prepare_it_in_native_runtimes(self):
        # This computer's own runtime (its endpoint carries the runtime mark).
        server = _Server(_report(_SERVED_ON_CPU))

        answer = _switch(server, runtime="omnia_infer").ensure(
            "custom:gpu", "stt", "w2", "gpu"
        )

        assert answer.state == "refused"
        assert "prepare it in AI settings → Native runtimes" in tr(answer.message)

    def test_a_server_refusing_it_as_not_prepared_here_says_the_same(self):
        refused = ProviderError(
            "HTTP 409 from x",
            status_code=409,
            body=b'{"error": {"message": "x", "code": "model_not_prepared", "model": "q"}}',
        )
        server = _Server(_report(_SERVED_ON_CPU), refusal=refused)

        answer = _switch(server, runtime="omnia_infer").ensure(
            "custom:gpu", "text", "q", "gpu"
        )

        assert "prepare it in AI settings → Native runtimes" in tr(answer.message)

    def test_it_asks_with_the_admin_key_when_the_card_has_one(self):
        server = _Server(_report(_SERVED_ON_CPU))

        _switch(server, admin_token="adm").ensure("custom:gpu", "text", "q", "gpu")

        admin = [headers for _, url, _, headers in server.asked if "/admin/" in url]
        assert {headers["Authorization"] for headers in admin} == {"Bearer adm"}

    def test_a_refusal_is_said_in_omnias_words(self):
        refused = ProviderError(
            "HTTP 409 from x",
            status_code=409,
            body=b'{"error": {"message": "x", "code": "model_not_prepared", "model": "q"}}',
        )
        server = _Server(_report(_SERVED_ON_CPU), refusal=refused)

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == (
            "q is not prepared on this server: its operator prepares models on the server."
        )

    def test_a_model_not_prepared_in_that_mode_is_not_asked_for(self):
        server = _Server(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "stt", "w2", "gpu")

        assert answer.state == "refused"
        assert "has not prepared w2 for GPU" in tr(answer.message)
        assert server.puts() == []


class TestAKeyThatMayOnlyUseTheServer:
    def test_it_says_where_the_server_runs_it_never_falls_back(self):
        server = _use_only(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == (
            "This server runs q on CPU; ask its admin or pick CPU."
        )
        assert server.puts() == []

    def test_a_model_it_does_not_serve_at_all_says_so(self):
        server = _use_only(_report(_SERVED_ON_CPU))

        answer = _switch(server).ensure("custom:gpu", "stt", "w", "cpu")

        assert answer.state == "refused"
        assert "does not serve w yet" in tr(answer.message)


class TestWhatTheServerCannotDo:
    def test_an_unsupported_mode_says_why(self):
        machine = {
            **samples.MACHINE,
            "mode_support": {
                "cpu": {"supported": True},
                "gpu": {"supported": False, "reason_code": "no_gpu", "reason": "x"},
            },
        }
        server = _Server(_report(_SERVED_ON_CPU, machine=machine))

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == "This server cannot run GPU: No GPU was found."
        assert server.puts() == []

    def test_an_omnia_infer_older_than_0_7_says_so(self):
        server = _Server(
            {**_report(_SERVED_ON_CPU), "/health": {"ok": True, "version": "0.6.4"}}
        )

        answer = _switch(server).ensure("custom:gpu", "text", "q", "gpu")

        assert answer.state == "refused"
        assert tr(answer.message) == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.7 or newer."
        )
        assert server.puts() == []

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

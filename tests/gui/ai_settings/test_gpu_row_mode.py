"""Mode (CPU | GPU) and the recommended models on an endpoint card's GPU row.

The controller half asks the card's server for ``/capabilities`` (replaced here) and decides
whether the learner may switch: only on this machine's managed omnia-infer. The page half runs the
shipped receiver in node over the fake DOM.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.providers.endpoints.server_control import ServerControl
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.omnia_infer import (
    OmniaInferEndpointLink,
    RuntimeStatus,
    ServerCapabilities,
    SetupState,
)
from omnia.gui.ai_settings.html import build_ai_settings_html
from tests.gui.ai_settings.test_default_save_bar import _PAGE
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

_REPORT = {
    "version": "0.3.0",
    "current_mode": "cpu",
    "modes": {
        "cpu": {"supported": True, "backend": "cpu", "engine_ready": True},
        "gpu": {
            "supported": False,
            "reason_code": "no_gpu",
            "reason": "no GPU was found",
        },
    },
    "recommended_models": {
        "cpu": [
            {"id": "qwen3-1.7b-q4_k_m", "size_mb": 1100, "recommended": True},
            {"id": "qwen3-4b-instruct-2507-q4_k_m", "size_mb": 2500},
        ],
        "gpu": [],
    },
    "models_present": ["qwen3-1.7b-q4_k_m"],
}


class _Runtime:
    def __init__(self, allowed=frozenset({"switch"})) -> None:
        self.allowed = allowed
        self.state = SetupState.RUNNING
        self.cli_asked = 0

    def status(self) -> RuntimeStatus:
        return RuntimeStatus(
            state=self.state,
            allowed=self.allowed,
            desired="running",
            mode="cpu",
            model="qwen3-1.7b-q4_k_m",
            port=8771,
        )

    def capabilities(self) -> ServerCapabilities:
        self.cli_asked += 1
        return ServerCapabilities.parse(_REPORT)


@pytest.fixture
def setup(config_dir, monkeypatch):
    from omnia.core import anki_compat
    from omnia.core.config.repository import ConfigRepository
    from omnia.core.config.storage.loader import ConfigLoader
    from omnia.gui.ai_settings.controllers.omnia_infer import OmniaInferController

    def run_now(fn, on_success=None, on_failure=None, label="", uses_collection=True):
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_now)
    repo = ConfigRepository(ConfigLoader(config_dir))
    managed = OmniaInferEndpointLink(repo).link(
        base_url="http://127.0.0.1:8771/v1", token="t" * 43, model="m"
    )
    repo.add_custom_provider("llm", "remote")
    repo.set_provider_fields(
        "llm",
        "custom:remote",
        [("base_url", "text", "https://gpu.example/v1"), ("api_key", "secret", "k")],
    )
    evals: list[str] = []
    runtime = _Runtime()
    ctx = types.SimpleNamespace(
        repo=repo, eval_js=evals.append, friendly=lambda exc, prefix: f"{prefix}: {exc}"
    )
    controller = OmniaInferController(ctx, runtime=lambda: runtime)  # type: ignore[arg-type]
    return types.SimpleNamespace(
        controller=controller, evals=evals, runtime=runtime, managed=managed
    )


def _pushed(evals: list[str]) -> dict:
    assert evals, "nothing was pushed"
    last = evals[-1]
    assert last.startswith("window.__snEndpointCapabilities(")
    args = last[len("window.__snEndpointCapabilities(") : -2]
    provider, payload = json.loads(f"[{args}]")
    return {"provider": provider, **payload}


class TestTheController:
    def test_the_managed_endpoint_may_switch(self, setup, monkeypatch):
        monkeypatch.setattr(ServerControl, "capabilities", lambda self: _REPORT)

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        got = _pushed(setup.evals)
        assert got["managed"] is True and got["can_switch"] is True
        assert got["modes"]["gpu"]["supported"] is False
        assert got["modes"]["gpu"]["reason"]
        assert [m["id"] for m in got["models"]["cpu"]] == [
            "qwen3-1.7b-q4_k_m",
            "qwen3-4b-instruct-2507-q4_k_m",
        ]

    def test_another_server_is_read_only(self, setup, monkeypatch):
        monkeypatch.setattr(ServerControl, "capabilities", lambda self: _REPORT)

        setup.controller.on_endpoint_capabilities({"provider": "custom:remote"})

        assert _pushed(setup.evals)["managed"] is False

    def test_an_older_server_keeps_todays_row(self, setup, monkeypatch):
        monkeypatch.setattr(ServerControl, "capabilities", lambda self: None)

        setup.controller.on_endpoint_capabilities({"provider": "custom:remote"})

        assert _pushed(setup.evals) == {
            "provider": "custom:remote",
            "unsupported": True,
        }

    def test_a_managed_server_that_is_down_is_answered_by_the_command_line(
        self, setup, monkeypatch
    ):
        def refused(self):
            raise ProviderError("connection refused")

        monkeypatch.setattr(ServerControl, "capabilities", refused)

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert setup.runtime.cli_asked == 1
        assert _pushed(setup.evals)["managed"] is True

    def test_an_uninstalled_runtimes_endpoint_keeps_todays_row(
        self, setup, monkeypatch
    ):
        def refused(self):
            raise ProviderError("connection refused")

        monkeypatch.setattr(ServerControl, "capabilities", refused)
        setup.runtime.state = SetupState.NOT_INSTALLED

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert _pushed(setup.evals) == {"provider": setup.managed, "unsupported": True}
        assert setup.runtime.cli_asked == 0

    def test_a_remote_server_that_is_down_is_an_error(self, setup, monkeypatch):
        def refused(self):
            raise ProviderError("connection refused")

        monkeypatch.setattr(ServerControl, "capabilities", refused)

        setup.controller.on_endpoint_capabilities({"provider": "custom:remote"})

        assert "connection refused" in _pushed(setup.evals)["error"]
        assert setup.runtime.cli_asked == 0

    def test_a_switch_the_row_does_not_allow_is_not_offered(self, setup, monkeypatch):
        monkeypatch.setattr(ServerControl, "capabilities", lambda self: _REPORT)
        setup.runtime.allowed = frozenset({"restart"})

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert _pushed(setup.evals)["can_switch"] is False


# --- the page ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def script() -> str:
    page = build_ai_settings_html(dark=False, catalog={}, tab="text", account={})
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


_CARD = """
const _plain = document.createElement;
document.createElement = function (tag) {
  const node = _plain(tag);
  node.dataset = {};
  return node;
};
window.confirm = function () { return true; };
const card = make(document.body, "div", {class: "sn-key-card"});
card.dataset = {provider: "custom:omnia-infer (local)"};
const modeRowEl = make(card, "div", {class: "sn-key-field sn-key-mode"});
make(modeRowEl, "div", {class: "sn-key-controls sn-key-mode-controls"});
function radios() {
  return card.querySelectorAll("input").map(function (r) {
    return {value: r.value, checked: r.checked, disabled: r.disabled};
  });
}
function models() {
  return card.querySelectorAll(".sn-key-mode-model").map(function (m) {
    return {model: m.dataset.model, button: m.tagName === "BUTTON"};
  });
}
"""


def _receive(run_in_page, script: str, payload: dict, *checks: str) -> list:
    return run_in_page(
        _PAGE,
        script,
        _CARD,
        "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
        f"{json.dumps(payload)});",
        *checks,
    )


def _managed(**extra) -> dict:
    payload = {
        **ServerCapabilities.parse(_REPORT).payload(),
        "managed": True,
        "can_switch": True,
        "mode": "cpu",
        "model": "qwen3-1.7b-q4_k_m",
    }
    payload.update(extra)
    return payload


class TestTheRowDrawsIt:
    def test_an_unsupported_gpu_is_disabled_with_its_reason(self, run_in_page, script):
        shown, text = _receive(
            run_in_page,
            script,
            _managed(),
            "out.push(radios()); out.push(card.textContent);",
        )

        assert shown == [
            {"value": "cpu", "checked": True, "disabled": False},
            {"value": "gpu", "checked": False, "disabled": True},
        ]
        assert "No GPU was found." in text

    def test_the_models_follow_the_mode_and_can_be_picked(self, run_in_page, script):
        (listed,) = _receive(run_in_page, script, _managed(), "out.push(models());")

        assert listed == [
            {"model": "qwen3-1.7b-q4_k_m", "button": True},
            {"model": "qwen3-4b-instruct-2507-q4_k_m", "button": True},
        ]

    def test_picking_a_model_switches(self, run_in_page, script):
        (sent,) = _receive(
            run_in_page,
            script,
            _managed(),
            "fire(card.querySelectorAll('.sn-key-mode-model')[1], 'click');"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice(6)); })"
            ".filter(function (e) { return e.op === 'omnia_infer_switch'; })"
            ".map(function (e) { return e.data; }));",
        )

        assert sent == [{"mode": "cpu", "model": "qwen3-4b-instruct-2507-q4_k_m"}]

    def test_a_remote_server_is_shown_read_only(self, run_in_page, script):
        payload = {**ServerCapabilities.parse(_REPORT).payload(), "managed": False}

        shown, listed = _receive(
            run_in_page,
            script,
            payload,
            "out.push(radios()); out.push(models());",
        )

        assert all(radio["disabled"] for radio in shown)
        assert not any(model["button"] for model in listed)

    def test_an_older_server_hides_the_mode_line(self, run_in_page, script):
        (hidden,) = _receive(
            run_in_page, script, {"unsupported": True}, "out.push(modeRowEl.hidden);"
        )

        assert hidden is True

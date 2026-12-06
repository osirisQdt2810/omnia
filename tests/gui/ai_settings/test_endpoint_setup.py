"""An endpoint card's Models & mode: the controller over a fake server, and the row the page draws.

The controller half replaces :class:`ServerControl` with a recording fake and runs background
work at once; the repository is real, so a finished job's models land in ``providers.toml``. The
page half runs the shipped receivers in node over the fake DOM.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.providers.endpoints.server_control import ServerRefusedError
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.omnia_infer import OmniaInferEndpointLink, ServerCapabilities
from omnia.gui.ai_settings.html import build_ai_settings_html
from tests.core.runtime.omnia_infer.report.test_capabilities import _REPORT, _REPORT_04
from tests.gui.ai_settings.test_default_save_bar import _PAGE
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()


def _job(state: str, **extra) -> dict:
    return {
        "selection": extra.pop(
            "selection", {"mode": "cpu", "text": "qwen3-1.7b-q4_k_m", "stt": []}
        ),
        "job": {"id": "j1", "state": state, "percent": -1, **extra},
    }


class _Server:
    """A ServerControl stand-in: records what was asked and with which key."""

    def __init__(self) -> None:
        self.report: dict | None = _REPORT_04
        self.job: dict | None = _job("fetching", step="model", percent=10)
        self.refusal: Exception | None = None
        self.calls: list[tuple] = []

    def make(self, base_url: str, key: str, auto: bool) -> _Server:
        self.calls.append(("make", base_url, key, auto))
        return self

    def capabilities(self):
        self.calls.append(("capabilities",))
        return self.report

    def request_setup(self, *, mode=None, text=None, stt=None, load=True):
        self.calls.append(("request", mode, text, stt))
        if self.refusal is not None:
            raise self.refusal
        return self.job

    def setup_status(self):
        self.calls.append(("status",))
        return self.job

    def cancel_setup(self):
        self.calls.append(("cancel",))
        return self.job


class _Runtime:
    def __init__(self) -> None:
        self.running = True
        self.refuse = False
        self.wakes = 0

    def endpoint(self):
        return ("http://127.0.0.1:8771/v1", "t" * 43) if self.running else None

    def wake(self) -> None:
        self.wakes += 1
        if self.refuse:
            raise ProviderError("omnia-infer is stopped — press Restart")
        self.running = True


@pytest.fixture
def setup(config_dir, monkeypatch):
    from omnia.core import anki_compat
    from omnia.core.config.repository import ConfigRepository
    from omnia.core.config.storage.loader import ConfigLoader
    from omnia.gui.ai_settings.controllers.endpoint_setup import (
        EndpointSetupController,
    )

    def run_now(fn, on_success=None, on_failure=None, label="", uses_collection=True):
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_now)
    monkeypatch.setattr(anki_compat, "call_on_main_and_wait", lambda work: work())
    repo = ConfigRepository(ConfigLoader(config_dir))
    managed = OmniaInferEndpointLink(repo).link(
        base_url="http://127.0.0.1:8771/v1", token="t" * 43
    )
    repo.add_custom_provider("llm", "gpu")
    repo.set_provider_fields(
        "llm",
        "custom:gpu",
        [("base_url", "text", "https://gpu.example/v1"), ("api_key", "secret", "use")],
    )
    evals: list[str] = []
    server, runtime = _Server(), _Runtime()
    ctx = types.SimpleNamespace(
        repo=repo, eval_js=evals.append, friendly=lambda exc, prefix: f"{prefix}: {exc}"
    )
    monkeypatch.setattr(EndpointSetupController, "_asked", {})
    controller = EndpointSetupController(
        ctx,  # type: ignore[arg-type]
        runtime=lambda: runtime,  # type: ignore[arg-type,return-value]
        control=server.make,  # type: ignore[arg-type]
    )
    return types.SimpleNamespace(
        controller=controller,
        evals=evals,
        server=server,
        runtime=runtime,
        repo=repo,
        managed=managed,
    )


def _pushed(evals: list[str], hook: str) -> dict:
    found = [e for e in evals if e.startswith(f"window.{hook}(")]
    assert found, f"nothing was pushed to {hook}"
    args = found[-1][len(f"window.{hook}(") : -2]
    provider, payload = json.loads(f"[{args}]")
    return {"provider": provider, **payload}


class TestReadingTheServer:
    def test_the_managed_endpoint_shows_both_kinds_and_may_change(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        got = _pushed(setup.evals, "__snEndpointCapabilities")
        assert got["managed"] is True
        assert got["kinds"] == ["text", "stt"]
        assert got["control"]["can_setup"] is True

    def test_drawing_the_card_never_starts_the_managed_server(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_capabilities(
            {"provider": setup.managed, "auto": True}
        )

        got = _pushed(setup.evals, "__snEndpointCapabilities")
        assert got["not_running"] is True
        assert setup.runtime.wakes == 0
        assert ("capabilities",) not in setup.server.calls

    def test_refresh_starts_it_when_the_learner_left_it_running(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert setup.runtime.wakes == 1
        assert ("capabilities",) in setup.server.calls

    def test_a_stopped_server_says_press_restart(self, setup):
        setup.runtime.running = False
        setup.runtime.refuse = True

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert (
            "press Restart" in _pushed(setup.evals, "__snEndpointCapabilities")["error"]
        )

    def test_a_remote_card_asks_with_its_admin_key_when_it_has_one(self, setup):
        setup.repo.set_provider_fields(
            "llm", "custom:gpu", [("admin_token", "secret", "adm")]
        )

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert setup.server.calls[0] == ("make", "https://gpu.example/v1", "adm", False)
        assert _pushed(setup.evals, "__snEndpointCapabilities")["managed"] is False

    def test_without_an_admin_key_it_asks_with_the_api_key(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert setup.server.calls[0][2] == "use"

    def test_an_older_server_keeps_todays_card(self, setup):
        setup.server.report = None

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointCapabilities") == {
            "provider": "custom:gpu",
            "unsupported": True,
        }

    def test_a_03_server_is_read_only(self, setup):
        setup.server.report = _REPORT

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        got = _pushed(setup.evals, "__snEndpointCapabilities")
        assert got["control"] is None and got["kinds"] == ["text"]

    def test_a_card_with_no_address_asks_nothing(self, setup):
        setup.repo.add_custom_provider("llm", "empty")

        setup.controller.on_endpoint_capabilities({"provider": "custom:empty"})

        assert setup.server.calls == []


class TestChangingIt:
    def test_a_speech_pick_sends_only_the_speech_models(self, setup):
        setup.controller.on_endpoint_setup(
            {"provider": "custom:gpu", "stt": ["whisper-small.en"]}
        )

        assert ("request", None, None, ["whisper-small.en"]) in setup.server.calls
        got = _pushed(setup.evals, "__snEndpointSetup")
        assert got["running"] is True and got["step_label"] == "Downloading the model"

    def test_a_mode_pick_sends_the_mode(self, setup):
        setup.controller.on_endpoint_setup({"provider": setup.managed, "mode": "gpu"})

        assert ("request", "gpu", None, None) in setup.server.calls

    def test_an_unknown_mode_is_refused_before_anything_is_sent(self, setup):
        setup.controller.on_endpoint_setup({"provider": "custom:gpu", "mode": "tpu"})

        assert setup.server.calls == []
        assert _pushed(setup.evals, "__snEndpointSetup")["error_code"] == "bad_request"

    def test_a_key_that_may_not_change_the_server_is_told_to_paste_an_admin_key(
        self, setup
    ):
        setup.server.refusal = ServerRefusedError(
            "this token may use the server but not change it",
            status_code=403,
            code="forbidden",
        )

        setup.controller.on_endpoint_setup({"provider": "custom:gpu", "text": "q"})

        got = _pushed(setup.evals, "__snEndpointSetup")
        assert got["error_code"] == "forbidden"
        assert "admin key" in got["error"]

    def test_disk_full_says_the_sizes(self, setup):
        setup.server.refusal = ServerRefusedError(
            "not enough disk space: need 2.1 GB, have 0.9 GB",
            status_code=507,
            code="disk_full",
        )

        setup.controller.on_endpoint_setup({"provider": "custom:gpu", "text": "big"})

        assert (
            "need 2.1 GB, have 0.9 GB"
            in _pushed(setup.evals, "__snEndpointSetup")["error"]
        )

    def test_a_managed_pick_starts_the_server_first(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_setup({"provider": setup.managed, "text": "q"})

        assert setup.runtime.wakes == 1


def _picked(setup, provider: str, job_id: str = "j1", **change) -> None:
    """A pick on the card (a text model unless ``change`` says) started job ``job_id``."""
    setup.server.job = _job("fetching", id=job_id)
    if not job_id:
        del setup.server.job["job"]["id"]
    setup.controller.on_endpoint_setup(
        {"provider": provider, **(change or {"text": "q"})}
    )


class TestFollowingTheJob:
    def test_a_finished_job_points_the_card_at_the_served_models(self, setup):
        _picked(setup, setup.managed, text="q", stt=["whisper-small.en"])
        setup.server.job = _job(
            "done",
            selection={
                "mode": "cpu",
                "text": "qwen3-1.7b-q4_k_m",
                "stt": ["whisper-small.en"],
            },
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == (
            "qwen3-1.7b-q4_k_m",
            "whisper-small.en",
        )
        got = _pushed(setup.evals, "__snEndpointSetup")
        assert got["state"] == "done"
        assert got["remembered"] == {
            "text_model": "qwen3-1.7b-q4_k_m",
            "stt_model": "whisper-small.en",
        }

    def test_a_text_pick_never_clears_the_speech_model(self, setup):
        # The server sends its whole selection: no speech model of its own (a remote one
        # serving Whisper from its config) must not empty the card's.
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("stt_model", "text", "whisper-small.en")]
        )
        _picked(setup, setup.managed, text="q")
        setup.server.job = _job(
            "done", selection={"mode": "cpu", "text": "q", "stt": []}
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("q", "whisper-small.en")

    def test_a_malformed_model_id_is_never_written(self, setup):
        _picked(setup, setup.managed, text="q")
        setup.server.job = _job("done", selection={"text": {"id": "x"}, "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("", "")

    def test_a_mode_pick_writes_no_model(self, setup):
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "typed")]
        )
        _picked(setup, setup.managed, mode="gpu")
        setup.server.job = _job(
            "done", selection={"mode": "gpu", "text": "", "stt": []}
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("typed", "")

    def test_an_earlier_jobs_end_read_late_keeps_the_pick_pending(self, setup):
        # The poll the card's draw sent answers after the pick: the earlier job j1 is done.
        _picked(setup, setup.managed, job_id="j2")
        setup.server.job = _job("done", id="j1", selection={"text": "old", "stt": []})
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        setup.server.job = _job("done", id="j2", selection={"text": "q", "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("q", "")

    def test_a_jobless_reading_keeps_the_pick_pending(self, setup):
        # The gateway restarted mid-change: GET /setup has no job (idle) for a moment.
        _picked(setup, setup.managed, job_id="j2")
        setup.server.job = {"selection": {"text": "", "stt": []}}
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        setup.server.job = _job("done", id="j2", selection={"text": "q", "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("q", "")

    def test_a_pick_that_failed_is_forgotten(self, setup):
        # A server that sends no job id: the failed pick must not claim a later job.
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "typed")]
        )
        _picked(setup, setup.managed, job_id="")
        setup.server.job = {"job": {"state": "failed", "error": "bad"}}
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        setup.server.job = {"selection": {"text": "other"}, "job": {"state": "done"}}

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("typed", "")

    def test_a_server_without_job_ids_still_finishes_the_pick(self, setup):
        _picked(setup, setup.managed, job_id="")
        setup.server.job = {
            "selection": {"text": "q", "stt": []},
            "job": {"state": "done"},
        }

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("q", "")

    def test_a_job_this_session_did_not_ask_for_leaves_the_card_alone(self, setup):
        # Opening Keys reads the server's last job: a model typed by hand stays.
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "typed")]
        )
        _picked(setup, setup.managed, job_id="mine")
        setup.server.job = _job("done", id="someone-elses")

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("typed", "")
        assert "remembered" not in _pushed(setup.evals, "__snEndpointSetup")

    def test_reading_it_again_writes_nothing_more(self, setup, config_dir):
        _picked(setup, setup.managed)
        setup.server.job = _job("done")
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        stamp = (config_dir / "providers.toml").stat().st_mtime_ns

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert (config_dir / "providers.toml").stat().st_mtime_ns == stamp

    def test_a_selection_naming_one_kind_leaves_the_other_alone(self, setup):
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("stt_model", "text", "kept-stt")]
        )
        _picked(setup, setup.managed)
        setup.server.job = {
            "selection": {"text": "q"},
            "job": {"id": "j1", "state": "done"},
        }

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("q", "kept-stt")
        assert _pushed(setup.evals, "__snEndpointSetup")["remembered"] == {
            "text_model": "q"
        }

    def test_a_done_job_without_a_selection_leaves_the_card_alone(self, setup):
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "kept")]
        )
        _picked(setup, setup.managed)
        setup.server.job = {"job": {"id": "j1", "state": "done"}}

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert OmniaInferEndpointLink(setup.repo).models() == ("kept", "")

    def test_a_failed_job_says_why_and_changes_no_model(self, setup):
        setup.server.job = _job(
            "failed", error="sha256 mismatch for model.bin", error_code="fetch_failed"
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        got = _pushed(setup.evals, "__snEndpointSetup")
        assert "sha256 mismatch" in got["error"]
        assert OmniaInferEndpointLink(setup.repo).models() == ("", "")

    def test_cancel_deletes_the_job(self, setup):
        setup.server.job = _job("cancelled", error_code="cancelled")

        setup.controller.on_endpoint_setup_cancel({"provider": "custom:gpu"})

        assert ("cancel",) in setup.server.calls
        assert _pushed(setup.evals, "__snEndpointSetup")["state"] == "cancelled"

    def test_an_older_server_has_no_job(self, setup):
        setup.server.job = None

        setup.controller.on_endpoint_setup_status({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointSetup")["unsupported"] is True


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
const timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
const card = make(document.body, "div", {class: "sn-key-card"});
card.dataset = {provider: "custom:omnia-infer (local)"};
const textBox = make(card, "input", {class: "sn-key-input"});
textBox.dataset = {key: "text_model"};
textBox.setAttribute("data-key", "text_model");
const sttBox = make(card, "input", {class: "sn-key-input"});
sttBox.dataset = {key: "stt_model"};
sttBox.setAttribute("data-key", "stt_model");
const modeRowEl = make(card, "div", {class: "sn-key-field sn-key-mode"});
make(modeRowEl, "div", {class: "sn-key-controls sn-key-mode-controls"});
function radios() {
  return card.querySelectorAll(".sn-seg-btn").map(function (b) {
    return {value: b.dataset.mode, checked: b.className.indexOf("sn-seg-on") >= 0,
      disabled: b.disabled};
  });
}
function picks() {
  return card.querySelectorAll(".sn-key-mode-pick").map(function (p) {
    return {kind: p.dataset.kind, value: p.value, disabled: p.disabled,
      options: p.querySelectorAll("option").map(function (o) { return o.value; })};
  });
}
function sent(op) {
  return calls.map(function (m) { return JSON.parse(m.slice(6)); })
    .filter(function (e) { return e.op === op; }).map(function (e) { return e.data; });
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


def _payload(report: dict = _REPORT_04, **extra) -> dict:
    return {**ServerCapabilities.parse(report).payload(), "managed": True, **extra}


class TestTheRowDrawsIt:
    def test_mode_and_a_picker_per_kind(self, run_in_page, script):
        shown, listed = _receive(
            run_in_page, script, _payload(), "out.push(radios()); out.push(picks());"
        )

        # The mode it runs in is highlighted (nothing to press); the other one switches.
        assert shown == [
            {"value": "cpu", "checked": True, "disabled": True},
            {"value": "gpu", "checked": False, "disabled": False},
        ]
        assert listed[0] == {
            "kind": "text",
            "value": "qwen3-1.7b-q4_k_m",
            "disabled": False,
            "options": ["", "qwen3-1.7b-q4_k_m", "gemma-4-26b-a4b-it"],
        }
        assert listed[1]["kind"] == "stt" and listed[1]["value"] == ""

    def test_the_gpu_row_goes_while_the_server_runs_on_the_cpu(
        self, run_in_page, script
    ):
        """It offered "■ Stop GPU now" for a server in CPU mode, which has no GPU to free."""
        cpu, gpu = _receive(
            run_in_page,
            script,
            _payload(),
            "const gpuRow = make(card, 'div', {class: 'sn-key-field sn-key-server'});"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())}); out.push(gpuRow.hidden);"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload(selection={'mode': 'gpu', 'text': '', 'stt': []}))});"
            "out.push(gpuRow.hidden);",
        )

        assert (cpu, gpu) == (True, False)

    def test_a_large_model_is_marked_not_recommended_on_the_cpu(
        self, run_in_page, script
    ):
        text, groups = _receive(
            run_in_page,
            script,
            _payload(),
            "out.push(card.textContent);"
            "out.push(card.querySelectorAll('optgroup').map(function (g) {"
            " return g.label; }));",
        )

        assert (
            "gemma-4-26b-a4b-it — CPU · 16900 MB · not recommended on CPU (slow)"
            in text
        )
        assert "qwen3-1.7b-q4_k_m — CPU · 1107 MB · the default · downloaded" in text
        assert groups[:2] == ["Recommended", "Also runs here (slow, or may not fit)"]

    def test_a_key_that_may_not_change_it_shows_it_read_only_with_the_reason(
        self, run_in_page, script
    ):
        report = {
            **_REPORT_04,
            "control": {"can_setup": False, "reason_code": "not_admin", "reason": "x"},
        }

        shown, listed, text = _receive(
            run_in_page,
            script,
            _payload(report),
            "out.push(radios()); out.push(picks()); out.push(card.textContent);",
        )

        assert all(radio["disabled"] for radio in shown)
        assert all(pick["disabled"] for pick in listed)
        assert "paste an admin key" in text and "(it runs in CPU)" in text

    def test_a_03_server_is_shown_only_with_the_mode_it_runs_in(
        self, run_in_page, script
    ):
        shown, text = _receive(
            run_in_page,
            script,
            _payload(_REPORT),
            "out.push(radios()); out.push(card.textContent);",
        )

        assert all(radio["disabled"] for radio in shown)
        assert [radio["value"] for radio in shown if radio["checked"]] == ["cpu"]
        assert "cannot be changed from Omnia (it runs in CPU)" in text

    def test_a_hand_config_server_says_its_mode_is_fixed(self, run_in_page, script):
        report = {
            **_REPORT_04,
            "current_mode": "gpu",
            "selection": {"mode": "gpu", "text": "gemma", "stt": []},
            "control": {
                "can_setup": False,
                "reason_code": "not_managed",
                "reason": "x",
            },
        }

        shown, text = _receive(
            run_in_page,
            script,
            _payload(report),
            "out.push(radios()); out.push(card.textContent);",
        )

        assert [radio["value"] for radio in shown if radio["checked"]] == ["gpu"]
        assert all(radio["disabled"] for radio in shown)
        assert "its mode is fixed at GPU" in text and "managed home" in text

    def test_every_model_says_where_it_runs(self, run_in_page, script):
        report = {
            **_REPORT_04,
            "selection": {"mode": "gpu", "text": "", "stt": []},
        }

        (text,) = _receive(
            run_in_page, script, _payload(report), "out.push(card.textContent);"
        )

        # In GPU mode on a Mac the text model runs on the GPU, speech on the CPU.
        assert "qwen3-1.7b-q4_k_m — GPU" in text
        assert "whisper-small.en — CPU" in text

    def test_an_unsupported_gpu_is_disabled_with_its_reason(self, run_in_page, script):
        report = {
            **_REPORT_04,
            "modes": {
                "cpu": {"supported": True, "backend": "cpu"},
                "gpu": {
                    "supported": False,
                    "reason_code": "no_gpu",
                    "reason": "no GPU was found",
                },
            },
        }

        shown, text = _receive(
            run_in_page,
            script,
            _payload(report),
            "out.push(radios()); out.push(card.textContent);",
        )

        assert shown[1] == {"value": "gpu", "checked": False, "disabled": True}
        assert "GPU: not supported — No GPU was found." in text
        # Said and disabled, nothing more: no button offers to try it anyway.
        assert "anyway" not in text.lower()

    def test_picking_a_speech_model_asks_the_server(self, run_in_page, script):
        (asked,) = _receive(
            run_in_page,
            script,
            _payload(),
            "const sttPick = card.querySelectorAll('.sn-key-mode-pick')[1];"
            "sttPick.value = 'whisper-small.en'; fire(sttPick, 'change');"
            "out.push(sent('endpoint_setup'));",
        )

        assert len(asked) == 1
        assert asked[0]["stt"] == ["whisper-small.en"]
        assert asked[0]["provider"] == "custom:omnia-infer (local)"

    def test_a_server_that_is_not_running_offers_try_again(self, run_in_page, script):
        text, asked = _receive(
            run_in_page,
            script,
            {"managed": True, "not_running": True},
            "out.push(card.textContent);"
            "fire(card.querySelector('.sn-key-mode-retry'), 'click');"
            "out.push(sent('endpoint_capabilities'));",
        )

        assert "not running yet" in text and "Try again" in text
        assert "↻" not in text
        assert [a["auto"] for a in asked] == [False]

    def test_a_drawn_row_has_no_reload_button(self, run_in_page, script):
        (text,) = _receive(
            run_in_page, script, _payload(), "out.push(card.textContent);"
        )

        assert "↻" not in text


#: A server in CPU mode serving a model its catalog marks not viable on the GPU.
_SWAP_REPORT = {
    **_REPORT_04,
    "models": {
        "text": {
            "cpu": [_REPORT_04["models"]["text"]["cpu"][0]],
            "gpu": [
                {
                    **_REPORT_04["models"]["text"]["gpu"][0],
                    "id": "qwen3-4b-gpu",
                    "default": True,
                },
                {
                    **_REPORT_04["models"]["text"]["cpu"][0],
                    "id": "qwen3-1.7b-q4_k_m",
                    "runs_on": "gpu",
                    "viable": False,
                    "default": False,
                },
            ],
        },
        "stt": {
            "cpu": _REPORT_04["models"]["stt"]["cpu"],
            "gpu": _REPORT_04["models"]["stt"]["gpu"],
        },
    },
}


class TestSwitchingTheMode:
    """The server keeps its selection across a switch: what will not run there is swapped."""

    def _switch(self, run_in_page, script, report: dict, confirm: bool = True) -> list:
        return _receive(
            run_in_page,
            script,
            _payload(report),
            "const asked = [];"
            f"window.confirm = function (q) {{ asked.push(q); return {json.dumps(confirm)}; }};"
            "fire(card.querySelectorAll('.sn-seg-btn')[1], 'click');"
            "out.push({asked: asked, sent: sent('endpoint_setup')});",
        )

    def test_a_model_not_viable_in_the_new_mode_is_swapped_for_its_default(
        self, run_in_page, script
    ):
        (state,) = self._switch(run_in_page, script, _SWAP_REPORT)

        assert len(state["asked"]) == 1
        assert "Switch the server to GPU?" in state["asked"][0]
        assert (
            "qwen3-1.7b-q4_k_m is not recommended in GPU mode: it is replaced by "
            "qwen3-4b-gpu, that mode's default." in state["asked"][0]
        )
        (asked,) = state["sent"]
        assert (asked["mode"], asked["text"]) == ("gpu", "qwen3-4b-gpu")
        assert "stt" not in asked

    def test_a_model_that_runs_in_the_new_mode_is_kept(self, run_in_page, script):
        (state,) = self._switch(run_in_page, script, _REPORT_04)

        (asked,) = state["sent"]
        assert asked["mode"] == "gpu"
        assert "text" not in asked and "stt" not in asked
        assert "replaced" not in state["asked"][0]

    def test_saying_no_changes_nothing(self, run_in_page, script):
        (state,) = self._switch(run_in_page, script, _SWAP_REPORT, confirm=False)

        assert state["sent"] == []

    def test_an_older_server_hides_the_row(self, run_in_page, script):
        (hidden,) = _receive(
            run_in_page,
            script,
            {"unsupported": True},
            "out.push(modeRowEl.hidden);",
        )

        assert hidden is True


class TestTheJobLine:
    def test_a_download_shows_its_progress_and_cancel_and_polls(
        self, run_in_page, script
    ):
        job = {
            "state": "fetching",
            "running": True,
            "step_label": "Downloading the model",
            "percent": 42,
            "name": "model.bin",
            "done_mb": 150,
            "total_mb": 300,
            "cancellable": True,
        }

        text, polls, cancels = _receive(
            run_in_page,
            script,
            _payload(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            f"window.__snEndpointSetup('custom:omnia-infer (local)', {json.dumps(job)});"
            "out.push(card.querySelector('.sn-key-setup').textContent);"
            "out.push(timers.length);"
            "fire(card.querySelector('.sn-key-setup-cancel'), 'click');"
            "out.push(sent('endpoint_setup_cancel').length);",
        )

        assert "Downloading the model — 42%" in text
        assert "model.bin — 150 of 300 MB" in text
        assert polls == 1 and cancels == 1

    _RUNNING = {"state": "loading", "running": True, "step_label": "Loading"}
    _DONE = {
        "state": "done",
        "running": False,
        "selection": {"mode": "cpu", "text": "q", "stt": ["whisper-small.en"]},
        "remembered": {"text_model": "q", "stt_model": "whisper-small.en"},
    }

    def test_a_finished_job_fills_the_cards_model_boxes(self, run_in_page, script):
        boxes = _receive(
            run_in_page,
            script,
            _payload(),
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            f"window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._DONE)});"
            "out.push(textBox.value); out.push(sttBox.value);"
            "out.push(sent('endpoint_capabilities').length);",
        )

        assert boxes == ["q", "whisper-small.en", 1]  # and the report is asked again

    def test_the_result_survives_the_poll_the_redraw_schedules(
        self, run_in_page, script
    ):
        # The job ends; the row is drawn again (saying it), and its first poll reads the
        # same finished job: the result line must still be there afterwards.
        texts = _receive(
            run_in_page,
            script,
            _payload(),
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._DONE)});"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "const said = () => card.querySelector('.sn-key-setup').textContent;"
            "out.push(said());"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._DONE)});"
            "out.push(said());",
        )

        assert texts == ["Done: the server serves what you picked."] * 2

    def test_a_failure_stays_readable_after_the_redraw(self, run_in_page, script):
        failed = {
            "state": "failed",
            "running": False,
            "error": "A download failed; nothing was changed: sha256 mismatch",
        }

        (text,) = _receive(
            run_in_page,
            script,
            _payload(),
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(failed)});"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(failed)});"
            "out.push(card.querySelector('.sn-key-setup').textContent);",
        )

        assert "sha256 mismatch" in text

    def test_a_job_that_ended_before_the_card_opened_changes_nothing(
        self, run_in_page, script
    ):
        # Opening the card asks for the job; an old "done" (Python wrote nothing) must not
        # redraw the row again and again, nor touch a box.
        old = {key: value for key, value in self._DONE.items() if key != "remembered"}
        boxes = _receive(
            run_in_page,
            script,
            _payload(),
            "textBox.value = 'typed'; sttBox.value = 'mine';"
            f"window.__snEndpointSetup('custom:omnia-infer (local)', {json.dumps(old)});"
            "out.push(textBox.value); out.push(sttBox.value);"
            "out.push(sent('endpoint_capabilities').length);",
        )

        assert boxes == ["typed", "mine", 0]

    def test_a_job_naming_one_kind_fills_only_its_box(self, run_in_page, script):
        done = {**self._DONE, "remembered": {"text_model": "q"}}
        boxes = _receive(
            run_in_page,
            script,
            _payload(),
            "sttBox.value = 'mine';"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            f"window.__snEndpointSetup('custom:omnia-infer (local)', {json.dumps(done)});"
            "out.push(textBox.value); out.push(sttBox.value);",
        )

        assert boxes == ["q", "mine"]

    def test_a_poll_that_misses_keeps_following_the_job(self, run_in_page, script):
        missed = {"error": "Could not reach the server: timed out"}

        state = _receive(
            run_in_page,
            script,
            _payload(),
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "timers.length = 0;"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(missed)});"
            "out.push(timers.length);"
            "out.push(card.querySelector('.sn-key-setup').textContent);"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._DONE)});"
            "out.push(sent('endpoint_capabilities').length);",
        )

        # The miss is said beside the bar; the job is still followed, so its end is said
        # (the report is asked again to draw the row under it).
        assert "timed out" in state[1]
        assert state[2] == 1

    def test_a_refusal_about_the_running_job_keeps_following_it(
        self, run_in_page, script
    ):
        # A second pick while a download runs: the server says busy, the job goes on.
        busy = {
            "error": "The server is already changing its setup",
            "error_code": "busy",
        }

        state = _receive(
            run_in_page,
            script,
            _payload(),
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(busy)});"
            "out.push(timers.length);"
            "out.push(card.querySelectorAll('.sn-key-mode-pick').filter("
            "function (p) { return !p.disabled; }).length);"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._DONE)});"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "out.push(card.querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] == 1  # asked again
        assert state[1] == 0  # one change at a time: the pickers wait
        # Its end is said as the earlier change it is, never as the learner's pick.
        assert "yours was not made" in state[2]
        assert "what you picked" not in state[2]

    def test_a_refused_pick_gives_the_pickers_back_and_says_why(
        self, run_in_page, script
    ):
        # The pick locks the row while it is asked; the server refuses (disk full): nothing
        # runs, so the row is drawn again, usable, the refusal said under it.
        refusal = {
            "error": "Not enough free disk space: need 2.1 GB, have 0.9 GB",
            "error_code": "disk_full",
        }
        state = _receive(
            run_in_page,
            script,
            _payload(),
            "const usable = () => card.querySelectorAll('.sn-key-mode-pick').filter("
            "function (p) { return !p.disabled; }).length;"
            "const sttPick = card.querySelectorAll('.sn-key-mode-pick')[1];"
            "sttPick.value = 'whisper-small.en'; fire(sttPick, 'change');"
            "out.push(usable());"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(refusal)});"
            "out.push(sent('endpoint_capabilities').length);"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "out.push(usable() > 0);"
            "out.push(card.querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] == 0  # locked while asked
        assert state[1] == 1  # drawn again from a fresh report
        assert state[2] is True
        assert "need 2.1 GB" in state[3]

    def test_a_change_the_server_no_longer_reports_frees_the_row(
        self, run_in_page, script
    ):
        idle = {"state": "idle", "running": False, "selection": {}}
        state = _receive(
            run_in_page,
            script,
            _payload(),
            "const sttPick = card.querySelectorAll('.sn-key-mode-pick')[1];"
            "sttPick.value = 'whisper-small.en'; fire(sttPick, 'change');"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(idle)});"
            "out.push(sent('endpoint_capabilities').length);"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "out.push(card.querySelectorAll('.sn-key-mode-pick').filter("
            "function (p) { return !p.disabled; }).length > 0);"
            "out.push(card.querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] == 1
        assert state[1] is True
        assert "no longer reports your change" in state[2]

    def test_a_running_job_is_polled_by_its_timer(self, run_in_page, script):
        (count,) = _receive(
            run_in_page,
            script,
            _payload(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "calls.length = 0;"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "out.push(sent('endpoint_setup_status').length);",
        )

        assert count == 1

    def test_keys_drawn_again_mid_job_keeps_polling_the_new_card(
        self, run_in_page, script
    ):
        # An endpoint added while a download runs: Keys rebuilds every card.
        (state,) = _receive(
            run_in_page,
            script,
            _payload(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "calls.length = 0;"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(self._RUNNING)});"
            "card.dataset = {provider: 'detached'};"
            "const fresh = make(document.body, 'div', {class: 'sn-key-card'});"
            "fresh.dataset = {provider: 'custom:omnia-infer (local)'};"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "out.push({polled: sent('endpoint_setup_status').map(function (d) {"
            " return d.provider; })});",
        )

        assert state == {"polled": ["custom:omnia-infer (local)"]}

    def test_a_refusal_is_said_even_when_the_server_is_down_after_it(
        self, run_in_page, script
    ):
        refusal = {"error": "No space left on device", "error_code": "disk_full"}
        state = _receive(
            run_in_page,
            script,
            _payload(),
            "const sttPick = card.querySelectorAll('.sn-key-mode-pick')[1];"
            "sttPick.value = 'whisper-small.en'; fire(sttPick, 'change');"
            "window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(refusal)});"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            "{managed: true, not_running: true});"
            "out.push(card.querySelector('.sn-key-mode-controls').textContent);"
            "window.__snEndpointCapabilities('custom:omnia-infer (local)', "
            f"{json.dumps(_payload())});"
            "out.push(card.querySelector('.sn-key-mode-controls').textContent);",
        )

        assert "No space left on device" in state[0]
        assert "No space left on device" not in state[1]  # said once, not again later

    def test_a_refusal_is_said(self, run_in_page, script):
        refusal = {"error": "This key cannot change the server", "error_code": "x"}

        (text,) = _receive(
            run_in_page,
            script,
            _payload(),
            f"window.__snEndpointSetup('custom:omnia-infer (local)', "
            f"{json.dumps(refusal)});"
            "out.push(card.querySelector('.sn-key-setup').textContent);",
        )

        assert text == "This key cannot change the server"

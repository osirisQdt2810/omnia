"""An endpoint card's model rows (each a model list beside CPU | GPU, ADR-067): the controller over
a fake server, and the rows the page draws.

The controller half replaces :class:`ServerControl` with a recording fake and runs background
work at once; the repository is real, so a finished job's models land in ``providers.toml``. The
page half draws the shipped Keys tab in node over the fake DOM and feeds it the server's answers.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.providers.endpoints.server_control import ServerRefusedError
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.omnia_infer import ServerCapabilities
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
    # This computer's omnia-infer, installed on 8771, and the endpoint the learner added with
    # the address and key its row showed (ADR-068).
    repo.update_section("omnia_infer", {"port": 8771, "desired": "running"})
    managed = repo.add_custom_provider("llm", "omnia-infer (local)")
    repo.set_provider_fields(
        "llm",
        managed,
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "t" * 43),
            ("text_model", "text", ""),
        ],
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


def _models(setup) -> tuple[str, str]:
    """The ``(text_model, stt_model)`` the managed card holds now."""
    endpoint = setup.repo.llm_settings().subsection(setup.managed)
    return endpoint.text_model, endpoint.stt_model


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


class TestEachKindInItsOwnMode:
    """omnia-infer 0.5: a row's pick sends its kind's model with its mode (ADR-067)."""

    def test_a_selection_is_sent_as_it_is(self, setup):
        calls: list[dict] = []
        setup.server.select_models = lambda selection: (
            calls.append(selection) or setup.server.job
        )

        setup.controller.on_endpoint_setup(
            {
                "provider": "custom:gpu",
                "selection": {"text": {"model": "q", "mode": "gpu"}},
            }
        )

        assert calls == [{"text": {"model": "q", "mode": "gpu"}}]
        assert _pushed(setup.evals, "__snEndpointSetup")["running"] is True

    def test_a_started_job_drops_the_model_lists_kept_from_before(
        self, setup, monkeypatch
    ):
        from omnia.core.providers.endpoints import EndpointModelLister

        forgotten: list[bool] = []
        monkeypatch.setattr(
            EndpointModelLister,
            "forget",
            classmethod(lambda cls: forgotten.append(True)),
        )
        setup.server.select_models = lambda selection: setup.server.job

        setup.controller.on_endpoint_setup(
            {
                "provider": "custom:gpu",
                "selection": {"text": {"model": "q", "mode": "gpu"}},
            }
        )

        assert forgotten, "a list badging the old selection as served was kept"

    def test_a_refused_job_keeps_the_model_lists(self, setup, monkeypatch):
        from omnia.core.providers.endpoints import EndpointModelLister

        forgotten: list[bool] = []
        monkeypatch.setattr(
            EndpointModelLister,
            "forget",
            classmethod(lambda cls: forgotten.append(True)),
        )
        setup.server.refusal = ProviderError("no")

        setup.controller.on_endpoint_setup({"provider": "custom:gpu", "mode": "gpu"})

        assert forgotten == []

    @pytest.mark.parametrize(
        "selection",
        [
            {},
            {"text": {"model": "q", "mode": "tpu"}},
            {"video": {"model": "q", "mode": "gpu"}},
            {"stt": {"model": "w", "mode": "cpu"}},
            "text",
        ],
    )
    def test_a_selection_that_is_not_one_is_refused_before_anything_is_sent(
        self, setup, selection
    ):
        setup.controller.on_endpoint_setup(
            {"provider": "custom:gpu", "selection": selection}
        )

        assert setup.server.calls == []
        assert _pushed(setup.evals, "__snEndpointSetup")["error_code"] == "bad_request"

    def test_a_finished_job_puts_each_model_and_its_mode_on_the_card(self, setup):
        setup.server.select_models = lambda selection: _job("fetching", id="j1")
        setup.controller.on_endpoint_setup(
            {
                "provider": setup.managed,
                "selection": {"stt": [{"model": "whisper-small.en", "mode": "gpu"}]},
            }
        )
        setup.server.job = _job(
            "done",
            selection={
                "choices": {
                    "text": {"model": "q", "mode": "gpu"},
                    "stt": [{"model": "whisper-small.en", "mode": "gpu"}],
                }
            },
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        card = setup.repo.llm_settings().subsection(setup.managed)
        assert (card.stt_model, card.stt_mode) == ("whisper-small.en", "gpu")
        assert card.text_mode == ""  # the pick named speech only
        assert _pushed(setup.evals, "__snEndpointSetup")["remembered"] == {
            "stt_model": "whisper-small.en",
            "stt_mode": "gpu",
        }

    def test_the_report_says_what_runs_where(self, setup):
        setup.server.report = {
            **_REPORT_04,
            "version": "0.5.0",
            "selection": {
                "choices": {"text": {"model": "qwen3-1.7b-q4_k_m", "mode": "gpu"}}
            },
        }

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        got = _pushed(setup.evals, "__snEndpointCapabilities")
        assert got["per_model"] is True and got["gpu_in_use"] is True
        assert got["selection"]["models"]["text"] == [
            {"model": "qwen3-1.7b-q4_k_m", "mode": "gpu"}
        ]

    def test_an_api_key_that_is_an_admin_key_may_change_the_server(self, setup):
        # No admin key pasted: the API key is asked with, and the server says it may.
        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert ("make", "https://gpu.example/v1", "use", False) in setup.server.calls
        assert _pushed(setup.evals, "__snEndpointCapabilities")["control"]["can_setup"]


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

        assert _models(setup) == (
            "qwen3-1.7b-q4_k_m",
            "whisper-small.en",
        )
        got = _pushed(setup.evals, "__snEndpointSetup")
        assert got["state"] == "done"
        assert got["remembered"] == {
            "text_model": "qwen3-1.7b-q4_k_m",
            "text_mode": "cpu",
            "stt_model": "whisper-small.en",
            "stt_mode": "cpu",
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

        assert _models(setup) == ("q", "whisper-small.en")

    def test_a_malformed_model_id_is_never_written(self, setup):
        _picked(setup, setup.managed, text="q")
        setup.server.job = _job("done", selection={"text": {"id": "x"}, "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("", "")

    def test_a_mode_pick_writes_no_model(self, setup):
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "typed")]
        )
        _picked(setup, setup.managed, mode="gpu")
        setup.server.job = _job(
            "done", selection={"mode": "gpu", "text": "", "stt": []}
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("typed", "")

    def test_an_earlier_jobs_end_read_late_keeps_the_pick_pending(self, setup):
        # The poll the card's draw sent answers after the pick: the earlier job j1 is done.
        _picked(setup, setup.managed, job_id="j2")
        setup.server.job = _job("done", id="j1", selection={"text": "old", "stt": []})
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        setup.server.job = _job("done", id="j2", selection={"text": "q", "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("q", "")

    def test_a_jobless_reading_keeps_the_pick_pending(self, setup):
        # The gateway restarted mid-change: GET /setup has no job (idle) for a moment.
        _picked(setup, setup.managed, job_id="j2")
        setup.server.job = {"selection": {"text": "", "stt": []}}
        setup.controller.on_endpoint_setup_status({"provider": setup.managed})
        setup.server.job = _job("done", id="j2", selection={"text": "q", "stt": []})

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("q", "")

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

        assert _models(setup) == ("typed", "")

    def test_a_server_without_job_ids_still_finishes_the_pick(self, setup):
        _picked(setup, setup.managed, job_id="")
        setup.server.job = {
            "selection": {"text": "q", "stt": []},
            "job": {"state": "done"},
        }

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("q", "")

    def test_a_job_this_session_did_not_ask_for_leaves_the_card_alone(self, setup):
        # Opening Keys reads the server's last job: a model typed by hand stays.
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "typed")]
        )
        _picked(setup, setup.managed, job_id="mine")
        setup.server.job = _job("done", id="someone-elses")

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("typed", "")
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

        assert _models(setup) == ("q", "kept-stt")
        assert _pushed(setup.evals, "__snEndpointSetup")["remembered"] == {
            "text_model": "q",
            "text_mode": "",
        }

    def test_a_done_job_without_a_selection_leaves_the_card_alone(self, setup):
        setup.repo.set_provider_fields(
            "llm", setup.managed, [("text_model", "text", "kept")]
        )
        _picked(setup, setup.managed)
        setup.server.job = {"job": {"id": "j1", "state": "done"}}

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        assert _models(setup) == ("kept", "")

    def test_a_failed_job_says_why_and_changes_no_model(self, setup):
        setup.server.job = _job(
            "failed", error="sha256 mismatch for model.bin", error_code="fetch_failed"
        )

        setup.controller.on_endpoint_setup_status({"provider": setup.managed})

        got = _pushed(setup.evals, "__snEndpointSetup")
        assert "sha256 mismatch" in got["error"]
        assert _models(setup) == ("", "")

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


_PROVIDER = "custom:omnia-infer (local)"


def _card(admin: bool = False, local: bool = False, **models: str) -> dict:
    """An endpoint card as Python sends it (``key_cards``): its address, key, model rows."""

    def row(key: str, label: str) -> dict:
        return {
            "key": f"{key}_model",
            "label": label,
            "type": "model",
            "value": models.get(key, ""),
            "mode": models.get(f"{key}_mode", ""),
        }

    fields = [
        {
            "key": "base_url",
            "label": "Base URL",
            "type": "text",
            "value": "http://h/v1",
        },
        {"key": "api_key", "label": "API key", "type": "secret", "value": "k"},
        row("text", "Text model"),
        row("image", "Image model"),
        row("stt", "Speech model"),
    ]
    if admin:
        fields.append(
            {"key": "admin_token", "label": "Admin key", "type": "secret", "value": ""}
        )
    return {
        "id": _PROVIDER,
        "label": "omnia-infer (local)",
        "custom": True,
        "local_runtime": local,
        "fields": fields,
    }


#: Helpers over the drawn card: its rows, their CPU | GPU, what it sent.
_ROWS = """
window.confirm = function () { return true; };
const timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
function row(kind) {
  return card().querySelectorAll(".sn-key-model").filter(function (s) {
    return s.dataset.kind === kind; })[0];
}
function rowOf(kind) {
  return {value: row(kind).value, disabled: row(kind).disabled,
    options: row(kind).querySelectorAll("option").map(function (o) { return o.value; }),
    off: row(kind).querySelectorAll("option").filter(function (o) { return o.disabled; })
      .map(function (o) { return o.value; })};
}
function modes(kind) {
  const seg = row(kind)._seg;
  if (seg.hidden) { return null; }
  return seg.querySelectorAll(".sn-seg-btn").map(function (b) {
    return {mode: b.dataset.mode, on: b.className.indexOf("sn-seg-on") >= 0, disabled: b.disabled};
  });
}
function press(kind, mode) {
  fire(row(kind)._seg.querySelectorAll(".sn-seg-btn").filter(function (b) {
    return b.dataset.mode === mode; })[0], "click");
}
function choose(kind, value) { row(kind).value = value; fire(row(kind), "change"); }
function asked(op) { return sent(op).map(function (e) { return e.data; }); }
function caps(payload) { window.__snEndpointCapabilities(PROVIDER, payload); }
function job(payload) { window.__snEndpointSetup(PROVIDER, payload); }
function said() { return card().querySelector(".sn-key-serving").textContent; }
function gpuRow() { return card().querySelector(".sn-key-server"); }
"""


def _draw(run_in_page, script, card: dict, *steps: str) -> list:
    from tests.gui.ai_settings.test_endpoint_models import _KEYS

    return run_in_page(
        _PAGE,
        script,
        _KEYS,
        _ROWS,
        f"const PROVIDER = {json.dumps(_PROVIDER)};",
        f"drawKeys({json.dumps(card)});",
        *steps,
    )


def _payload(report: dict = _REPORT_04, **extra) -> dict:
    return {**ServerCapabilities.parse(report).payload(), "managed": True, **extra}


def _caps(report: dict = _REPORT_04, **extra) -> str:
    return f"caps({json.dumps(_payload(report, **extra))});"


#: omnia-infer 0.5: each model in its own mode — text on the GPU, nothing for speech yet.
_REPORT_05 = {
    **_REPORT_04,
    "version": "0.5.0",
    "os": "linux",
    "modes": {
        "cpu": {"supported": True, "backend": "cpu"},
        "gpu": {"supported": True, "backend": "cuda"},
    },
    "models": {
        "text": {
            "cpu": _REPORT_04["models"]["text"]["cpu"],
            "gpu": [
                {**_REPORT_04["models"]["text"]["gpu"][0], "present": True},
                {
                    **_REPORT_04["models"]["text"]["cpu"][1],
                    "runs_on": "gpu",
                    "viable": True,
                    "recommended": True,
                },
            ],
        },
        "stt": {
            "cpu": _REPORT_04["models"]["stt"]["cpu"],
            "gpu": [{**_REPORT_04["models"]["stt"]["gpu"][0], "runs_on": "gpu"}],
        },
    },
    "selection": {
        "mode": "gpu",
        "text": "qwen3-1.7b-q4_k_m",
        "stt": [],
        "choices": {"text": {"model": "qwen3-1.7b-q4_k_m", "mode": "gpu"}, "stt": []},
    },
}
#: A model-free install (0.4.2): nothing chosen yet.
_EMPTY = {**_REPORT_04, "selection": {"mode": "cpu", "text": "", "stt": []}}
#: The same server asked with a key that may only use it.
_USE_ONLY = {
    **_REPORT_04,
    "control": {"can_setup": False, "reason_code": "not_admin", "reason": "x"},
}


class TestTheRowsShowTheCatalog:
    def test_each_row_lists_its_modes_models_beside_cpu_and_gpu(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push({text: rowOf('text'), textModes: modes('text'), stt: rowOf('stt'),"
            " image: modes('image'), modeBlock: card().querySelectorAll('.sn-key-mode').length});",
        )

        assert state["text"]["options"] == [
            "",
            "qwen3-1.7b-q4_k_m",
            "gemma-4-26b-a4b-it",
        ]
        assert state["text"]["value"] == "qwen3-1.7b-q4_k_m"
        assert state["textModes"] == [
            {"mode": "cpu", "on": True, "disabled": True},
            {"mode": "gpu", "on": False, "disabled": False},
        ]
        assert state["stt"]["value"] == ""  # (none): nothing served yet
        assert state["image"] is None  # no image engine: its plain list, no mode
        assert state["modeBlock"] == 0  # no separate Models & mode section

    def test_a_model_says_where_it_runs_its_size_and_whether_it_is_downloaded(
        self, run_in_page, script
    ):
        (text,) = _draw(
            run_in_page, script, _card(), _caps(), "out.push(card().textContent);"
        )

        assert "qwen3-1.7b-q4_k_m — CPU · 1107 MB · the default · downloaded" in text
        assert (
            "gemma-4-26b-a4b-it — CPU · 16900 MB · not downloaded yet · "
            "not recommended on CPU (slow)" in text
        )

    def test_a_model_free_server_says_to_pick_one_per_row_never_zero_models(
        self, run_in_page, script
    ):
        # The local install starts with no model: its card read "0 text · 0 image · 0
        # speech model(s)", as if the server could run nothing.
        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_EMPTY),
            "out.push(card().querySelector('.sn-key-models-count').textContent);"
            "window.__snEndpointModels(PROVIDER, {text: [], image: [], stt: []});"
            "out.push(card().querySelector('.sn-key-models-count').textContent);"
            "out.push(rowOf('text').options);",
        )

        assert state[0] == "No model chosen yet — pick one per row."
        assert (
            state[1] == state[0]
        )  # the plain listing arriving later says nothing over it
        assert state[2] == ["", "qwen3-1.7b-q4_k_m", "gemma-4-26b-a4b-it"]

    def test_what_is_served_is_said_with_its_mode(self, run_in_page, script):
        (line,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert line == "Serving: qwen3-1.7b-q4_k_m (GPU)."

    def test_a_use_only_key_shows_the_catalog_to_read_and_says_paste_an_admin_key(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(admin=True),
            _caps(_USE_ONLY),
            "out.push({text: rowOf('text'), modes: modes('text'), said: said()});",
        )

        # It may still pick what the server serves (for its own requests), nothing else.
        assert state["text"]["off"] == ["gemma-4-26b-a4b-it"]
        assert state["text"]["value"] == "qwen3-1.7b-q4_k_m"
        assert all(mode["disabled"] for mode in state["modes"])
        assert "paste an admin key to choose its models" in state["said"]

    def test_a_use_only_key_on_a_model_free_server_says_so(self, run_in_page, script):
        report = {**_EMPTY, "control": _USE_ONLY["control"]}

        (line,) = _draw(
            run_in_page,
            script,
            _card(admin=True),
            _caps(report),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert line == "No model chosen yet — paste an admin key to choose models."

    def test_a_mode_the_server_cannot_run_is_disabled_with_its_reason(
        self, run_in_page, script
    ):
        report = {
            **_REPORT_04,
            "modes": {
                "cpu": {"supported": True, "backend": "cpu"},
                "gpu": {
                    "supported": False,
                    "reason_code": "no_gpu",
                    "reason": "no GPU",
                },
            },
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(report),
            "const gpu = row('text')._seg.querySelectorAll('.sn-seg-btn')[1];"
            "out.push({modes: modes('text'), title: gpu.title, said: said()});",
        )

        assert state["modes"][1] == {"mode": "gpu", "on": False, "disabled": True}
        assert state["title"] == "GPU: not supported — No GPU was found."
        assert "GPU: not supported — No GPU was found." in state["said"]
        assert "anyway" not in state["said"].lower()  # no fallback offered

    def test_a_hand_config_server_is_read_only_with_why(self, run_in_page, script):
        report = {
            **_REPORT_04,
            "control": {
                "can_setup": False,
                "reason_code": "not_managed",
                "reason": "x",
            },
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(report),
            "out.push({modes: modes('text'), said: said()});",
        )

        assert all(mode["disabled"] for mode in state["modes"])
        assert (
            "hand-written config" in state["said"] and "managed home" in state["said"]
        )

    def test_a_03_server_is_shown_only(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT),
            "out.push({modes: modes('text'), said: said()});",
        )

        assert all(mode["disabled"] for mode in state["modes"])
        assert "cannot be changed from Omnia" in state["said"]

    def test_a_server_without_capabilities_keeps_plain_lists_and_no_mode(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="my-model"),
            _caps(),
            "caps({unsupported: true});"
            "out.push({modes: modes('text'), options: rowOf('text').options,"
            " block: card().querySelector('.sn-key-serving').hidden});",
        )

        assert state == {
            "modes": None,
            "options": ["", "my-model", ":loading"],
            "block": True,
        }

    def test_a_server_that_is_not_running_offers_try_again(self, run_in_page, script):
        text, again = _draw(
            run_in_page,
            script,
            _card(),
            "caps({managed: true, not_running: true});"
            "out.push(said());"
            "calls.length = 0;"
            "fire(card().querySelector('.sn-key-mode-retry'), 'click');"
            "out.push(asked('endpoint_capabilities').map(function (d) { return d.auto; }));",
        )

        assert "not running yet" in text and "Try again" in text
        assert again == [False]

    def test_no_reload_button_is_drawn(self, run_in_page, script):
        (text,) = _draw(
            run_in_page, script, _card(), _caps(), "out.push(card().textContent);"
        )

        assert "↻" not in text

    def test_this_computers_runtime_says_so(self, run_in_page, script):
        (text,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            "out.push(card().querySelector('.sn-key-local').textContent);",
        )

        assert text == "This is this computer's omnia-infer (Native runtimes)."

    def test_another_server_says_nothing_of_the_sort(self, run_in_page, script):
        (found,) = _draw(
            run_in_page,
            script,
            _card(),
            "out.push(!!card().querySelector('.sn-key-local'));",
        )

        assert found is False


class TestAPick:
    def test_a_model_is_asked_for_in_its_rows_mode(self, run_in_page, script):
        questions, setups = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "const questions = [];"
            "window.confirm = function (q) { questions.push(q); return true; };"
            "choose('text', 'gemma-4-26b-a4b-it');"
            "out.push(questions); out.push(asked('endpoint_setup'));",
        )

        (setup,) = setups
        assert setup["selection"] == {
            "text": {"model": "gemma-4-26b-a4b-it", "mode": "gpu"}
        }
        assert "mode" not in setup and "text" not in setup
        assert questions == [
            "Download gemma-4-26b-a4b-it (~16900 MB) and run it on GPU?"
        ]

    def test_a_speech_pick_asks_for_a_list_of_one(self, run_in_page, script):
        (setups,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "choose('stt', 'whisper-small.en');" "out.push(asked('endpoint_setup'));",
        )

        assert setups[0]["selection"] == {
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}]
        }
        assert setups[0]["provider"] == _PROVIDER

    def test_an_older_server_is_asked_the_older_way(self, run_in_page, script):
        (setups,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "choose('stt', 'whisper-small.en');" "out.push(asked('endpoint_setup'));",
        )

        assert setups[0]["stt"] == ["whisper-small.en"]
        assert "selection" not in setups[0]

    def test_saying_no_puts_the_row_back(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "window.confirm = function () { return false; };"
            "choose('text', 'gemma-4-26b-a4b-it');"
            "out.push({value: row('text').value, sent: asked('endpoint_setup').length});",
        )

        assert state == {"value": "qwen3-1.7b-q4_k_m", "sent": 0}

    def test_a_use_only_key_picking_what_is_served_asks_the_server_nothing(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(admin=True),
            _caps(_USE_ONLY),
            "choose('text', 'qwen3-1.7b-q4_k_m');"
            "out.push({sent: asked('endpoint_setup').length,"
            " saved: field('text_model').value});",
        )

        assert state == {"sent": 0, "saved": "qwen3-1.7b-q4_k_m"}


class TestTheRowsMode:
    def test_the_other_mode_moves_the_rows_model_there(self, run_in_page, script):
        questions, setups = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "const questions = [];"
            "window.confirm = function (q) { questions.push(q); return true; };"
            "press('text', 'cpu');"
            "out.push(questions); out.push(asked('endpoint_setup'));",
        )

        assert questions == [
            "Run qwen3-1.7b-q4_k_m on CPU? What that needs is downloaded first."
        ]
        assert setups[0]["selection"] == {
            "text": {"model": "qwen3-1.7b-q4_k_m", "mode": "cpu"}
        }

    def test_a_model_the_other_mode_does_not_list_is_swapped_for_its_default(
        self, run_in_page, script
    ):
        report = {
            **_REPORT_05,
            "selection": {
                "choices": {"text": {"model": "gemma-4-26b-a4b-it", "mode": "cpu"}}
            },
            "models": {
                **_REPORT_05["models"],
                "text": {
                    "cpu": _REPORT_04["models"]["text"]["cpu"],
                    "gpu": [_REPORT_05["models"]["text"]["gpu"][0]],
                },
            },
        }

        questions, setups = _draw(
            run_in_page,
            script,
            _card(),
            _caps(report),
            "const questions = [];"
            "window.confirm = function (q) { questions.push(q); return true; };"
            "press('text', 'gpu');"
            "out.push(questions); out.push(asked('endpoint_setup'));",
        )

        assert "use qwen3-1.7b-q4_k_m, that mode's default, instead?" in questions[0]
        assert setups[0]["selection"] == {
            "text": {"model": "qwen3-1.7b-q4_k_m", "mode": "gpu"}
        }

    def test_with_nothing_chosen_it_only_shows_that_modes_list(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "press('stt', 'gpu');"
            "out.push({modes: modes('stt'), options: rowOf('stt').options,"
            " sent: asked('endpoint_setup').length});",
        )

        assert state["sent"] == 0
        assert state["modes"][1] == {"mode": "gpu", "on": True, "disabled": True}
        assert state["options"] == ["", "whisper-small.en"]

    def test_a_row_starts_on_the_mode_the_card_keeps(self, run_in_page, script):
        (on,) = _draw(
            run_in_page,
            script,
            _card(stt="", stt_mode="gpu"),
            _caps(_REPORT_05),
            "out.push(modes('stt').filter(function (m) { return m.on; })[0].mode);",
        )

        assert on == "gpu"


#: A server in CPU mode serving a model its catalog marks not viable on the GPU (0.4).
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


class TestAnOlderServerSwitchesWhole:
    """Before 0.5 one mode runs every model: a row's mode moves the whole server, and what will
    not run there is swapped."""

    def _switch(self, run_in_page, script, report: dict, confirm: bool = True) -> list:
        return _draw(
            run_in_page,
            script,
            _card(),
            _caps(report),
            "const questions = [];"
            f"window.confirm = function (q) {{ questions.push(q); return {json.dumps(confirm)}; }};"
            "press('text', 'gpu');"
            "out.push({asked: questions, sent: asked('endpoint_setup')});",
        )

    def test_a_model_not_viable_in_the_new_mode_is_swapped_for_its_default(
        self, run_in_page, script
    ):
        (state,) = self._switch(run_in_page, script, _SWAP_REPORT)

        assert len(state["asked"]) == 1
        assert "This server runs every model in one mode: switch it to GPU?" in (
            state["asked"][0]
        )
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


class TestTheGpuRow:
    """Blurred and not clickable while no model of the card runs on the GPU (ADR-067)."""

    def _state(self) -> str:
        return (
            "out.push({off: gpuRow().classList.contains('sn-key-server-off'),"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " apply: card().querySelector('.sn-key-idle-apply').disabled,"
            " title: gpuRow().title});"
        )

    def test_it_is_off_while_every_model_runs_on_the_cpu(self, run_in_page, script):
        (state,) = _draw(run_in_page, script, _card(), _caps(), self._state())

        assert state == {
            "off": True,
            "stop": True,
            "apply": True,
            "title": "No model on this card runs on the GPU.",
        }

    def test_it_is_on_while_a_model_runs_on_the_gpu(self, run_in_page, script):
        (state,) = _draw(run_in_page, script, _card(), _caps(_REPORT_05), self._state())

        assert state == {"off": False, "stop": False, "apply": False, "title": ""}

    def test_an_answer_from_the_server_keeps_it_off(self, run_in_page, script):
        (stop,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "window.__snEndpointServer(PROVIDER, {idle_timeout_minutes: 5,"
            " default_idle_timeout_minutes: 30});"
            "out.push(card().querySelector('.sn-key-stop-gpu').disabled);",
        )

        assert stop is True

    def test_stop_frees_only_the_gpu_on_a_server_with_modes_per_model(
        self, run_in_page, script
    ):
        (stops,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "fire(card().querySelector('.sn-key-stop-gpu'), 'click');"
            + _caps(
                {
                    **_REPORT_04,
                    "selection": {
                        "mode": "gpu",
                        "text": "qwen3-1.7b-q4_k_m",
                        "stt": [],
                    },
                }
            )
            + "fire(card().querySelector('.sn-key-stop-gpu'), 'click');"
            "out.push(asked('endpoint_stop_gpu').map(function (d) {"
            " return d.device || ''; }));",
        )

        assert stops == ["gpu", ""]  # an older server stops everything, as before

    def test_auto_stop_is_the_gpus_on_a_server_with_modes_per_model(
        self, run_in_page, script
    ):
        (applied,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(_REPORT_05),
            "card().querySelector('.sn-key-idle').value = '10';"
            "fire(card().querySelector('.sn-key-idle-apply'), 'click');"
            "out.push(asked('endpoint_server_settings').filter(function (d) {"
            " return d.minutes; }));",
        )

        assert [(d["minutes"], d["device"]) for d in applied] == [("10", "gpu")]

    def test_a_server_without_a_catalog_leaves_it_on(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "caps({unsupported: true});",
            self._state(),
        )

        assert state["off"] is False and state["stop"] is False


class TestTheJobLine:
    _RUNNING = {"state": "loading", "running": True, "step_label": "Loading"}
    _DONE = {
        "state": "done",
        "running": False,
        "selection": {"mode": "cpu", "text": "q", "stt": ["whisper-small.en"]},
        "remembered": {
            "text_model": "q",
            "text_mode": "gpu",
            "stt_model": "whisper-small.en",
            "stt_mode": "cpu",
        },
    }

    def test_a_download_shows_its_progress_and_cancel_and_polls(
        self, run_in_page, script
    ):
        running = {
            "state": "fetching",
            "running": True,
            "step_label": "Downloading the model",
            "percent": 42,
            "name": "model.bin",
            "done_mb": 150,
            "total_mb": 300,
            "cancellable": True,
        }

        text, polls, cancels, locked = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            f"job({json.dumps(running)});"
            "out.push(card().querySelector('.sn-key-setup').textContent);"
            "out.push(timers.length);"
            "fire(card().querySelector('.sn-key-setup-cancel'), 'click');"
            "out.push(asked('endpoint_setup_cancel').length);"
            "out.push([rowOf('text').disabled, modes('text').every(function (m) {"
            " return m.disabled; })]);",
        )

        assert "Downloading the model — 42%" in text
        assert "model.bin — 150 of 300 MB" in text
        assert polls == 1 and cancels == 1
        assert locked == [True, True]  # one change at a time

    def test_a_finished_job_puts_the_models_and_modes_on_the_card(
        self, run_in_page, script
    ):
        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(self._DONE)});"
            "out.push([row('text')._current, row('text')._savedMode,"
            " row('stt')._current, row('stt')._savedMode]);"
            "out.push(asked('endpoint_capabilities').length);",
        )

        assert state[0] == ["q", "gpu", "whisper-small.en", "cpu"]
        assert state[1] == 2  # drawn, then asked again for the rows

    def test_the_result_survives_the_poll_the_redraw_schedules(
        self, run_in_page, script
    ):
        texts = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(self._DONE)});"
            + _caps()
            + "const line = () => card().querySelector('.sn-key-setup').textContent;"
            "out.push(line());"
            f"job({json.dumps(self._DONE)});"
            "out.push(line());",
        )

        assert texts == ["Done: the server serves what you picked."] * 2

    def test_a_failure_stays_readable_after_the_redraw(self, run_in_page, script):
        failed = {
            "state": "failed",
            "running": False,
            "error": "A download failed; nothing was changed: sha256 mismatch",
        }

        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(failed)});" + _caps() + f"job({json.dumps(failed)});"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert "sha256 mismatch" in text

    def test_a_job_that_ended_before_the_card_opened_changes_nothing(
        self, run_in_page, script
    ):
        old = {key: value for key, value in self._DONE.items() if key != "remembered"}
        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "calls.length = 0;"
            f"job({json.dumps(old)});"
            "out.push(row('text').value);"
            "out.push(asked('endpoint_capabilities').length);",
        )

        assert state == ["qwen3-1.7b-q4_k_m", 0]

    def test_a_poll_that_misses_keeps_following_the_job(self, run_in_page, script):
        missed = {"error": "Could not reach the server: timed out"}

        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._RUNNING)});"
            "timers.length = 0; calls.length = 0;"
            f"job({json.dumps(missed)});"
            "out.push(timers.length);"
            "out.push(card().querySelector('.sn-key-setup').textContent);"
            f"job({json.dumps(self._DONE)});"
            "out.push(asked('endpoint_capabilities').length);",
        )

        # The miss is said beside the bar; the job is still followed, so its end is said
        # (the report is asked again to draw the rows under it).
        assert "timed out" in state[1]
        assert state[2] == 1

    def test_a_refusal_about_the_running_job_keeps_following_it(
        self, run_in_page, script
    ):
        busy = {
            "error": "The server is already changing its setup",
            "error_code": "busy",
        }

        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._RUNNING)});"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            f"job({json.dumps(busy)});"
            "out.push(timers.length);"
            "out.push(rowOf('text').disabled);"
            f"job({json.dumps(self._DONE)});"
            + _caps()
            + "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] == 1  # asked again
        assert state[1] is True  # one change at a time: the rows wait
        assert "yours was not made" in state[2]
        assert "what you picked" not in state[2]

    def test_a_refused_pick_gives_the_rows_back_and_says_why(self, run_in_page, script):
        refusal = {
            "error": "Not enough free disk space: need 2.1 GB, have 0.9 GB",
            "error_code": "disk_full",
        }

        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "calls.length = 0;"
            "choose('stt', 'whisper-small.en');"
            "out.push(rowOf('stt').disabled);"
            f"job({json.dumps(refusal)});"
            "out.push(asked('endpoint_capabilities').length);"
            + _caps()
            + "out.push(rowOf('stt').disabled);"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] is True  # locked while asked
        assert state[1] == 1  # drawn again from a fresh report
        assert state[2] is False
        assert "need 2.1 GB" in state[3]

    def test_a_change_the_server_no_longer_reports_frees_the_rows(
        self, run_in_page, script
    ):
        idle = {"state": "idle", "running": False, "selection": {}}

        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "calls.length = 0;"
            "choose('stt', 'whisper-small.en');"
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(idle)});"
            "out.push(asked('endpoint_capabilities').length);"
            + _caps()
            + "out.push(rowOf('stt').disabled);"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert state[0] == 1
        assert state[1] is False
        assert "no longer reports your change" in state[2]

    def test_a_running_job_is_polled_by_its_timer(self, run_in_page, script):
        (count,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "calls.length = 0;"
            f"job({json.dumps(self._RUNNING)});"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "out.push(asked('endpoint_setup_status').length);",
        )

        assert count == 1

    def test_keys_drawn_again_mid_job_keeps_polling_the_new_card(
        self, run_in_page, script
    ):
        (polled,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            f"job({json.dumps(self._RUNNING)});"
            "tab('text'); tab('keys');"  # Keys drawn again (an endpoint added, say)
            "calls.length = 0;"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "out.push(asked('endpoint_setup_status').map(function (d) {"
            " return d.provider; }));",
        )

        assert polled == [_PROVIDER]

    def test_a_refusal_is_said_even_when_the_server_is_down_after_it(
        self, run_in_page, script
    ):
        refusal = {"error": "No space left on device", "error_code": "disk_full"}

        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "choose('stt', 'whisper-small.en');"
            f"job({json.dumps(refusal)});"
            "caps({managed: true, not_running: true});"
            "out.push(said());" + _caps() + "out.push(said());",
        )

        assert "No space left on device" in state[0]
        assert "No space left on device" not in state[1]  # said once, not again later

    def test_a_refusal_is_said(self, run_in_page, script):
        refusal = {"error": "This key cannot change the server", "error_code": "x"}

        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(refusal)});"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert text == "This key cannot change the server"

"""GPU controls on an endpoint card: stop the server's models now, and set the idle timeout.

The controller half (two ops, run off the collection thread, pushing to
``window.__snEndpointServer``) over a fake omnia-infer 0.7 behind the client's ``Transport``
(``/admin/settings``, ``/admin/stop``), and the page half (the shipped receiver, run in node over
a DOM just big enough).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import types

import pytest

from tests.conftest import SRC_ROOT
from tests.core.intelligence.providers.infer.fake_server import (
    NOT_A_ROUTE,
    FakeInferServer,
    refusal,
)
from tests.gui.aqt_stubs import install_gui_stubs

# The Account controller's module imports Qt widgets; there is no display here.
install_gui_stubs()

_SETTINGS = {
    "idle": {"minutes": 30, "by_device": {"gpu": 12}},
    "queue": {"depth": 16, "timeout_seconds": 120},
}


class TestTheControllerOps:
    """The ops, with the background runner made synchronous and the server faked."""

    def _controller(self, config_dir, monkeypatch, routes=None):
        import omnia.core.intelligence.providers.infer as infer
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from omnia.core.system import anki_compat
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        runs: list[dict] = []
        built: list[dict] = []
        server = FakeInferServer(
            routes
            if routes is not None
            else {
                "GET /admin/settings": (200, _SETTINGS),
                "PUT /admin/settings": (200, _SETTINGS),
                "POST /admin/stop": (200, {"stopped": True}),
            }
        )

        def for_endpoint(cls, repo=None, *, wake=False, timeout=30, http=None):
            built.append({"http": http, "wake": wake})
            return cls(
                repo, factory=infer.InferClientFactory(transport=server, wake=wake)
            )

        def run_now(
            fn, on_success=None, on_failure=None, label="", uses_collection=True
        ):
            runs.append({"uses_collection": uses_collection})
            try:
                result = fn()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        monkeypatch.setattr(anki_compat, "run_in_background", run_now)
        monkeypatch.setattr(infer.InferAdmin, "for_endpoint", classmethod(for_endpoint))
        evals: list[str] = []
        ctx = types.SimpleNamespace(
            repo=ConfigRepository(ConfigLoader(config_dir)),
            eval_js=evals.append,
            friendly=lambda exc, prefix: f"{prefix}: {exc}",
        )
        self.runs, self.built, self.server = runs, built, server
        return keys_controllers(ctx), evals

    @staticmethod
    def _pushed(evals):
        match = re.fullmatch(r"window\.__snEndpointServer\((.*?), (.*)\);", evals[-1])
        assert match, evals[-1]
        return json.loads(match.group(1)), json.loads(match.group(2))

    def test_reading_the_settings_pushes_the_gpus_own_by_default(
        self, config_dir, monkeypatch
    ):
        # The automatic read and the refresh send no "device" at all (only Apply and Stop
        # GPU do): defaulting to "gpu" here is what keeps a read in step with what Apply
        # just wrote (ADR-067) — the global `idle.minutes` is never this row's value.
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "tok"}
        )

        assert self.server.asked("GET", "/admin/settings") == 1
        assert self._pushed(evals) == ("custom:gpu", {"idle_timeout_minutes": 12})

    def test_device_all_reads_the_global_minutes(self, config_dir, monkeypatch):
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {
                "provider": "custom:gpu",
                "base_url": "https://h/v1",
                "api_key": "tok",
                "device": "all",
            }
        )

        assert self._pushed(evals)[1] == {"idle_timeout_minutes": 30}

    def test_an_automatic_read_matches_what_apply_just_saved(
        self, config_dir, monkeypatch
    ):
        # The exact round trip the JS wires: Apply sends {minutes, device: "gpu"}; the next
        # automatic read sends only {auto: true}, no "device" at all. The server's own state
        # (here, what the PUT/GET fakes answer) now holds 5 on the GPU, not the stale global
        # 30 — a device-less read must land on the same number Apply just wrote.
        saved = {
            "idle": {"minutes": 30.0, "by_device": {"gpu": 5.0}},
            "queue": _SETTINGS["queue"],
        }
        controller, evals = self._controller(
            config_dir,
            monkeypatch,
            routes={
                "GET /admin/settings": (200, saved),
                "PUT /admin/settings": (200, saved),
            },
        )
        address = {
            "provider": "custom:gpu",
            "base_url": "https://h/v1",
            "api_key": "tok",
        }

        controller.on_endpoint_server_settings(
            {**address, "minutes": "5", "device": "gpu"}
        )
        controller.on_endpoint_server_settings({**address, "auto": True})

        assert self._pushed(evals)[1] == {"idle_timeout_minutes": 5.0}

    def test_the_gpu_row_reads_the_gpus_own_timeout(self, config_dir, monkeypatch):
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {
                "provider": "custom:gpu",
                "base_url": "https://h/v1",
                "api_key": "tok",
                "device": "gpu",
            }
        )

        assert self._pushed(evals)[1] == {"idle_timeout_minutes": 12}

    def test_given_minutes_it_saves_them_and_says_so(self, config_dir, monkeypatch):
        # No "device" sent (Apply always sends "gpu" in practice, but the default must agree
        # with the read side regardless): the GPU's own timeout is what this row sets.
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {
                "provider": "custom:gpu",
                "base_url": "https://h/v1",
                "api_key": "tok",
                "minutes": "5",
            }
        )

        (sent,) = self.server.sent("PUT", "/admin/settings")
        assert sent["idle"] == {"minutes": 30, "by_device": {"gpu": 5.0}}
        assert sent["queue"] == _SETTINGS["queue"]  # the rest kept as the server has it
        assert self._pushed(evals)[1]["saved"] is True

    @pytest.mark.parametrize("minutes", ["x", "0", "1441"])
    def test_minutes_that_are_not_a_whole_number_in_range_are_said_plainly(
        self, config_dir, monkeypatch, minutes
    ):
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {
                "provider": "p",
                "base_url": "https://h",
                "api_key": "k",
                "minutes": minutes,
            }
        )

        assert "1 to 1440" in self._pushed(evals)[1]["error"]
        assert self.server.calls == []

    def test_stop_pushes_stopped(self, config_dir, monkeypatch):
        controller, evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_stop_gpu(
            {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "tok"}
        )

        assert self.server.asked("POST", "/admin/stop") == 1
        assert self._pushed(evals) == ("custom:gpu", {"stopped": True})

    def test_stop_frees_only_the_gpu_when_the_card_asks(self, config_dir, monkeypatch):
        # Each model runs in its own mode (ADR-067): speech on the CPU goes on.
        controller, _evals = self._controller(config_dir, monkeypatch)
        address = {"provider": "custom:gpu", "base_url": "https://h/v1", "api_key": "t"}

        controller.on_endpoint_stop_gpu({**address, "device": "gpu"})
        controller.on_endpoint_stop_gpu({**address, "device": "tpu"})

        assert self.server.sent("POST", "/admin/stop") == [
            {"device": "gpu"},
            {"device": None},  # anything else stops every model
        ]

    def test_the_gpu_rows_timeout_is_the_gpus_when_the_card_asks(
        self, config_dir, monkeypatch
    ):
        controller, _evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {
                "provider": "custom:gpu",
                "base_url": "https://h/v1",
                "api_key": "t",
                "minutes": "10",
                "device": "gpu",
            }
        )

        (sent,) = self.server.sent("PUT", "/admin/settings")
        assert sent["idle"] == {"minutes": 30, "by_device": {"gpu": 10.0}}

    def test_a_server_that_is_not_an_omnia_infer_is_unsupported_not_an_error(
        self, config_dir, monkeypatch
    ):
        controller, evals = self._controller(
            config_dir, monkeypatch, routes={"GET /health": NOT_A_ROUTE}
        )

        controller.on_endpoint_stop_gpu(
            {"provider": "p", "base_url": "https://h/v1", "api_key": "k"}
        )

        assert self._pushed(evals)[1] == {"unsupported": True}

    def test_an_omnia_infer_older_than_0_7_is_said(self, config_dir, monkeypatch):
        controller, evals = self._controller(
            config_dir, monkeypatch, routes={"GET /health": (200, {"ok": True})}
        )

        controller.on_endpoint_server_settings(
            {"provider": "p", "base_url": "https://h/v1", "api_key": "k"}
        )

        assert self._pushed(evals)[1] == {
            "error": "This server's omnia-infer is too old: Omnia needs omnia-infer 0.7 "
            "or newer."
        }

    def test_a_refusal_is_said(self, config_dir, monkeypatch):
        controller, evals = self._controller(
            config_dir,
            monkeypatch,
            routes={"POST /admin/stop": (401, refusal("unauthorized"))},
        )

        controller.on_endpoint_stop_gpu(
            {"provider": "p", "base_url": "https://h", "api_key": "k"}
        )

        assert "did not accept this key" in self._pushed(evals)[1]["error"]

    @pytest.mark.parametrize(
        "op", ["on_endpoint_server_settings", "on_endpoint_stop_gpu"]
    )
    def test_it_never_runs_on_the_collection_thread(self, config_dir, monkeypatch, op):
        controller, _evals = self._controller(config_dir, monkeypatch)

        getattr(controller, op)(
            {"provider": "p", "base_url": "https://h", "api_key": "k"}
        )

        assert self.runs == [{"uses_collection": False}]

    def test_reading_a_card_never_starts_this_computers_runtime(
        self, config_dir, monkeypatch
    ):
        controller, _evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_server_settings(
            {"provider": "p", "base_url": "http://127.0.0.1:8771/v1", "api_key": "k"}
        )

        assert self.built[-1]["wake"] is False

    def test_what_is_typed_is_used_before_it_is_saved(self, config_dir, monkeypatch):
        controller, _evals = self._controller(config_dir, monkeypatch)

        controller.on_endpoint_stop_gpu(
            {
                "provider": "openai_compatible",
                "base_url": "https://typed/v1",
                "api_key": "typed",
            }
        )

        assert self.server.calls[-1][1] == "/admin/stop"

    def test_the_saved_address_and_key_are_the_fallback(self, config_dir, monkeypatch):
        controller, _evals = self._controller(config_dir, monkeypatch)
        sub = types.SimpleNamespace(base_url="https://saved/v1", api_key="saved-key")
        monkeypatch.setattr(
            controller._ctx.repo,
            "llm_settings",
            lambda: types.SimpleNamespace(subsection=lambda _p: sub),
        )

        controller.on_endpoint_stop_gpu({"provider": "custom:gpu"})

        assert self.server.asked("POST", "/admin/stop") == 1

    @pytest.mark.parametrize(
        ("data", "said"),
        [
            ({"base_url": "", "api_key": "k"}, "Base URL"),
            ({"base_url": "https://h/v1", "api_key": ""}, "API key"),
        ],
    )
    @pytest.mark.parametrize(
        "op", ["on_endpoint_server_settings", "on_endpoint_stop_gpu"]
    )
    def test_a_missing_url_or_key_is_said_plainly_and_nothing_is_asked(
        self, config_dir, monkeypatch, data, said, op
    ):
        controller, evals = self._controller(config_dir, monkeypatch)

        getattr(controller, op)({"provider": "custom:gpu", **data})

        assert said in self._pushed(evals)[1]["error"]
        assert self.server.calls == [] and self.runs == []

    def test_an_automatic_read_gives_up_fast_and_a_click_is_patient(
        self, config_dir, monkeypatch
    ):
        controller, _evals = self._controller(config_dir, monkeypatch)
        address = {"provider": "p", "base_url": "https://h", "api_key": "k"}

        controller.on_endpoint_server_settings({**address, "auto": True})
        quick = self.built[-1]["http"]
        controller.on_endpoint_stop_gpu(address)
        patient = self.built[-1]["http"]

        assert quick._timeout <= 10 and quick._retry.max_attempts == 1
        assert patient._timeout > quick._timeout


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestTheCardShowsTheServer:
    """The page half: the shipped receiver, run in node over a DOM just big enough."""

    def _run(self, payload, idle=""):
        source = (
            SRC_ROOT / "omnia/gui/intelligence/settings/web/03-keys.js"
        ).read_text(encoding="utf-8")
        receiver = re.search(
            r"  window\.__snEndpointServer = function.*?\n  \};", source, re.S
        )
        assert receiver, "__snEndpointServer moved"
        # The page's translator, as every page builder prepends it (gui/shell/kit/assets.with_i18n).
        i18n_js = (SRC_ROOT / "omnia/gui/shell/kit/web/i18n.js").read_text(
            encoding="utf-8"
        )
        script = f"""
{i18n_js}
function node(props) {{ return Object.assign({{className: "", textContent: "", value: "",
  hidden: false, disabled: true}}, props); }}
const parts = {{
  ".sn-key-server-note": node({{}}),
  ".sn-key-server-actions": node({{}}),
  ".sn-key-idle": node({{value: {json.dumps(idle)}}}),
  ".sn-key-idle-apply": node({{}}),
  ".sn-key-stop-gpu": node({{}}),
}};
const card = node({{dataset: {{provider: "custom:gpu"}},
  querySelector(s) {{ return parts[s] || null; }} }});
const document = {{ querySelectorAll() {{ return [card]; }} }};
const window = {{}};
{receiver.group(0).strip()}
window.__snEndpointServer("custom:gpu", {json.dumps(payload)});
console.log(JSON.stringify({{
  note: parts[".sn-key-server-note"].textContent,
  noteClass: parts[".sn-key-server-note"].className,
  actionsHidden: parts[".sn-key-server-actions"].hidden,
  idle: String(parts[".sn-key-idle"].value),
  applyDisabled: parts[".sn-key-idle-apply"].disabled,
  stopDisabled: parts[".sn-key-stop-gpu"].disabled }}));
"""
        out = subprocess.run(
            ["node", "-e", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    def test_the_settings_fill_the_minutes_box(self):
        got = self._run({"idle_timeout_minutes": 12})

        assert got["idle"] == "12"
        assert got["note"] == "Idle models stop after 12 min."
        assert not got["actionsHidden"]
        assert not got["applyDisabled"] and not got["stopDisabled"]

    def test_a_save_is_confirmed(self):
        got = self._run({"idle_timeout_minutes": 5, "saved": True})

        assert got["note"] == "Saved: models stop after 5 min idle"
        assert "sn-key-ok" in got["noteClass"]

    def test_a_server_without_remote_control_hides_the_controls_with_a_note(self):
        got = self._run({"unsupported": True})

        assert got["actionsHidden"]
        assert "not an omnia-infer" in got["note"]
        assert "sn-err" not in got["noteClass"]

    def test_a_stop_says_the_gpu_is_free(self):
        got = self._run({"stopped": True})

        assert got["note"] == "Stopped — the GPU is free"
        assert "sn-key-ok" in got["noteClass"]
        assert not got["stopDisabled"]

    def test_an_error_is_shown_and_the_box_is_left_alone(self):
        got = self._run({"error": "Could not save: must be from 1 to 1440"}, idle="0")

        assert got["note"] == "Could not save: must be from 1 to 1440"
        assert "sn-err" in got["noteClass"]
        assert got["idle"] == "0"
        assert not got["applyDisabled"]

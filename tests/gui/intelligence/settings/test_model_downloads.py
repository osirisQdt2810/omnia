"""An endpoint card's model rows on an omnia-infer 0.8 (each a model list beside CPU | GPU,
ADR-067): the controller over a fake server behind the client's ``Transport``, and the rows the
page draws.

What the maintainer asked of the card: ONE key, and a key the server lets manage models
(``can_manage``) lists every model the endpoint supports,
each "Installed · size" (with its 🗑 on the row in the open list) or "⬇ Download · size";
picking an installed one is saved by the card's Save like any field, picking one not installed
downloads it on Save (``POST /admin/models/{id}/fetch``, one per row) and writes it onto the card
once installed; a use-only key lists what is installed and installs nothing; ``409
model_not_prepared`` says where the model is prepared; an older server is said plainly.

Since omnia-infer 1.1 (ADR-100): a model whose runtime is not prepared is "Prepare + Download"
for a managing key; its Save prepares the runtime (a remote server only after one confirmation
naming the server, the mode and the sizes), then downloads it; a failed or cancelled prepare
writes nothing. A text model says its speed on the server.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.omnia_infer import ServerCapabilities
from omnia.gui.intelligence.settings.document import build_ai_settings_html
from tests.core.intelligence.providers.infer.fake_server import (
    NOT_A_ROUTE,
    FakeInferServer,
    job,
    refusal,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples
from tests.gui.aqt_stubs import install_gui_stubs
from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

install_gui_stubs()

_INSTALLED = {"env": "prepared", "weights": "present"}
_MISSING = {"env": "prepared", "weights": "absent"}

#: What the server supports: Qwen3 4B installed for both modes (loaded on the CPU), Qwen3 1.7B
#: on the GPU (not installed), and Whisper on the CPU (not installed).
_SUPPORTED = [
    samples.model(
        "qwen3-4b",
        "text",
        "Qwen3 4B",
        2500,
        {
            "cpu": samples.mode(**_INSTALLED, weights_mib=2500, loaded=True),
            "gpu": samples.mode(**_INSTALLED, weights_mib=2500),
        },
        installed_mib=2500,
    ),
    samples.model(
        "qwen3-1.7b",
        "text",
        "Qwen3 1.7B",
        1100,
        {"gpu": samples.mode(**_MISSING, weights_mib=1100)},
    ),
    samples.model(
        "whisper-small.en",
        "stt",
        "Whisper small.en",
        480,
        {"cpu": samples.mode(**_MISSING, weights_mib=480)},
    ),
]


def _listing(can_manage: bool = True) -> dict:
    return {
        "models": _SUPPORTED,
        "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
        "can_manage": can_manage,
    }


def _routes(**changes) -> dict:
    """An omnia-infer 0.8 whose card's key may manage its models."""
    return {
        "GET /admin/machine": (200, samples.MACHINE),
        "GET /admin/models": (200, _listing()),
        "POST /admin/models/qwen3-1.7b/fetch": (
            202,
            job("j1", target="qwen3-1.7b"),
        ),
        "POST /admin/models/whisper-small.en/fetch": (
            202,
            job("j2", target="whisper-small.en"),
        ),
        "GET /admin/jobs/j1": (200, job("j1", target="qwen3-1.7b", percent=40.0)),
        "GET /admin/jobs/j2": (200, job("j2", target="whisper-small.en", percent=5.0)),
        "DELETE /admin/jobs/j1": (200, job("j1", state="cancelled")),
        **changes,
    }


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
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage.loader import ConfigLoader
    from omnia.core.intelligence.providers.infer import InferAdmin, InferClientFactory
    from omnia.core.system import anki_compat
    from omnia.gui.intelligence.settings.controllers.installs.download import (
        ModelDownloadController,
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
        ],
    )
    repo.add_custom_provider("llm", "gpu")
    repo.set_provider_fields(
        "llm",
        "custom:gpu",
        [("base_url", "text", "https://gpu.example/v1"), ("api_key", "secret", "use")],
    )
    evals: list[str] = []
    server, runtime = FakeInferServer(_routes()), _Runtime()
    ctx = types.SimpleNamespace(
        repo=repo, eval_js=evals.append, friendly=lambda exc, prefix: f"{prefix}: {exc}"
    )
    keys: list[str] = []

    def admin(auto):
        factory = InferClientFactory(transport=_KeyRecorder(server, keys), wake=False)
        return InferAdmin(repo, factory=factory)

    controller = ModelDownloadController(
        ctx,  # type: ignore[arg-type]
        runtime=lambda: runtime,  # type: ignore[arg-type,return-value]
        admin=admin,  # type: ignore[arg-type]
    )
    return types.SimpleNamespace(
        controller=controller,
        evals=evals,
        server=server,
        runtime=runtime,
        repo=repo,
        managed=managed,
        keys=keys,
    )


class _KeyRecorder:
    """The server's transport, recording the key each keyed request carried (``/health`` is
    open: it is asked with none)."""

    def __init__(self, server: FakeInferServer, keys: list[str]) -> None:
        self._server, self._keys = server, keys

    def request(self, method, url, *, headers, body, timeout):
        if not url.endswith("/health"):
            self._keys.append(headers.get("Authorization", ""))
        return self._server.request(
            method, url, headers=headers, body=body, timeout=timeout
        )

    def stream(self, *args, **kwargs):
        raise NotImplementedError


def _pushed(evals: list[str], hook: str) -> dict:
    found = [e for e in evals if e.startswith(f"window.{hook}(")]
    assert found, f"nothing was pushed to {hook}"
    args = found[-1][len(f"window.{hook}(") : -2]
    provider, payload = json.loads(f"[{args}]")
    return {"provider": provider, **payload}


def _card_of(setup, provider: str):
    return setup.repo.llm_settings().subsection(provider)


class TestReadingTheServer:
    def test_the_managed_endpoint_lists_every_model_it_supports(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        payload = _pushed(setup.evals, "__snEndpointCapabilities")
        text = payload["models"]["text"]
        assert [(m["id"], m["installed"]) for m in text["gpu"]] == [
            ("qwen3-4b", True),
            ("qwen3-1.7b", False),
        ]
        assert text["gpu"][1]["mark"] == "Download · 1.1 GB"
        assert payload["control"] == {"can_setup": True} and payload["managed"] is True
        assert setup.server.asked("GET", "/admin/selection") == 0

    def test_drawing_the_card_never_starts_the_managed_server(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_capabilities(
            {"provider": setup.managed, "auto": True}
        )

        assert _pushed(setup.evals, "__snEndpointCapabilities")["not_running"] is True
        assert setup.runtime.wakes == 0

    def test_try_again_starts_it_when_the_learner_left_it_running(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert setup.runtime.wakes == 1
        assert "models" in _pushed(setup.evals, "__snEndpointCapabilities")

    def test_a_stopped_server_says_press_restart(self, setup):
        setup.runtime.running, setup.runtime.refuse = False, True

        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        assert (
            "press Restart" in _pushed(setup.evals, "__snEndpointCapabilities")["error"]
        )

    def test_a_remote_card_asks_with_its_api_key(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert set(setup.keys) == {"Bearer use"}

    def test_a_key_typed_on_the_card_is_the_one_sent(self, setup):
        setup.controller.on_endpoint_capabilities(
            {"provider": "custom:gpu", "api_key": "typed", "admin_token": "adm"}
        )

        assert set(setup.keys) == {"Bearer typed"}

    def test_a_use_only_key_lists_what_is_installed(self, setup):
        setup.server.routes["GET /admin/models"] = (200, _listing(can_manage=False))

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        payload = _pushed(setup.evals, "__snEndpointCapabilities")
        assert payload["control"] == {"can_setup": False}
        assert [m["id"] for m in payload["models"]["text"]["gpu"]] == ["qwen3-4b"]
        assert "stt" not in payload["models"]

    def test_a_server_that_is_not_an_omnia_infer_keeps_todays_card(self, setup):
        setup.server.routes["GET /health"] = NOT_A_ROUTE

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointCapabilities") == {
            "provider": "custom:gpu",
            "unsupported": True,
        }

    def test_an_omnia_infer_older_than_0_8_is_said_plainly(self, setup):
        setup.server.routes["GET /health"] = (200, {"status": "ok", "version": "0.7.6"})

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        payload = _pushed(setup.evals, "__snEndpointCapabilities")
        assert payload["too_old"] is True
        assert payload["error"] == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer."
        )

    def test_a_card_with_no_address_asks_nothing(self, setup):
        setup.repo.set_provider_fields("llm", "custom:gpu", [("base_url", "text", "")])

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointCapabilities")["unsupported"] is True
        assert setup.server.calls == []


def _install(setup, provider: str = "custom:gpu", **picks) -> None:
    setup.controller.on_endpoint_install(
        {
            "provider": provider,
            "picks": picks or {"text": {"model": "qwen3-1.7b", "mode": "gpu"}},
        }
    )


class TestSaveDownloads:
    def test_one_fetch_per_row_that_picked_a_model_not_installed(self, setup):
        _install(
            setup,
            text={"model": "qwen3-1.7b", "mode": "gpu"},
            stt={"model": "whisper-small.en", "mode": "cpu"},
        )

        assert setup.server.sent("POST", "/admin/models/qwen3-1.7b/fetch") == [
            {"mode": "gpu"}
        ]
        assert setup.server.sent("POST", "/admin/models/whisper-small.en/fetch") == [
            {"mode": "cpu"}
        ]
        assert _card_of(setup, "custom:gpu").pending_pick == (
            "j1|text|qwen3-1.7b|gpu|fetch;j2|stt|whisper-small.en|cpu|fetch"
        )
        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["running"] is True and pushed["model"] == "qwen3-1.7b"
        assert pushed["left"] == 2

    @pytest.mark.parametrize(
        "picks",
        [
            {},
            {"video": {"model": "x", "mode": "cpu"}},
            {"text": {"model": "", "mode": "cpu"}},
            {"text": {"model": "q", "mode": "tpu"}},
            {"text": "qwen3-1.7b"},
            {"text": {"model": 3, "mode": "cpu"}},
        ],
    )
    def test_picks_that_are_not_one_are_refused_before_anything_is_sent(
        self, setup, picks
    ):
        setup.controller.on_endpoint_install({"provider": "custom:gpu", "picks": picks})

        assert setup.server.calls == []
        assert _pushed(setup.evals, "__snEndpointSetup")["error_code"] == "bad_request"

    def test_a_managed_download_starts_the_server_first(self, setup):
        setup.runtime.running = False

        _install(setup, setup.managed)

        assert setup.runtime.wakes == 1
        assert setup.server.asked("POST", "/admin/models/qwen3-1.7b/fetch") == 1

    def test_not_prepared_on_this_computer_points_to_native_runtimes(self, setup):
        setup.server.routes["POST /admin/models/qwen3-1.7b/fetch"] = (
            409,
            refusal("model_not_prepared", "x", model="qwen3-1.7b", mode="gpu"),
        )

        _install(setup, setup.managed)

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["error_code"] == "model_not_prepared"
        assert pushed["error"] == (
            "qwen3-1.7b is not prepared on this computer yet: prepare it in AI settings → "
            "Local models, then download it again."
        )
        assert _card_of(setup, setup.managed).pending_pick == ""

    def test_not_prepared_on_a_remote_server_points_to_its_operator(self, setup):
        setup.server.routes["POST /admin/models/qwen3-1.7b/fetch"] = (
            409,
            refusal("model_not_prepared", "x", model="qwen3-1.7b"),
        )

        _install(setup)

        assert (
            "its operator prepares models"
            in _pushed(setup.evals, "__snEndpointSetup")["error"]
        )

    def test_a_later_refusal_keeps_the_downloads_already_started(self, setup):
        setup.server.routes["POST /admin/models/whisper-small.en/fetch"] = (
            403,
            refusal("forbidden", "x"),
        )

        _install(
            setup,
            text={"model": "qwen3-1.7b", "mode": "gpu"},
            stt={"model": "whisper-small.en", "mode": "cpu"},
        )

        assert (
            _card_of(setup, "custom:gpu").pending_pick == "j1|text|qwen3-1.7b|gpu|fetch"
        )
        assert (
            "installed models only"
            in _pushed(setup.evals, "__snEndpointSetup")["error"]
        )

    def test_a_started_download_drops_the_model_lists_kept_from_before(
        self, setup, monkeypatch
    ):
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        forgot: list[bool] = []
        monkeypatch.setattr(EndpointModelLister, "forget", lambda: forgot.append(True))

        _install(setup)

        assert forgot


class TestFollowingTheDownloads:
    def test_a_running_download_is_said_with_its_model(self, setup):
        _install(setup)

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert (pushed["running"], pushed["percent"], pushed["job_id"]) == (
            True,
            40,
            "j1",
        )
        assert pushed["model"] == "qwen3-1.7b" and pushed["step_label"] == "Downloading"

    def test_a_finished_download_puts_its_model_and_mode_on_the_card(self, setup):
        _install(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="done", percent=100.0),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["state"] == "done" and pushed["left"] == 0
        assert pushed["remembered"] == {"text_model": "qwen3-1.7b", "text_mode": "gpu"}
        card = _card_of(setup, "custom:gpu")
        assert (card.text_model, card.text_mode, card.pending_pick) == (
            "qwen3-1.7b",
            "gpu",
            "",
        )

    def test_reading_it_again_writes_nothing_more(self, setup):
        _install(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="done"),
        )
        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert "remembered" not in pushed and pushed["state"] == "idle"

    def test_one_done_while_another_runs_is_written_and_the_other_said(self, setup):
        _install(
            setup,
            text={"model": "qwen3-1.7b", "mode": "gpu"},
            stt={"model": "whisper-small.en", "mode": "cpu"},
        )
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="done"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["running"] is True and pushed["model"] == "whisper-small.en"
        assert pushed["remembered"] == {"text_model": "qwen3-1.7b", "text_mode": "gpu"}
        assert pushed["left"] == 1

    def test_a_download_still_running_when_anki_closed_is_finished_next_time(
        self, setup
    ):
        setup.repo.set_provider_fields(
            "llm", "custom:gpu", [("pending_pick", "text", "j1|text|qwen3-1.7b|gpu")]
        )
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="done"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        assert _card_of(setup, "custom:gpu").text_model == "qwen3-1.7b"

    def test_a_download_the_server_no_longer_knows_is_forgotten(self, setup):
        _install(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (404, refusal("not_found", "gone"))

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        card = _card_of(setup, "custom:gpu")
        assert card.pending_pick == "" and card.text_model != "qwen3-1.7b"

    def test_a_failed_download_says_why_and_changes_no_model(self, setup):
        _install(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="failed", error_code="fetch_failed"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["state"] == "failed"
        assert pushed["error"].startswith("A download failed")
        assert _card_of(setup, "custom:gpu").text_model != "qwen3-1.7b"

    def test_with_no_download_it_is_idle(self, setup):
        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["state"] == "idle" and pushed["left"] == 0

    def test_cancel_deletes_the_job(self, setup):
        _install(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="cancelled"),
        )

        setup.controller.on_endpoint_job_cancel(
            {"provider": "custom:gpu", "job_id": "j1"}
        )

        assert setup.server.asked("DELETE", "/admin/jobs/j1") == 1
        assert _pushed(setup.evals, "__snEndpointSetup")["state"] == "cancelled"
        assert _card_of(setup, "custom:gpu").pending_pick == ""


class TestAProfileClose:
    """Anki does not finish closing until a call's op returns: it stops between requests."""

    def _closing_after_the_first_fetch(self, setup, monkeypatch):
        from omnia.core.system.concurrency import shutdown
        from omnia.gui.intelligence.settings.controllers.installs import download

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(download, "SHUTDOWN", registry)
        answer = setup.server.request

        def request(method, url, **kwargs):
            reply = answer(method, url, **kwargs)
            if method == "POST" and url.endswith("/fetch"):
                registry.cancel_all()  # the profile closes while the first row downloads
            return reply

        monkeypatch.setattr(setup.server, "request", request)

    def test_a_save_stops_before_the_next_row_and_keeps_the_one_started(
        self, setup, monkeypatch
    ):
        self._closing_after_the_first_fetch(setup, monkeypatch)

        _install(
            setup,
            text={"model": "qwen3-1.7b", "mode": "gpu"},
            stt={"model": "whisper-small.en", "mode": "cpu"},
        )

        assert setup.server.sent("POST", "/admin/models/qwen3-1.7b/fetch")
        assert not setup.server.sent("POST", "/admin/models/whisper-small.en/fetch")
        # The one started goes on downloading on the server, and is settled next time.
        assert (
            _card_of(setup, "custom:gpu").pending_pick == "j1|text|qwen3-1.7b|gpu|fetch"
        )
        # ...and no job was asked about on the way out.
        assert setup.server.asked("GET", "/admin/jobs/j1") == 0


# --- the page ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def script() -> str:
    page = build_ai_settings_html(dark=False, catalog={}, tab="text", account={})
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


_PROVIDER = "custom:omnia-infer (local)"


def _card(local: bool = False, **models: str) -> dict:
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
        row("tts", "Sound model"),
        row("embedding", "Sentence embedding model"),
    ]
    return {
        "id": _PROVIDER,
        "label": "omnia-infer (local)",
        "custom": True,
        "local_runtime": local,
        "fields": fields,
    }


#: Helpers over the drawn card: its rows (each a model list), their CPU | GPU, what it sent.
_ROWS = """
const timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
const questions = [];
let agree = true;
window.confirm = function (q) { questions.push(q); return agree; };
function row(kind) {
  return card().querySelectorAll(".sn-key-model").filter(function (s) {
    return s.dataset.kind === kind; })[0];
}
function list(kind) { return row(kind)._list; }
function layer() {
  return document.body.children.filter(function (n) {
    return n.classList.contains('omnia-ml-layer'); })[0] || null;
}
function open(kind) { fire(list(kind).button, "click"); }
function lines() {
  return layer().querySelectorAll(".omnia-ml-row").map(function (r) { return r.textContent; });
}
function rowLabel(name) {
  return layer().querySelectorAll(".omnia-ml-label").filter(function (l) {
    return l.querySelector(".omnia-ml-name").textContent === name; })[0];
}
function trash(name) { return rowLabel(name).parentNode.querySelector(".omnia-ml-action"); }
function pickRow(kind, name) { open(kind); fire(rowLabel(name), "click"); }
function shownOn(kind) { return list(kind).shown.textContent; }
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
function asked(op) { return sent(op).map(function (e) { return e.data; }); }
function caps(payload) { window.__snEndpointCapabilities(PROVIDER, payload); }
function job(payload) { window.__snEndpointSetup(PROVIDER, payload); }
function said() { return card().querySelector(".sn-key-serving").textContent; }
function pending() { return card().querySelector(".sn-key-pending").textContent; }
function save() { reply = {ok: true}; fire(card().querySelector(".sn-key-save"), "click"); }
function saved() {
  const all = asked("set_secrets");
  const fields = all[all.length - 1].fields;
  const out = {};
  fields.forEach(function (f) { out[f.key] = f.value; });
  return out;
}
function gpuRow() { return card().querySelector(".sn-key-server"); }
"""


def _draw(run_in_page, script, card: dict, *steps: str) -> list:
    from tests.gui.intelligence.settings.test_endpoint_models import _KEYS

    return run_in_page(
        _PAGE,
        script,
        _KEYS,
        _ROWS,
        f"const PROVIDER = {json.dumps(_PROVIDER)};",
        f"drawKeys({json.dumps(card)});",
        *steps,
    )


def _payload(can_setup: bool = True, models: list | None = None, **extra) -> dict:
    """What ``endpoint_capabilities`` pushes for :data:`_SUPPORTED`."""
    listing = samples.listing(
        _SUPPORTED if models is None else models, can_manage=can_setup
    )
    caps = ServerCapabilities.read(samples.machine(), listing)
    return {**caps.payload(), "managed": True, **extra}


def _caps(**kwargs) -> str:
    return f"caps({json.dumps(_payload(**kwargs))});"


class TestTheRowsListWhatTheServerSupports:
    def test_each_row_is_a_list_of_its_modes_models_beside_cpu_and_gpu(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            _caps(),
            "open('text');"
            "out.push({lines: lines(), shown: shownOn('text'), modes: modes('text'),"
            " select: row('text').hidden, stt: modes('stt'), image: modes('image')});",
        )

        assert state == {
            "lines": [
                "Qwen3 4BInstalled · 2.5 GB🗑 Remove",
                "Qwen3 1.7B⬇ Download · 1.1 GB",
            ],
            "shown": "Qwen3 4B · Installed · 2.5 GB",
            "modes": [
                {"mode": "cpu", "on": False, "disabled": False},
                {"mode": "gpu", "on": True, "disabled": True},
            ],
            "select": True,
            "stt": [
                {"mode": "cpu", "on": True, "disabled": True},
                {"mode": "gpu", "on": False, "disabled": True},
            ],
            "image": None,  # the server lists no image model: its plain list stays
        }

    def test_a_model_loaded_now_says_so(self, run_in_page, script):
        (lines_,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(),
            "open('text'); out.push(lines());",
        )

        assert lines_ == ["Qwen3 4BInstalled · 2.5 GBLoaded now🗑 Remove"]

    def test_the_line_says_what_is_installed_and_loaded(self, run_in_page, script):
        (line,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert line == "Installed: qwen3-4b (CPU, GPU) · loaded now: qwen3-4b (CPU)."

    def test_nothing_prepared_here_points_to_native_runtimes(self, run_in_page, script):
        (line,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            _caps(models=[]),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert line.startswith("Nothing prepared on this server yet: prepare models")

    def test_a_server_that_is_not_an_omnia_infer_keeps_plain_lists_and_no_mode(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "caps({unsupported: true});"
            "out.push({hidden: row('text').hidden, mode: modes('text'),"
            " modeField: !!card().querySelector('.sn-key-row-mode-value')});",
        )

        assert state == {"hidden": False, "mode": None, "modeField": False}

    def test_an_older_server_is_said_with_no_try_again(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            "caps({error: 'Omnia needs omnia-infer 0.8 or newer', too_old: true});"
            "out.push({said: said(),"
            " retry: card().querySelectorAll('.sn-key-mode-retry').length});",
        )

        assert "Omnia needs omnia-infer 0.8 or newer" in state["said"]
        assert state["retry"] == 0

    def test_a_mode_the_server_cannot_run_is_disabled_with_its_reason(
        self, run_in_page, script
    ):
        machine = {
            **samples.MACHINE,
            "mode_support": {
                "cpu": {"supported": True},
                "gpu": {"supported": False, "reason_code": "no_gpu"},
            },
        }
        listing = samples.listing(_SUPPORTED)
        payload = {
            **ServerCapabilities.read(samples.machine(**machine), listing).payload(),
            "managed": True,
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            f"caps({json.dumps(payload)});",
            "const gpu = row('text')._seg.querySelectorAll('.sn-seg-btn')[1];"
            "out.push({disabled: gpu.disabled, title: gpu.title, said: said()});",
        )

        assert state["disabled"] is True
        assert state["title"] == "GPU: not supported — No GPU was found."
        assert "GPU: not supported — No GPU was found." in state["said"]


#: Qwen3 1.7B installed on the GPU only, Qwen3 4B on the CPU only.
_ONE_MODE_EACH = [
    samples.model(
        "qwen3-1.7b",
        "text",
        "Qwen3 1.7B",
        1100,
        {"gpu": samples.mode(**_INSTALLED, weights_mib=1100)},
        installed_mib=1100,
    ),
    samples.model(
        "qwen3-4b",
        "text",
        "Qwen3 4B",
        2500,
        {"cpu": samples.mode(**_INSTALLED, weights_mib=2500)},
        installed_mib=2500,
    ),
]


#: Qwen3 1.7B installed on the GPU; on the CPU only Qwen3 4B, not installed.
_NOTHING_ON_CPU = [
    _ONE_MODE_EACH[0],
    samples.model(
        "qwen3-4b",
        "text",
        "Qwen3 4B",
        2500,
        {"cpu": samples.mode(**_MISSING, weights_mib=2500)},
    ),
]


class TestPickingAModel:
    def test_an_installed_model_is_saved_by_the_cards_own_save(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 4B'); save();"
            "out.push({saved: saved(), installs: asked('endpoint_install').length,"
            " pending: pending()});",
        )

        assert state["saved"]["text_model"] == "qwen3-4b"
        assert state["saved"]["text_mode"] == "gpu"
        assert state["installs"] == 0
        assert state["pending"] == ""

    def test_a_model_not_installed_waits_for_save_and_says_what_it_takes(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B');"
            "const before = {pending: pending(), installs: asked('endpoint_install').length};"
            "save();"
            "out.push({before: before, picks: asked('endpoint_install')[0].picks,"
            " saved: saved()});",
        )

        assert state["before"] == {
            "pending": "Not saved yet: Qwen3 1.7B on GPU (Download · 1.1 GB). Press Save "
            "to download it.",
            "installs": 0,
        }
        assert state["picks"] == {
            "text": {"model": "qwen3-1.7b", "mode": "gpu", "prepare": False}
        }
        # The card keeps its model until the download is done: on the GPU it was moved to
        # (it is installed there too).
        assert state["saved"]["text_model"] == "qwen3-4b"
        assert state["saved"]["text_mode"] == "gpu"

    def test_the_other_mode_keeps_the_rows_model_when_it_is_installed_there(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(),
            "press('text', 'gpu'); save();"
            "out.push({shown: shownOn('text'), saved: saved()});",
        )

        assert state["shown"] == "Qwen3 4B · Installed · 2.5 GB"
        assert (state["saved"]["text_model"], state["saved"]["text_mode"]) == (
            "qwen3-4b",
            "gpu",
        )

    def test_the_other_mode_shows_a_model_installed_there(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-1.7b", text_mode="gpu"),
            _caps(models=_ONE_MODE_EACH),
            "press('text', 'cpu'); save();"
            "out.push({shown: shownOn('text'), saved: saved(), pending: pending()});",
        )

        # The row's model is not installed on the CPU, Qwen3 4B is: that one, not "(not set)".
        assert state["shown"] == "Qwen3 4B · Installed · 2.5 GB"
        assert (state["saved"]["text_model"], state["saved"]["text_mode"]) == (
            "qwen3-4b",
            "cpu",
        )
        assert state["pending"] == ""

    def test_the_other_mode_clears_the_rows_model_when_nothing_is_installed_there(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-1.7b", text_mode="gpu"),
            _caps(models=_NOTHING_ON_CPU),
            "press('text', 'cpu'); save();"
            "out.push({shown: shownOn('text'), saved: saved(),"
            " installs: asked('endpoint_install').length});",
        )

        # What Save writes is what the row shows: "(not set)", not the GPU model kept hidden,
        # and never a download nobody picked.
        assert state["shown"] == "(not set)"
        assert (state["saved"]["text_model"], state["saved"]["text_mode"]) == ("", "")
        assert state["installs"] == 0

    def test_the_mode_saved_is_where_the_server_has_the_model_now(
        self, run_in_page, script
    ):
        # The card says CPU, but the server has the model on the GPU only now (removed and
        # installed again behind Omnia's back): the row shows GPU, and Save writes GPU.
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-1.7b", text_mode="cpu"),
            _caps(models=_ONE_MODE_EACH),
            "save(); out.push({modes: modes('text'), saved: saved()});",
        )

        assert [m["mode"] for m in state["modes"] if m["on"]] == ["gpu"]
        assert (state["saved"]["text_model"], state["saved"]["text_mode"]) == (
            "qwen3-1.7b",
            "gpu",
        )

    def test_a_card_that_states_no_mode_keeps_leaving_it_to_the_server(
        self, run_in_page, script
    ):
        # No mode stated (an older build's card): requests name none, so the server picks.
        # Reading the server and saving must not pin the mode the row happens to show.
        (saved,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b"),
            _caps(),
            "save(); out.push(saved());",
        )

        assert (saved["text_model"], saved["text_mode"]) == ("qwen3-4b", "")

    def test_a_row_left_with_no_model_keeps_its_mode_when_read_again(
        self, run_in_page, script
    ):
        # CPU pressed on a row whose model is on the GPU only, nothing installed on the CPU:
        # "(not set)" on CPU, which a fresh reading of the server (opening a list asks one)
        # must not move back to GPU.
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-1.7b", text_mode="gpu"),
            _caps(models=_NOTHING_ON_CPU),
            "press('text', 'cpu');",
            _caps(models=_NOTHING_ON_CPU),
            "out.push({modes: modes('text'), shown: shownOn('text')});",
        )

        assert [m["mode"] for m in state["modes"] if m["on"]] == ["cpu"]
        assert state["shown"] == "(not set)"

    def test_save_with_no_download_sends_none(self, run_in_page, script):
        (installs,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "save(); out.push(asked('endpoint_install').length);",
        )

        assert installs == 0


class TestWhatTheKeyMayDo:
    """The card says what its one key may do, as the server says (``can_manage``)."""

    @pytest.mark.parametrize(
        ("can_manage", "lang", "words"),
        [
            (True, "en", "This key can download and remove models."),
            (False, "en", "This key can use installed models only."),
            (True, "vi", "Key này tải về và gỡ được model."),
            (False, "vi", "Key này chỉ dùng được các model đã cài."),
        ],
    )
    def test_the_status_line_follows_can_manage(
        self, run_in_page, script, can_manage, lang, words
    ):
        (said,) = _draw(
            run_in_page,
            script,
            _card(),
            f"window.__OMNIA_LANG = {json.dumps(lang)};",
            _caps(can_setup=can_manage),
            "out.push(said());",
        )

        assert words in said

    def test_the_card_has_no_admin_key_field(self, run_in_page, script):
        (keys,) = _draw(
            run_in_page,
            script,
            _card(),
            "out.push(card().querySelectorAll('.sn-key-input')"
            ".map(function (i) { return i.dataset.key; }));",
        )

        assert "api_key" in keys and "admin_token" not in keys


class TestAUseOnlyKey:
    def test_it_lists_what_is_installed_with_no_trash_and_says_why(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(can_setup=False),
            "press('text', 'gpu'); open('text');"
            "out.push({lines: lines(), said: said()});",
        )

        assert state["lines"] == ["Qwen3 4BInstalled · 2.5 GB"]
        assert "This key can use installed models only." in state["said"]
        assert "download and remove" not in state["said"]

    def test_save_sends_no_download(self, run_in_page, script):
        (installs,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(can_setup=False),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 4B'); save();"
            "out.push(asked('endpoint_install').length);",
        )

        assert installs == 0


class TestTheDownloadLine:
    _RUNNING = {
        "job_id": "j1",
        "state": "running",
        "running": True,
        "step_label": "Downloading",
        "percent": 42,
        "cancellable": True,
        "model": "qwen3-1.7b",
        "row": "text",
        "left": 1,
    }
    _DONE = {
        "job_id": "j1",
        "state": "done",
        "running": False,
        "model": "qwen3-1.7b",
        "left": 0,
        "remembered": {"text_model": "qwen3-1.7b", "text_mode": "gpu"},
    }

    def test_a_download_shows_its_progress_and_cancel_and_polls(
        self, run_in_page, script
    ):
        text, polled, cancelled, locked = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "timers.splice(0).forEach(function (fn) { fn(); });"
            f"job({json.dumps(self._RUNNING)});"
            "out.push(card().querySelector('.sn-key-setup').textContent);"
            "timers.splice(0).forEach(function (fn) { fn(); });"
            "out.push(asked('endpoint_job').length);"
            "const locked = [list('text').button.disabled, modes('text').every(function (m) {"
            " return m.disabled; })];"
            "fire(card().querySelector('.sn-key-setup-cancel'), 'click');"
            "out.push(asked('endpoint_job_cancel').map(function (d) { return d.job_id; }));"
            "out.push(locked);",
        )

        assert "qwen3-1.7b: Downloading · 42%" in text
        assert polled >= 2
        assert cancelled == ["j1"]
        assert locked == [True, True]  # the row being downloaded waits for it

    def test_a_finished_download_puts_the_model_and_mode_on_the_card(
        self, run_in_page, script
    ):
        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(self._DONE)});"
            "out.push([row('text')._current, row('text')._modeInput.value]);"
            "out.push(asked('endpoint_capabilities').length);",
        )

        assert state[0] == ["qwen3-1.7b", "gpu"]
        assert state[1] == 2  # drawn, then asked again for the rows once it is done

    def test_the_lists_are_usable_again_once_the_download_is_done(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            f"job({json.dumps(self._RUNNING)});"
            "const during = list('text').button.disabled;"
            f"job({json.dumps(self._DONE)});"
            + _caps()
            + "out.push({during: during, after: list('text').button.disabled,"
            " stt: list('stt').button.disabled, title: list('text').button.title});",
        )

        assert state["during"] is True
        assert (state["after"], state["stt"]) == (False, False)
        assert state["title"] != "Wait until the server is done."

    def test_a_refused_download_gives_the_rows_back_and_says_why(
        self, run_in_page, script
    ):
        refused = {
            "error": "qwen3-1.7b is not prepared on this computer yet: prepare it in AI "
            "settings → Local models, then download it again.",
            "error_code": "model_not_prepared",
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            f"job({json.dumps(refused)});"
            "out.push({said: card().querySelector('.sn-key-setup').textContent,"
            " again: asked('endpoint_capabilities').length});",
        )

        assert "then download it again" in state["said"]
        assert state["again"] >= 2

    def test_a_download_that_ended_before_the_card_opened_says_nothing(
        self, run_in_page, script
    ):
        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "job({state: 'done', running: false, left: 0});"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert text == ""


#: The speech models of a remote server: Whisper large-v3 on neither mode, large-v3-turbo on
#: the GPU only, small on the CPU, and another family's model on the CPU, listed first.
_SPEECH = [
    samples.model(
        "parakeet",
        "stt",
        "Parakeet",
        600,
        {"cpu": samples.mode(**_INSTALLED, weights_mib=600)},
        family="Parakeet",
        installed_mib=600,
    ),
    samples.model(
        "whisper-small",
        "stt",
        "Whisper small",
        480,
        {"cpu": samples.mode(**_INSTALLED, weights_mib=480)},
        family="Whisper",
        installed_mib=480,
    ),
    samples.model(
        "whisper-large-v3-turbo",
        "stt",
        "Whisper large-v3-turbo",
        1600,
        {
            "cpu": samples.mode(**_MISSING, weights_mib=1600),
            "gpu": samples.mode(**_INSTALLED, weights_mib=1600),
        },
        family="Whisper",
        installed_mib=1600,
    ),
    samples.model(
        "whisper-large-v3",
        "stt",
        "Whisper large-v3",
        3100,
        {
            "cpu": samples.mode(**_MISSING, weights_mib=3100),
            "gpu": samples.mode(**_MISSING, weights_mib=3100),
        },
        family="Whisper",
    ),
    *_SUPPORTED[:1],
]

#: Reads a row: what it shows, and whether its list and each of its modes can be used.
_USABLE = """
function usable(kind) {
  return {shown: shownOn(kind), list: !list(kind).button.disabled,
    modes: modes(kind).map(function (m) { return m.mode + (m.on ? '*' : '') +
      (m.disabled ? '' : '+'); })};
}
"""


class TestSwitchingModeWhileADownloadWaits:
    """What the maintainer hit on a remote card: GPU on the Speech row, a model not installed
    picked, then the card frozen. Picking and switching are the page's alone until Save.
    """

    def _draw(self, run_in_page, script, *steps: str) -> list:
        return _draw(
            run_in_page,
            script,
            _card(
                stt="whisper-large-v3-turbo",
                stt_mode="gpu",
                text="qwen3-4b",
                text_mode="cpu",
            ),
            _USABLE,
            _caps(models=_SPEECH),
            *steps,
        )

    def test_the_other_mode_prefers_an_installed_model_of_the_same_family(
        self, run_in_page, script
    ):
        cpu, gpu = self._draw(
            run_in_page,
            script,
            "press('stt', 'cpu'); out.push({shown: shownOn('stt'), pending: pending()});",
            "press('stt', 'gpu'); out.push({shown: shownOn('stt'), pending: pending()});",
        )

        # Whisper small, not Parakeet (listed first) and never large-v3 (not installed).
        assert cpu == {"shown": "Whisper small · Installed · 480 MB", "pending": ""}
        assert gpu == {
            "shown": "Whisper large-v3-turbo · Installed · 1.6 GB",
            "pending": "",
        }

    def test_a_model_not_installed_picked_locks_nothing_and_sends_nothing(
        self, run_in_page, script
    ):
        before, picked, back = self._draw(
            run_in_page,
            script,
            "out.push({install: asked('endpoint_install').length,"
            " job: asked('endpoint_job').length});",
            "pickRow('stt', 'Whisper large-v3');"
            "out.push({stt: usable('stt'), text: usable('text'), pending: pending(),"
            " install: asked('endpoint_install').length, job: asked('endpoint_job').length});",
            "press('stt', 'cpu'); press('text', 'gpu');"
            "out.push({stt: usable('stt'), text: usable('text'), pending: pending()});",
        )

        assert picked["stt"] == {
            "shown": "Whisper large-v3 · Download · 3.1 GB",
            "list": True,
            "modes": ["cpu+", "gpu*"],
        }
        assert picked["text"]["list"] is True and "gpu+" in picked["text"]["modes"]
        assert picked["pending"].startswith("Not saved yet: Whisper large-v3 on GPU")
        # Nothing went to the server: no download, no new reading of its jobs.
        assert (picked["install"], picked["job"]) == (before["install"], before["job"])
        assert back["stt"]["shown"] == "Whisper small · Installed · 480 MB"
        assert back["stt"]["modes"] == ["cpu*", "gpu+"]
        assert back["text"]["modes"] == ["cpu+", "gpu*"]
        assert back["pending"] == ""

    def test_the_download_starts_on_save_only_and_the_note_follows_it(
        self, run_in_page, script
    ):
        (state,) = self._draw(
            run_in_page,
            script,
            "pickRow('stt', 'Whisper large-v3'); press('text', 'gpu');"
            "const unsaved = asked('endpoint_install').length;"
            "save();"
            "out.push({unsaved: unsaved, picks: asked('endpoint_install').map(function (d) {"
            " return d.picks; }), pending: pending(), saved: saved().stt_model});",
        )

        assert state["unsaved"] == 0
        assert state["picks"] == [
            {"stt": {"model": "whisper-large-v3", "mode": "gpu", "prepare": False}}
        ]
        # Sent: no longer "not saved yet", and the card keeps its installed model meanwhile.
        assert state["pending"] == ""
        assert state["saved"] == "whisper-large-v3-turbo"

    _RUNNING = {
        "job_id": "j9",
        "state": "running",
        "running": True,
        "step_label": "Downloading",
        "percent": 2,
        "cancellable": True,
        "model": "whisper-large-v3",
        "row": "stt",
        "left": 1,
    }

    def test_a_download_locks_only_its_own_row(self, run_in_page, script):
        (state,) = self._draw(
            run_in_page,
            script,
            "pickRow('stt', 'Whisper large-v3'); save();"
            f"job({json.dumps(self._RUNNING)});"
            "out.push({stt: usable('stt'), text: usable('text'),"
            " why: list('stt').button.title});",
        )

        assert state["stt"]["list"] is False
        assert state["stt"]["modes"] == ["cpu", "gpu*"]
        assert state["why"] == "Wait until this model is downloaded, or press Cancel."
        assert state["text"] == {
            "shown": "Qwen3 4B · Installed · 2.5 GB",
            "list": True,
            "modes": ["cpu*", "gpu+"],
        }

    def test_cancel_gives_the_row_back_at_once(self, run_in_page, script):
        cancelled, stopping = self._draw(
            run_in_page,
            script,
            "pickRow('stt', 'Whisper large-v3'); save();"
            f"job({json.dumps(self._RUNNING)});"
            "fire(card().querySelector('.sn-key-setup-cancel'), 'click');"
            "out.push(usable('stt'));",
            # The server is still stopping it: the row stays usable, and says so.
            f"job({json.dumps(self._RUNNING)});"
            "out.push({stt: usable('stt'),"
            " said: card().querySelector('.sn-key-setup').textContent});",
        )

        assert cancelled["list"] is True and cancelled["modes"] == ["cpu+", "gpu*"]
        assert stopping["stt"]["list"] is True
        assert stopping["said"] == "Cancelling…"


class TestRemovingAModel:
    def test_the_trash_asks_who_uses_it_then_removes_it_for_every_mode(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            _caps(),
            "reply = {places: [{label: '🔑 Keys · omnia-infer (local) · Text',"
            " after: '(not set)'}, {label: 'Phrase Check · Text', after: 'Omnia’s default'}],"
            " more: 2};"
            "open('text'); fire(trash('Qwen3 4B'), 'click');"
            "out.push({preview: asked('endpoint_remove_preview'), question: questions[0],"
            " removed: asked('endpoint_remove').map(function (d) { return d.model; }),"
            " picked: shownOn('text'), open: !!layer()});",
        )

        assert state["preview"] == [{"provider": _PROVIDER, "model": "qwen3-4b"}]
        assert state["question"] == (
            "Remove Qwen3 4B? It frees 2.5 GB on the server.\n"
            "It is removed for CPU and GPU.\n\n"
            "These use it, and will change:\n"
            "• 🔑 Keys · omnia-infer (local) · Text → (not set)\n"
            "• Phrase Check · Text → Omnia’s default\n"
            "and 2 more"
        )
        assert state["removed"] == ["qwen3-4b"]
        assert (
            state["picked"] == "Qwen3 4B · Installed · 2.5 GB"
        )  # the trash never picks
        assert state["open"] is False

    def test_nothing_is_removed_when_the_learner_declines(self, run_in_page, script):
        (removed,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "reply = {places: [], more: 0}; agree = false;"
            "press('text', 'gpu'); open('text'); fire(trash('Qwen3 4B'), 'click');"
            "out.push(asked('endpoint_remove').length);",
        )

        assert removed == 0

    def test_once_removed_it_says_what_was_freed_and_the_rows_forget_it(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            _caps(),
            "window.__snEndpointRemoved(PROVIDER, {model: 'qwen3-4b', freed: '2.5 GB',"
            " fell_back: 3});"
            "caps(" + json.dumps(_payload()) + ");"
            "out.push({said: said(), current: row('text')._current,"
            " mode: row('text')._modeInput.value, account: asked('account_data').length});",
        )

        assert (
            "qwen3-4b was removed: 2.5 GB freed. 3 settings that used it now use Omnia’s "
            "default or nothing." in state["said"]
        )
        assert (state["current"], state["mode"]) == ("", "")
        assert state["account"] >= 1  # Omnia's defaults are read again

    def test_the_lists_are_usable_again_once_the_removal_is_done(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            _caps(),
            "reply = {places: [], more: 0};"
            "open('text'); fire(trash('Qwen3 4B'), 'click');"
            "const during = list('text').button.disabled;"
            "window.__snEndpointRemoved(PROVIDER, {model: 'qwen3-4b', freed: '2.5 GB',"
            " fell_back: 0});"
            + _caps()
            + "out.push({during: during, after: list('text').button.disabled});",
        )

        assert state == {"during": True, "after": False}


class TestTheGpuRow:
    def test_it_is_off_while_nothing_is_loaded_on_the_gpu(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push({off: gpuRow().className.indexOf('sn-key-server-off') >= 0,"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " said: gpuRow().querySelector('.sn-key-gpu-state').textContent});",
        )

        assert state == {"off": True, "stop": True, "said": "GPU idle — nothing loaded"}

    @pytest.mark.parametrize(("local", "admin"), [(False, True), (True, False)])
    def test_the_idle_timeout_stays_usable_while_nothing_is_loaded(
        self, run_in_page, script, local, admin
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(local=local),
            _caps(can_setup=admin),
            "const read = function () { return {"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " idle: card().querySelector('.sn-key-idle').disabled,"
            " apply: card().querySelector('.sn-key-idle-apply').disabled}; };"
            "const drawn = read();"
            "window.__snEndpointServer(PROVIDER, {idle_timeout_minutes: 5});"
            "out.push({drawn: drawn, answered: read()});",
        )

        settings = {"stop": True, "idle": False, "apply": False}
        assert state == {"drawn": settings, "answered": settings}

    def test_a_use_only_key_cannot_set_the_idle_timeout(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(can_setup=False),
            "out.push([card().querySelector('.sn-key-idle').disabled,"
            " card().querySelector('.sn-key-idle-apply').disabled]);",
        )

        assert state == [True, True]

    def test_it_is_on_while_a_model_is_loaded_on_the_gpu(self, run_in_page, script):
        loaded = [
            samples.model(
                "qwen3-4b",
                "text",
                "Qwen3 4B",
                2500,
                {"gpu": samples.mode(**_INSTALLED, loaded=True)},
            )
        ]

        state, device = _draw(
            run_in_page,
            script,
            _card(),
            _caps(models=loaded),
            "out.push({off: gpuRow().className.indexOf('sn-key-server-off') >= 0,"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " said: gpuRow().querySelector('.sn-key-gpu-state').textContent});"
            "fire(card().querySelector('.sn-key-stop-gpu'), 'click');"
            "out.push(asked('endpoint_stop_gpu')[0].device);",
        )

        assert state == {"off": False, "stop": False, "said": "On GPU now: qwen3-4b"}
        assert device == "gpu"  # Stop frees only the GPU


# --- preparing a runtime from the card (omnia-infer 1.1, ADR-100) ------------------------

#: Qwen3 1.7B available on the GPU, its runtime not prepared there (150 MB to prepare).
_PREPARABLE = [
    *_SUPPORTED[:1],
    samples.model(
        "qwen3-1.7b",
        "text",
        "Qwen3 1.7B",
        1100,
        {"gpu": samples.mode(env_mib=150, weights_mib=1100)},
    ),
]


def _prepare_routes(setup, **jobs) -> None:
    setup.server.routes.update(
        {
            "POST /admin/models/qwen3-1.7b/prepare": (
                202,
                job("p1", kind="prepare", target="qwen3-1.7b"),
            ),
            "GET /admin/jobs/p1": (
                200,
                job("p1", kind="prepare", target="qwen3-1.7b", **jobs),
            ),
        }
    )


def _prepare(setup, provider: str = "custom:gpu", confirmed: bool = True) -> None:
    setup.controller.on_endpoint_install(
        {
            "provider": provider,
            "confirmed": confirmed,
            "picks": {"text": {"model": "qwen3-1.7b", "mode": "gpu", "prepare": True}},
        }
    )


class TestPrepareThenDownload:
    def test_a_confirmed_save_prepares_the_remote_server_first(self, setup):
        _prepare_routes(setup, percent=10.0)

        _prepare(setup)

        assert setup.server.sent("POST", "/admin/models/qwen3-1.7b/prepare") == [
            {"modes": ["gpu"]}
        ]
        assert setup.server.asked("POST", "/admin/models/qwen3-1.7b/fetch") == 0
        assert _card_of(setup, "custom:gpu").pending_pick == (
            "p1|text|qwen3-1.7b|gpu|prepare"
        )
        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["running"] is True and pushed["kind"] == "prepare"
        assert pushed["step_label"] == "Preparing the runtime"

    def test_an_unconfirmed_remote_prepare_sends_nothing(self, setup):
        _prepare_routes(setup)

        _prepare(setup, confirmed=False)

        assert setup.server.asked("POST", "/admin/models/qwen3-1.7b/prepare") == 0
        assert _pushed(setup.evals, "__snEndpointSetup")["error"]
        assert _card_of(setup, "custom:gpu").pending_pick == ""

    def test_this_computers_server_is_prepared_with_no_question(self, setup):
        _prepare_routes(setup)

        _prepare(setup, provider=setup.managed, confirmed=False)

        assert setup.server.asked("POST", "/admin/models/qwen3-1.7b/prepare") == 1

    def test_a_done_prepare_starts_its_download_in_its_place(self, setup):
        _prepare_routes(setup)
        _prepare(setup)
        _prepare_routes(setup, state="done")

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        assert setup.server.sent("POST", "/admin/models/qwen3-1.7b/fetch") == [
            {"mode": "gpu"}
        ]
        assert (
            _card_of(setup, "custom:gpu").pending_pick == "j1|text|qwen3-1.7b|gpu|fetch"
        )
        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["running"] is True and pushed["model"] == "qwen3-1.7b"
        assert "remembered" not in pushed

    def test_then_its_download_puts_the_model_on_the_card(self, setup):
        _prepare_routes(setup)
        _prepare(setup)
        _prepare_routes(setup, state="done")
        setup.controller.on_endpoint_job({"provider": "custom:gpu"})
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", target="qwen3-1.7b", state="done"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        card = _card_of(setup, "custom:gpu")
        assert (card.text_model, card.text_mode, card.pending_pick) == (
            "qwen3-1.7b",
            "gpu",
            "",
        )

    @pytest.mark.parametrize("state", ["failed", "cancelled"])
    def test_a_prepare_that_did_not_finish_writes_nothing(self, setup, state):
        _prepare_routes(setup)
        _prepare(setup)
        _prepare_routes(setup, state=state, error_code="engine_error")

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        card = _card_of(setup, "custom:gpu")
        assert card.pending_pick == "" and card.text_model != "qwen3-1.7b"
        assert setup.server.asked("POST", "/admin/models/qwen3-1.7b/fetch") == 0
        assert _pushed(setup.evals, "__snEndpointSetup")["state"] == state

    def test_a_refused_download_after_the_prepare_is_said_and_forgotten(self, setup):
        _prepare_routes(setup)
        _prepare(setup)
        _prepare_routes(setup, state="done")
        setup.server.routes["POST /admin/models/qwen3-1.7b/fetch"] = (
            409,
            refusal("busy"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointSetup")["error"]
        assert _card_of(setup, "custom:gpu").pending_pick == ""

    @pytest.mark.parametrize(
        "entry, kept",
        [
            ("j1|text|qwen3-1.7b|gpu", "j1|text|qwen3-1.7b|gpu|fetch"),
            ("j1|text|qwen3-1.7b|gpu|fetch", "j1|text|qwen3-1.7b|gpu|fetch"),
            ("j1|text|qwen3-1.7b|gpu|bake", ""),
        ],
    )
    def test_four_and_five_field_entries_are_read(self, setup, entry, kept):
        setup.repo.set_provider_fields(
            "llm", "custom:gpu", [("pending_pick", "text", entry)]
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["left"] == (1 if kept else 0)

    def test_a_prepare_flag_that_is_not_one_is_refused(self, setup):
        setup.controller.on_endpoint_install(
            {
                "provider": "custom:gpu",
                "picks": {"text": {"model": "qwen3-1.7b", "mode": "gpu", "prepare": 1}},
            }
        )

        assert _pushed(setup.evals, "__snEndpointSetup")["error_code"] == "bad_request"


def _with_speed(payload: dict, model: str, mode: str, speed: str, viable=True) -> dict:
    """``payload`` with one entry carrying omnia-infer 1.1's speed words."""
    for entry in payload["models"]["text"][mode]:
        if entry["id"] == model:
            entry.update(speed=speed, tokens_per_second=31.7, viable=viable)
    return payload


class TestPreparingFromTheCard:
    def test_a_preparable_model_says_both_sizes_and_what_save_does(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(models=_PREPARABLE),
            "press('text', 'gpu'); open('text'); const shown = lines();"
            "fire(rowLabel('Qwen3 1.7B'), 'click');"
            "out.push({lines: shown, pending: pending()});",
        )

        assert "Qwen3 1.7B⬇ Prepare + Download · 150 MB + 1.1 GB" in state["lines"]
        assert state["pending"] == (
            "Not saved yet: Qwen3 1.7B on GPU (Prepare + Download · 150 MB + 1.1 GB). "
            "Press Save to prepare the server for it, then download it."
        )

    def test_save_on_a_remote_card_asks_once_naming_the_server_mode_and_sizes(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(models=_PREPARABLE),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            "const sent_ = asked('endpoint_install');"
            "out.push({questions: questions, picks: sent_[0].picks,"
            " confirmed: sent_[0].confirmed});",
        )

        (question,) = state["questions"]
        assert "http://h/v1" in question
        assert "Qwen3 1.7B on GPU: runtime 150 MB, then 1.1 GB" in question
        assert state["picks"] == {
            "text": {"model": "qwen3-1.7b", "mode": "gpu", "prepare": True}
        }
        assert state["confirmed"] is True

    def test_cancel_keeps_the_pick_unsent(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _caps(models=_PREPARABLE),
            "agree = false; press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            "out.push({installs: asked('endpoint_install').length, pending: pending()});",
        )

        assert state["installs"] == 0
        assert state["pending"].startswith("Not saved yet: Qwen3 1.7B on GPU")

    def test_this_computers_card_asks_nothing(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(local=True, text="qwen3-4b", text_mode="cpu"),
            _caps(models=_PREPARABLE),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B'); save();"
            "out.push({questions: questions,"
            " confirmed: asked('endpoint_install')[0].confirmed});",
        )

        assert state == {"questions": [], "confirmed": False}

    def test_a_running_prepare_is_said_as_one(self, run_in_page, script):
        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(models=_PREPARABLE),
            "job({job_id: 'p1', kind: 'prepare', state: 'running', running: true,"
            " step_label: 'Preparing the runtime', percent: 30, cancellable: true,"
            " model: 'qwen3-1.7b', row: 'text', left: 1});"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert "qwen3-1.7b: Preparing the runtime · 30%" in text


class TestTheSpeedOnARow:
    def test_a_model_says_how_fast_it_runs_there(self, run_in_page, script):
        payload = _with_speed(_payload(), "qwen3-1.7b", "gpu", "about 32 tokens/s here")
        (shown,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            f"caps({json.dumps(payload)});",
            "open('text'); out.push(lines());",
        )

        assert any(
            "Qwen3 1.7B" in line and "about 32 tokens/s here" in line for line in shown
        )

    def test_too_slow_says_its_speed(self, run_in_page, script):
        payload = _with_speed(
            _payload(), "qwen3-1.7b", "gpu", "about 3.1 tokens/s here", viable=False
        )
        (shown,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="gpu"),
            f"caps({json.dumps(payload)});",
            "open('text'); out.push(lines());",
        )

        line = next(line for line in shown if "Qwen3 1.7B" in line)
        assert "too slow here: about 3.1 tokens/s here" in line


class TestTechDebtRowsAndPicks:
    """Two follow-ups from #380's review (td:2c393055, td:9cf1f190)."""

    def test_the_other_mode_keeps_the_pending_model_before_the_cards(
        self, run_in_page, script
    ):
        both_on_cpu = [
            samples.model(
                "whisper-large-v3-turbo",
                "stt",
                "Whisper large-v3-turbo",
                1600,
                {
                    "cpu": samples.mode(**_INSTALLED, weights_mib=1600),
                    "gpu": samples.mode(**_INSTALLED, weights_mib=1600),
                },
                family="Whisper",
                installed_mib=1600,
            ),
            samples.model(
                "whisper-large-v3",
                "stt",
                "Whisper large-v3",
                3100,
                {
                    "cpu": samples.mode(**_INSTALLED, weights_mib=3100),
                    "gpu": samples.mode(**_MISSING, weights_mib=3100),
                },
                family="Whisper",
                installed_mib=3100,
            ),
        ]
        (shown,) = _draw(
            run_in_page,
            script,
            _card(stt="whisper-large-v3-turbo", stt_mode="gpu"),
            _caps(models=both_on_cpu),
            "pickRow('stt', 'Whisper large-v3'); press('stt', 'cpu');"
            "out.push(shownOn('stt'));",
        )

        assert shown == "Whisper large-v3 · Installed · 3.1 GB"

    def test_a_row_whose_download_ended_is_usable_while_another_runs(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(text="qwen3-4b", text_mode="cpu"),
            _USABLE,
            _caps(),
            "press('text', 'gpu'); pickRow('text', 'Qwen3 1.7B');"
            "pickRow('stt', 'Whisper small.en'); save();"
            "job({job_id: 'j1', state: 'running', running: true, step_label: 'Downloading',"
            " percent: 10, cancellable: true, model: 'qwen3-1.7b', row: 'text', left: 2});"
            "job({job_id: 'j2', state: 'running', running: true, step_label: 'Downloading',"
            " percent: 20, cancellable: true, model: 'whisper-small.en', row: 'stt',"
            " left: 1, remembered: {text_model: 'qwen3-1.7b', text_mode: 'gpu'}});"
            "out.push({text: usable('text').list, stt: usable('stt').list});",
        )

        assert state == {"text": True, "stt": False}

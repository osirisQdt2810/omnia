"""An endpoint card's model rows on an omnia-infer 0.7 (each a list beside CPU | GPU, ADR-067):
the controller over a fake server behind the client's ``Transport``, and the rows the page draws.

What the maintainer asked of a pick (§5.5, D4, D7): the rows list only the models the server has
PREPARED, each "Ready" or "downloads N MB"; a pick is the card's until Save, which sends ONE
``PUT /admin/selection``; an unsaved pick sends nothing; a use-only key gets only what is served;
``409 model_not_prepared`` says where the model is prepared; an older server is said plainly.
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

_READY = {"env": "prepared", "weights": "present"}
_MISSING = {"env": "prepared", "weights": "absent"}

#: What the server has prepared: Qwen3 4B on both modes (its weights here), Qwen3 1.7B on the
#: GPU (weights missing), and Whisper on the CPU (weights missing).
_PREPARED = [
    samples.model(
        "qwen3-4b",
        "text",
        "Qwen3 4B",
        2500,
        {
            "cpu": samples.mode(**_READY, weights_mib=2500),
            "gpu": samples.mode(**_READY, weights_mib=2500),
        },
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
_LISTING = {
    "models": _PREPARED,
    "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
}
_SERVED = {"text": {"model": "qwen3-4b", "mode": "cpu"}}


def _routes(**changes) -> dict:
    """An omnia-infer 0.7 serving :data:`_SERVED`, with an admin key."""
    return {
        "GET /admin/machine": (200, samples.MACHINE),
        "GET /admin/models": (200, _LISTING),
        "GET /admin/selection": (200, _SERVED),
        "PUT /admin/selection": (202, job("j1")),
        "GET /admin/jobs/j1": (200, job("j1", percent=40.0)),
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
    def test_the_managed_endpoint_lists_its_prepared_models(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": setup.managed})

        pushed = _pushed(setup.evals, "__snEndpointCapabilities")
        assert pushed["kinds"] == ["text", "stt"]
        assert [m["id"] for m in pushed["models"]["text"]["gpu"]] == [
            "qwen3-4b",
            "qwen3-1.7b",
        ]
        assert pushed["control"] == {"can_setup": True}
        assert pushed["managed"] is True

    def test_drawing_the_card_never_starts_the_managed_server(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_capabilities(
            {"provider": setup.managed, "auto": True}
        )

        assert _pushed(setup.evals, "__snEndpointCapabilities")["not_running"]
        assert setup.runtime.wakes == 0 and setup.server.calls == []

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

    def test_a_remote_card_asks_with_its_admin_key_when_it_has_one(self, setup):
        setup.controller.on_endpoint_capabilities(
            {"provider": "custom:gpu", "admin_token": "adm"}
        )

        assert set(setup.keys) == {"Bearer adm"}

    def test_without_an_admin_key_it_asks_with_the_api_key(self, setup):
        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert set(setup.keys) == {"Bearer use"}

    def test_a_use_only_key_may_only_use(self, setup):
        setup.server.routes["GET /admin/models"] = [
            (403, refusal("forbidden")),
            (200, _LISTING),
        ]

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointCapabilities")["control"] == {
            "can_setup": False
        }

    def test_a_server_that_is_not_an_omnia_infer_keeps_todays_card(self, setup):
        setup.server.routes = {"GET /health": NOT_A_ROUTE}

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointCapabilities")["unsupported"]

    def test_an_omnia_infer_older_than_0_7_is_said_plainly(self, setup):
        setup.server.routes = {
            **_routes(),
            "GET /health": (200, {"ok": True, "version": "0.6.4"}),
        }

        setup.controller.on_endpoint_capabilities({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointCapabilities")
        assert pushed["error"] == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.7 or newer."
        )
        assert pushed["too_old"] is True
        # Nothing of its /admin is asked.
        assert {c[1] for c in setup.server.calls} == {"/health"}

    def test_a_card_with_no_address_asks_nothing(self, setup):
        setup.repo.add_custom_provider("llm", "empty")

        setup.controller.on_endpoint_capabilities({"provider": "custom:empty"})

        assert _pushed(setup.evals, "__snEndpointCapabilities")["unsupported"]
        assert setup.server.calls == []


class TestASavedPick:
    def test_sends_one_put_admin_selection_with_every_row(self, setup):
        setup.controller.on_endpoint_pick(
            {
                "provider": "custom:gpu",
                "selection": {
                    "text": {"model": "qwen3-1.7b", "mode": "gpu"},
                    "stt": {"model": "whisper-small.en", "mode": "cpu"},
                },
            }
        )

        (body,) = setup.server.sent("PUT", "/admin/selection")
        assert body["text"]["model"] == "qwen3-1.7b" and body["text"]["mode"] == "gpu"
        assert [(c["model"], c["mode"]) for c in body["stt"]] == [
            ("whisper-small.en", "cpu")
        ]
        assert body["image"] is None and body["tts"] is None  # left as they are
        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["running"] and pushed["job_id"] == "j1"

    def test_none_for_a_speech_row_clears_the_model_it_showed(self, setup):
        # The server lists another speech model first by now: only the row's goes.
        setup.server.routes["GET /admin/selection"] = (
            200,
            {
                "stt": [
                    {"model": "whisper-large-v3-turbo", "mode": "gpu"},
                    {"model": "whisper-small.en", "mode": "cpu"},
                ]
            },
        )

        setup.controller.on_endpoint_pick(
            {
                "provider": "custom:gpu",
                "selection": {
                    "stt": {"model": "", "mode": "cpu", "shown": "whisper-small.en"}
                },
            }
        )

        (body,) = setup.server.sent("PUT", "/admin/selection")
        assert [(c["model"], c["mode"]) for c in body["stt"]] == [
            ("whisper-large-v3-turbo", "gpu")
        ]

    def test_a_voice_pick_keeps_the_other_voices_the_server_serves(self, setup):
        # A Smart Notes field speaks with piper-vi: picking Kokoro must not unload it.
        setup.server.routes["GET /admin/selection"] = (
            200,
            {"tts": [{"model": "piper-vi", "mode": "cpu"}]},
        )

        setup.controller.on_endpoint_pick(
            {
                "provider": "custom:gpu",
                "selection": {"tts": {"model": "kokoro-82m", "mode": "cpu"}},
            }
        )

        (body,) = setup.server.sent("PUT", "/admin/selection")
        assert [(c["model"], c["mode"]) for c in body["tts"]] == [
            ("kokoro-82m", "cpu"),
            ("piper-vi", "cpu"),
        ]

    @pytest.mark.parametrize(
        "selection",
        [
            {},
            {"engines": {"model": "x", "mode": "cpu"}},
            {"text": {"model": "x", "mode": "tpu"}},
            {"text": {"model": "", "mode": "cpu"}},  # one text model: no "none" to pick
            {"stt": {"model": "", "mode": "cpu"}},  # a cleared row names what it showed
            {"text": "qwen3-4b"},
        ],
    )
    def test_a_selection_that_is_not_one_is_refused_before_anything_is_sent(
        self, setup, selection
    ):
        setup.controller.on_endpoint_pick(
            {"provider": "custom:gpu", "selection": selection}
        )

        assert _pushed(setup.evals, "__snEndpointSetup")["error_code"] == "bad_request"
        assert setup.server.calls == []

    def test_a_managed_pick_starts_the_server_first(self, setup):
        setup.runtime.running = False

        setup.controller.on_endpoint_pick(
            {
                "provider": setup.managed,
                "selection": {"text": {"model": "qwen3-4b", "mode": "gpu"}},
            }
        )

        assert setup.runtime.wakes == 1
        assert setup.server.asked("PUT", "/admin/selection") == 1

    def test_not_prepared_on_this_computer_points_to_native_runtimes(self, setup):
        setup.server.routes["PUT /admin/selection"] = (
            409,
            refusal("model_not_prepared", "x", model="qwen3-1.7b"),
        )

        setup.controller.on_endpoint_pick(
            {
                "provider": setup.managed,
                "selection": {"text": {"model": "qwen3-1.7b", "mode": "cpu"}},
            }
        )

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["error_code"] == "model_not_prepared"
        assert "prepare it in AI settings → Native runtimes" in pushed["error"]

    def test_not_prepared_on_a_remote_server_points_to_its_operator(self, setup):
        setup.server.routes["PUT /admin/selection"] = (
            409,
            refusal("model_not_prepared", "x", model="qwen3-1.7b"),
        )

        setup.controller.on_endpoint_pick(
            {
                "provider": "custom:gpu",
                "selection": {"text": {"model": "qwen3-1.7b", "mode": "cpu"}},
            }
        )

        assert (
            "its operator prepares models on the server"
            in _pushed(setup.evals, "__snEndpointSetup")["error"]
        )

    def test_a_started_pick_drops_the_model_lists_kept_from_before(
        self, setup, monkeypatch
    ):
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        forgotten: list[bool] = []
        monkeypatch.setattr(
            EndpointModelLister, "forget", classmethod(lambda cls: forgotten.append(1))
        )

        setup.controller.on_endpoint_pick(
            {
                "provider": "custom:gpu",
                "selection": {"text": {"model": "qwen3-4b", "mode": "gpu"}},
            }
        )

        assert forgotten


def _picked(setup, provider: str = "custom:gpu", **selection) -> None:
    setup.controller.on_endpoint_pick(
        {
            "provider": provider,
            "selection": selection or {"text": {"model": "qwen3-1.7b", "mode": "gpu"}},
        }
    )


class TestFollowingTheJob:
    def test_a_running_job_is_read_by_its_id(self, setup):
        _picked(setup)

        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j1"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["percent"] == 40 and pushed["cancellable"]

    def test_a_finished_pick_puts_the_served_model_and_mode_on_the_card(self, setup):
        _picked(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (200, job("j1", state="done"))
        setup.server.routes["GET /admin/selection"] = (
            200,
            {"text": {"model": "qwen3-1.7b", "mode": "gpu"}},
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j1"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["remembered"] == {"text_model": "qwen3-1.7b", "text_mode": "gpu"}
        card = _card_of(setup, "custom:gpu")
        assert (card.text_model, card.text_mode) == ("qwen3-1.7b", "gpu")

    def test_reading_it_again_writes_nothing_more(self, setup):
        _picked(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (200, job("j1", state="done"))

        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j1"})
        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j1"})

        assert "remembered" not in _pushed(setup.evals, "__snEndpointSetup")

    def test_a_pick_still_running_when_anki_closed_is_finished_next_time(self, setup):
        from omnia.gui.intelligence.settings.controllers.installs.download import (
            ModelDownloadController,
        )

        _picked(setup)
        # Anki closes mid-download; the next session's controller reads the card's job.
        later = ModelDownloadController(
            setup.controller._ctx,
            runtime=setup.controller._runtime_factory,
            admin=setup.controller._admin_factory,
        )
        setup.server.routes["GET /admin/jobs/j1"] = (200, job("j1", state="done"))
        setup.server.routes["GET /admin/selection"] = (
            200,
            {"text": {"model": "qwen3-1.7b", "mode": "gpu"}},
        )

        later.on_endpoint_job({"provider": "custom:gpu"})  # no job id: the card's own

        card = _card_of(setup, "custom:gpu")
        assert (card.text_model, card.text_mode) == ("qwen3-1.7b", "gpu")
        assert card.pending_pick == ""

    def test_a_job_the_server_no_longer_knows_is_forgotten(self, setup):
        _picked(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (404, refusal("not_found"))

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointSetup")["state"] == "idle"
        assert _card_of(setup, "custom:gpu").pending_pick == ""

    def test_a_failed_pick_says_why_and_changes_no_model(self, setup):
        _picked(setup)
        setup.server.routes["GET /admin/jobs/j1"] = (
            200,
            job("j1", state="failed", error_code="fetch_failed", message="502"),
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j1"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["error"].startswith("A download failed")
        assert "remembered" not in pushed
        assert _card_of(setup, "custom:gpu").text_model == ""

    def test_a_job_this_session_did_not_ask_for_leaves_the_card_alone(self, setup):
        setup.server.routes["GET /admin/jobs/j9"] = (200, job("j9", state="done"))

        setup.controller.on_endpoint_job({"provider": "custom:gpu", "job_id": "j9"})

        assert "remembered" not in _pushed(setup.evals, "__snEndpointSetup")

    def test_a_card_opened_later_finds_the_running_pick(self, setup):
        setup.server.routes["GET /admin/jobs"] = (
            200,
            [job("p", "prepare", target="x"), job("j7", percent=10.0)],
        )

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        assert _pushed(setup.evals, "__snEndpointSetup")["job_id"] == "j7"

    def test_with_no_job_it_is_idle(self, setup):
        setup.server.routes["GET /admin/jobs"] = (200, [])

        setup.controller.on_endpoint_job({"provider": "custom:gpu"})

        pushed = _pushed(setup.evals, "__snEndpointSetup")
        assert pushed["state"] == "idle" and not pushed["running"]

    def test_cancel_deletes_the_job(self, setup):
        _picked(setup)

        setup.controller.on_endpoint_job_cancel(
            {"provider": "custom:gpu", "job_id": "j1"}
        )

        assert setup.server.asked("DELETE", "/admin/jobs/j1") == 1
        assert _pushed(setup.evals, "__snEndpointSetup")["state"] == "cancelled"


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
        row("tts", "Sound model"),
        row("embedding", "Sentence embedding model"),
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
const timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
function row(kind) {
  return card().querySelectorAll(".sn-key-model").filter(function (s) {
    return s.dataset.kind === kind; })[0];
}
function rowOf(kind) {
  return {value: row(kind).value, disabled: row(kind).disabled,
    options: row(kind).querySelectorAll("option").map(function (o) { return o.value; }),
    labels: row(kind).querySelectorAll("option").map(function (o) { return o.textContent; }),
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
function pending() { return card().querySelector(".sn-key-pending").textContent; }
function save() { reply = {ok: true}; fire(card().querySelector(".sn-key-save"), "click"); }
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


def _payload(can_setup: bool = True, served: dict | None = None, **extra) -> dict:
    """What ``endpoint_capabilities`` pushes for :data:`_PREPARED`."""
    caps = ServerCapabilities.read(
        samples.machine(),
        samples.listing(_PREPARED),
        samples.selection(_SERVED if served is None else served),
        can_setup=can_setup,
    )
    return {**caps.payload(), "managed": True, **extra}


def _caps(**kwargs) -> str:
    return f"caps({json.dumps(_payload(**kwargs))});"


class TestTheRowsShowWhatIsPrepared:
    def test_each_row_lists_its_modes_prepared_models_beside_cpu_and_gpu(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push({text: rowOf('text'), textModes: modes('text'), stt: rowOf('stt'),"
            " image: modes('image')});",
        )

        assert state["text"]["options"] == ["", "qwen3-4b"]
        assert state["text"]["value"] == "qwen3-4b"
        assert state["textModes"] == [
            {"mode": "cpu", "on": True, "disabled": True},
            {"mode": "gpu", "on": False, "disabled": False},
        ]
        assert state["stt"]["options"] == ["", "whisper-small.en"]
        assert state["image"] is None  # nothing prepared: its plain list, no mode

    def test_each_model_is_marked_ready_or_what_it_downloads(self, run_in_page, script):
        (labels,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu');" "out.push(rowOf('text').labels);",
        )

        assert labels[1:] == [
            "Qwen3 4B — GPU · Ready",
            "Qwen3 1.7B — GPU · Downloads 1.1 GB",
        ]

    def test_a_selected_model_never_claims_to_run(self, run_in_page, script):
        # "Ready": its weights are there, and it loads on first use; "selected", not running.
        (labels,) = _draw(
            run_in_page, script, _card(), _caps(), "out.push(rowOf('text').labels);"
        )

        assert labels[1] == "Qwen3 4B — CPU · Ready · selected"

    def test_only_a_model_loaded_now_says_loaded(self, run_in_page, script):
        served = {"text": {"model": "qwen3-4b", "mode": "cpu", "loaded": True}}

        (labels,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(served=served),
            "out.push(rowOf('text').labels);",
        )

        assert labels[1] == "Qwen3 4B — CPU · Ready · loaded"

    def test_the_line_tells_selected_from_loaded(self, run_in_page, script):
        loaded = {
            "text": {"model": "qwen3-4b", "mode": "cpu", "loaded": True},
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
        }

        idle, busy = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
            _caps(served=loaded),
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert idle == "Selected: qwen3-4b (CPU) · loaded now: none."
        assert busy == (
            "Selected: qwen3-4b (CPU) · whisper-small.en (CPU) · loaded now: qwen3-4b."
        )

    def test_nothing_prepared_here_points_to_native_runtimes(self, run_in_page, script):
        empty = {
            **_payload(served={}),
            "kinds": [],
            "models": {},
        }

        (text,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            f"caps({json.dumps(empty)});",
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert "prepare models in AI settings → Native runtimes" in text

    def test_nothing_prepared_on_a_remote_server_points_to_its_operator(
        self, run_in_page, script
    ):
        empty = {**_payload(served={}), "kinds": [], "models": {}}

        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            f"caps({json.dumps(empty)});",
            "out.push(card().querySelector('.sn-key-models-count').textContent);",
        )

        assert "its operator prepares models on the server" in text

    def test_a_server_that_is_not_an_omnia_infer_keeps_plain_lists_and_no_mode(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            "caps({unsupported: true});",
            "out.push({modes: modes('text'), hidden: card()"
            ".querySelector('.sn-key-serving').hidden});",
        )

        assert state == {"modes": None, "hidden": True}

    def test_an_older_server_is_said_with_no_try_again(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            "caps({error: 'This server\\'s omnia-infer is too old: Omnia needs omnia-infer"
            " 0.7 or newer.', too_old: true});",
            "out.push({said: said(),"
            " retry: card().querySelectorAll('.sn-key-mode-retry').length});",
        )

        assert "Omnia needs omnia-infer 0.7 or newer" in state["said"]
        assert state["retry"] == 0

    def test_a_mode_the_server_cannot_run_is_disabled_with_its_reason(
        self, run_in_page, script
    ):
        payload = _payload()
        payload["modes"]["gpu"] = {
            "supported": False,
            "reason_code": "no_gpu",
            "reason": "No GPU was found.",
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            f"caps({json.dumps(payload)});",
            "out.push({gpu: modes('text')[1], said: said()});",
        )

        assert state["gpu"]["disabled"] is True
        assert "GPU: not supported — No GPU was found." in state["said"]


class TestAPickWaitsForSave:
    def test_an_unsaved_pick_sends_nothing_and_says_what_save_will_do(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu');"
            "choose('text', 'qwen3-1.7b');"
            "out.push({picks: asked('endpoint_pick').length,"
            " secrets: asked('set_secrets').length, pending: pending()});",
        )

        assert state["picks"] == 0 and state["secrets"] == 0
        assert state["pending"] == (
            "Not saved yet: qwen3-1.7b on GPU (Downloads 1.1 GB). Press Save to load it."
        )

    def test_save_sends_one_pick_with_every_changed_row(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu');"
            "choose('text', 'qwen3-1.7b');"
            "choose('stt', 'whisper-small.en');"
            "save();"
            "out.push({picks: asked('endpoint_pick'), secrets: asked('set_secrets')});",
        )

        (pick,) = state["picks"]
        assert pick["selection"] == {
            "text": {"model": "qwen3-1.7b", "mode": "gpu"},
            "stt": {"model": "whisper-small.en", "mode": "cpu"},
        }
        assert pick["provider"] == _PROVIDER
        # The rows the server picks are written once it serves them, never by Save itself.
        (secrets,) = state["secrets"]
        keys = {f["key"] for f in secrets["fields"]}
        assert "text_model" not in keys and "stt_model" not in keys
        assert "base_url" in keys

    def test_a_first_save_reads_what_the_server_offers_again(self, run_in_page, script):
        # A new endpoint's first Save: the rows must not stay the empty plain listing.
        card = _card()
        card["fields"][0]["value"] = ""  # no address yet: nothing was asked on draw

        before, after = _draw(
            run_in_page,
            script,
            card,
            "out.push(asked('endpoint_capabilities').length);"
            "field('base_url').value = 'http://127.0.0.1:8771/v1';"
            "save();"
            "out.push(asked('endpoint_capabilities'));",
        )

        assert before == 0
        assert [a["base_url"] for a in after] == ["http://127.0.0.1:8771/v1"]

    def test_save_with_no_pick_sends_no_pick(self, run_in_page, script):
        (picks,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "save(); out.push(asked('endpoint_pick').length);",
        )

        assert picks == 0

    def test_picking_back_what_is_served_forgets_the_pick(self, run_in_page, script):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); press('text', 'cpu');"
            "save(); out.push({picks: asked('endpoint_pick').length, pending: pending()});",
        )

        assert state == {"picks": 0, "pending": ""}

    def test_the_other_mode_keeps_the_rows_model_when_it_is_prepared_there(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu');"
            "out.push({value: rowOf('text').value, modes: modes('text'),"
            " pending: pending()});",
        )

        assert state["value"] == "qwen3-4b"
        assert [m["on"] for m in state["modes"]] == [False, True]
        assert state["pending"] == (
            "Not saved yet: qwen3-4b on GPU (Ready). Press Save to load it."
        )

    def test_a_mode_with_nothing_prepared_is_disabled_with_its_reason(
        self, run_in_page, script
    ):
        # Whisper is prepared for the CPU only: GPU can never empty the row.
        (gpu,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            _caps(),
            "out.push(modes('stt')[1]);",
        )

        assert gpu["disabled"] is True

    def test_its_reason_says_where_to_prepare_one(self, run_in_page, script):
        (title,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            _caps(),
            "out.push(row('stt')._seg.querySelectorAll('.sn-seg-btn')[1].title);",
        )

        assert "prepare one in AI settings → Native runtimes" in title

    def test_a_model_missing_in_the_other_mode_asks_before_switching(
        self, run_in_page, script
    ):
        served = {"text": {"model": "qwen3-1.7b", "mode": "gpu"}}

        declined, accepted = _draw(
            run_in_page,
            script,
            _card(),
            _caps(served=served),
            "window.confirm = function () { return false; };"
            "press('text', 'cpu');"
            "out.push({value: rowOf('text').value, pending: pending()});"
            "window.confirm = function () { return true; };"
            "press('text', 'cpu');"
            "out.push({value: rowOf('text').value, pending: pending()});",
        )

        assert declined == {"value": "qwen3-1.7b", "pending": ""}
        assert accepted["value"] == "qwen3-4b"
        assert accepted["pending"].startswith("Not saved yet: qwen3-4b on CPU")

    def test_one_text_model_is_always_served_so_none_cannot_be_picked(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page, script, _card(), _caps(), "out.push(rowOf('text'));"
        )

        assert "" in state["off"]


class TestAUseOnlyKey:
    def test_only_what_is_served_can_be_picked_and_it_says_to_paste_an_admin_key(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(admin=True),
            _caps(can_setup=False),
            "out.push({text: rowOf('text'), modes: modes('text'), said: said()});",
        )

        assert state["text"]["value"] == "qwen3-4b"
        assert state["text"]["options"] == ["", "qwen3-4b"]  # only what it serves
        assert all(m["disabled"] for m in state["modes"])
        assert "paste an admin key" in state["said"]

    def test_save_sends_no_pick_and_keeps_the_served_model_on_the_card(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(admin=True),
            _caps(can_setup=False),
            "save();"
            "out.push({picks: asked('endpoint_pick').length,"
            " secrets: asked('set_secrets')[0].fields.filter(function (f) {"
            " return f.key === 'text_model'; })});",
        )

        assert state["picks"] == 0
        assert state["secrets"] == [
            {"key": "text_model", "type": "model", "value": "qwen3-4b"}
        ]


class TestTheJobLine:
    _RUNNING = {
        "job_id": "j1",
        "state": "running",
        "running": True,
        "step_label": "Downloading the weights, then loading the model",
        "percent": 42,
        "cancellable": True,
    }
    _DONE = {
        "job_id": "j1",
        "state": "done",
        "running": False,
        "remembered": {"text_model": "qwen3-1.7b", "text_mode": "gpu"},
    }

    def test_a_pick_shows_its_progress_and_cancel_and_polls_its_job(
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
            "out.push(asked('endpoint_job').map(function (d) { return d.job_id; }));"
            "fire(card().querySelector('.sn-key-setup-cancel'), 'click');"
            "out.push(asked('endpoint_job_cancel').map(function (d) { return d.job_id; }));"
            "out.push([rowOf('text').disabled, modes('text').every(function (m) {"
            " return m.disabled; })]);",
        )

        assert "Downloading the weights, then loading the model — 42%" in text
        assert polled[-1] == "j1"
        assert cancelled == ["j1"]
        assert locked == [True, True]  # one change at a time

    def test_a_finished_pick_puts_the_model_and_mode_on_the_card(
        self, run_in_page, script
    ):
        state = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "press('text', 'gpu'); choose('text', 'qwen3-1.7b'); save();"
            f"job({json.dumps(self._RUNNING)});"
            f"job({json.dumps(self._DONE)});"
            "out.push([row('text')._current, row('text')._savedMode]);"
            "out.push(asked('endpoint_capabilities').length);",
        )

        assert state[0] == ["qwen3-1.7b", "gpu"]
        assert state[1] == 2  # drawn, then asked again for the rows

    def test_a_refused_pick_gives_the_rows_back_and_says_why(self, run_in_page, script):
        refused = {
            "error": "qwen3-1.7b is not prepared on this computer yet: prepare it in AI "
            "settings → Native runtimes, then pick it again.",
            "error_code": "model_not_prepared",
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(local=True),
            _caps(),
            "press('text', 'gpu'); choose('text', 'qwen3-1.7b'); save();"
            f"job({json.dumps(refused)});"
            f"{_caps()}"
            "out.push({said: said(), disabled: rowOf('text').disabled});",
        )

        assert "Native runtimes" in state["said"]
        assert state["disabled"] is False

    def test_a_job_that_ended_before_the_card_opened_says_nothing(
        self, run_in_page, script
    ):
        (text,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            f"job({json.dumps(self._DONE)});"
            "out.push(card().querySelector('.sn-key-setup').textContent);",
        )

        assert text == ""


class TestTheGpuRow:
    def test_it_is_off_while_every_model_runs_on_the_cpu(self, run_in_page, script):
        (off,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            "out.push(gpuRow().className.indexOf('sn-key-server-off') >= 0);",
        )

        assert off is True

    def test_a_gpu_model_only_selected_leaves_it_off_and_says_the_gpu_is_idle(
        self, run_in_page, script
    ):
        # Idle-stopped: selected on the GPU, but nothing of ours holds GPU memory.
        served = {"text": {"model": "qwen3-4b", "mode": "gpu", "loaded": False}}

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(served=served),
            "out.push({off: gpuRow().className.indexOf('sn-key-server-off') >= 0,"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " said: gpuRow().querySelector('.sn-key-gpu-state').textContent});",
        )

        assert state == {"off": True, "stop": True, "said": "GPU idle — nothing loaded"}

    @pytest.mark.parametrize(("local", "admin"), [(False, True), (True, False)])
    def test_the_idle_timeout_stays_usable_while_nothing_is_loaded(
        self, run_in_page, script, local, admin
    ):
        # Idle-stopped models are the ordinary state: raising the timeout must stay possible
        # with an admin key, or on this computer's own runtime.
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
        served = {
            "text": {"model": "qwen3-4b", "mode": "gpu", "loaded": True},
            "image": {"model": "sdxl-turbo", "mode": "gpu", "loaded": True},
        }

        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(served=served),
            "out.push({off: gpuRow().className.indexOf('sn-key-server-off') >= 0,"
            " stop: card().querySelector('.sn-key-stop-gpu').disabled,"
            " said: gpuRow().querySelector('.sn-key-gpu-state').textContent});",
        )

        assert state == {
            "off": False,
            "stop": False,
            "said": "On GPU now: qwen3-4b, sdxl-turbo",
        }

    def test_stop_frees_only_the_gpu(self, run_in_page, script):
        served = {"text": {"model": "qwen3-4b", "mode": "gpu", "loaded": True}}

        (stops,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(served=served),
            "fire(card().querySelector('.sn-key-stop-gpu'), 'click');"
            "out.push(asked('endpoint_stop_gpu'));",
        )

        assert stops[0]["device"] == "gpu"


def _whisper(size: str, mib: int, weights: str = "absent") -> dict:
    """A Whisper size on faster_whisper's CPU runtime, prepared once for every size."""
    return samples.model(
        f"whisper-{size}",
        "stt",
        f"Whisper {size}",
        mib,
        {
            "cpu": samples.mode(
                env="prepared", env_mib=150, weights=weights, weights_mib=mib
            )
        },
        family="Whisper",
        size_label=size,
    )


#: faster_whisper's CPU runtime prepared (through Whisper base), only base's weights here.
_WHISPERS = [
    _whisper("large-v3", 3100),
    _whisper("base", 145, weights="present"),
    _whisper("small", 480),
    _whisper("tiny", 75),
]


def _whisper_caps(models: list[dict]) -> str:
    caps = ServerCapabilities.read(
        samples.machine(),
        samples.listing([_PREPARED[0], *models]),
        samples.selection(_SERVED),
        can_setup=True,
    )
    return f"caps({json.dumps({**caps.payload(), 'managed': True})});"


#: Run the card's pending timers (its first job poll) and move the clock past the ask gap.
_SETTLE = (
    "timers.splice(0).forEach(function (fn) { fn(); });"
    "const _now = Date.now; let _shift = 0; Date.now = function () { return _now() + _shift; };"
    "function later(ms) { _shift += ms; }"
)


class TestEveryReadySizeIsOffered:
    def test_a_prepared_runtime_lists_every_whisper_size_by_size(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _whisper_caps(_WHISPERS),
            "out.push({stt: rowOf('stt'), groups: row('stt').querySelectorAll('optgroup')"
            ".map(function (g) { return g.label; })});",
        )

        assert state["stt"]["options"] == [
            "",
            "whisper-tiny",
            "whisper-base",
            "whisper-small",
            "whisper-large-v3",
        ]
        assert state["stt"]["labels"][1:] == [
            "Whisper tiny — CPU · Downloads 75 MB",
            "Whisper base — CPU · Ready",
            "Whisper small — CPU · Downloads 480 MB",
            "Whisper large-v3 — CPU · Downloads 3.1 GB",
        ]
        assert state["groups"] == ["Whisper"]


class TestTheRowsFollowTheServer:
    def test_opening_a_row_asks_again_and_keeps_an_unsaved_pick(
        self, run_in_page, script
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _card(),
            _caps(),
            _SETTLE,
            "press('text', 'gpu'); choose('text', 'qwen3-1.7b');"
            "later(5000);"
            "const before = asked('endpoint_capabilities').length;"
            "fire(row('text'), 'mousedown');"
            "const asks = asked('endpoint_capabilities').length - before;"
            # A second open right away asks nothing more.
            "fire(row('text'), 'focus');"
            "const again = asked('endpoint_capabilities').length - before;"
            f"{_caps()}"
            "out.push({asks: asks, again: again, value: rowOf('text').value,"
            " pending: pending()});",
        )

        assert state["asks"] == 1 and state["again"] == 1
        assert state["value"] == "qwen3-1.7b"
        assert state["pending"].startswith("Not saved yet: qwen3-1.7b on GPU")

    def test_a_finished_job_on_the_models_page_reads_the_card_again(
        self, run_in_page, script
    ):
        # Only Whisper base prepared at first; the Models page then prepares the engine
        # (a job), and once it ends the card's next read offers every size.
        before, asks, after = _draw(
            run_in_page,
            script,
            _card(),
            _whisper_caps([_whisper("base", 145, weights="present")]),
            _SETTLE,
            "out.push(rowOf('stt').options);"
            "const n = asked('endpoint_capabilities').length;"
            "window.__snModelLibrary({page: 'running', headline: '', busy: true});"
            "window.__snModelLibrary({page: 'running', headline: '', busy: false});"
            "out.push(asked('endpoint_capabilities').length - n);"
            f"{_whisper_caps(_WHISPERS)}"
            "out.push(rowOf('stt').options);",
        )

        assert before == ["", "whisper-base"]
        assert asks == 1
        assert after == [
            "",
            "whisper-tiny",
            "whisper-base",
            "whisper-small",
            "whisper-large-v3",
        ]

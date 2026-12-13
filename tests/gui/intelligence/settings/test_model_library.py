"""Local models → Models (§5.5): the controller over a fake omnia-infer 0.8 behind the
client's ``Transport``, and the page the shipped script draws from its payload."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.omnia_infer import (
    LibraryFilter,
    ModelLibraryView,
    RuntimeStatus,
    SetupState,
)
from omnia.gui.intelligence.settings.document import build_ai_settings_html
from tests.core.intelligence.providers.infer.fake_server import (
    FakeInferServer,
    job,
    refusal,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples
from tests.gui.aqt_stubs import install_gui_stubs
from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

install_gui_stubs()

_KEY = "k" * 43
_LISTING = {
    "models": samples.MODELS,
    "disk": {"weights_mib": 3100, "envs_mib": 1400, "free_mib": 112000},
}


def _routes() -> dict:
    return {
        "GET /admin/machine": (200, samples.MACHINE),
        "GET /admin/models": (200, _LISTING),
        "GET /admin/jobs": (200, samples.JOBS),
        "POST /admin/models/qwen3-1.7b/prepare": (
            202,
            job("p1", "prepare", target="qwen3-1.7b"),
        ),
        "DELETE /admin/models/qwen3-4b": (202, job("r1", "remove", target="qwen3-4b")),
        "DELETE /admin/jobs/j-mini": (200, job("j-mini", "prepare", "cancelled")),
    }


class _Runtime:
    """omnia-infer as the row reads it: its state, and where it serves when it runs."""

    def __init__(self, state: SetupState = SetupState.RUNNING) -> None:
        self.state = state
        self.wakes = 0
        self.failure = None
        self.update_needed = False

    def status(self) -> RuntimeStatus:
        return RuntimeStatus(
            state=self.state,
            allowed=frozenset(),
            desired="running",
            port=8771,
            platform="macOS arm64",
            failure=self.failure,
            update_needed=self.update_needed,
        )

    def endpoint(self):
        if self.state is SetupState.RUNNING:
            return ("http://127.0.0.1:8771/v1", _KEY)
        return None

    def wake(self) -> None:
        self.wakes += 1


@pytest.fixture
def library(config_dir, monkeypatch):
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage.loader import ConfigLoader
    from omnia.core.intelligence.providers.infer import InferAdmin, InferClientFactory
    from omnia.core.system import anki_compat
    from omnia.gui.intelligence.settings.controllers import ModelLibraryController

    runs: list[bool] = []

    def run_now(fn, on_success=None, on_failure=None, label="", uses_collection=True):
        runs.append(uses_collection)
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_now)
    repo = ConfigRepository(ConfigLoader(config_dir))
    server, runtime = FakeInferServer(_routes()), _Runtime()
    keys: list[str] = []

    class _Keys:
        def request(self, method, url, *, headers, body, timeout):
            if not url.endswith("/health"):  # open: asked with no key
                keys.append(headers.get("Authorization", ""))
            return server.request(
                method, url, headers=headers, body=body, timeout=timeout
            )

        def stream(self, *args, **kwargs):
            raise NotImplementedError

    evals: list[str] = []
    ctx = types.SimpleNamespace(repo=repo, eval_js=evals.append)
    controller = ModelLibraryController(
        ctx,  # type: ignore[arg-type]
        runtime=lambda: runtime,  # type: ignore[arg-type,return-value]
        admin=lambda: InferAdmin(
            repo, factory=InferClientFactory(transport=_Keys(), wake=False)
        ),
    )
    return types.SimpleNamespace(
        controller=controller,
        server=server,
        runtime=runtime,
        evals=evals,
        runs=runs,
        keys=keys,
    )


def _pushed(evals: list[str]) -> dict:
    found = [e for e in evals if e.startswith("window.__snModelLibrary(")]
    assert found, "nothing was pushed"
    return json.loads(found[-1][len("window.__snModelLibrary(") : -2])


def _rows(payload: dict) -> list[dict]:
    """Every size's row on the page (the kind shown), card by card: its own details with the
    runtime that acts for it (its own in a mode its sizes do not share, else its family's).
    """
    rows = []
    for group in payload["groups"]:
        for family in group["families"]:
            for variant in family["variants"]:
                runtime = variant["runtime"] or family["runtime"] or {}
                rows.append({**variant["row"], **runtime})
    return rows


#: The cancel tests' job prepares MiniLM: its kind's tab is the one shown.
_EMBEDDINGS = {"job_id": "j-mini", "kind": "embeddings"}


def test_the_endpoint_cards_poll_tolerates_the_same_misses():
    # _MISS_BUDGET's docstring promises the endpoint card's own setup poll the same budget;
    # the JS keeps its own literal, so this keeps the two in step.
    import re

    from omnia.gui.intelligence.settings.controllers import model_library
    from tests.conftest import SRC_ROOT

    js = (
        SRC_ROOT / "omnia/gui/intelligence/settings/web/05-installed-models.js"
    ).read_text(encoding="utf-8")
    found = re.search(r"const SETUP_MISSES_MAX = (\d+);", js)

    assert found is not None
    assert int(found.group(1)) == model_library._MISS_BUDGET


class TestReadingThePage:
    @pytest.mark.parametrize(
        ("state", "page"),
        [
            (SetupState.NOT_INSTALLED, "not_installed"),
            (SetupState.INSTALLING, "installing"),
            (SetupState.UPDATING, "installing"),
            (SetupState.STARTING, "probing"),
            (SetupState.RESTARTING, "probing"),
            (SetupState.STOPPING, "stopped"),
            (SetupState.STOPPED, "stopped"),
            (SetupState.FAILED, "probe_failed"),
        ],
    )
    def test_a_runtime_that_is_not_running_is_never_asked(self, library, state, page):
        library.runtime.state = state

        library.controller.on_library({})

        assert _pushed(library.evals)["page"] == page
        assert library.server.calls == [] and library.runtime.wakes == 0

    def test_an_idle_runtime_reads_as_probing_without_waking_it(self, library):
        # Drawing the page never starts the runtime (ADR-049): the profile-open hook's own
        # resume() is the only thing that wakes an IDLE one left `desired = running`.
        library.runtime.state = SetupState.IDLE

        library.controller.on_library({})

        assert _pushed(library.evals)["page"] == "probing"
        assert library.runtime.wakes == 0

    def test_a_stale_install_never_spins_or_wakes_it(self, library):
        # A marker from before omnia-infer 0.7: wake() refuses before the state machine moves
        # (UPDATE_NEEDED), so an unconditional IDLE -> "probing" would re-ask every second
        # forever, each pass spawning another wake thread. update_needed is checked first.
        library.runtime.state = SetupState.IDLE
        library.runtime.update_needed = True

        library.controller.on_library({})
        library.controller.on_library({})  # a second open/poll: still no wake, ever

        payload = _pushed(library.evals)
        assert payload["page"] == "stopped"
        assert "press Update" in payload["reason"]
        assert payload["busy"] is False
        assert library.runtime.wakes == 0

    def test_a_failed_runtime_says_its_own_reason(self, library):
        from omnia.core.system.native_runtimes.omnia_infer import Failure

        library.runtime.state = SetupState.FAILED
        library.runtime.failure = Failure("start", "starting", Text("port in use", "x"))

        library.controller.on_library({})

        assert _pushed(library.evals)["reason"] == "port in use"

    def test_a_poll_during_a_job_reads_the_jobs_only(self, library):
        library.controller.on_library({})
        first = len(library.server.calls)

        library.controller.on_library({"poll": True})

        polled = {c[1].split("?")[0] for c in library.server.calls[first:]}
        assert polled == {"/health", "/admin/jobs"}
        assert _pushed(library.evals)["groups"]

    def test_once_the_job_ends_the_list_is_read_again_but_not_the_machine(
        self, library
    ):
        library.controller.on_library({})
        library.server.routes["GET /admin/jobs"] = (200, [])
        first = len(library.server.calls)

        library.controller.on_library({"poll": True})

        polled = {c[1].split("?")[0] for c in library.server.calls[first:]}
        assert polled == {"/health", "/admin/jobs", "/admin/models"}

    def test_a_transient_jobs_miss_keeps_the_list_and_keeps_polling(self, library):
        # A prepare runs at 42% (samples.JOBS); the server hiccups once on /admin/jobs. The
        # page must not vanish (groups stay) nor stop polling (busy stays true) — the next
        # poll would have answered fine.
        library.controller.on_library({})
        library.server.routes["GET /admin/jobs"] = (502, refusal("engine_error"))
        first = len(library.server.calls)

        library.controller.on_library({"poll": True})

        payload = _pushed(library.evals)
        assert payload["page"] == "running" and payload["groups"]
        assert payload["busy"] is True
        polled = {c[1].split("?")[0] for c in library.server.calls[first:]}
        assert "/admin/models" not in polled

    def test_a_jobs_miss_budget_exceeded_gives_up(self, library):
        library.controller.on_library({})
        library.server.routes["GET /admin/jobs"] = (502, refusal("engine_error"))

        for _ in range(5):  # _MISS_BUDGET: the fifth consecutive miss gives up
            library.controller.on_library({"poll": True})

        payload = _pushed(library.evals)
        assert payload["page"] == "probe_failed"

    def test_a_transient_listing_miss_keeps_the_last_list(self, library):
        # The job flips running -> done (running_ids changes, forcing a fresh listing)
        # exactly when the server hiccups on /admin/models: the page must keep showing the
        # last list, not flip to probe_failed on the very first miss.
        library.controller.on_library({})
        library.server.routes["GET /admin/jobs"] = (200, [])
        library.server.routes["GET /admin/models"] = (502, refusal("engine_error"))

        library.controller.on_library({"poll": True})

        payload = _pushed(library.evals)
        assert payload["page"] == "running" and payload["groups"]

    def test_a_listing_miss_budget_exceeded_gives_up(self, library):
        library.controller.on_library({})
        library.server.routes["GET /admin/models"] = (502, refusal("engine_error"))

        for i in range(5):  # _MISS_BUDGET: the fifth consecutive miss gives up
            # A different running job id each time, so the cache reuse never shortcuts the
            # refetch attempt (the miss must come from /admin/models, not be skipped).
            library.server.routes["GET /admin/jobs"] = (
                200,
                [job(f"j-{i}", "prepare", "running")],
            )
            library.controller.on_library({"poll": True})

        payload = _pushed(library.evals)
        assert payload["page"] == "probe_failed"

    def test_a_second_queued_job_finishing_also_refetches_the_list(self, library):
        # Prepare A running, Prepare B queued: A completes but B still runs — the set of
        # running ids changed (not emptied), and the listing must still be refetched so A's
        # row stops reading "Not prepared".
        library.server.routes["GET /admin/jobs"] = (
            200,
            [job("j-a", "prepare", "running"), job("j-b", "prepare", "queued")],
        )
        library.controller.on_library({})
        library.server.routes["GET /admin/jobs"] = (
            200,
            [job("j-b", "prepare", "queued")],
        )
        first = len(library.server.calls)

        library.controller.on_library({"poll": True})

        polled = {c[1].split("?")[0] for c in library.server.calls[first:]}
        assert polled == {"/health", "/admin/jobs", "/admin/models"}

    def test_not_installed_carries_the_install_card(self, library):
        library.runtime.state = SetupState.NOT_INSTALLED

        library.controller.on_library({})

        install = _pushed(library.evals)["install"]
        assert install["platform"] == "macOS arm64" and len(install["bullets"]) == 3

    def test_running_reads_the_server_with_the_key_saved_at_install(self, library):
        library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "running" and payload["busy"] is True
        assert [g["kind"] for g in payload["groups"]] == ["text"]
        assert [k["id"] for k in payload["filters"]["kinds"]] == [
            "text",
            "image",
            "stt",
            "tts",
            "embeddings",
        ]
        assert set(library.keys) == {f"Bearer {_KEY}"}
        assert {c[1].split("?")[0] for c in library.server.calls} == {
            "/health",
            "/admin/machine",
            "/admin/models",
            "/admin/jobs",
        }

    def test_the_filters_ride_along(self, library):
        library.controller.on_library({"kind": "stt"})

        assert [g["kind"] for g in _pushed(library.evals)["groups"]] == ["stt"]

    def test_a_machine_it_cannot_read_is_probe_failed_with_cpu_chips(self, library):
        library.server.routes["GET /admin/machine"] = (502, refusal("engine_error"))

        for _ in range(5):  # _MISS_BUDGET: a single miss is tolerated quietly
            library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "probe_failed"
        assert payload["gpu_note"] == "The GPU could not be read."
        assert payload["groups"]

    def test_one_transient_machine_miss_is_tolerated(self, library):
        # A single blip (a timeout, a 502) must not flip a running page to probe_failed when
        # the next poll would have answered fine — same tolerance as the endpoint card's own
        # setup poll (SETUP_MISSES_MAX).
        library.server.routes["GET /admin/machine"] = (502, refusal("engine_error"))

        library.controller.on_library({})

        assert _pushed(library.evals)["page"] == "running"

        library.server.routes["GET /admin/machine"] = (200, samples.MACHINE)
        library.controller.on_library({})

        assert _pushed(library.evals)["page"] == "running"

    def test_a_server_that_cannot_be_read_says_why(self, library):
        library.server.routes["GET /admin/models"] = (401, refusal("unauthorized"))

        library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "probe_failed"
        assert payload["reason"] == "The server did not accept this key."

    def test_an_omnia_infer_older_than_0_8_is_said(self, library):
        library.server.routes = {"GET /health": (200, {"ok": True})}

        library.controller.on_library({})

        assert _pushed(library.evals)["reason"] == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer."
        )

    def test_every_call_runs_off_the_collection_thread(self, library):
        library.controller.on_library({})
        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["gpu"]})

        assert library.runs == [False, False]


class TestActions:
    def test_prepare_installs_the_runtime_for_the_modes_then_reads_again(self, library):
        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["gpu", "cpu"]})

        assert library.server.sent("POST", "/admin/models/qwen3-1.7b/prepare") == [
            {"modes": ["gpu", "cpu"]}
        ]
        # Its runtime only: a model's weights are its endpoint card's, in 🔑 Keys.
        assert not [c for c in library.server.calls if c[1].endswith("/fetch")]
        assert _pushed(library.evals)["page"] == "running"

    @pytest.mark.parametrize(
        "data",
        [{"model": "qwen3-1.7b", "modes": ["tpu"]}, {"model": "", "modes": ["cpu"]}],
    )
    def test_a_prepare_the_page_should_never_send_is_refused_unsent(
        self, library, data
    ):
        library.controller.on_prepare(data)

        assert _pushed(library.evals)["refresh"] is True
        assert library.server.calls == []

    @pytest.mark.parametrize("modes", [5, "gpu", None])
    def test_modes_that_are_not_a_list_are_refused_unsent(self, library, modes):
        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": modes})

        assert _pushed(library.evals)["refresh"] is True
        assert library.server.calls == []

    def test_a_poll_while_a_prepare_is_on_its_way_offers_no_second_click(
        self, library, monkeypatch
    ):
        # The poll reads jobs that predate the prepare's job: without the pending mark it
        # would draw an enabled Prepare, and a second click would send a duplicate.
        plain = library.server.request
        during: list[dict] = []

        def prepare_then_poll(method, url, **kwargs):
            if method == "POST" and url.endswith("/prepare"):
                library.controller.on_library({})
                during.append(_pushed(library.evals))
            return plain(method, url, **kwargs)

        monkeypatch.setattr(library.server, "request", prepare_then_poll)

        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["cpu"]})

        def row(payload):
            return next(r for r in _rows(payload) if r["id"] == "qwen3-1.7b")

        assert row(during[0])["prepare"] == [] and row(during[0])["remove"] == []
        assert row(_pushed(library.evals))["prepare"]  # the mark ends with the action

    def test_a_click_never_waits_for_a_poll_holding_the_page_lock(
        self, library, monkeypatch
    ):
        # A poll holds `_lock` across its HTTP reads; a click on the Qt thread must not
        # queue behind it (a stuck server would freeze Anki).
        import threading
        import time

        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "run_in_background", lambda *a, **k: None)
        held, release = threading.Event(), threading.Event()

        def hold() -> None:
            with library.controller._lock:
                held.set()
                release.wait(5)

        holder = threading.Thread(target=hold)
        holder.start()
        held.wait(5)
        try:
            started = time.monotonic()
            library.controller.on_remove({"model": "qwen3-4b", "part": "env"})
            elapsed = time.monotonic() - started
        finally:
            release.set()
            holder.join(5)

        assert elapsed < 1.0
        assert library.controller._pending_now() == {"qwen3-4b"}

    def test_a_page_read_before_one_already_drawn_is_dropped(self, library):
        older = library.controller._read({})
        newer = library.controller._read({})

        library.controller._draw(newer)
        library.controller._draw(older)

        assert len(library.evals) == 1

    def test_an_older_page_with_a_notice_is_still_drawn(self, library):
        older = library.controller._read({}, Text("refused", "bị từ chối"))
        newer = library.controller._read({})

        library.controller._draw(newer)
        library.controller._draw(older)

        assert _pushed(library.evals)["notice"] == "refused"

    def test_a_stopped_runtime_prepares_nothing_and_says_start_it(self, library):
        library.runtime.state = SetupState.STOPPED

        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["cpu"]})

        payload = _pushed(library.evals)
        assert payload["notice"] == "Start omnia-infer to prepare or remove models."
        assert library.server.calls == []

    def test_a_refused_prepare_is_said_above_the_list(self, library):
        library.server.routes["POST /admin/models/qwen3-1.7b/prepare"] = (
            507,
            refusal("disk_full", "needs 870 MB, 100 MB free"),
        )

        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["gpu"]})

        payload = _pushed(library.evals)
        assert payload["notice"].startswith("Not enough free disk space")
        assert "870 MB, 100 MB" not in payload["notice"]  # never the server's sentence
        assert payload["groups"]

    def test_a_failed_prepare_is_retried_with_the_mode_the_learner_chose(self, library):
        # qwen3-1.7b: neither mode prepared, neither recommended, so the old main-mode
        # guess defaults to GPU. The learner explicitly asked for CPU; the controller must
        # remember that so Retry retries CPU, not a multi-gigabyte GPU download nobody
        # asked for (§3 of the review).
        library.controller.on_prepare({"model": "qwen3-1.7b", "modes": ["cpu"]})
        library.server.routes["GET /admin/jobs"] = (
            200,
            [
                job(
                    "p1",
                    "prepare",
                    "failed",
                    target="qwen3-1.7b",
                    error_code="disk_full",
                )
            ],
        )

        library.controller.on_library({})

        (row,) = [r for r in _rows(_pushed(library.evals)) if r["id"] == "qwen3-1.7b"]
        assert row["retry"]["modes"] == ["cpu"]
        assert row["prepare"] == []

    def test_remove_sends_the_runtime_and_the_mode(self, library):
        library.controller.on_remove(
            {"model": "qwen3-4b", "mode": "gpu", "part": "env"}
        )

        _m, path, _b = next(c for c in library.server.calls if c[0] == "DELETE")
        assert "part=env" in path and "mode=gpu" in path

    @pytest.mark.parametrize(
        "data",
        [
            {"model": "qwen3-4b", "part": "engine"},
            # A model's weights are removed on its endpoint card (🔑 Keys), never here.
            {"model": "qwen3-4b", "part": "weights"},
            {"model": "qwen3-4b", "part": "all"},
            {"model": "qwen3-4b", "mode": "tpu"},
            {"part": "env"},
        ],
    )
    def test_a_remove_the_page_should_never_send_is_refused_unsent(self, library, data):
        library.controller.on_remove(data)

        assert library.server.calls == []

    def test_cancel_deletes_the_job(self, library):
        library.controller.on_cancel(_EMBEDDINGS)

        assert library.server.asked("DELETE", "/admin/jobs/j-mini") == 1

    def test_a_cancel_in_flight_says_cancelling_until_the_job_ends(self, library):
        library.controller.on_cancel(_EMBEDDINGS)

        rows = _rows(_pushed(library.evals))
        (row,) = [r for r in rows if r["job"] and r["job"]["job_id"] == "j-mini"]
        assert row["state"] == "cancelling" and row["job"]["cancellable"] is False

        library.server.routes["GET /admin/jobs"] = (200, [])
        library.controller.on_library({"poll": True, "kind": "embeddings"})

        assert not any(
            r["state"] == "cancelling" for r in _rows(_pushed(library.evals))
        )

    def test_a_refused_cancel_restores_the_cancel_button(self, library):
        library.server.routes["DELETE /admin/jobs/j-mini"] = (
            409,
            refusal("engine_busy"),
        )

        library.controller.on_cancel(_EMBEDDINGS)

        rows = _rows(_pushed(library.evals))
        (row,) = [r for r in rows if r["job"] and r["job"]["job_id"] == "j-mini"]
        assert row["state"] != "cancelling"
        assert row["job"]["cancellable"] is True


# --- the page ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def script() -> str:
    page = build_ai_settings_html(dark=False, catalog={}, tab="runtimes", account={})
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


_HELPERS = """
const _plainCreate = document.createElement;
document.createElement = function (tag) {
  const node = _plainCreate(tag);
  node.dataset = {};
  return node;
};
const timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
clearTimeout = function () {};
let confirmed = [];
window.confirm = function (q) { confirmed.push(q); return true; };
const lib = () => document.getElementById("sn-model-library");
function draw(payload) { window.__snModelLibrary(payload); }
function rowEl(id) {
  return lib().querySelectorAll(".sn-mlib-row").filter(function (r) {
    return r.dataset.model === id; })[0];
}
function rowIds() {
  return lib().querySelectorAll(".sn-mlib-row").map(function (r) { return r.dataset.model; });
}
function cardEl(key) {
  return lib().querySelectorAll(".sn-mlib-row").filter(function (r) {
    return r.dataset.family === key; })[0];
}
function sizeBtn(id) {
  return lib().querySelectorAll(".sn-mlib-size-btn").filter(function (b) {
    return b.dataset.model === id; })[0];
}
// Show a size on its family's card (the card opens on its prepared size).
function pickSize(id) { fire(sizeBtn(id), "click"); }
function asked(op) { return sent(op).map(function (e) { return e.data; }); }
"""


def _page_payload(page: str = "running", **kwargs) -> dict:
    defaults = {
        "machine": samples.machine(),
        "listing": samples.listing(),
        "jobs": samples.jobs(),
    }
    if page not in ("running", "probe_failed"):
        defaults = {}
    return ModelLibraryView(page, **{**defaults, **kwargs}).payload()


def _run(run_in_page, script, payload: dict, *steps: str) -> list:
    return run_in_page(
        _PAGE,
        script,
        _HELPERS,
        f"draw({json.dumps(payload)});",
        *steps,
    )


def _whisper(size: str, mib: int, weights: str = "absent") -> dict:
    """A Whisper size on one engine: its CPU runtime prepared, its GPU one not, the same for
    every size (a runtime is the engine's)."""
    return samples.model(
        f"whisper-{size}",
        "stt",
        f"Whisper {size}",
        mib,
        {
            "cpu": samples.mode(
                env="prepared", env_mib=150, weights=weights, weights_mib=mib
            ),
            "gpu": samples.mode(env_mib=900, weights=weights, weights_mib=mib),
        },
        family="Whisper",
        size_label=size,
    )


def _whisper_page() -> dict:
    listing = samples.listing(
        [_whisper("base", 145, weights="present"), _whisper("small", 480)]
    )
    return _page_payload(listing=listing, jobs=(), filter=LibraryFilter("stt"))


class TestThePage:
    def test_not_installed_is_an_install_card_whose_button_installs(
        self, run_in_page, script
    ):
        payload = _page_payload("not_installed", platform="macOS arm64")

        text, actions = _run(
            run_in_page,
            script,
            payload,
            "out.push(lib().textContent);"
            "fire(lib().querySelector('.sn-mlib-install-btn'), 'click');"
            "out.push(asked('omnia_infer_action'));",
        )

        assert "Run AI models on this computer" in text
        assert "Offline" in text and "~200 MB" in text and "macOS arm64" in text
        assert actions == [{"action": "install"}]

    def test_probing_shows_skeleton_rows_and_asks_again(self, run_in_page, script):
        skeleton, polls = _run(
            run_in_page,
            script,
            _page_payload("probing"),
            "out.push(lib().querySelectorAll('.sn-mlib-skel').length);"
            "out.push(timers.length);",
        )

        assert skeleton == 3 and polls == 1

    def test_running_draws_each_group_and_row_with_its_chips(self, run_in_page, script):
        ids, chips, blocked = _run(
            run_in_page,
            script,
            _page_payload(),
            "out.push(rowIds());"
            "out.push(rowEl('gemma-4-26b').querySelectorAll('.sn-mlib-chip')"
            ".map(function (c) { return [c.dataset.mode,"
            " c.className.indexOf('sn-mlib-chip-off') >= 0]; }));"
            "out.push(rowEl('gemma-4-26b').className.indexOf('sn-mlib-blocked') >= 0);",
        )

        assert "vision-only-cuda" not in ids and ids[0] == "qwen3-4b"
        assert chips == [["cpu", True], ["gpu", True]]
        assert blocked is True

    def test_a_running_job_asks_again_in_a_second(self, run_in_page, script):
        (polls,) = _run(
            run_in_page, script, _page_payload(), "out.push(timers.length);"
        )

        assert polls == 1

    def test_the_poll_asks_for_the_jobs_and_arms_again_on_the_next_page(
        self, run_in_page, script
    ):
        payload = json.dumps(_page_payload())
        armed_before, asks, armed_after = _run(
            run_in_page,
            script,
            _page_payload(),
            # One read pending at a time: a page drawn before the timer fired arms none.
            f"draw({payload}); out.push(timers.length);"
            "const before = asked('model_library').length;"
            "timers[0]();"
            "out.push(asked('model_library').slice(before));"
            # Fired, it arms again on the next page that is still busy.
            f"draw({payload}); out.push(timers.length);",
        )

        assert asks == [{"kind": "", "poll": True}]
        assert armed_before == 1 and armed_after == 2

    def test_the_poll_asks_nothing_while_the_runtimes_tab_is_hidden(
        self, run_in_page, script
    ):
        (asks,) = _run(
            run_in_page,
            script,
            _page_payload(),
            "document.getElementById('sn-runtimes').hidden = true;"
            "const before = asked('model_library').length;"
            "timers[0]();"
            "out.push(asked('model_library').length - before);",
        )

        assert asks == 0

    def test_a_new_runtime_state_reads_the_list_again_the_same_one_does_not(
        self, run_in_page, script
    ):
        row = {
            "allowed": [],
            "desired": "running",
            "port": 8771,
            "address": "",
            "key": "",
            "platform": "",
            "progress": None,
            "failure": None,
            "notice": "",
            "update": "",
        }
        stopped = json.dumps({**row, "state": "stopped"})
        running = json.dumps({**row, "state": "running"})
        same, changed = _run(
            run_in_page,
            script,
            _page_payload("stopped"),
            f"reply = {stopped};"
            "fire(lib().querySelector('.sn-mlib-start-btn'), 'click');"
            "let before = asked('model_library').length;"
            # The row's own poll reads it again, unchanged: the list is not re-read.
            "timers[timers.length - 1]();"
            "out.push(asked('model_library').length - before);"
            f"reply = {running};"
            "before = asked('model_library').length;"
            "timers[timers.length - 1]();"
            "out.push(asked('model_library').length - before);",
        )

        assert same == 0 and changed == 1

    def test_prepare_sends_the_recommended_mode_with_its_size(
        self, run_in_page, script
    ):
        label, sent = _run(
            run_in_page,
            script,
            _page_payload(),
            "pickSize('qwen3-1.7b');"
            "const btn = rowEl('qwen3-1.7b').querySelector('.sn-mlib-prepare');"
            "out.push(btn.textContent); fire(btn, 'click');"
            "out.push(asked('prepare_model'));",
        )

        assert label == "Prepare for GPU · 870 MB"
        assert sent == [
            {
                "model": "qwen3-1.7b",
                "modes": ["gpu"],
                "kind": "",
            }
        ]

    def test_the_menu_offers_every_other_mode(self, run_in_page, script):
        labels, sent = _run(
            run_in_page,
            script,
            _page_payload(),
            "pickSize('qwen3-1.7b');"
            "const menu = rowEl('qwen3-1.7b').querySelector('.sn-mlib-menu-prepare');"
            "fire(menu.querySelector('.sn-mlib-menu-btn'), 'click');"
            "const items = menu.querySelectorAll('.sn-mlib-menu-item');"
            "out.push(items.map(function (i) { return i.textContent; }));"
            "fire(items[1], 'click');"
            "out.push(asked('prepare_model').map(function (d) { return d.modes; }));",
        )

        assert labels == [
            "Prepare for CPU · 150 MB",
            "Prepare for CPU and GPU · 1.0 GB",
        ]
        assert sent == [["cpu", "gpu"]]

    def test_remove_asks_first_and_sends_the_part(self, run_in_page, script):
        labels, sent, questions = _run(
            run_in_page,
            script,
            _page_payload(),
            "const menu = rowEl('qwen3-4b').querySelector('.sn-mlib-menu-remove');"
            "fire(menu.querySelector('.sn-mlib-menu-btn'), 'click');"
            "const items = menu.querySelectorAll('.sn-mlib-menu-item');"
            "out.push(items.map(function (i) { return i.textContent; }));"
            "fire(items[0], 'click');"
            "out.push(asked('remove_model')); out.push(confirmed);",
        )

        # Its runtime only: the model's weights are its endpoint card's, in 🔑 Keys.
        assert labels == ["Remove the GPU runtime"]
        assert [(d["model"], d["mode"], d["part"]) for d in sent] == [
            ("qwen3-4b", "gpu", "env"),
        ]
        # A runtime is shared: the question says so. Loaded now: it says what stops.
        assert "Every model that uses this runtime" in questions[0]
        assert "omnia-infer runs it now" in questions[0]

    @pytest.mark.parametrize(
        ("lang", "words"), [("en", "Remove runtime"), ("vi", "Gỡ runtime")]
    )
    def test_remove_is_a_button_that_says_so(self, run_in_page, script, lang, words):
        """Words, not a bare ⋯: what the button does shows before it is opened."""
        (seen,) = run_in_page(
            _PAGE,
            script,
            _HELPERS,
            f"window.__OMNIA_LANG = {json.dumps(lang)};",
            f"draw({json.dumps(_page_payload())});",
            "const btn = rowEl('qwen3-4b').querySelector('.sn-mlib-menu-remove')"
            "  .querySelector('.sn-mlib-menu-btn');"
            "out.push([btn.textContent, btn.title, btn.getAttribute('aria-label')]);",
        )

        assert seen == [words, words, words]

    def test_a_preparing_row_has_its_bar_and_cancel(self, run_in_page, script):
        width, sent = _run(
            run_in_page,
            script,
            _page_payload(filter=LibraryFilter("embeddings")),
            "const row = rowEl('all-minilm-l6-v2');"
            "out.push(row.querySelector('.sn-oinf-bar-fill').style.width);"
            "fire(row.querySelector('.sn-mlib-cancel'), 'click');"
            "out.push(asked('cancel_model_job'));",
        )

        assert width == "42%"
        assert sent[0]["job_id"] == "j-mini"

    def test_a_failed_prepare_offers_retry_and_show_log(self, run_in_page, script):
        (buttons,) = _run(
            run_in_page,
            script,
            _page_payload(filter=LibraryFilter("tts")),
            "out.push(rowEl('piper-vi').querySelectorAll('button')"
            ".map(function (b) { return b.textContent; }));",
        )

        assert buttons[:2] == ["Retry", "Show log"]

    def test_a_kind_filter_reads_the_list_again_with_it(self, run_in_page, script):
        (sent,) = _run(
            run_in_page,
            script,
            _page_payload(),
            "fire(lib().querySelectorAll('.sn-mlib-kind')"
            ".filter(function (b) { return b.dataset.kind === 'stt'; })[0], 'click');"
            "out.push(asked('model_library'));",
        )

        assert sent[-1] == {"kind": "stt"}

    def test_the_kind_tabs_have_no_all_and_mark_the_kind_shown(
        self, run_in_page, script
    ):
        labels, role, selected, focusable = _run(
            run_in_page,
            script,
            _page_payload(),
            "const tabs = lib().querySelectorAll('.sn-mlib-kind');"
            "out.push(tabs.map(function (b) { return b.textContent; }));"
            "out.push(lib().querySelector('.sn-mlib-kinds').getAttribute('role'));"
            "out.push(tabs.map(function (b) { return b.getAttribute('aria-selected'); }));"
            "out.push(tabs.map(function (b) { return b.tabIndex; }));",
        )

        assert labels == [
            "Text",
            "Image",
            "Speech",
            "Voices",
            "Sentence embedding",
        ]
        assert role == "tablist"
        assert selected == ["true", "false", "false", "false", "false"]
        assert focusable == [0, -1, -1, -1, -1]

    def test_arrow_keys_move_along_the_tabs_without_reading_the_list(
        self, run_in_page, script
    ):
        focusable, asks = _run(
            run_in_page,
            script,
            _page_payload(),
            "const before = asked('model_library').length;"
            "fire(lib().querySelectorAll('.sn-mlib-kind')[0], 'keydown', {key: 'End'});"
            "out.push(lib().querySelectorAll('.sn-mlib-kind')"
            ".map(function (b) { return b.tabIndex; }));"
            "out.push(asked('model_library').length - before);",
        )

        assert focusable == [-1, -1, -1, -1, 0] and asks == 0

    def test_a_family_is_one_card_opened_on_its_prepared_size_with_no_size_marked(
        self, run_in_page, script
    ):
        title, sizes, checked, dots, shown = _run(
            run_in_page,
            script,
            _page_payload(),
            "const card = cardEl('family:Qwen3 Instruct');"
            "out.push(card.querySelector('.sn-mlib-name').textContent);"
            "const btns = card.querySelectorAll('.sn-mlib-size-btn');"
            "out.push(btns.map(function (b) { return b.textContent; }));"
            "out.push(btns.map(function (b) { return b.getAttribute('aria-checked'); }));"
            "out.push(btns.map(function (b) {"
            " return b.querySelectorAll('.sn-mlib-size-dot').length; }));"
            "out.push(card.dataset.model);",
        )

        assert title == "Qwen3 Instruct"
        assert sizes == ["1.7B", "4B"]
        assert checked == ["false", "true"]
        assert dots == [0, 0]  # a runtime is the family's: no size is marked prepared
        assert shown == "qwen3-4b"

    def test_a_single_model_card_has_no_size_control(self, run_in_page, script):
        (controls,) = _run(
            run_in_page,
            script,
            _page_payload(),
            "out.push(rowEl('gemma-4-26b').querySelectorAll('.sn-mlib-sizes').length);",
        )

        assert controls == 0

    def test_switching_the_size_swaps_the_details_and_the_actions(
        self, run_in_page, script
    ):
        before, after, sizes, sent = _run(
            run_in_page,
            script,
            _page_payload(),
            "function details() {"
            " const card = cardEl('family:Qwen3 Instruct');"
            " return [card.dataset.model, card.querySelector('.sn-mlib-size').textContent,"
            "  card.querySelector('.sn-mlib-prepare').textContent,"
            "  card.querySelectorAll('.sn-mlib-menu-remove').length];"
            "}"
            "out.push(details());"
            "pickSize('qwen3-1.7b');"
            "out.push(details());"
            "out.push(lib().querySelectorAll('.sn-mlib-row').length);"
            "fire(cardEl('family:Qwen3 Instruct').querySelector('.sn-mlib-prepare'),"
            " 'click');"
            "out.push(asked('prepare_model').map(function (d) { return d.model; }));",
        )

        # 4B is prepared for the GPU: the CPU is left to prepare, and it has a Remove.
        assert before == ["qwen3-4b", "2.5 GB", "Prepare for CPU · 30 MB", 1]
        # 1.7B is not prepared: its own Prepare, nothing to remove.
        assert after == ["qwen3-1.7b", "1.1 GB", "Prepare for GPU · 870 MB", 0]
        assert sizes == 2  # the card was swapped in place, not added
        assert sent == ["qwen3-1.7b"]

    def test_a_shared_runtime_has_one_prepare_for_the_family_whatever_size_is_shown(
        self, run_in_page, script
    ):
        before, after, sent = _run(
            run_in_page,
            script,
            _whisper_page(),
            "function view() {"
            " const card = cardEl('family:Whisper');"
            " return [card.querySelectorAll('.sn-mlib-status')"
            "  .map(function (l) { return l.textContent; }),"
            "  card.querySelectorAll('.sn-mlib-prepare')"
            "  .map(function (b) { return b.textContent; }),"
            "  card.querySelectorAll('.sn-mlib-weights').length];"
            "}"
            "out.push(view());"
            "pickSize('whisper-small');"
            "out.push(view());"
            "fire(cardEl('family:Whisper').querySelector('.sn-mlib-prepare'), 'click');"
            "out.push(asked('prepare_model'));",
        )

        runtime = ["Ready · CPU (runtime 150 MB)"]
        # No weights line: a model's weights are its endpoint card's, in 🔑 Keys.
        assert before == [runtime, ["Prepare for GPU · 900 MB"], 0]
        # Another size: the same runtime and Prepare.
        assert after == [runtime, ["Prepare for GPU · 900 MB"], 0]
        assert sent == [{"model": "whisper-base", "modes": ["gpu"], "kind": ""}]

    def test_a_shared_runtime_is_removed_per_mode_whatever_size_is_shown(
        self, run_in_page, script
    ):
        base, small = _run(
            run_in_page,
            script,
            _whisper_page(),
            "function items() {"
            " const menu = cardEl('family:Whisper').querySelector('.sn-mlib-menu-remove');"
            " return menu.querySelectorAll('.sn-mlib-menu-item')"
            "  .map(function (i) { return i.textContent; });"
            "}"
            "out.push(items()); pickSize('whisper-small'); out.push(items());",
        )

        assert base == ["Remove the CPU runtime"]
        assert small == ["Remove the CPU runtime"]

    def test_arrow_keys_pick_the_next_size(self, run_in_page, script):
        shown, checked = _run(
            run_in_page,
            script,
            _page_payload(),
            "fire(sizeBtn('qwen3-4b'), 'keydown', {key: 'ArrowLeft'});"
            "out.push(cardEl('family:Qwen3 Instruct').dataset.model);"
            "out.push(sizeBtn('qwen3-1.7b').getAttribute('aria-checked'));",
        )

        assert shown == "qwen3-1.7b" and checked == "true"

    def test_a_picked_size_survives_the_next_poll(self, run_in_page, script):
        payload = json.dumps(_page_payload())
        (shown,) = _run(
            run_in_page,
            script,
            _page_payload(),
            "pickSize('qwen3-1.7b');"
            f"draw({payload});"
            "out.push(cardEl('family:Qwen3 Instruct').dataset.model);",
        )

        assert shown == "qwen3-1.7b"

    def test_there_is_no_prepared_only_checkbox(self, run_in_page, script):
        (boxes,) = _run(
            run_in_page,
            script,
            _page_payload(),
            "out.push(lib().querySelectorAll('input').length);",
        )

        assert boxes == 0

    def test_stopped_greys_the_last_list_and_offers_start(self, run_in_page, script):
        frozen, buttons, start = _run(
            run_in_page,
            script,
            _page_payload(),
            f"draw({json.dumps(_page_payload('stopped'))});"
            "out.push(lib().querySelectorAll('.sn-mlib-frozen').length);"
            "out.push(lib().querySelectorAll('.sn-mlib-prepare').length);"
            "fire(lib().querySelector('.sn-mlib-start-btn'), 'click');"
            "out.push(asked('omnia_infer_action'));",
        )

        assert frozen == 1 and buttons == 0
        assert start == [{"action": "restart"}]

    def test_probe_failed_says_why_with_retry_and_show_log(self, run_in_page, script):
        payload = _page_payload(
            "probe_failed", reason=Text("GPU probe crashed", "x")  # i18n: keep
        )

        text, before, after = _run(
            run_in_page,
            script,
            payload,
            "out.push(lib().textContent);"
            "out.push(asked('model_library').length);"
            "fire(lib().querySelector('.sn-mlib-retry'), 'click');"
            "out.push(asked('model_library').length);",
        )

        assert "GPU probe crashed" in text and "The GPU could not be read." in text
        assert after == before + 1

    def test_a_refusal_without_a_page_is_said_and_the_list_read_again(
        self, run_in_page, script
    ):
        before, text, after = _run(
            run_in_page,
            script,
            _page_payload(),
            "out.push(asked('model_library').length);"
            "draw({notice: 'That is not possible right now', refresh: true});"
            "out.push(lib().querySelector('.sn-mlib-notice').textContent);"
            "out.push(asked('model_library').length);",
        )

        assert text == "That is not possible right now" and after == before + 1

    def test_the_vietnamese_page_draws_its_own_words(self, run_in_page, script):
        from omnia.core.language.i18n import set_language

        set_language("vi")
        payload = _page_payload()

        (text,) = _run(run_in_page, script, payload, "out.push(lib().textContent);")

        assert "Văn bản" in text and "Nhúng câu (sentence embedding)" in text
        assert "Qwen3 Instruct" in text and "Sẵn sàng · GPU" in text


def test_a_provider_error_reads_as_its_own_words():
    from omnia.gui.intelligence.settings.controllers.model_library import (
        ModelLibraryController,
    )

    pair = ModelLibraryController._pair(ProviderError("refused"))

    assert (str(pair), pair.vi) == ("refused", "refused")

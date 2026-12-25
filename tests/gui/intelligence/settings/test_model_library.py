"""Local models → Models (§5.5), a read-only catalog: the controller over a fake omnia-infer
0.8 behind the client's ``Transport``, and the page the shipped script draws from its payload
(nothing on it acts: models are downloaded and removed in 🔑 Keys)."""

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
    from omnia.core.components.config.storage import ConfigLoader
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
        assert library.runtime.wakes == 0

    def test_a_failed_runtime_says_its_own_reason(self, library):
        from omnia.core.system.native_runtimes.omnia_infer import Failure

        library.runtime.state = SetupState.FAILED
        library.runtime.failure = Failure("start", "starting", Text("port in use", "x"))

        library.controller.on_library({})

        assert _pushed(library.evals)["reason"] == "port in use"

    def test_a_transient_listing_miss_keeps_the_last_list(self, library):
        # The server hiccups on /admin/models once: the page keeps showing the last list,
        # not flipping to probe_failed on the very first miss.
        library.controller.on_library({})
        library.server.routes["GET /admin/models"] = (502, refusal("engine_error"))

        library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "running" and payload["groups"]

    def test_a_listing_miss_budget_exceeded_gives_up(self, library):
        library.controller.on_library({})
        library.server.routes["GET /admin/models"] = (502, refusal("engine_error"))

        for _ in range(5):  # _MISS_BUDGET: the fifth consecutive miss gives up
            library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "probe_failed"

    def test_not_installed_carries_the_install_card(self, library):
        library.runtime.state = SetupState.NOT_INSTALLED

        library.controller.on_library({})

        install = _pushed(library.evals)["install"]
        assert install["platform"] == "macOS arm64" and len(install["bullets"]) == 3

    def test_running_reads_the_server_with_the_key_saved_at_install(self, library):
        library.controller.on_library({})

        payload = _pushed(library.evals)
        assert payload["page"] == "running" and "busy" not in payload
        assert [g["kind"] for g in payload["groups"]] == ["text"]
        assert [k["id"] for k in payload["filters"]["kinds"]] == [
            "text",
            "image",
            "stt",
            "tts",
            "embeddings",
            "ocr",
            "vad",
        ]
        assert set(library.keys) == {f"Bearer {_KEY}"}
        assert {c[1].split("?")[0] for c in library.server.calls} == {
            "/health",
            "/admin/machine",
            "/admin/models",
        }

    def test_the_catalog_offers_no_action(self, library):
        assert set(library.controller.ops()) == {"model_library"}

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
        library.controller.on_library({"kind": "stt"})

        assert library.runs == [False, False]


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
    return _page_payload(listing=listing, filter=LibraryFilter("stt"))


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
            "Text in pictures",
            "Voice activity",
        ]
        assert role == "tablist"
        assert selected == ["true"] + ["false"] * 6
        assert focusable == [0] + [-1] * 6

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

        assert focusable == [-1] * 6 + [0] and asks == 0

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

    def test_a_card_has_no_button_and_says_where_it_is_installed(
        self, run_in_page, script
    ):
        buttons, status, chips = _run(
            run_in_page,
            script,
            _page_payload(),
            "out.push(lib().querySelectorAll('.sn-mlib-row .sn-btn').length);"
            "const card = cardEl('family:Qwen3 Instruct');"
            "out.push(card.querySelector('.sn-mlib-status').textContent);"
            "out.push(card.querySelectorAll('.sn-mlib-chip').map(function (c) {"
            " return [c.dataset.mode, c.className.indexOf('sn-mlib-chip-ready') >= 0]; }));",
        )

        assert buttons == 0
        assert status == "Installed (GPU) · Loaded now"
        assert chips == [["cpu", False], ["gpu", True]]

    def test_switching_the_size_swaps_the_details(self, run_in_page, script):
        before, after, rows = _run(
            run_in_page,
            script,
            _page_payload(),
            "function details() {"
            " const card = cardEl('family:Qwen3 Instruct');"
            " return [card.dataset.model, card.querySelector('.sn-mlib-size').textContent,"
            "  card.querySelector('.sn-mlib-status').textContent];"
            "}"
            "out.push(details());"
            "pickSize('qwen3-1.7b');"
            "out.push(details());"
            "out.push(lib().querySelectorAll('.sn-mlib-row').length);",
        )

        assert before == ["qwen3-4b", "2.5 GB", "Installed (GPU) · Loaded now"]
        assert after[:2] == ["qwen3-1.7b", "1.1 GB"]
        assert after[2].startswith("Not installed")
        assert rows == 2  # the card was swapped in place, not added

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
            "out.push(lib().querySelectorAll('.sn-mlib-row .sn-btn').length);"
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

    def test_the_vietnamese_page_draws_its_own_words(self, run_in_page, script):
        from omnia.core.language.i18n import set_language

        set_language("vi")
        payload = _page_payload()

        (text,) = _run(run_in_page, script, payload, "out.push(lib().textContent);")

        assert "Văn bản" in text and "Nhúng câu (sentence embedding)" in text
        assert "Qwen3 Instruct" in text and "Đã cài (GPU)" in text


def test_a_provider_error_reads_as_its_own_words():
    from omnia.gui.intelligence.settings.controllers.model_library import (
        ModelLibraryController,
    )

    pair = ModelLibraryController._pair(ProviderError("refused"))

    assert (str(pair), pair.vi) == ("refused", "refused")

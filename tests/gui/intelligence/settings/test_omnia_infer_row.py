"""The omnia-infer row on Local models: the controller's ops, and the row the page draws.

The controller half runs over a fake runtime (the real one is tested in
``tests/core/system/native_runtimes/omnia_infer``); the page half runs the assembled page script in node over the
fake DOM, answering ``omnia_infer_status`` with a scripted payload.
"""

from __future__ import annotations

import json
import sys
import types

import pytest

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.omnia_infer import (
    OmniaInferRuntime,
    RuntimeStatus,
    SetupState,
)
from omnia.core.system.native_runtimes.omnia_infer.setup_state import Failure
from omnia.gui.intelligence.settings.document import (
    build_ai_settings_html,
    native_runtimes_payload,
    set_native_runtime,
)
from tests.gui.aqt_stubs import install_gui_stubs
from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

install_gui_stubs()


def _status(state: SetupState, allowed: set[str], **extra) -> RuntimeStatus:
    return RuntimeStatus(
        state=state,
        allowed=frozenset(allowed),
        desired=extra.pop("desired", "running"),
        port=8771,
        **extra,
    )


_RUNNING = _status(
    SetupState.RUNNING,
    {"restart", "stop", "new_key", "show_log", "uninstall"},
    address="http://127.0.0.1:8771/v1",
    key="k" * 43,
)
_STOPPED = _status(
    SetupState.STOPPED,
    {"restart", "show_log", "uninstall"},
    desired="stopped",
    address="http://127.0.0.1:8771/v1",
    key="k" * 43,
)


class _Runtime:
    def __init__(self, status: RuntimeStatus = _RUNNING) -> None:
        self.current = status
        self.calls: list[tuple] = []

    def status(self) -> RuntimeStatus:
        return self.current

    def endpoint(self):
        if self.current.state is SetupState.RUNNING:
            return self.current.address, self.current.key
        return None

    def log_text(self) -> str:
        return "== gateway ==\nready"

    def cancel(self) -> None:
        self.calls.append(("cancel",))

    def __getattr__(self, name):
        if name in ("install", "update", "restart", "stop", "new_key", "uninstall"):
            return lambda: self.calls.append((name,))
        raise AttributeError(name)


@pytest.fixture
def controller(monkeypatch):
    from omnia.core.system.native_runtimes.omnia_infer.control import facade as service
    from omnia.gui.intelligence.settings.controllers.omnia_infer import (
        OmniaInferController,
    )

    ran: list[str] = []

    def run_now(action, name):
        ran.append(name)
        action()

    monkeypatch.setattr(service, "in_background", run_now)
    import omnia.core.system.native_runtimes.omnia_infer as package

    monkeypatch.setattr(package, "in_background", run_now)
    runtime = _Runtime()
    ctx = types.SimpleNamespace(repo=None, eval_js=lambda js: None)
    made = OmniaInferController(ctx, runtime=lambda: runtime)  # type: ignore[arg-type]
    made.runtime = runtime  # type: ignore[attr-defined]
    made.ran = ran  # type: ignore[attr-defined]
    return made


class TestTheOps:
    def test_status_only_reads(self, controller):
        payload = controller.on_status({})

        assert payload["state"] == "running"
        assert controller.runtime.calls == []

    @pytest.mark.parametrize("action", ["restart", "stop", "new_key", "uninstall"])
    def test_an_allowed_action_runs_off_the_qt_thread(self, controller, action):
        controller.on_action({"action": action})

        assert controller.runtime.calls == [(action,)]
        assert controller.ran == [f"omnia-infer {action}"]

    def test_update_runs_off_the_qt_thread_when_offered(self, controller):
        controller.runtime.current = _status(
            SetupState.RUNNING, {"update"}, update_needed=True
        )

        controller.on_action({"action": "update"})

        assert controller.runtime.calls == [("update",)]

    def test_an_action_the_row_does_not_offer_is_refused(self, controller):
        payload = controller.on_action({"action": "install"})

        assert payload["error"]
        assert controller.runtime.calls == []

    def test_an_unknown_action_is_refused(self, controller):
        assert controller.on_action({"action": "format_disk"})["error"]
        assert controller.runtime.calls == []

    def test_cancel_is_answered_at_once(self, controller):
        controller.runtime.current = _status(SetupState.INSTALLING, {"cancel"})

        controller.on_action({"action": "cancel"})

        assert controller.runtime.calls == [("cancel",)]
        assert controller.ran == []

    def test_the_row_offers_no_mode_switch_any_more(self, controller):
        assert "omnia_infer_switch" not in controller.ops()
        assert "endpoint_capabilities" not in controller.ops()

    def test_copy_puts_the_value_on_the_clipboard(self, controller, monkeypatch):
        copied: list[str] = []
        clipboard = types.SimpleNamespace(setText=copied.append)
        fake = types.SimpleNamespace(clipboard=lambda: clipboard)
        monkeypatch.setattr(sys.modules["aqt.qt"], "QApplication", fake, raising=False)

        controller.on_copy({"what": "key"})
        controller.on_copy({"what": "address"})

        assert copied == ["k" * 43, "http://127.0.0.1:8771/v1"]

    def test_copy_before_an_install_copies_nothing(self, controller):
        controller.runtime.current = _status(
            SetupState.NOT_INSTALLED, {"install"}, desired=""
        )

        assert controller.on_copy({"what": "key"})["error"]

    def test_copy_with_no_key_says_so(self, controller):
        controller.runtime.current = _status(
            SetupState.FAILED,
            {"install"},
            address="http://127.0.0.1:8771/v1",
        )

        assert controller.on_copy({"what": "key"})["ok"] is False

    def test_copy_works_while_stopped(self, controller, monkeypatch):
        # ADR-068: the learner copies them into Keys whether or not it runs now.
        copied: list[str] = []
        clipboard = types.SimpleNamespace(setText=copied.append)
        fake = types.SimpleNamespace(clipboard=lambda: clipboard)
        monkeypatch.setattr(sys.modules["aqt.qt"], "QApplication", fake, raising=False)
        controller.runtime.current = _STOPPED

        assert controller.on_copy({"what": "address"}) == {"ok": True}
        assert copied == ["http://127.0.0.1:8771/v1"]

    def test_the_log_is_returned(self, controller):
        assert "ready" in controller.on_log({})["text"]


class TestTheGenericListLeavesItOut:
    def test_the_omnia_infer_row_is_not_a_generic_switch(self):
        import omnia.core.system.native_runtimes.omnia_infer  # noqa: F401  (registers the runtime)

        class _NotInstalled:
            def is_installed(self):
                return False

        names = {
            row["name"]
            for section in native_runtimes_payload(lambda _n: _NotInstalled())[
                "sections"
            ]
            for row in section["runtimes"]
        }

        assert OmniaInferRuntime.own_row
        assert "omnia_infer" not in names

    def test_the_generic_switch_cannot_install_it(self):
        import omnia.core.system.native_runtimes.omnia_infer  # noqa: F401

        done: list[tuple] = []

        set_native_runtime(
            "omnia_infer",
            True,
            run_async=lambda *a: pytest.fail("nothing may run"),
            push_progress=lambda *a: None,
            push_done=lambda *a: done.append(a),
        )

        assert done and done[0][1] is False


# --- the page ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def script() -> str:
    page = build_ai_settings_html(dark=False, catalog={}, tab="runtimes", account={})
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


def _replies(status: dict) -> str:
    """Answers each op from a table, and keeps timers from running (the row polls)."""
    return f"""
// The fake DOM has no `dataset`: every element the page makes gets one.
const _plain = document.createElement;
document.createElement = function (tag) {{
  const node = _plain(tag);
  node.dataset = {{}};
  return node;
}};
const replies = {{omnia_infer_status: {json.dumps(status)}, native_runtimes: {{sections: []}},
  omnia_infer_log: {{text: "== gateway ==\\nready"}}, omnia_infer_action: {json.dumps(status)},
  omnia_infer_copy: {{ok: true}}}};
pycmd = function (msg, cb) {{
  calls.push(msg);
  const e = JSON.parse(msg.slice("omnia:".length));
  if (cb) {{ cb(replies[e.op] || null); }}
}};
const timers = [];
setTimeout = function (fn) {{ timers.push(fn); return timers.length; }};
clearTimeout = function () {{}};
window.confirm = function () {{ return true; }};
const row = () => document.getElementById("sn-omnia-infer");
const buttons = () => row().querySelectorAll("button")
  .filter(function (b) {{ return b.dataset && b.dataset.action; }})
  .map(function (b) {{ return b.dataset.action; }});
"""


def _run(run_in_page, script: str, status: RuntimeStatus | dict, *checks: str):
    payload = status.payload() if isinstance(status, RuntimeStatus) else status
    return run_in_page(_PAGE, _replies(payload), script, *checks)


class TestTheRow:
    @pytest.mark.parametrize(
        ("status", "expected"),
        [
            # Not installed: the model list's install card installs it, not the row.
            (_status(SetupState.NOT_INSTALLED, {"install"}, desired=""), []),
            (_status(SetupState.INSTALLING, {"cancel"}), ["cancel"]),
            (
                _RUNNING,
                ["restart", "stop", "new_key", "show_log", "uninstall"],
            ),
            (
                _status(SetupState.STOPPED, {"restart", "show_log", "uninstall"}),
                ["restart", "show_log", "uninstall"],
            ),
            (
                _status(
                    SetupState.FAILED,
                    {"install", "show_log", "uninstall"},
                    failure=Failure("install", "model", Text("disk full", "x")),
                ),
                ["install", "show_log", "uninstall"],
            ),
        ],
    )
    def test_the_buttons_are_the_states_allowed(
        self, run_in_page, script, status, expected
    ):
        (shown,) = _run(run_in_page, script, status, "out.push(buttons());")

        assert shown == expected

    def test_an_older_install_says_update_and_offers_it(self, run_in_page, script):
        status = _status(
            SetupState.RUNNING,
            {"restart", "stop", "show_log", "uninstall", "update"},
            update_needed=True,
        )

        shown, lines = _run(
            run_in_page,
            script,
            status,
            "out.push(buttons());"
            "out.push(row().querySelectorAll('.sn-oinf-line')"
            ".map(function (l) { return l.textContent; }));",
        )

        assert shown[0] == "update"
        assert any("press Update" in line for line in lines)

    def test_restart_and_stop_sit_side_by_side(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, _RUNNING, "out.push(buttons());")

        assert shown.index("stop") == shown.index("restart") + 1

    def test_the_key_is_masked_until_show(self, run_in_page, script):
        before, after = _run(
            run_in_page,
            script,
            _RUNNING,
            "const value = () => row().querySelectorAll('.sn-oinf-value')[1].textContent;"
            "out.push(value());"
            "fire(row().querySelector('.sn-oinf-show'), 'click');"
            "out.push(value());",
        )

        assert "k" not in before
        assert after == "k" * 43

    def test_the_address_is_shown_with_copy(self, run_in_page, script):
        address, sent = _run(
            run_in_page,
            script,
            _RUNNING,
            "out.push(row().querySelectorAll('.sn-oinf-value')[0].textContent);"
            "fire(row().querySelectorAll('.sn-oinf-copy-btn')[0], 'click');"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice(6)); })"
            ".filter(function (e) { return e.op === 'omnia_infer_copy'; })"
            ".map(function (e) { return e.data; }));",
        )

        assert address == "http://127.0.0.1:8771/v1"
        assert sent == [{"what": "address"}]

    def test_stopped_it_still_shows_its_address_and_key(self, run_in_page, script):
        (count,) = _run(
            run_in_page,
            script,
            _STOPPED,
            "out.push(row().querySelectorAll('.sn-oinf-value').length);",
        )

        assert count == 2

    def test_not_installed_it_shows_neither(self, run_in_page, script):
        status = _status(SetupState.NOT_INSTALLED, {"install"}, desired="")

        (count,) = _run(
            run_in_page,
            script,
            status,
            "out.push(row().querySelectorAll('.sn-oinf-value').length);",
        )

        assert count == 0

    def test_progress_shows_the_step_and_cancel(self, run_in_page, script):
        from omnia.core.system.native_runtimes.omnia_infer.install import (
            InstallProgress,
        )

        status = _status(
            SetupState.INSTALLING,
            {"cancel"},
            progress=InstallProgress("setup", 40, Text("installing omnia-infer")),
        )

        text, width, shown, polls = _run(
            run_in_page,
            script,
            status,
            "out.push(row().textContent);"
            "out.push(row().querySelector('.sn-oinf-bar-fill').style.width);"
            "out.push(buttons());"
            "out.push(timers.length);",
        )

        assert "Python and omnia-infer — 40%" in text and "installing" in text
        assert width == "40%"
        assert shown == ["cancel"]
        assert polls == 1  # it asks again while an operation runs

    def test_a_settled_state_does_not_poll(self, run_in_page, script):
        (polls,) = _run(run_in_page, script, _RUNNING, "out.push(timers.length);")

        assert polls == 0

    def test_a_click_sends_the_action(self, run_in_page, script):
        (sent,) = _run(
            run_in_page,
            script,
            _RUNNING,
            "fire(row().querySelector('.sn-oinf-stop'), 'click');"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice(6)); })"
            ".filter(function (e) { return e.op === 'omnia_infer_action'; })"
            ".map(function (e) { return e.data; }));",
        )

        assert sent == [{"action": "stop"}]

    def test_after_a_click_the_row_asks_again(self, run_in_page, script):
        # The reply may predate the action's first step: the row must not settle on it.
        (polls,) = _run(
            run_in_page,
            script,
            _RUNNING,
            "fire(row().querySelector('.sn-oinf-stop'), 'click');"
            "out.push(timers.length);",
        )

        assert polls == 1

    def test_show_log_opens_the_log(self, run_in_page, script):
        shown, text = _run(
            run_in_page,
            script,
            _RUNNING,
            "fire(row().querySelector('.sn-oinf-show-log'), 'click');"
            "out.push(document.getElementById('sn-oinf-log-modal').hidden);"
            "out.push(document.getElementById('sn-oinf-log-text').textContent);",
        )

        assert shown is False
        assert "ready" in text

    def test_a_failure_says_its_step_and_reason(self, run_in_page, script):
        status = _status(
            SetupState.FAILED,
            {"restart", "stop", "show_log", "uninstall"},
            failure=Failure("start", "starting", Text("port in use", "x")),
        )

        (text,) = _run(run_in_page, script, status, "out.push(row().textContent);")

        assert "Starting: port in use" in text


class TestWhatTheRowSays:
    def test_not_installed_the_row_gives_way_to_the_install_card(
        self, run_in_page, script
    ):
        status = _status(SetupState.NOT_INSTALLED, {"install"}, desired="")

        text, hidden = _run(
            run_in_page,
            script,
            status,
            "out.push(row().textContent); out.push(row().hidden);",
        )

        assert (text, hidden) == ("", True)

    def test_a_failed_install_keeps_the_row_with_its_reason(self, run_in_page, script):
        status = _status(
            SetupState.NOT_INSTALLED,
            {"install"},
            desired="",
            notice=Text("Could not install: disk full", "x"),
        )

        (hidden,) = _run(run_in_page, script, status, "out.push(row().hidden);")

        assert hidden is False

    def test_an_installed_row_says_to_add_it_in_keys(self, run_in_page, script):
        text, info, sent = _run(
            run_in_page,
            script,
            _RUNNING,
            "out.push(row().querySelectorAll('.sn-oinf-line')"
            ".map(function (l) { return l.textContent; })"
            ".filter(function (x) { return x.indexOf('Add it in') === 0; })[0]);"
            "fire(row().querySelector('.omnia-im'), 'mouseenter');"
            "out.push(row().querySelector('.omnia-im-pop').textContent);"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice(6)).op; }));",
        )

        assert text.startswith("Add it in 🔑 Keys as an endpoint to use it")
        assert "Base URL" in info and "API key" in info
        # Nothing is added for the learner: the row only reads (ADR-068).
        assert not {"add_endpoint", "set_secrets"} & set(sent)
        assert "Mode CPU" not in text

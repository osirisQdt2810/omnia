"""Tests for the Settings "Native runtimes" panel: payload + install/uninstall routing.

Fully offline — a ``_FakeManager`` scripts ``is_installed`` and records ``ensure_installed`` /
``uninstall`` calls, so no real venv, pip, subprocess, or network is touched. The dialog glue
(``dialog.py``) can't import headless (it pulls ``aqt.theme`` / a QDialog), so the pure builders
in ``gui/ai_settings/html.py`` (``native_runtimes_payload`` + ``set_native_runtime``) are tested directly with
the injected collaborators the dialog otherwise supplies. The controller is tested over a fake
``run_in_background``, and the row over the page script run in node on the fake DOM.
"""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from omnia.core.runtime.native_runtime import (
    NativeRuntimeSpec,
    native_runtimes_by_section,
)
from omnia.gui.ai_settings import html
from tests.gui.ai_settings.test_default_save_bar import _PAGE
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

# After the stubs: the controller imports Anki-facing helpers.
from omnia.gui.ai_settings.controllers.native_runtime import (  # noqa: E402
    NativeRuntimeController,
)


class _FakeManager:
    """Records install/uninstall calls and scripts ``is_installed`` per spec name."""

    def __init__(
        self, installed: set[str] | None = None, left: list[Path] | None = None
    ) -> None:
        self._installed = set(installed or ())
        self._left = list(left or ())
        self.installed_calls: list[str] = []
        self.uninstalled: list[str] = []
        self.progress_emitted: list[str] = []

    def is_installed(self, spec: NativeRuntimeSpec) -> bool:
        return spec.name in self._installed

    def ensure_installed(self, spec: NativeRuntimeSpec, on_progress=None) -> None:
        self.installed_calls.append(spec.name)
        if on_progress is not None:
            on_progress("installing…")
            self.progress_emitted.append(spec.name)
        self._installed.add(spec.name)

    def uninstall(self, spec: NativeRuntimeSpec) -> list[Path]:
        self.uninstalled.append(spec.name)
        self._installed.discard(spec.name)
        return self._left

    def venv_dir(self, spec: NativeRuntimeSpec) -> Path:
        return Path("/envs") / spec.name


def _spec(name: str, section: str) -> NativeRuntimeSpec:
    return NativeRuntimeSpec(
        name=name,
        section=section,
        label=f"{name} label",
        pip_packages=(name,),
        mode="cli",
        size_hint="~10 MB",
        cli_argv=("{bin}/" + name,),
    )


class TestNativeRuntimesPayload:
    def test_groups_by_section_with_installed_flags(self, monkeypatch):
        grouped = {
            "tts": [_spec("alpha", "tts"), _spec("beta", "tts")],
            "llm": [_spec("gamma", "llm")],
        }
        monkeypatch.setattr(
            html, "native_runtimes_by_section", lambda: grouped, raising=False
        )
        # native_runtimes_payload imports the symbol lazily from the source module, so patch
        # there too.
        monkeypatch.setattr(
            "omnia.core.runtime.native_runtime.native_runtimes_by_section",
            lambda: grouped,
        )
        manager = _FakeManager(installed={"beta"})
        payload = html.native_runtimes_payload(manager)

        sections = payload["sections"]
        assert [s["section"] for s in sections] == ["tts", "llm"]
        tts_rows = sections[0]["runtimes"]
        assert [r["name"] for r in tts_rows] == ["alpha", "beta"]
        assert tts_rows[0]["installed"] is False
        assert tts_rows[1]["installed"] is True
        assert tts_rows[0]["label"] == "alpha label"
        assert tts_rows[0]["size_hint"] == "~10 MB"
        assert tts_rows[0]["section"] == "tts"

    def test_real_registry_specs_round_trip(self):
        # viettts + piper register at import; with nothing installed every flag is False and the
        # manager's is_installed is consulted for each registered spec.
        manager = _FakeManager()
        payload = html.native_runtimes_payload(manager)
        names = {r["name"] for s in payload["sections"] for r in s["runtimes"]}
        assert {"viettts", "piper"} <= names
        registered = {
            spec.name
            for specs in native_runtimes_by_section().values()
            for spec in specs
            if spec.name not in html.OWN_ROWS  # drawn by a row of their own
        }
        # Every registered runtime appears exactly once in the payload.
        assert names == registered
        for section in payload["sections"]:
            for row in section["runtimes"]:
                assert row["installed"] is False


class _Recorder:
    """Captures the injected push hooks + the (optional) synchronous run_async."""

    def __init__(self) -> None:
        self.progress: list[tuple[str, str]] = []
        self.done: list[tuple[str, bool, str, str]] = []

    def push_progress(self, name: str, msg: str) -> None:
        self.progress.append((name, msg))

    def push_done(self, name: str, installed: bool, error: str, notice: str) -> None:
        self.done.append((name, installed, error, notice))


class _Runner:
    """A synchronous stand-in for the dialog's off-thread runner; records each label."""

    def __init__(self) -> None:
        self.labels: list[str] = []

    def __call__(self, op, on_success, on_failure, label) -> None:
        self.labels.append(str(label))
        try:
            result = op()
        except Exception as exc:  # mirror QueryOp's failure routing
            on_failure(exc)
        else:
            on_success(result)


def _toggle(manager, name: str, enabled: bool, rec: _Recorder, runner=None):
    return html.set_native_runtime(
        manager,
        name,
        enabled,
        run_async=runner or _Runner(),
        push_progress=rec.push_progress,
        push_done=rec.push_done,
    )


class TestSetNativeRuntimeRouting:
    def test_enable_installs_off_thread_and_pushes_done(self):
        manager = _FakeManager()
        rec = _Recorder()
        runner = _Runner()

        result = _toggle(manager, "piper", True, rec, runner)

        assert result is None  # the row updates via pushes
        assert manager.installed_calls == ["piper"]
        assert manager.uninstalled == []
        assert rec.progress == [("piper", "installing…")]
        assert rec.done == [("piper", True, "", "")]
        assert runner.labels == ["Omnia: installing native runtime…"]

    def test_disable_uninstalls_off_thread_and_pushes_done(self):
        """The uninstall waits on Windows (processes ending, files unlocking): never inline."""
        manager = _FakeManager(installed={"piper"})
        rec = _Recorder()
        runner = _Runner()

        result = _toggle(manager, "piper", False, rec, runner)

        assert result is None
        assert manager.uninstalled == ["piper"]
        assert manager.installed_calls == []
        assert rec.done == [("piper", False, "", "")]
        assert runner.labels == ["Omnia: removing native runtime…"]

    def test_disable_does_nothing_until_the_runner_runs_it(self):
        manager = _FakeManager(installed={"piper"})
        rec = _Recorder()
        queued: list[tuple] = []

        _toggle(manager, "piper", False, rec, lambda *job: queued.append(job))

        assert manager.uninstalled == [] and rec.done == []
        assert len(queued) == 1

    def test_what_an_uninstall_left_is_the_rows_notice(self):
        manager = _FakeManager(
            installed={"viettts"}, left=[Path("/envs/viettts/Scripts/python.exe")]
        )
        rec = _Recorder()

        _toggle(manager, "viettts", False, rec)

        ((name, installed, error, notice),) = rec.done
        assert (name, installed, error) == ("viettts", False, "")
        assert "1 file in" in notice
        assert str(Path("/envs/viettts")) in notice

    def test_a_failed_uninstall_reports_what_is_on_disk(self):
        class _Stuck(_FakeManager):
            def uninstall(self, spec):
                raise OSError("access denied")

        rec = _Recorder()

        _toggle(_Stuck(installed={"piper"}), "piper", False, rec)

        assert rec.done == [("piper", True, "Uninstall failed — see logs.", "")]

    def test_unknown_runtime_pushes_error(self):
        manager = _FakeManager()
        rec = _Recorder()

        result = _toggle(manager, "does-not-exist", True, rec)

        assert result is None
        assert manager.installed_calls == []
        assert rec.done == [("does-not-exist", False, "Unknown runtime.", "")]

    def test_install_failure_pushes_friendly_error(self):
        class _Boom(_FakeManager):
            def ensure_installed(self, spec, on_progress=None):
                from omnia.core.providers.errors import ProviderError

                raise ProviderError("no host Python found")

        rec = _Recorder()

        result = _toggle(_Boom(), "piper", True, rec)

        assert result is None
        assert len(rec.done) == 1
        name, installed, error, notice = rec.done[0]
        assert name == "piper" and installed is False and notice == ""
        assert error == "Install failed: no host Python found"


class TestTheController:
    """The controller hands both directions to ``run_in_background``, off the collection."""

    @pytest.fixture
    def world(self, monkeypatch):
        from omnia.core import anki_compat

        world = types.SimpleNamespace(jobs=[], pushed=[])

        def run_in_background(op, *, on_success, on_failure=None, **options):
            world.jobs.append(options)
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)
        world.manager = _FakeManager(
            installed={"piper"}, left=[Path("/envs/piper/bin/piper")]
        )
        ctx = types.SimpleNamespace(
            native_manager=world.manager, eval_js=world.pushed.append
        )
        world.controller = NativeRuntimeController(ctx)  # type: ignore[arg-type]
        return world

    @staticmethod
    def _done(pushed: list[str]) -> tuple[str, dict]:
        (js,) = pushed
        prefix = "window.__snNativeRuntimeDone("
        assert js.startswith(prefix)
        name, _, result = js[len(prefix) : -2].partition(", ")
        return json.loads(name), json.loads(result)

    def test_an_uninstall_runs_off_the_main_and_collection_threads(self, world):
        reply = world.controller.on_set_native_runtime(
            {"name": "piper", "enabled": False}
        )

        assert reply is None
        assert world.manager.uninstalled == ["piper"]
        (options,) = world.jobs
        assert options["uses_collection"] is False
        assert str(options["label"]) == "Omnia: removing native runtime…"

    def test_the_outcome_carries_the_notice(self, world):
        world.controller.on_set_native_runtime({"name": "piper", "enabled": False})

        name, result = self._done(world.pushed)
        assert name == "piper"
        assert result["installed"] is False and "error" not in result
        assert "1 file in" in result["notice"]

    def test_a_failure_keeps_the_switch_on_with_the_error(self, world, monkeypatch):
        monkeypatch.setattr(
            world.manager, "uninstall", lambda spec: (_ for _ in ()).throw(OSError())
        )

        world.controller.on_set_native_runtime({"name": "piper", "enabled": False})

        _, result = self._done(world.pushed)
        assert result == {"installed": True, "error": "Uninstall failed — see logs."}


# --- the row ------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def script() -> str:
    page = html.build_ai_settings_html(
        dark=False, catalog={}, tab="runtimes", account={}, presets={}
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


_ROWS = {
    "sections": [
        {
            "section": "tts",
            "title": "tts",
            "runtimes": [
                {
                    "name": "piper",
                    "label": "Piper",
                    "size_hint": "~30 MB",
                    "section": "tts",
                    "installed": True,
                }
            ],
        }
    ]
}

_HARNESS = f"""
// A dataset written through to its data-* attribute, as a browser's is: the page finds a row
// again by [data-name="…"].
const _plain = document.createElement;
document.createElement = function (tag) {{
  const node = _plain(tag);
  node.dataset = new Proxy({{}}, {{
    set: function (target, key, value) {{
      target[key] = value;
      node.setAttribute("data-" + key, value);
      return true;
    }},
  }});
  return node;
}};
const replies = {{native_runtimes: {json.dumps(_ROWS)}, omnia_infer_status: null}};
pycmd = function (msg, cb) {{
  calls.push(msg);
  const e = JSON.parse(msg.slice("omnia:".length));
  if (cb) {{ cb(replies[e.op] || null); }}
}};
setTimeout = function () {{ return 0; }};
const row = () => document.getElementById("sn-native-list").querySelector(".sn-native-row");
const check = () => row().querySelector(".sn-native-toggle");
const state = () => ({{
  checked: check().checked,
  disabled: check().disabled,
  status: row().querySelector(".sn-native-status").textContent,
  notice: row().querySelector(".sn-native-notice").textContent,
}});
function untick() {{ check().checked = false; fire(check(), "change"); }}
// Showing the subtab again re-renders the rows from the (stale: still installed) payload.
function reopen() {{
  fire(document.querySelectorAll(".sn-subtab")
    .filter(function (b) {{ return b.dataset.subtab === "runtimes"; }})[0], "click");
}}
"""


def _row(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE, _HARNESS, script, *checks)


class TestTheRow:
    def test_unticking_shows_uninstalling_and_locks_the_switch(
        self, run_in_page, script
    ):
        shown, sent = _row(
            run_in_page,
            script,
            "untick(); out.push(state());"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice(6)); })"
            ".filter(function (e) { return e.op === 'set_native_runtime'; })"
            ".map(function (e) { return e.data; }));",
        )

        assert shown == {
            "checked": False,
            "disabled": True,
            "status": "Uninstalling…",
            "notice": "",
        }
        assert sent == [{"name": "piper", "enabled": False}]

    def test_reopening_mid_uninstall_keeps_it_uninstalling(self, run_in_page, script):
        """The payload still says installed; a live switch would start a second operation."""
        (shown,) = _row(run_in_page, script, "untick(); reopen(); out.push(state());")

        assert shown == {
            "checked": False,
            "disabled": True,
            "status": "Uninstalling…",
            "notice": "",
        }

    def test_the_notice_outlives_a_reopen_until_the_next_toggle(
        self, run_in_page, script
    ):
        replies = "replies.native_runtimes.sections[0].runtimes[0].installed = false;"
        after_reopen, after_toggle = _row(
            run_in_page,
            script,
            "untick();"
            "window.__snNativeRuntimeDone('piper', {installed: false, notice: 'left'});"
            + replies
            + "reopen(); out.push(state().notice);"
            "check().checked = true; fire(check(), 'change'); out.push(state());",
        )

        assert after_reopen == "left"
        assert after_toggle == {
            "checked": True,
            "disabled": True,
            "status": "Installing…",
            "notice": "",
        }

    def test_done_shows_not_installed_and_the_notice(self, run_in_page, script):
        (shown,) = _row(
            run_in_page,
            script,
            "untick();"
            "window.__snNativeRuntimeDone('piper', {installed: false,"
            " notice: 'Uninstalled, but 1 file in /envs/piper could not be deleted'});"
            "out.push(state());",
        )

        assert shown == {
            "checked": False,
            "disabled": False,
            "status": "Not installed",
            "notice": "Uninstalled, but 1 file in /envs/piper could not be deleted",
        }

    def test_a_failed_uninstall_switches_back_on_with_the_error(
        self, run_in_page, script
    ):
        (shown,) = _row(
            run_in_page,
            script,
            "untick();"
            "window.__snNativeRuntimeDone('piper', {installed: true,"
            " error: 'Uninstall failed — see logs.'});"
            "out.push(state());",
        )

        assert shown["checked"] is True and shown["disabled"] is False
        assert shown["status"] == "Error: Uninstall failed — see logs."
        assert shown["notice"] == ""


class TestPageMarkup:
    def test_native_runtimes_panel_baked(self):
        markup = html.build_ai_settings_html(dark=False, tab="runtimes")
        assert "sn-native-list" in markup
        assert "Native runtimes" in markup
        assert "set_native_runtime" in markup
        assert "native_runtimes" in markup
        assert "window.__snNativeRuntimeProgress" in markup
        assert "window.__snNativeRuntimeDone" in markup

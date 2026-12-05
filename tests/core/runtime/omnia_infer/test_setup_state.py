"""The omnia-infer row's state machine: every row of its table, and the buttons per state."""

from __future__ import annotations

import pytest

from omnia.core.i18n import Text
from omnia.core.runtime.omnia_infer.setup_state import (
    InvalidTransition,
    OmniaInferSetup,
    SetupState,
)

S = SetupState

#: The events that reach each state, in order from NOT_INSTALLED.
_PATHS: dict[str, tuple[str, ...]] = {
    "installing": ("install",),
    "starting": ("install", "install_ok"),
    "running": ("install", "install_ok", "healthy"),
    "stopping": ("install", "install_ok", "healthy", "stop"),
    "stopped": ("install", "install_ok", "healthy", "stop", "stopped"),
    "restarting": ("install", "install_ok", "healthy", "restart"),
    "switching": ("install", "install_ok", "healthy", "switch"),
    "failed_install": ("install", "install_failed"),
    "failed_start": ("install", "install_ok", "start_failed"),
    "failed_run": ("install", "install_ok", "healthy", "crashed"),
    "uninstalling": ("install", "install_ok", "healthy", "uninstall"),
}


def _at(name: str, start: SetupState = S.NOT_INSTALLED) -> OmniaInferSetup:
    setup = OmniaInferSetup(start)
    for event in _PATHS.get(name, ()):
        setup.apply(event, step="model", reason=Text("why", "vì sao"))
    return setup


#: ``(starting point, event, expected state)`` — one per row of the table.
_TABLE = [
    ("not_installed", "install", S.INSTALLING),
    ("installing", "install_ok", S.STARTING),
    ("installing", "install_failed", S.FAILED),
    ("installing", "cancel", S.NOT_INSTALLED),
    ("idle", "wake", S.STARTING),
    ("idle", "restart", S.STARTING),
    ("idle", "stop", S.STOPPED),
    ("idle", "found_running", S.RUNNING),
    ("idle", "switch", S.SWITCHING),
    ("idle", "uninstall", S.UNINSTALLING),
    ("starting", "healthy", S.RUNNING),
    ("starting", "start_failed", S.FAILED),
    ("running", "stop", S.STOPPING),
    ("stopping", "stopped", S.STOPPED),
    ("running", "restart", S.RESTARTING),
    ("restarting", "relaunch", S.STARTING),
    ("running", "switch", S.SWITCHING),
    ("switching", "switched", S.RESTARTING),
    ("switching", "switch_refused", S.RUNNING),
    ("running", "crashed", S.FAILED),
    ("running", "uninstall", S.UNINSTALLING),
    ("stopped", "restart", S.STARTING),
    ("stopped", "uninstall", S.UNINSTALLING),
    ("failed_install", "install", S.INSTALLING),
    ("failed_install", "uninstall", S.UNINSTALLING),
    ("failed_start", "restart", S.STARTING),
    ("failed_start", "wake", S.STARTING),
    ("failed_start", "stop", S.STOPPED),
    ("failed_start", "switch", S.SWITCHING),
    ("failed_start", "found_running", S.RUNNING),
    ("failed_start", "uninstall", S.UNINSTALLING),
    ("failed_run", "restart", S.STARTING),
    ("failed_run", "wake", S.STARTING),
    ("failed_run", "found_running", S.RUNNING),
    ("failed_run", "stop", S.STOPPED),
    ("failed_run", "switch", S.SWITCHING),
    ("failed_run", "uninstall", S.UNINSTALLING),
    ("uninstalling", "uninstalled", S.NOT_INSTALLED),
]

_EVENTS = sorted({event for _, event, _ in _TABLE})


def _setup_for(name: str) -> OmniaInferSetup:
    if name == "idle":
        return OmniaInferSetup(S.IDLE)
    return _at(name)


class TestTheTable:
    @pytest.mark.parametrize(("start", "event", "expected"), _TABLE)
    def test_each_row(self, start, event, expected):
        setup = _setup_for(start)

        assert setup.apply(event) is expected
        assert setup.state() is expected

    @pytest.mark.parametrize("start", ["not_installed", "idle", *sorted(set(_PATHS))])
    def test_every_event_a_state_does_not_take_is_refused(self, start):
        allowed = {event for name, event, _ in _TABLE if name == start}
        for event in _EVENTS:
            if event in allowed:
                continue
            setup = _setup_for(start)
            before = setup.state()

            with pytest.raises(InvalidTransition):
                setup.apply(event)
            assert setup.state() is before


class TestFailures:
    def test_failed_keeps_the_phase_step_and_reason(self):
        setup = _at("failed_install")

        failure = setup.failure
        assert failure is not None
        assert (failure.phase, failure.step, str(failure.reason)) == (
            "install",
            "model",
            "why",
        )

    @pytest.mark.parametrize(
        ("name", "phase"),
        [("failed_start", "start"), ("failed_run", "run")],
    )
    def test_the_phase_follows_the_event(self, name, phase):
        assert _at(name).failure.phase == phase

    def test_leaving_failed_forgets_the_failure(self):
        setup = _at("failed_start")

        setup.apply("restart")

        assert setup.failure is None

    def test_a_refused_switch_from_failed_goes_back_with_its_failure(self):
        setup = _at("failed_start")
        setup.apply("switch")

        setup.apply("switch_refused", reason=Text("GPU unsupported", "GPU"))

        assert setup.state() is S.FAILED
        assert setup.failure.phase == "start"
        assert str(setup.notice) == "GPU unsupported"

    def test_a_refused_switch_from_running_shows_its_reason_as_a_notice(self):
        setup = _at("switching")

        setup.apply("switch_refused", reason="no GPU here")

        assert setup.state() is S.RUNNING
        assert str(setup.notice) == "no GPU here"

    def test_the_notice_goes_with_the_next_event(self):
        setup = _at("switching")
        setup.apply("switch_refused", reason="no GPU here")

        setup.apply("restart")

        assert str(setup.notice) == ""

    def test_an_uninstall_that_left_files_says_so_under_not_installed(self):
        setup = _at("uninstalling")

        setup.apply("uninstalled", reason=Text("2 file(s) still in use", "2 tệp"))

        assert setup.state() is S.NOT_INSTALLED
        assert str(setup.notice) == "2 file(s) still in use"
        setup.apply("install")
        assert str(setup.notice) == ""

    def test_a_clean_uninstall_has_no_notice(self):
        setup = _at("uninstalling")

        setup.apply("uninstalled")

        assert str(setup.notice) == ""


class TestButtons:
    @pytest.mark.parametrize(
        ("name", "buttons"),
        [
            ("not_installed", {"install"}),
            ("installing", {"cancel"}),
            ("idle", {"restart", "stop", "switch", "show_log", "uninstall"}),
            ("starting", {"show_log"}),
            (
                "running",
                {"restart", "stop", "new_key", "switch", "show_log", "uninstall"},
            ),
            ("stopping", set()),
            ("stopped", {"restart", "show_log", "uninstall"}),
            ("restarting", {"show_log"}),
            ("switching", {"show_log"}),
            ("failed_install", {"install", "show_log", "uninstall"}),
            ("failed_start", {"restart", "stop", "switch", "show_log", "uninstall"}),
            ("failed_run", {"restart", "stop", "switch", "show_log", "uninstall"}),
            ("uninstalling", set()),
        ],
    )
    def test_allowed_is_the_rows_buttons(self, name, buttons):
        assert _setup_for(name).allowed() == buttons

    def test_restart_and_stop_are_offered_together_while_running(self):
        assert {"restart", "stop"} <= _at("running").allowed()

    def test_can_answers_without_moving(self):
        setup = _at("running")

        assert setup.can("stop") and not setup.can("install")
        assert setup.state() is S.RUNNING

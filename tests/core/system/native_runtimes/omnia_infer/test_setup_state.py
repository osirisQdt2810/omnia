"""The omnia-infer row's state machine: every row of its table, and the buttons per state."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.omnia_infer.setup_state import (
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
    ("installing", "installed_stopped", S.STOPPED),
    ("idle", "wake", S.STARTING),
    ("idle", "restart", S.STARTING),
    ("idle", "stop", S.STOPPED),
    ("idle", "found_running", S.RUNNING),
    ("idle", "uninstall", S.UNINSTALLING),
    ("starting", "healthy", S.RUNNING),
    ("starting", "start_failed", S.FAILED),
    ("running", "stop", S.STOPPING),
    ("stopping", "stopped", S.STOPPED),
    ("running", "restart", S.RESTARTING),
    ("restarting", "relaunch", S.STARTING),
    ("running", "crashed", S.FAILED),
    ("running", "uninstall", S.UNINSTALLING),
    ("stopped", "restart", S.STARTING),
    ("stopped", "uninstall", S.UNINSTALLING),
    ("failed_install", "install", S.INSTALLING),
    ("failed_install", "uninstall", S.UNINSTALLING),
    ("failed_start", "restart", S.STARTING),
    ("failed_start", "wake", S.STARTING),
    ("failed_start", "stop", S.STOPPED),
    ("failed_start", "found_running", S.RUNNING),
    ("failed_start", "uninstall", S.UNINSTALLING),
    ("failed_run", "restart", S.STARTING),
    ("failed_run", "wake", S.STARTING),
    ("failed_run", "found_running", S.RUNNING),
    ("failed_run", "stop", S.STOPPED),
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

    def test_a_move_that_left_files_says_so_and_keeps_it_through_the_start(self):
        setup = _at("installing")

        setup.apply("install_ok", reason=Text("1 file(s) still in use", "1 tệp"))
        setup.apply("healthy")

        assert setup.state() is S.RUNNING
        assert str(setup.notice) == "1 file(s) still in use"
        setup.apply("restart")
        assert str(setup.notice) == ""

    def test_a_move_whose_first_start_fails_keeps_its_notice(self):
        setup = _at("installing")

        setup.apply("install_ok", reason="left: x")
        setup.apply("start_failed", step="starting", reason="port in use")

        assert setup.state() is S.FAILED and str(setup.notice) == "left: x"

    def test_a_move_while_stopped_ends_stopped_with_its_notice(self):
        setup = _at("installing")

        setup.apply("installed_stopped", reason="left: x")

        assert setup.state() is S.STOPPED
        assert str(setup.notice) == "left: x"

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
            ("idle", {"restart", "stop", "show_log", "uninstall", "update"}),
            ("starting", {"show_log"}),
            (
                "running",
                {"restart", "stop", "new_key", "show_log", "uninstall", "update"},
            ),
            ("stopping", set()),
            ("stopped", {"restart", "show_log", "uninstall", "update"}),
            ("restarting", {"show_log"}),
            ("failed_install", {"install", "show_log", "uninstall"}),
            ("failed_start", {"restart", "stop", "show_log", "uninstall", "update"}),
            ("failed_run", {"restart", "stop", "show_log", "uninstall", "update"}),
            ("uninstalling", set()),
        ],
    )
    def test_allowed_is_the_rows_buttons(self, name, buttons):
        assert _setup_for(name).allowed() == buttons

    def test_restart_and_stop_are_offered_together_while_running(self):
        assert {"restart", "stop"} <= _at("running").allowed()

    def test_no_state_offers_a_mode_switch_any_more(self):
        # The mode and the models are chosen on the endpoint's card in Keys now.
        for name in ["not_installed", "idle", *sorted(set(_PATHS))]:
            assert "switch" not in _setup_for(name).allowed()
        assert not hasattr(S, "SWITCHING")

    def test_an_update_offers_no_cancel_and_a_failed_one_is_tried_again(self):
        setup = _at("running")
        setup.apply("update")

        assert setup.state() is S.UPDATING and setup.allowed() == frozenset()
        setup.apply("update_failed", step="setup", reason=Text("pip failed", "x"))

        assert setup.allowed() == {"update", "show_log", "uninstall"}
        assert setup.apply("update") is S.UPDATING
        assert setup.apply("update_ok") is S.STARTING

    def test_can_answers_without_moving(self):
        setup = _at("running")

        assert setup.can("stop") and not setup.can("install")
        assert setup.state() is S.RUNNING

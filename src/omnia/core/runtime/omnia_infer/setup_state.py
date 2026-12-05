"""The omnia-infer row's state machine: which state it is in, and which buttons it shows.

Pure and synchronous: :class:`OmniaInferSetup` knows nothing of processes, threads or the page.
The runtime facade applies an event for each thing that happened (the learner clicked Install,
the install finished, the gateway answered its health check, it crashed); the row draws the
state and offers exactly the buttons :meth:`OmniaInferSetup.allowed` lists. An event a state does
not take raises :class:`InvalidTransition`, which is how a double click or a stale page can
never start a second install or stop a server that is mid-switch.

The table is ADR-049's lifecycle, plus one state the plan leaves implicit: ``IDLE`` — installed
and meant to run (``desired = running``), with no gateway started in this Anki yet (Anki has just
opened). A request or the profile opening wakes it into ``STARTING``.

    NOT_INSTALLED --install--> INSTALLING --install_ok--> STARTING --healthy--> RUNNING
                               INSTALLING --install_failed--> FAILED(install)
                               INSTALLING --cancel--> NOT_INSTALLED
    IDLE --wake | restart--> STARTING          STARTING --start_failed--> FAILED(start)
    RUNNING --stop--> STOPPING --stopped--> STOPPED --restart--> STARTING
    RUNNING --restart--> RESTARTING --relaunch--> STARTING
    RUNNING | IDLE | FAILED(start|run) --switch--> SWITCHING --switched--> RESTARTING
                        SWITCHING --switch_refused--> back where it came from (+ a notice)
    RUNNING --crashed--> FAILED(run)           FAILED(start|run) --restart | wake--> STARTING
    FAILED(install) --install--> INSTALLING
    IDLE | RUNNING | STOPPED | FAILED --uninstall--> UNINSTALLING --uninstalled--> NOT_INSTALLED
                        (+ a notice naming the files a process still held, if any)
    IDLE | FAILED(start|run) --found_running--> RUNNING   (another Anki started it)
    IDLE | FAILED(start|run) --stop--> STOPPED

A switch is offered from FAILED(start|run) as well as RUNNING so that a mode which would not
start (a GPU whose driver fails to load the model) can be switched back to CPU; a refused switch
returns to the state it left, its failure included.

Opening AI settings applies nothing: the row only reads the state.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from omnia.core.i18n import Text

#: The empty pair: no reason, no notice, no detail.
NO_TEXT = Text("", "")  # i18n: keep (empty)


class SetupState(Enum):
    """Where the omnia-infer row is."""

    NOT_INSTALLED = "not_installed"
    INSTALLING = "installing"
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    RESTARTING = "restarting"
    SWITCHING = "switching"
    FAILED = "failed"
    UNINSTALLING = "uninstalling"


class InvalidTransition(Exception):  # noqa: N818 - the plan's public name
    """An event the current state does not take (a stale page, a double click)."""


@dataclass(frozen=True)
class Failure:
    """Why the row is FAILED: in which phase, at which step, and the reason to show."""

    phase: str  # "install" | "start" | "run"
    step: str = ""
    reason: Text = NO_TEXT


_S = SetupState

#: ``{(state, event): next state}``. FAILED's events depend on its phase (see ``_failed``).
_TRANSITIONS: dict[tuple[SetupState, str], SetupState] = {
    (_S.NOT_INSTALLED, "install"): _S.INSTALLING,
    (_S.INSTALLING, "install_ok"): _S.STARTING,
    (_S.INSTALLING, "install_failed"): _S.FAILED,
    (_S.INSTALLING, "cancel"): _S.NOT_INSTALLED,
    (_S.IDLE, "wake"): _S.STARTING,
    (_S.IDLE, "restart"): _S.STARTING,
    (_S.IDLE, "stop"): _S.STOPPED,
    (_S.IDLE, "found_running"): _S.RUNNING,
    (_S.IDLE, "switch"): _S.SWITCHING,
    (_S.IDLE, "uninstall"): _S.UNINSTALLING,
    (_S.STARTING, "healthy"): _S.RUNNING,
    (_S.STARTING, "start_failed"): _S.FAILED,
    (_S.RUNNING, "stop"): _S.STOPPING,
    (_S.RUNNING, "restart"): _S.RESTARTING,
    (_S.RUNNING, "switch"): _S.SWITCHING,
    (_S.RUNNING, "crashed"): _S.FAILED,
    (_S.RUNNING, "uninstall"): _S.UNINSTALLING,
    (_S.STOPPING, "stopped"): _S.STOPPED,
    (_S.STOPPED, "restart"): _S.STARTING,
    (_S.STOPPED, "uninstall"): _S.UNINSTALLING,
    (_S.RESTARTING, "relaunch"): _S.STARTING,
    (_S.SWITCHING, "switched"): _S.RESTARTING,
    (_S.UNINSTALLING, "uninstalled"): _S.NOT_INSTALLED,
}

#: FAILED's events, by the phase that failed: an install that failed is installed again; a
#: gateway that would not start, or crashed, is restarted (by the learner or a request).
_FAILED_TRANSITIONS: dict[str, dict[str, SetupState]] = {
    "install": {"install": _S.INSTALLING, "uninstall": _S.UNINSTALLING},
    "start": {
        "restart": _S.STARTING,
        "wake": _S.STARTING,
        "stop": _S.STOPPED,
        "found_running": _S.RUNNING,
        "switch": _S.SWITCHING,
        "uninstall": _S.UNINSTALLING,
    },
}
_FAILED_TRANSITIONS["run"] = _FAILED_TRANSITIONS["start"]

#: Which events leave their ``reason`` as the row's notice (cleared by the next event).
_NOTICING = frozenset({"switch_refused", "uninstalled"})

#: Which events record a failure, and of which phase.
_FAILING = {"install_failed": "install", "start_failed": "start", "crashed": "run"}

#: The row's buttons per state (FAILED by phase below). ``switch`` is the GPU row's Mode and
#: model pickers; ``show_log`` and ``new_key`` change no state.
_BUTTONS: dict[SetupState, frozenset[str]] = {
    _S.NOT_INSTALLED: frozenset({"install"}),
    _S.INSTALLING: frozenset({"cancel"}),
    _S.IDLE: frozenset({"restart", "stop", "switch", "show_log", "uninstall"}),
    _S.STARTING: frozenset({"show_log"}),
    _S.RUNNING: frozenset(
        {"restart", "stop", "new_key", "switch", "show_log", "uninstall"}
    ),
    _S.STOPPING: frozenset(),
    _S.STOPPED: frozenset({"restart", "show_log", "uninstall"}),
    _S.RESTARTING: frozenset({"show_log"}),
    _S.SWITCHING: frozenset({"show_log"}),
    _S.UNINSTALLING: frozenset(),
}
_FAILED_BUTTONS = {
    "install": frozenset({"install", "show_log", "uninstall"}),
    "start": frozenset({"restart", "stop", "switch", "show_log", "uninstall"}),
    "run": frozenset({"restart", "stop", "switch", "show_log", "uninstall"}),
}


class OmniaInferSetup:
    """The row's state, moved only by :meth:`apply`. Not thread-safe: its owner holds a lock."""

    def __init__(self, state: SetupState = SetupState.NOT_INSTALLED) -> None:
        self._state = state
        self._failure: Failure | None = None
        self._notice: Text = NO_TEXT
        # Where a switch started, so a refused one goes back there, failure included.
        self._before_switch: tuple[SetupState, Failure | None] = (state, None)

    def state(self) -> SetupState:
        """The current state."""
        return self._state

    @property
    def failure(self) -> Failure | None:
        """Why the row is FAILED (None in any other state)."""
        return self._failure if self._state is SetupState.FAILED else None

    @property
    def notice(self) -> Text:
        """A refused mode or model change, shown under a still-RUNNING row, or the files an
        uninstall had to leave behind, under NOT_INSTALLED (else empty)."""
        return self._notice

    def allowed(self) -> frozenset[str]:
        """The buttons the row shows now (install, cancel, restart, stop, new_key, switch,
        show_log, uninstall)."""
        if self._state is SetupState.FAILED and self._failure is not None:
            return _FAILED_BUTTONS[self._failure.phase]
        return _BUTTONS.get(self._state, frozenset())

    def can(self, event: str) -> bool:
        """Whether :meth:`apply` would take ``event`` now."""
        return self._next(event) is not None

    def apply(self, event: str, **detail: Any) -> SetupState:
        """Move on ``event`` and return the new state.

        Args:
            event: What happened (see the module table).
            **detail: ``step`` and ``reason`` for a failing event, ``reason`` for
                ``switch_refused`` and ``uninstalled``.

        Raises:
            InvalidTransition: The current state does not take ``event``.
        """
        target = self._next(event)
        if target is None:
            raise InvalidTransition(f"{self._state.value} does not take {event!r}")
        reason = detail.get("reason")
        reason_text = (
            reason
            if isinstance(reason, Text)
            else Text(str(reason or ""))  # i18n: keep
        )
        self._notice = reason_text if event in _NOTICING else NO_TEXT
        if event == "switch":
            self._before_switch = (self._state, self._failure)
        if event == "switch_refused":
            self._state, self._failure = self._before_switch
            return self._state
        if event in _FAILING:
            self._failure = Failure(
                phase=_FAILING[event],
                step=str(detail.get("step", "") or ""),
                reason=reason_text,
            )
        elif target is not SetupState.FAILED:
            self._failure = None
        self._state = target
        return target

    def _next(self, event: str) -> SetupState | None:
        if self._state is SetupState.SWITCHING and event == "switch_refused":
            return self._before_switch[0]
        if self._state is SetupState.FAILED and self._failure is not None:
            return _FAILED_TRANSITIONS[self._failure.phase].get(event)
        return _TRANSITIONS.get((self._state, event))

"""The omnia-infer row's state machine: which state it is in, and which buttons it shows.

Pure and synchronous: :class:`OmniaInferSetup` knows nothing of processes, threads or the page.
The runtime facade applies an event for each thing that happened (the learner clicked Install,
the install finished, the gateway answered its health check, it crashed); the row draws the
state and offers exactly the buttons :meth:`OmniaInferSetup.allowed` lists. An event a state does
not take raises :class:`InvalidTransition`, which is how a double click or a stale page can
never start a second install or stop a server that is mid-start.

The table is ADR-049's lifecycle, plus one state the plan leaves implicit: ``IDLE`` — installed
and meant to run (``desired = running``), with no gateway started in this Anki yet (Anki has just
opened). A request or the profile opening wakes it into ``STARTING``.

    NOT_INSTALLED --install--> INSTALLING --install_ok--> STARTING --healthy--> RUNNING
                               INSTALLING --install_failed--> FAILED(install)
                               INSTALLING --cancel--> NOT_INSTALLED
                               INSTALLING --installed_stopped--> STOPPED
                                 (omnia-llm's install moved over while the learner had it stopped)
    IDLE --wake | restart--> STARTING          STARTING --start_failed--> FAILED(start)
    RUNNING --stop--> STOPPING --stopped--> STOPPED --restart--> STARTING
    RUNNING --restart--> RESTARTING --relaunch--> STARTING
    RUNNING --crashed--> FAILED(run)           FAILED(start|run) --restart | wake--> STARTING
    FAILED(install) --install--> INSTALLING
    IDLE | RUNNING | STOPPED | FAILED --uninstall--> UNINSTALLING --uninstalled--> NOT_INSTALLED
                        (+ a notice naming the files a process still held, if any)
    UNINSTALLING --uninstall_refused--> FAILED(install)
                        (an unfinished move from omnia-llm whose files could not go back)
    IDLE | FAILED(start|run) --found_running--> RUNNING   (another Anki started it)
    IDLE | FAILED(start|run) --stop--> STOPPED
    IDLE | RUNNING | STOPPED | FAILED(start|run|update) --update--> UPDATING
                        (an omnia-infer older than this Omnia's pin, installed over in place)
    UPDATING --update_ok--> STARTING     UPDATING --updated_stopped--> STOPPED
    UPDATING --update_failed--> FAILED(update)

The models are not this row's: they are prepared on the model list below it and chosen on the
endpoint's card in Keys, through the running server's ``/admin`` API, without a restart.

Opening AI settings applies nothing: the row only reads the state.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from omnia.core.language.i18n import Text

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
    FAILED = "failed"
    UNINSTALLING = "uninstalling"
    UPDATING = "updating"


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
    (_S.INSTALLING, "installed_stopped"): _S.STOPPED,
    (_S.IDLE, "wake"): _S.STARTING,
    (_S.IDLE, "restart"): _S.STARTING,
    (_S.IDLE, "stop"): _S.STOPPED,
    (_S.IDLE, "found_running"): _S.RUNNING,
    (_S.IDLE, "uninstall"): _S.UNINSTALLING,
    (_S.STARTING, "healthy"): _S.RUNNING,
    (_S.STARTING, "start_failed"): _S.FAILED,
    (_S.RUNNING, "stop"): _S.STOPPING,
    (_S.RUNNING, "restart"): _S.RESTARTING,
    (_S.RUNNING, "crashed"): _S.FAILED,
    (_S.RUNNING, "uninstall"): _S.UNINSTALLING,
    (_S.STOPPING, "stopped"): _S.STOPPED,
    (_S.STOPPED, "restart"): _S.STARTING,
    (_S.STOPPED, "uninstall"): _S.UNINSTALLING,
    (_S.RESTARTING, "relaunch"): _S.STARTING,
    (_S.UNINSTALLING, "uninstalled"): _S.NOT_INSTALLED,
    (_S.UNINSTALLING, "uninstall_refused"): _S.FAILED,
    (_S.IDLE, "update"): _S.UPDATING,
    (_S.RUNNING, "update"): _S.UPDATING,
    (_S.STOPPED, "update"): _S.UPDATING,
    (_S.UPDATING, "update_ok"): _S.STARTING,
    (_S.UPDATING, "updated_stopped"): _S.STOPPED,
    (_S.UPDATING, "update_failed"): _S.FAILED,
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
        "uninstall": _S.UNINSTALLING,
        "update": _S.UPDATING,
    },
    # An update that failed keeps the install (and its home): it is tried again, never
    # installed from scratch, which would delete the learner's models.
    "update": {"update": _S.UPDATING, "uninstall": _S.UNINSTALLING},
}
_FAILED_TRANSITIONS["run"] = _FAILED_TRANSITIONS["start"]

#: Which events leave their ``reason`` as the row's notice (cleared by the next event).
_NOTICING = frozenset({"install_ok", "installed_stopped", "uninstalled"})

#: Events that leave a notice standing: the start right after a move (succeeded or failed), so
#: the files it had to leave behind stay said under the row.
_KEEPS_NOTICE = frozenset({"healthy", "start_failed"})

#: Which events record a failure, and of which phase.
_FAILING = {
    "install_failed": "install",
    "uninstall_refused": "install",
    "start_failed": "start",
    "crashed": "run",
    "update_failed": "update",
}

#: The row's buttons per state (FAILED by phase below). ``show_log`` and ``new_key`` change no
#: state. ``update`` is offered only while the install is older than this Omnia's pin (the
#: runtime drops it otherwise).
_BUTTONS: dict[SetupState, frozenset[str]] = {
    _S.NOT_INSTALLED: frozenset({"install"}),
    _S.INSTALLING: frozenset({"cancel"}),
    _S.IDLE: frozenset({"restart", "stop", "show_log", "uninstall", "update"}),
    _S.STARTING: frozenset({"show_log"}),
    _S.RUNNING: frozenset(
        {"restart", "stop", "new_key", "show_log", "uninstall", "update"}
    ),
    _S.STOPPING: frozenset(),
    _S.STOPPED: frozenset({"restart", "show_log", "uninstall", "update"}),
    _S.RESTARTING: frozenset({"show_log"}),
    _S.UNINSTALLING: frozenset(),
    # No Cancel: a half-updated install is updated again, never removed with the models.
    _S.UPDATING: frozenset(),
}
_FAILED_BUTTONS = {
    "install": frozenset({"install", "show_log", "uninstall"}),
    "start": frozenset({"restart", "stop", "show_log", "uninstall", "update"}),
    "run": frozenset({"restart", "stop", "show_log", "uninstall", "update"}),
    "update": frozenset({"update", "show_log", "uninstall"}),
}


class OmniaInferSetup:
    """The row's state, moved only by :meth:`apply`. Not thread-safe: its owner holds a lock."""

    def __init__(self, state: SetupState = SetupState.NOT_INSTALLED) -> None:
        self._state = state
        self._failure: Failure | None = None
        self._notice: Text = NO_TEXT

    def state(self) -> SetupState:
        """The current state."""
        return self._state

    @property
    def failure(self) -> Failure | None:
        """Why the row is FAILED (None in any other state)."""
        return self._failure if self._state is SetupState.FAILED else None

    @property
    def notice(self) -> Text:
        """What a move from omnia-llm or an uninstall had to leave behind (files a process still
        held), shown under the row it ended in (else empty)."""
        return self._notice

    def allowed(self) -> frozenset[str]:
        """The buttons the row shows now (install, cancel, restart, stop, new_key, show_log,
        uninstall)."""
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
            **detail: ``step`` and ``reason`` for a failing event, ``reason`` (a notice) for
                ``install_ok``, ``installed_stopped`` and ``uninstalled``.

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
        if event in _NOTICING:
            self._notice = reason_text
        elif event not in _KEEPS_NOTICE:
            self._notice = NO_TEXT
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
        if self._state is SetupState.FAILED and self._failure is not None:
            return _FAILED_TRANSITIONS[self._failure.phase].get(event)
        return _TRANSITIONS.get((self._state, event))

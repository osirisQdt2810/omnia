"""The omnia-infer row's live state: the tracker that keeps it, and what the row shows.

:class:`SetupTracker` owns the one :class:`~..setup_state.OmniaInferSetup` of a process's runtime,
the install progress, and the lock that guards both — held only for an instant, so reading the
row never waits on an operation. :class:`RuntimeStatus` is one read of it, for the page.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, text_of, tr
from omnia.core.system.native_runtimes.omnia_infer.install import (
    STEP_LABELS,
    InstallProgress,
)
from omnia.core.system.native_runtimes.omnia_infer.settings import STOPPED
from omnia.core.system.native_runtimes.omnia_infer.setup_state import (
    NO_TEXT,
    Failure,
    OmniaInferSetup,
    SetupState,
)

_logger = get_logger("omnia_infer")

_CRASHED = Text(
    "omnia-infer stopped unexpectedly. Show log says why; Restart starts it again.",
    "omnia-infer đã dừng bất ngờ. Xem log để biết lý do; bấm Khởi động lại để chạy lại.",
)
_UNEXPECTED = Text(
    "Something unexpected went wrong — see the Omnia log.",
    "Đã có lỗi ngoài dự kiến — xem log của Omnia.",
)

#: States in which an operation is in flight: the row reports them as they are.
BUSY = frozenset(
    {
        SetupState.INSTALLING,
        SetupState.STARTING,
        SetupState.STOPPING,
        SetupState.RESTARTING,
        SetupState.UNINSTALLING,
        SetupState.UPDATING,
    }
)
#: What the row says while the install is older than this Omnia's pin.
UPDATE_NEEDED = Text(
    "This omnia-infer is older than this Omnia needs: press Update. Your prepared models and "
    "downloads are kept.",
    "omnia-infer này cũ hơn bản Omnia cần: hãy bấm Cập nhật. Các model đã chuẩn bị và dữ "
    "liệu đã tải vẫn được giữ.",
)
#: Buttons withdrawn from a row whose install is older than this Omnia's pin (ADR-049):
#: starting it would mislabel the row "running" the moment the probe accepts its old
#: gateway's open port (``found_running``), and rotating its key would ask an ``/admin``
#: that cannot speak back about it.
_STALE_WITHDRAWN = frozenset({"restart", "new_key"})


def allowed_while_stale(
    allowed: frozenset[str], *, stale: bool, failed_update: bool
) -> frozenset[str]:
    """The row's buttons, adjusted for an install older than this Omnia's pin.

    A stale install keeps "update" (the one safe action) but drops :data:`_STALE_WITHDRAWN`.
    ``failed_update`` is the one case that is not ``stale`` yet must still keep "update": a
    ``reinit()`` failure whose own ``setup()`` already rewrote the marker reads
    ``is_current()`` True again, so ``stale`` alone would miss it and leave a FAILED(update)
    row with only Uninstall.
    """
    if stale:
        return allowed - _STALE_WITHDRAWN
    if failed_update:
        return allowed
    return allowed - {"update"}


@dataclass(frozen=True)
class RuntimeStatus:
    """What the row shows. ``address`` and ``key`` are filled once it is installed (ADR-068)."""

    state: SetupState
    allowed: frozenset[str]
    desired: str
    port: int
    failure: Failure | None = None
    notice: Text = NO_TEXT
    progress: InstallProgress | None = None
    address: str = ""
    key: str = ""
    platform: str = ""
    update_needed: bool = False

    def payload(self) -> dict[str, Any]:
        """The page's view of it, every word in Omnia's current language."""
        progress = None
        if self.progress is not None:
            progress = {
                "step": self.progress.step,
                "label": tr(STEP_LABELS.get(self.progress.step, self.progress.step)),
                "percent": self.progress.percent,
                "detail": tr(self.progress.detail),
            }
        failure = None
        if self.failure is not None:
            failure = {
                "phase": self.failure.phase,
                "step": tr(STEP_LABELS.get(self.failure.step, self.failure.step)),
                "reason": tr(self.failure.reason),
            }
        return {
            "state": self.state.value,
            "allowed": sorted(self.allowed),
            "desired": self.desired,
            "port": self.port,
            "address": self.address,
            "key": self.key,
            "platform": self.platform,
            "progress": progress,
            "failure": failure,
            "notice": tr(self.notice),
            "update": tr(UPDATE_NEEDED) if self.update_needed else "",
        }


def resolved_state(
    desired: str, installed: Callable[[], bool], listening: bool
) -> SetupState:
    """The state a fresh Anki finds the runtime in (``installed`` asked only when it matters)."""
    if not desired or not installed():
        return SetupState.NOT_INSTALLED
    if desired == STOPPED:
        return SetupState.STOPPED
    return SetupState.RUNNING if listening else SetupState.IDLE


class SetupTracker:
    """The runtime's state machine, its install progress, and the lock that guards both.

    Args:
        fresh: The state a fresh Anki finds the runtime in, read from disk and the port when
            the machine is first needed.
    """

    def __init__(self, fresh: Callable[[], SetupState]) -> None:
        self.lock = threading.Lock()
        self._fresh = fresh
        self._setup: OmniaInferSetup | None = None
        self._progress: InstallProgress | None = None

    @property
    def progress(self) -> InstallProgress | None:
        """The install's progress (read with :attr:`lock` held)."""
        return self._progress

    def ensure(self) -> OmniaInferSetup:
        """The state machine, resolved from disk the first time (:attr:`lock` held)."""
        if self._setup is None:
            self._setup = OmniaInferSetup(self._fresh())
        return self._setup

    def apply(self, event: str, **detail: Any) -> SetupState:
        """Move the machine on ``event`` under the lock; return the new state."""
        with self.lock:
            return self.ensure().apply(event, **detail)

    def fail(self, event: str, step: str, exc: Exception) -> None:
        """Move on a failing ``event``, its reason read from ``exc``."""
        self.apply(event, step=step, reason=self.reason_of(exc))

    def set_progress(self, progress: InstallProgress | None) -> None:
        """Record the install's progress (None once it is over)."""
        with self.lock:
            self._progress = progress

    def step(self) -> str:
        """The install step in progress ("" when none)."""
        with self.lock:
            return self._progress.step if self._progress else ""

    def reconciled(
        self, desired: str, installed: Callable[[], bool], listening: bool
    ) -> OmniaInferSetup:
        """The state machine, brought in line with what is on disk and on the port.

        Read-only towards the process: a gateway that died is recorded as crashed, one another
        Anki started is recorded as running, and nothing is started or stopped. ``installed``
        is asked only outside an operation in flight. Call with :attr:`lock` held.
        """
        if self._setup is None:
            self._setup = OmniaInferSetup(resolved_state(desired, installed, listening))
            return self._setup
        setup = self._setup
        current = setup.state()
        if current in BUSY:
            return setup
        is_installed = bool(desired) and installed()
        failed_install = setup.failure is not None and setup.failure.phase == "install"
        if (is_installed and current is SetupState.NOT_INSTALLED) or (
            not is_installed
            and current is not SetupState.NOT_INSTALLED
            and not failed_install
        ):
            self._setup = OmniaInferSetup(resolved_state(desired, installed, listening))
        elif current is SetupState.RUNNING and not listening:
            setup.apply("crashed", step="run", reason=_CRASHED)
        elif listening and setup.can("found_running"):
            setup.apply("found_running")
        return self._setup

    @staticmethod
    def reason_of(exc: Exception) -> Text:
        """What the row says about ``exc``: its own words, or "something unexpected"."""
        if isinstance(exc, ProviderError):
            reason = text_of(exc)
            if isinstance(reason, Text):
                return reason
            # omnia-infer's or the manager's own words, passed on as they are.
            return Text(reason, reason)  # i18n: keep
        _logger.exception("omnia_infer: unexpected failure")
        return _UNEXPECTED

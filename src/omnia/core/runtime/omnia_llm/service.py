"""The omnia-llm runtime facade: status, install, Restart, Stop, switch, New key, uninstall, wake.

One :class:`OmniaLlmRuntime` per Anki process (:func:`default_runtime`), shared by the AI
settings row, the GPU row, the provider hub's waker and the profile-open hook, so an install in
flight, the row's state and a request's start are one story, not four.

**The lifecycle rule (ADR-049) is enforced here, nowhere else:**

* Only the learner's Stop writes ``desired = stopped``; only Install and Restart write
  ``running``. A request to a stopped runtime fails with "press Restart" and starts nothing.
* :meth:`status` — all that opening AI settings or the row calls — never starts, stops or
  restarts anything: it reads the state, the settings and whether the port answers.
* With ``desired = running`` and no gateway (Anki just opened, or it crashed), the first request
  (:meth:`wake`, on the request's worker thread) or the profile opening (:meth:`resume`, on a
  thread of its own) starts it.
* Quitting Anki ends the gateway through ``--exit-with-stdin`` (and the manager's
  ``shutdown_all``), and writes nothing: it comes back with Anki.

**Threads.** Every operation but :meth:`status`, :meth:`cancel` and :meth:`endpoint` blocks for
as long as it takes (an install downloads a gigabyte), so callers run them off the Qt thread
(:func:`in_background`). Two locks: ``_state_lock`` guards the state machine and is held only for
an instant, so :meth:`status` never waits; ``_op_lock`` serialises everything that touches the
process or the home, so a request's start waits for an install's start instead of racing it.

**The key.** Generated here (``secrets.token_urlsafe``), handed to omnia-llm on stdin only, and
stored only in the secrets store, as the registered endpoint's key. It is never logged, never
on a command line, and masked in the log the row shows.

Pure, apart from the repository, manager and HTTP client it is handed: no ``aqt``/``anki``.
"""

from __future__ import annotations

import platform
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from omnia.core.i18n import Text, text_of, tr
from omnia.core.logging import get_logger
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.network.pinned_download import DownloadCancelledError
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    SubprocessRunner,
    default_manager,
)
from omnia.core.runtime.omnia_llm.capabilities import ServerCapabilities
from omnia.core.runtime.omnia_llm.endpoint_link import OmniaLlmEndpointLink
from omnia.core.runtime.omnia_llm.settings import (
    RUNNING,
    STOPPED,
    OmniaLlmChoice,
    OmniaLlmSettings,
)
from omnia.core.runtime.omnia_llm.setup_state import (
    NO_TEXT,
    Failure,
    InvalidTransition,
    OmniaLlmSetup,
    SetupState,
)
from omnia.core.runtime.omnia_llm.spec import NAME, SPEC
from omnia.core.runtime.omnia_llm.tools import (
    STEP_LABELS,
    InstallCancelledError,
    InstallProgress,
    LeftoverEngine,
    LoopbackPorts,
    OmniaLlmCli,
    OmniaLlmInstaller,
)
from omnia.core.runtime.runtime_log import RuntimeLog
from omnia.core.runtime.wakers import register_runtime_waker

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_llm")

#: What a request to a runtime the learner stopped is told (ADR-049).
STOPPED_MESSAGE = Text(
    "omnia-llm is stopped — press Restart in AI settings → Native runtimes.",
    "omnia-llm đang dừng — hãy bấm Khởi động lại trong Cài đặt AI → Runtime cục bộ.",
)
#: What a request to the endpoint of a runtime that is not (or no longer) installed is told.
NOT_INSTALLED_MESSAGE = Text(
    "omnia-llm is not installed — install it in AI settings → Native runtimes.",
    "omnia-llm chưa được cài — hãy cài trong Cài đặt AI → Runtime cục bộ.",
)
_CRASHED = Text(
    "omnia-llm stopped unexpectedly. Show log says why; Restart starts it again.",
    "omnia-llm đã dừng bất ngờ. Xem log để biết lý do; bấm Khởi động lại để chạy lại.",
)
_LEFT_BEHIND = Text(
    "Uninstalled, but {count} file(s) in {folder} were still in use and stay there. "
    "Install removes them, or delete that folder after closing Anki.",
    "Đã gỡ, nhưng {count} tệp trong {folder} vẫn đang được dùng nên còn lại đó. "
    "Cài lại sẽ xóa chúng, hoặc hãy xóa thư mục đó sau khi đóng Anki.",
)
#: How long an uninstall waits for the engine to let its port go before deleting its files.
_ENGINE_EXIT_SECONDS = 10.0
_NOT_ANSWERING = Text(
    "omnia-llm started but does not answer with its key. Show log says why.",
    "omnia-llm đã khởi động nhưng không trả lời với key của nó. Xem log để biết lý do.",
)
_UNEXPECTED = Text(
    "Something unexpected went wrong — see the Omnia log.",
    "Đã có lỗi ngoài dự kiến — xem log của Omnia.",
)

#: States in which an operation is in flight: :meth:`status` reports them as they are.
_BUSY = frozenset(
    {
        SetupState.INSTALLING,
        SetupState.STARTING,
        SetupState.STOPPING,
        SetupState.RESTARTING,
        SetupState.SWITCHING,
        SetupState.UNINSTALLING,
    }
)

_OURS, _UNAUTHORIZED, _OTHER = "ours", "unauthorized", "other"


@dataclass(frozen=True)
class RuntimeStatus:
    """What the row shows. ``address`` and ``key`` are filled only while RUNNING."""

    state: SetupState
    allowed: frozenset[str]
    desired: str
    mode: str
    model: str
    port: int
    failure: Failure | None = None
    notice: Text = NO_TEXT
    progress: InstallProgress | None = None
    address: str = ""
    key: str = ""
    platform: str = ""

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
            "mode": self.mode,
            "model": self.model,
            "port": self.port,
            "address": self.address,
            "key": self.key,
            "platform": self.platform,
            "progress": progress,
            "failure": failure,
            "notice": tr(self.notice),
        }


class OmniaLlmRuntime:
    """omnia-llm as Omnia's managed local runtime (ADR-049); also its :class:`RuntimeWaker`."""

    def __init__(
        self,
        repo: ConfigRepository,
        manager: NativeRuntimeManager | None = None,
        *,
        http: HttpClient | None = None,
        ports: LoopbackPorts | None = None,
        cli: OmniaLlmCli | None = None,
        installer: OmniaLlmInstaller | None = None,
        leftover: LeftoverEngine | None = None,
        new_token: Callable[[], str] | None = None,
    ) -> None:
        """Initialise the runtime facade.

        Args:
            repo: The profile's config repository (``machine.toml`` and the endpoint).
            manager: The native-runtime manager; the process-wide one by default (resolved on
                first use, so building this never touches Anki's paths).
            http: Client for the gateway's health checks (loopback: short, no retry).
            ports, cli, installer, leftover: The collaborators, injected by tests.
            new_token: Makes a new access key (``secrets.token_urlsafe(32)``).
        """
        self._repo = repo
        self._manager_override = manager
        self._http = http or UrllibHttpClient(
            timeout=5, retry=RetryPolicy(max_attempts=1)
        )
        self._ports = ports or LoopbackPorts()
        self._cli_override = cli
        self._installer_override = installer
        self._leftover_override = leftover
        self._new_token = new_token or (lambda: secrets.token_urlsafe(32))
        self._state_lock = threading.Lock()
        self._op_lock = threading.Lock()
        self._setup: OmniaLlmSetup | None = None
        self._progress: InstallProgress | None = None
        self._cancel = threading.Event()
        # A key adopted by omnia-llm but not yet in the secrets store: the start that would have
        # registered it failed. Kept for this session only, so a retry does not rotate the key.
        self._pending_token = ""

    # --- collaborators --------------------------------------------------------------
    def bind(self, repo: ConfigRepository) -> None:
        """Read and write through ``repo`` from now on (a profile was opened)."""
        self._repo = repo

    @property
    def _manager(self) -> NativeRuntimeManager:
        return self._manager_override or default_manager()

    @property
    def _cli(self) -> OmniaLlmCli:
        return self._cli_override or OmniaLlmCli(self._manager)

    @property
    def _installer(self) -> OmniaLlmInstaller:
        return self._installer_override or OmniaLlmInstaller(self._manager, self._cli)

    @property
    def _leftover(self) -> LeftoverEngine:
        return self._leftover_override or LeftoverEngine(
            self._manager.home_dir(SPEC), SubprocessRunner()
        )

    def _settings(self) -> OmniaLlmSettings:
        return OmniaLlmSettings(self._repo)

    def _link(self) -> OmniaLlmEndpointLink:
        return OmniaLlmEndpointLink(self._repo)

    # --- reading ----------------------------------------------------------------------
    def status(self) -> RuntimeStatus:
        """The row's state, read-only: never starts, stops or restarts anything."""
        choice = self._settings().read()
        listening = self._listening(choice.port)
        with self._state_lock:
            setup = self._reconciled(choice, listening)
            state = setup.state()
            failure, notice, allowed = setup.failure, setup.notice, setup.allowed()
            progress = self._progress if state in _BUSY else None
        running = state is SetupState.RUNNING
        return RuntimeStatus(
            state=state,
            allowed=allowed,
            desired=choice.desired,
            mode=choice.mode,
            model=choice.model,
            port=choice.port,
            failure=failure,
            notice=notice,
            progress=progress,
            address=self._address(choice.port) if running else "",
            key=self._link().token() if running else "",
            platform=f"{platform.system()} {platform.machine()}".strip(),
        )

    def endpoint(self) -> tuple[str, str] | None:
        """``(address, key)`` while RUNNING, else None."""
        status = self.status()
        if status.state is not SetupState.RUNNING:
            return None
        return status.address, status.key

    def log_text(self, max_lines: int = 120) -> str:
        """The last lines of the gateway's log and the model's, the key masked in both."""
        keys = [self._link().token(), self._pending_token]
        parts: list[str] = []
        gateway = self._manager.log(SPEC)
        if gateway is not None:
            parts.append(f"== gateway ==\n{gateway.tail(max_lines, secrets=keys)}")
        model = self._settings().read().model
        if model and Path(model).name == model:
            log = self._manager.home_dir(SPEC) / "state" / "logs" / f"{model}.log"
            parts.append(
                f"== {model} ==\n{RuntimeLog(log).tail(max_lines, secrets=keys)}"
            )
        return "\n\n".join(parts)

    def capabilities(self) -> ServerCapabilities:
        """This machine's modes and models, from the installed CLI (no server needed).

        Under the op lock, so an Uninstall cannot remove the venv beneath the command; taken
        without waiting, so the GPU row says "busy" instead of waiting out a long install.

        Raises:
            ProviderError: The runtime is not installed, another operation is running, or the
                command failed.
        """
        if not self._op_lock.acquire(blocking=False):
            raise ProviderError(
                Text(
                    "omnia-llm is busy — try again in a moment.",
                    "omnia-llm đang bận — hãy thử lại sau giây lát.",
                )
            )
        try:
            return self._cli.capabilities()
        finally:
            self._op_lock.release()

    # --- the learner's actions ----------------------------------------------------------
    def install(self) -> RuntimeStatus:
        """Install, set up CPU mode, serve, and register the endpoint (minutes; off-thread)."""
        self._cancel.clear()
        self._apply("install")
        self._set_progress(InstallProgress("setup"))
        with self._op_lock:
            try:
                choice = self._settings().read()
                token = self._new_token()
                report = self._installer.install(
                    token=token,
                    port=choice.port or self._ports.pick(),
                    feedback=self._set_progress,
                    cancelled=self._cancel.is_set,
                )
            except (InstallCancelledError, DownloadCancelledError):
                # Partial files go with the venv: the next Install starts clean.
                self._manager.uninstall(SPEC)
                self._set_progress(None)
                self._apply("cancel")
                return self.status()
            # Boundary: this runs on a thread of its own; any failure becomes the row's.
            except Exception as exc:
                step = self._step()
                self._set_progress(None)
                self._fail("install_failed", step, exc)
                return self.status()
            settings = self._settings()
            settings.remember(port=report.port, mode="cpu", model=report.model)
            settings.set_desired(RUNNING)
            self._pending_token = token
            self._apply("install_ok")
            self._start_locked()
        return self.status()

    def cancel(self) -> None:
        """Ask a running install to stop; it removes what it fetched and returns."""
        with self._state_lock:
            if "cancel" not in self._ensure_setup().allowed():
                raise InvalidTransition("there is no install to cancel")
        self._cancel.set()

    def restart(self) -> RuntimeStatus:
        """Start the gateway again (or for the first time since a Stop); ``desired = running``."""
        target = self._apply("restart")
        self._settings().set_desired(RUNNING)
        with self._op_lock:
            if target is SetupState.RESTARTING:
                self._manager.stop(SPEC)
                self._apply("relaunch")
            self._start_locked()
        return self.status()

    def stop(self) -> RuntimeStatus:
        """The learner's Stop — the only thing that writes ``desired = stopped``."""
        target = self._apply("stop")
        self._settings().set_desired(STOPPED)
        with self._op_lock:
            self._manager.stop(SPEC)
            if target is SetupState.STOPPING:
                self._apply("stopped")
        return self.status()

    def switch(self, mode: str, model: str = "") -> RuntimeStatus:
        """Change the mode (CPU/GPU) or the model, then restart in it.

        A mode this machine cannot run, or a download that fails, is refused with its reason
        and leaves the runtime as it was.
        """
        self._apply("switch")
        with self._op_lock:
            try:
                report = self._installer.switch(
                    mode=mode,
                    model=model,
                    port=self._settings().read().port or self._ports.pick(),
                    feedback=self._set_progress,
                )
            # Boundary: a refusal of any kind keeps the runtime as it was, with the reason.
            except Exception as exc:
                self._set_progress(None)
                self._apply("switch_refused", reason=self._reason_of(exc))
                return self.status()
            self._settings().remember(mode=report.mode, model=report.model)
            self._apply("switched")
            self._manager.stop(SPEC)
            self._apply("relaunch")
            self._start_locked()
        return self.status()

    def new_key(self) -> RuntimeStatus:
        """Replace the key: revoke the old one, adopt a new one, update the endpoint.

        Other programs using the old key get 401 from now on.

        Raises:
            InvalidTransition: The gateway is not running.
            ProviderError: omnia-llm refused the new key.
        """
        with self._state_lock:
            if "new_key" not in self._ensure_setup().allowed():
                raise InvalidTransition("a new key needs a running omnia-llm")
        with self._op_lock:
            token = self._new_token()
            self._installer.replace_token(token)
            choice = self._settings().read()
            self._link().link(
                base_url=self._address(choice.port), token=token, model=choice.model
            )
            self._pending_token = ""
        return self.status()

    def uninstall(self) -> RuntimeStatus:
        """Stop the gateway and remove the venv and home; the endpoint stays, answering
        "not installed".

        The engine is waited for in between (:meth:`LeftoverEngine.released`): on Windows it
        outlives the stop for a moment, holding its binary and DLLs. Files that still could not
        be deleted are reported under the row, not passed off as a clean removal.
        """
        self._apply("uninstall")
        with self._op_lock:
            self._manager.stop(SPEC)
            if not self._leftover.released(within=_ENGINE_EXIT_SECONDS):
                _logger.warning(
                    "omnia_llm: the engine port is still held; deleting anyway"
                )
            left = self._manager.uninstall(SPEC)
            self._settings().set_desired("")
            self._pending_token = ""
            notice = NO_TEXT
            if left:
                notice = _LEFT_BEHIND.format(
                    count=len(left), folder=self._manager.venv_dir(SPEC)
                )
            self._apply("uninstalled", reason=notice)
        return self.status()

    # --- requests and the profile -------------------------------------------------------
    def wake(self) -> None:
        """Make sure the gateway runs before a request (the hub's waker, ADR-049).

        Raises:
            ProviderError: Not installed; stopped by the learner ("press Restart"); or it did
                not start (the reason).
        """
        choice = self._settings().read()
        self._require_wakeable(choice)
        if self._listening(choice.port):
            return
        with self._op_lock:
            # Again, under the lock: a Stop, or another request's start, may have landed.
            choice = self._settings().read()
            self._require_wakeable(choice)
            if self._listening(choice.port):
                return
            with self._state_lock:
                setup = self._reconciled(choice, False)
                if setup.state() is SetupState.STOPPED:
                    raise ProviderError(STOPPED_MESSAGE)
                if not setup.can("wake"):
                    raise ProviderError(
                        Text(
                            "omnia-llm is busy ({state}) — try again in a moment.",
                            "omnia-llm đang bận ({state}) — hãy thử lại sau giây lát.",
                        ).format(state=setup.state().value)
                    )
                setup.apply("wake")
            if not self._start_locked():
                with self._state_lock:
                    failure = self._ensure_setup().failure
                raise ProviderError(failure.reason if failure else _NOT_ANSWERING)

    def resume(self) -> None:
        """At profile open: start the gateway in the background if it is meant to run."""
        choice = self._settings().read()
        if (
            choice.desired != RUNNING
            or not self._manager.is_installed(SPEC)
            or self._listening(choice.port)
        ):
            return
        in_background(self._wake_quietly, "omnia-llm start")

    def _wake_quietly(self) -> None:
        try:
            self.wake()
        except ProviderError:
            _logger.info("omnia_llm: the start at profile open did not succeed")

    # --- internals --------------------------------------------------------------------
    def _require_wakeable(self, choice: OmniaLlmChoice) -> None:
        if not choice.desired or not self._manager.is_installed(SPEC):
            raise ProviderError(NOT_INSTALLED_MESSAGE)
        if choice.desired == STOPPED:
            raise ProviderError(STOPPED_MESSAGE)

    def _start_locked(self) -> bool:
        """Serve, check, register (the state is STARTING; the op lock is held)."""
        self._set_progress(InstallProgress("starting"))
        try:
            self._serve()
        # Boundary: the state machine records any failure, which is what the row shows.
        except Exception as exc:
            self._fail("start_failed", "starting", exc)
            return False
        finally:
            self._set_progress(None)
        self._apply("healthy")
        return True

    def _serve(self) -> None:
        settings = self._settings()
        choice = settings.read()
        port = choice.port or self._ports.pick()
        if port != choice.port:
            settings.remember(port=port)
        # The key adopted last wins: after a reinstall the endpoint still holds the old key
        # (Uninstall keeps it), while the new home only knows the one just adopted.
        token = self._pending_token or self._link().token()
        if not token:
            token = self._new_token()
            self._installer.replace_token(token)
            self._pending_token = token
        if self._listening(port):
            # Another Anki's gateway, or one this Anki lost track of: same home, same key.
            if self._answers(port, token):
                self._register(port, token, choice.model)
                return
            # Something else holds the port: this machine's gateway moves to a free one.
            port = self._ports.pick()
            settings.remember(port=port)
        leftover = self._leftover
        if leftover.present() and not leftover.clear():
            # An engine we may not stop holds its port: init hands the engine a new one.
            self._installer.reinit(mode=choice.mode, model=choice.model, port=port)
        self._manager.ensure_running(SPEC, extra={"mode": choice.mode}, port=port)
        if not self._answers(port, token):
            raise ProviderError(_NOT_ANSWERING)
        self._register(port, token, choice.model)

    def _answers(self, port: int, token: str) -> bool:
        """Whether the gateway on ``port`` is omnia-llm and takes ``token``.

        A 401 means it does not hold our key (a home re-created, a key revoked by hand): the
        key is adopted again and asked once more. Two failed attempts at most, far below
        omnia-llm's lockout of ten.
        """
        verdict = self._health(port, token)
        if verdict == _UNAUTHORIZED:
            self._installer.replace_token(token)
            verdict = self._health(port, token)
        return verdict == _OURS

    def _health(self, port: int, token: str) -> str:
        root = f"http://{SPEC.host}:{port}"
        try:
            health = self._http.get_json(f"{root}/health")
        except ProviderError:
            return _OTHER
        if not isinstance(health, dict) or health.get("ok") is not True:
            return _OTHER
        try:
            self._http.get_json(
                f"{root}/v1/models", headers={"Authorization": f"Bearer {token}"}
            )
        except ProviderError as exc:
            return _UNAUTHORIZED if exc.status_code == 401 else _OTHER
        return _OURS

    def _register(self, port: int, token: str, model: str) -> None:
        self._link().link(base_url=self._address(port), token=token, model=model)
        self._pending_token = ""

    def _listening(self, port: int) -> bool:
        return self._ports.listening(port)

    @staticmethod
    def _address(port: int) -> str:
        return f"http://{SPEC.host}:{port}/v1"

    def _apply(self, event: str, **detail: Any) -> SetupState:
        with self._state_lock:
            return self._ensure_setup().apply(event, **detail)

    def _fail(self, event: str, step: str, exc: Exception) -> None:
        self._apply(event, step=step, reason=self._reason_of(exc))

    @staticmethod
    def _reason_of(exc: Exception) -> Text:
        if isinstance(exc, ProviderError):
            reason = text_of(exc)
            if isinstance(reason, Text):
                return reason
            # omnia-llm's or the manager's own words, passed on as they are.
            return Text(reason, reason)  # i18n: keep
        _logger.exception("omnia_llm: unexpected failure")
        return _UNEXPECTED

    def _set_progress(self, progress: InstallProgress | None) -> None:
        with self._state_lock:
            self._progress = progress

    def _step(self) -> str:
        with self._state_lock:
            return self._progress.step if self._progress else ""

    def _ensure_setup(self) -> OmniaLlmSetup:
        """The state machine, resolved from disk the first time (``_state_lock`` held)."""
        if self._setup is None:
            choice = self._settings().read()
            self._setup = OmniaLlmSetup(
                self._resolved(choice, self._listening(choice.port))
            )
        return self._setup

    def _reconciled(self, choice: OmniaLlmChoice, listening: bool) -> OmniaLlmSetup:
        """The state machine, brought in line with what is on disk and on the port.

        Read-only towards the process: a gateway that died is recorded as crashed, one another
        Anki started is recorded as running, and nothing is started or stopped.
        """
        if self._setup is None:
            self._setup = OmniaLlmSetup(self._resolved(choice, listening))
            return self._setup
        setup = self._setup
        state = setup.state()
        if state in _BUSY:
            return setup
        installed = bool(choice.desired) and self._manager.is_installed(SPEC)
        failed_install = setup.failure is not None and setup.failure.phase == "install"
        if (installed and state is SetupState.NOT_INSTALLED) or (
            not installed
            and state is not SetupState.NOT_INSTALLED
            and not failed_install
        ):
            self._setup = OmniaLlmSetup(self._resolved(choice, listening))
        elif state is SetupState.RUNNING and not listening:
            setup.apply("crashed", step="run", reason=_CRASHED)
        elif listening and setup.can("found_running"):
            setup.apply("found_running")
        return self._setup

    def _resolved(self, choice: OmniaLlmChoice, listening: bool) -> SetupState:
        """The state a fresh Anki finds the runtime in."""
        if not choice.desired or not self._manager.is_installed(SPEC):
            return SetupState.NOT_INSTALLED
        if choice.desired == STOPPED:
            return SetupState.STOPPED
        return SetupState.RUNNING if listening else SetupState.IDLE


def in_background(action: Callable[[], object], name: str) -> threading.Thread:
    """Run ``action`` on a daemon thread of its own and return the thread.

    Not a ``QueryOp``: an install runs for minutes, and a long ``QueryOp`` puts Anki's modal
    progress window over the row whose Cancel button the learner needs (ADR-045's precedent).
    """
    thread = threading.Thread(target=action, name=name, daemon=True)
    thread.start()
    return thread


_runtime: OmniaLlmRuntime | None = None
_runtime_guard = threading.Lock()


def default_runtime(repo: ConfigRepository) -> OmniaLlmRuntime:
    """The process-wide runtime, bound to ``repo`` (the open profile's repository).

    One per process for the same reason as ``default_manager``: two would each own a state
    machine and an op lock, and an install in one would be invisible to a request's start in
    the other.
    """
    global _runtime
    with _runtime_guard:
        if _runtime is None:
            _runtime = OmniaLlmRuntime(repo)
        else:
            _runtime.bind(repo)
        return _runtime


def activate(repo: ConfigRepository) -> OmniaLlmRuntime:
    """At profile open: bind the runtime, make it the endpoint's waker, start it if meant to."""
    runtime = default_runtime(repo)
    register_runtime_waker(NAME, runtime)
    runtime.resume()
    return runtime

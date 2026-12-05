"""The omnia-infer runtime facade: status, install, Restart, Stop, New key, uninstall, wake.

One :class:`OmniaInferRuntime` per Anki process (:func:`default_runtime`), shared by the AI
settings row, the endpoint's card in Keys, the provider hub's waker and the profile-open hook, so
an install in flight, the row's state and a request's start are one story, not four.

**Install fetches no model (ADR-049, amended).** It builds the venv, writes a home in CPU mode
with no model, adopts the key, serves and registers the endpoint. The learner then picks the
mode and the models on that endpoint's card in Keys, where the running server fetches and loads
them itself (its setup API): the same path as for a remote omnia-infer.

**omnia-llm 0.3 (ADR-010).** An install left by omnia-llm is moved over by Install, or by itself
at profile open when the learner had it running or stopped (:meth:`migrate`): its downloads,
key and port are kept (:class:`~.tools.LegacyOmniaLlmMigration`).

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
as long as it takes (an install downloads a Python and a package), so callers run them off the Qt thread
(:func:`in_background`). Two locks: ``_state_lock`` guards the state machine and is held only for
an instant, so :meth:`status` never waits; ``_op_lock`` serialises everything that touches the
process or the home, so a request's start waits for an install's start instead of racing it.

**The key.** Generated here (``secrets.token_urlsafe``), handed to omnia-infer on stdin only, and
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
from omnia.core.runtime.folder_remover import FolderRemover
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    SubprocessRunner,
    default_manager,
)
from omnia.core.runtime.omnia_infer.endpoint_link import OmniaInferEndpointLink
from omnia.core.runtime.omnia_infer.settings import (
    RUNNING,
    STOPPED,
    OmniaInferChoice,
    OmniaInferSettings,
)
from omnia.core.runtime.omnia_infer.setup_state import (
    NO_TEXT,
    Failure,
    InvalidTransition,
    OmniaInferSetup,
    SetupState,
)
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME, SPEC
from omnia.core.runtime.omnia_infer.tools import (
    STEP_LABELS,
    InitReport,
    InstallCancelledError,
    InstallProgress,
    LeftoverEngine,
    LegacyOmniaLlmMigration,
    LoopbackPorts,
    OmniaInferCli,
    OmniaInferInstaller,
)
from omnia.core.runtime.runtime_log import RuntimeLog
from omnia.core.runtime.wakers import register_runtime_waker

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

#: What a request to a runtime the learner stopped is told (ADR-049).
STOPPED_MESSAGE = Text(
    "omnia-infer is stopped — press Restart in AI settings → Native runtimes.",
    "omnia-infer đang dừng — hãy bấm Khởi động lại trong Cài đặt AI → Runtime cục bộ.",
)
#: What a request to the endpoint of a runtime that is not (or no longer) installed is told.
NOT_INSTALLED_MESSAGE = Text(
    "omnia-infer is not installed — install it in AI settings → Native runtimes.",
    "omnia-infer chưa được cài — hãy cài trong Cài đặt AI → Runtime cục bộ.",
)
_CRASHED = Text(
    "omnia-infer stopped unexpectedly. Show log says why; Restart starts it again.",
    "omnia-infer đã dừng bất ngờ. Xem log để biết lý do; bấm Khởi động lại để chạy lại.",
)
_UNSAVED = Text(
    "Done, but the setting could not be saved ({error}): it may come back when Anki opens.",
    "Đã xong, nhưng không lưu được thiết lập ({error}): nó có thể quay lại khi Anki mở.",
)
_OLD_STILL_RUNNING = Text(
    "omnia-llm is still running on this computer (another Anki, or one left after a crash): "
    "close it, then press Install again.",
    "omnia-llm vẫn đang chạy trên máy tính này (một Anki khác, hoặc còn sót sau khi bị sập): "
    "hãy đóng nó, rồi bấm Cài lại.",
)
_MOVE_UNFINISHED = Text(
    "Not uninstalled: an unfinished move from omnia-llm keeps your downloaded models in "
    "omnia-infer's folder, and they could not be put back (a file is still in use). Close what "
    "uses them and try again, or press Install to finish the move.",
    "Chưa gỡ cài đặt: việc chuyển từ omnia-llm còn dang dở nên các model bạn đã tải vẫn nằm "
    "trong thư mục của omnia-infer, và chưa trả về được (một tệp vẫn đang được dùng). Hãy đóng "
    "chương trình đang dùng chúng rồi thử lại, hoặc bấm Cài đặt để chuyển nốt.",
)
#: How long an uninstall waits for the engine to let its port go before deleting its files.
_ENGINE_EXIT_SECONDS = 10.0
_NOT_ANSWERING = Text(
    "omnia-infer started but does not answer with its key. Show log says why.",
    "omnia-infer đã khởi động nhưng không trả lời với key của nó. Xem log để biết lý do.",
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
            "port": self.port,
            "address": self.address,
            "key": self.key,
            "platform": self.platform,
            "progress": progress,
            "failure": failure,
            "notice": tr(self.notice),
        }


class OmniaInferRuntime:
    """omnia-infer as Omnia's managed local runtime (ADR-049); also its :class:`RuntimeWaker`."""

    def __init__(
        self,
        repo: ConfigRepository,
        manager: NativeRuntimeManager | None = None,
        *,
        http: HttpClient | None = None,
        ports: LoopbackPorts | None = None,
        cli: OmniaInferCli | None = None,
        installer: OmniaInferInstaller | None = None,
        leftover: LeftoverEngine | None = None,
        migration: LegacyOmniaLlmMigration | None = None,
        new_token: Callable[[], str] | None = None,
    ) -> None:
        """Initialise the runtime facade.

        Args:
            repo: The profile's config repository (``machine.toml`` and the endpoint).
            manager: The native-runtime manager; the process-wide one by default (resolved on
                first use, so building this never touches Anki's paths).
            http: Client for the gateway's health checks (loopback: short, no retry).
            ports, cli, installer, leftover, migration: The collaborators, injected by tests.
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
        self._migration_override = migration
        self._new_token = new_token or (lambda: secrets.token_urlsafe(32))
        self._state_lock = threading.Lock()
        self._op_lock = threading.Lock()
        self._setup: OmniaInferSetup | None = None
        self._progress: InstallProgress | None = None
        self._cancel = threading.Event()
        # A key adopted by omnia-infer but not yet in the secrets store: the start that would have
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
    def _cli(self) -> OmniaInferCli:
        return self._cli_override or OmniaInferCli(self._manager)

    @property
    def _installer(self) -> OmniaInferInstaller:
        return self._installer_override or OmniaInferInstaller(self._manager, self._cli)

    @property
    def _leftover(self) -> LeftoverEngine:
        return self._leftover_override or LeftoverEngine(
            self._manager.home_dir(SPEC), SubprocessRunner()
        )

    @property
    def _migration(self) -> LegacyOmniaLlmMigration:
        return self._migration_override or LegacyOmniaLlmMigration(
            self._manager, self._installer, self._cli
        )

    def _settings(self) -> OmniaInferSettings:
        return OmniaInferSettings(self._repo)

    def _link(self) -> OmniaInferEndpointLink:
        return OmniaInferEndpointLink(self._repo)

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
        """The last lines of the gateway's log and of the two models logged last, the key
        masked in all of them."""
        keys = [self._link().token(), self._pending_token]
        parts: list[str] = []
        gateway = self._manager.log(SPEC)
        if gateway is not None:
            parts.append(f"== gateway ==\n{gateway.tail(max_lines, secrets=keys)}")
        for log in self._model_logs(2):
            parts.append(
                f"== {log.stem} ==\n{RuntimeLog(log).tail(max_lines, secrets=keys)}"
            )
        return "\n\n".join(parts)

    def _model_logs(self, count: int) -> list[Path]:
        """The ``count`` most recently written model logs (``home/state/logs/*.log``)."""
        folder = self._manager.home_dir(SPEC) / "state" / "logs"
        try:
            logs = [path for path in folder.glob("*.log") if path.is_file()]
            logs.sort(key=lambda path: path.stat().st_mtime, reverse=True)
        except OSError:
            return []
        return logs[:count]

    # --- the learner's actions ----------------------------------------------------------
    def install(self, *, serve: bool = True) -> RuntimeStatus:
        """Install, set up CPU mode with no model, serve, register the endpoint (off-thread).

        An install omnia-llm 0.3 left on this computer is moved over instead, its downloads,
        key and mode kept. ``serve=False`` (a move at profile open while the learner had it
        stopped) ends in STOPPED instead of starting it.
        """
        self._cancel.clear()
        self._apply("install")
        self._set_progress(InstallProgress("setup"))
        with self._op_lock:
            try:
                report, token, notice = self._install_or_move()
                # Inside the boundary: a config that cannot be written (a full disk, a locked
                # machine.toml) fails the install instead of leaving the row installing.
                settings = self._settings()
                settings.remember(port=report.port)
                settings.set_desired(RUNNING if serve else STOPPED)
            except (InstallCancelledError, DownloadCancelledError):
                # Partial files go with the venv: the next Install starts clean — unless a
                # move from omnia-llm is to be finished, whose files the venv now keeps.
                if not self._migration.needed():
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
            self._set_progress(None)
            self._pending_token = token
            if not serve:
                self._apply("installed_stopped", reason=notice)
                return self.status()
            self._apply("install_ok", reason=notice)
            self._start_locked()
        return self.status()

    def _install_or_move(self) -> tuple[InitReport, str, Text]:
        """The model-free install, or the move from omnia-llm: its report, key and notice."""
        choice = self._settings().read()
        port = choice.port or self._ports.pick()
        migration = self._migration
        if not migration.needed():
            token = self._new_token()
            report = self._installer.install(
                token=token,
                port=port,
                feedback=self._set_progress,
                cancelled=self._cancel.is_set,
            )
            return report, token, NO_TEXT
        if self._listening(choice.port):
            # omnia-llm still serves from those files (another Anki, or one a crash left):
            # moving them now would pull them out from under it.
            raise ProviderError(_OLD_STILL_RUNNING)
        # The key the endpoint already holds: other programs given it keep working.
        token = self._link().token() or self._new_token()
        report, left = migration.run(
            token=token,
            port=port,
            mode=choice.mode,
            model=choice.model,
            feedback=self._set_progress,
            cancelled=self._cancel.is_set,
        )
        notice = FolderRemover.notice(left, migration.legacy_dir()) if left else NO_TEXT
        return report, token, notice

    def migrate(self) -> None:
        """At profile open: move omnia-llm 0.3's install over if the learner kept it.

        Only when they had it running or stopped (an unfinished 0.3 install waits for their
        Install). Postponed while its port answers: another Anki's old gateway is using its
        files. Runs for minutes (a package install): call it off the Qt thread.
        """
        choice = self._settings().read()
        if choice.desired not in (RUNNING, STOPPED) or not self._migration.needed():
            return
        if self._listening(choice.port):
            _logger.info("omnia_infer: omnia-llm still answers; its move is postponed")
            return
        self.install(serve=choice.desired == RUNNING)

    def cancel(self) -> None:
        """Ask a running install to stop; it removes what it fetched and returns."""
        with self._state_lock:
            if "cancel" not in self._ensure_setup().allowed():
                raise InvalidTransition("there is no install to cancel")
        self._cancel.set()

    def restart(self) -> RuntimeStatus:
        """Start the gateway again (or for the first time since a Stop); ``desired = running``."""
        target = self._apply("restart")
        self._write_desired(RUNNING)
        with self._op_lock:
            if target is SetupState.RESTARTING:
                self._manager.stop(SPEC)
                self._apply("relaunch")
            self._start_locked()
        return self.status()

    def stop(self) -> RuntimeStatus:
        """The learner's Stop — the only thing that writes ``desired = stopped``."""
        target = self._apply("stop")
        self._write_desired(STOPPED)
        with self._op_lock:
            self._manager.stop(SPEC)
            if target is SetupState.STOPPING:
                self._apply("stopped")
        return self.status()

    def new_key(self) -> RuntimeStatus:
        """Replace the key: revoke the old one, adopt a new one, update the endpoint.

        Other programs using the old key get 401 from now on.

        Raises:
            InvalidTransition: The gateway is not running.
            ProviderError: omnia-infer refused the new key.
        """
        with self._state_lock:
            if "new_key" not in self._ensure_setup().allowed():
                raise InvalidTransition("a new key needs a running omnia-infer")
        with self._op_lock:
            token = self._new_token()
            self._installer.replace_token(token)
            choice = self._settings().read()
            self._link().link(base_url=self._address(choice.port), token=token)
            self._pending_token = ""
        return self.status()

    def uninstall(self) -> RuntimeStatus:
        """Stop the gateway and remove the venv and home; the endpoint stays, answering
        "not installed".

        An unfinished move from omnia-llm puts its folders back into the old venv first; when
        one cannot go back, nothing is deleted (FAILED, with the reason).

        The engine is waited for in between (:meth:`LeftoverEngine.released`): on Windows it
        outlives the stop for a moment, holding its binary and DLLs. Files that still could not
        be deleted are reported under the row, not passed off as a clean removal.
        """
        self._apply("uninstall")
        with self._op_lock:
            try:
                self._manager.stop(SPEC)
                if not self._leftover.released(within=_ENGINE_EXIT_SECONDS):
                    _logger.warning(
                        "omnia_infer: the engine port is still held; deleting anyway"
                    )
                if not self._migration.put_back_unfinished():
                    # The learner's models live only in the new home: never deleted with it.
                    self._apply(
                        "uninstall_refused", step="moving", reason=_MOVE_UNFINISHED
                    )
                    return self.status()
                left = self._manager.uninstall(SPEC)
            # Boundary: this runs on a thread of its own; the row never stays without buttons.
            except Exception as exc:
                self._fail("uninstall_refused", "", exc)
                return self.status()
            unwritten = self._write_desired("")
            self._pending_token = ""
            notice = unwritten
            if left:
                notice = FolderRemover.notice(left, self._manager.venv_dir(SPEC))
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
                            "omnia-infer is busy ({state}) — try again in a moment.",
                            "omnia-infer đang bận ({state}) — hãy thử lại sau giây lát.",
                        ).format(state=setup.state().value)
                    )
                setup.apply("wake")
            if not self._start_locked():
                with self._state_lock:
                    failure = self._ensure_setup().failure
                raise ProviderError(failure.reason if failure else _NOT_ANSWERING)

    def needs_move(self) -> bool:
        """Whether an omnia-llm 0.3 install the learner kept waits to be moved over."""
        desired = self._settings().read().desired
        return desired in (RUNNING, STOPPED) and self._migration.needed()

    def resume(self) -> None:
        """At profile open: start the gateway in the background if it is meant to run."""
        choice = self._settings().read()
        if (
            choice.desired != RUNNING
            or not self._installed()
            or self._listening(choice.port)
        ):
            return
        in_background(self._wake_quietly, "omnia-infer start")

    def _wake_quietly(self) -> None:
        try:
            self.wake()
        except ProviderError:
            _logger.info("omnia_infer: the start at profile open did not succeed")

    # --- internals --------------------------------------------------------------------
    def _require_wakeable(self, choice: OmniaInferChoice) -> None:
        if not choice.desired or not self._installed():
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
                self._register(port, token)
                return
            # Something else holds the port: this machine's gateway moves to a free one.
            port = self._ports.pick()
            settings.remember(port=port)
        leftover = self._leftover
        if leftover.present() and not leftover.clear():
            # An engine we may not stop holds its port: init hands the engine a new one.
            self._installer.reinit(port=port)
        self._manager.ensure_running(SPEC, port=port)
        if not self._answers(port, token):
            raise ProviderError(_NOT_ANSWERING)
        self._register(port, token)

    def _answers(self, port: int, token: str) -> bool:
        """Whether the gateway on ``port`` is omnia-infer and takes ``token``.

        A 401 means it does not hold our key (a home re-created, a key revoked by hand): the
        key is adopted again and asked once more. Two failed attempts at most, far below
        omnia-infer's lockout of ten.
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

    def _register(self, port: int, token: str) -> None:
        # The models stay as they are: they are the learner's choice, made in Keys.
        self._link().link(base_url=self._address(port), token=token)
        self._pending_token = ""

    def _installed(self) -> bool:
        """Installed, and no move from omnia-llm left to finish (its home is not ready)."""
        return self._manager.is_installed(SPEC) and not self._migration.needed()

    def _write_desired(self, desired: str) -> Text:
        """Remember ``desired``; a config that cannot be written is said, never left to wedge
        the row in a busy state (its reason, else the empty pair)."""
        try:
            self._settings().set_desired(desired)
        # Boundary: a full disk or a locked machine.toml must not stop the lifecycle.
        except Exception as exc:
            _logger.warning(
                "omnia_infer: could not remember desired=%r: %s", desired, exc
            )
            return _UNSAVED.format(error=exc)
        return NO_TEXT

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
            # omnia-infer's or the manager's own words, passed on as they are.
            return Text(reason, reason)  # i18n: keep
        _logger.exception("omnia_infer: unexpected failure")
        return _UNEXPECTED

    def _set_progress(self, progress: InstallProgress | None) -> None:
        with self._state_lock:
            self._progress = progress

    def _step(self) -> str:
        with self._state_lock:
            return self._progress.step if self._progress else ""

    def _ensure_setup(self) -> OmniaInferSetup:
        """The state machine, resolved from disk the first time (``_state_lock`` held)."""
        if self._setup is None:
            choice = self._settings().read()
            self._setup = OmniaInferSetup(
                self._resolved(choice, self._listening(choice.port))
            )
        return self._setup

    def _reconciled(self, choice: OmniaInferChoice, listening: bool) -> OmniaInferSetup:
        """The state machine, brought in line with what is on disk and on the port.

        Read-only towards the process: a gateway that died is recorded as crashed, one another
        Anki started is recorded as running, and nothing is started or stopped.
        """
        if self._setup is None:
            self._setup = OmniaInferSetup(self._resolved(choice, listening))
            return self._setup
        setup = self._setup
        state = setup.state()
        if state in _BUSY:
            return setup
        installed = bool(choice.desired) and self._installed()
        failed_install = setup.failure is not None and setup.failure.phase == "install"
        if (installed and state is SetupState.NOT_INSTALLED) or (
            not installed
            and state is not SetupState.NOT_INSTALLED
            and not failed_install
        ):
            self._setup = OmniaInferSetup(self._resolved(choice, listening))
        elif state is SetupState.RUNNING and not listening:
            setup.apply("crashed", step="run", reason=_CRASHED)
        elif listening and setup.can("found_running"):
            setup.apply("found_running")
        return self._setup

    def _resolved(self, choice: OmniaInferChoice, listening: bool) -> SetupState:
        """The state a fresh Anki finds the runtime in."""
        if not choice.desired or not self._installed():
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


_runtime: OmniaInferRuntime | None = None
_runtime_guard = threading.Lock()


def default_runtime(repo: ConfigRepository) -> OmniaInferRuntime:
    """The process-wide runtime, bound to ``repo`` (the open profile's repository).

    One per process for the same reason as ``default_manager``: two would each own a state
    machine and an op lock, and an install in one would be invisible to a request's start in
    the other.
    """
    global _runtime
    with _runtime_guard:
        if _runtime is None:
            _runtime = OmniaInferRuntime(repo)
        else:
            _runtime.bind(repo)
        return _runtime


def activate(repo: ConfigRepository) -> OmniaInferRuntime:
    """At profile open: bind the runtime, make it the endpoint's waker, start it if meant to.

    The waker answers for both runtime names, so an endpoint omnia-llm 0.3 registered wakes the
    gateway before it is relinked. An omnia-llm install the learner kept is moved over in the
    background (then started, if it was running); otherwise the runtime resumes as left.
    """
    runtime = default_runtime(repo)
    register_runtime_waker(NAME, runtime)
    register_runtime_waker(LEGACY_NAME, runtime)
    try:
        OmniaInferEndpointLink(repo).migrate()
    # Boundary: profile open must go on; the endpoint is relinked at the next start anyway.
    except Exception:
        _logger.exception(
            "omnia_infer: could not bring omnia-llm's endpoint up to date"
        )
    if runtime.needs_move():
        in_background(runtime.migrate, "omnia-infer move")
    else:
        runtime.resume()
    return runtime

"""The omnia-infer runtime facade: its status, every action of its row (Update too), wake.

One :class:`OmniaInferRuntime` per Anki process (:func:`default_runtime`), shared by the AI
settings row, the Keys card, the hub's waker and the profile-open hook: one story, not four.

**Install fetches no model and adds no endpoint (ADR-061, ADR-068):** it builds the venv and a
model-free home, adopts the key and serves; models are prepared on Native runtimes and picked
for an endpoint added in Keys (``/admin``), as for a remote omnia-infer, and an endpoint at its
address is woken before each call (:meth:`serves`). Install, or the profile opening, moves
omnia-llm 0.3 over with its downloads, key and port (:meth:`migrate`, ADR-010).

**The lifecycle rule (ADR-049) is enforced here, nowhere else:**

* Only Stop writes ``desired = stopped``; only Install and Restart write ``running``. A
  request to a stopped runtime fails with "press Restart" and starts nothing.
* :meth:`status` (all opening AI settings or the row calls) never starts, stops or restarts.
* With ``desired = running`` and no gateway (Anki just opened, or it crashed), a request
  (:meth:`wake`) or the profile opening (:meth:`resume`) starts it; quitting Anki ends it
  (``--exit-with-stdin``, ``shutdown_all``) and writes nothing.

**Threads.** Every operation but :meth:`status`, :meth:`cancel` and :meth:`endpoint` blocks:
callers run them off the Qt thread (:func:`in_background`). The tracker's lock is held for an
instant; ``_op_lock`` serialises all that touches the process or the home (a start waits for an
install). :class:`~.gateway_probe.GatewayProbe` says whose a port is.

**The key** (``secrets.token_urlsafe``) reaches omnia-infer on stdin only and is kept only in
the secrets store (:class:`~.runtime_key.RuntimeKey`; an Uninstall leaves it), never logged or
on a command line, masked in the row's log. After every start and New key, the endpoints holding
it follow where it serves (:meth:`ServedEndpoints.follow`).

Pure, apart from the repository, manager and HTTP client it is handed: no ``aqt``/``anki``.
"""

from __future__ import annotations

import platform
import secrets
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.folder_remover import FolderRemover
from omnia.core.system.native_runtimes.omnia_infer.control.background import (
    in_background as in_background,
)
from omnia.core.system.native_runtimes.omnia_infer.control.gateway_probe import (
    GatewayProbe,
)
from omnia.core.system.native_runtimes.omnia_infer.control.logs import RuntimeLogs
from omnia.core.system.native_runtimes.omnia_infer.control.messages import (
    MOVE_UNFINISHED,
    NOT_ANSWERING,
    NOT_INSTALLED_MESSAGE,
    OLD_STILL_RUNNING,
    STOPPED_MESSAGE,
    UNSAVED,
)
from omnia.core.system.native_runtimes.omnia_infer.control.row_state import (
    BUSY,
    UPDATE_NEEDED,
    RuntimeStatus,
    SetupTracker,
    allowed_while_stale,
    resolved_state,
)
from omnia.core.system.native_runtimes.omnia_infer.install import (
    InitReport,
    InstallCancelledError,
    InstallProgress,
    LeftoverEngine,
    LegacyOmniaLlmMigration,
    LoopbackPorts,
    OmniaInferCli,
    OmniaInferInstaller,
)
from omnia.core.system.native_runtimes.omnia_infer.runtime_key import RuntimeKey
from omnia.core.system.native_runtimes.omnia_infer.served_endpoints import (
    ServedEndpoints,
)
from omnia.core.system.native_runtimes.omnia_infer.settings import (
    RUNNING,
    STOPPED,
    OmniaInferChoice,
    OmniaInferSettings,
)
from omnia.core.system.native_runtimes.omnia_infer.setup_state import (
    NO_TEXT,
    InvalidTransition,
    SetupState,
)
from omnia.core.system.native_runtimes.omnia_infer.spec import SPEC
from omnia.core.system.native_runtimes.venvs import (
    NativeRuntimeManager,
    SubprocessRunner,
    default_manager,
)
from omnia.core.system.network.pinned_download import DownloadCancelledError
from omnia.core.system.network.transport import (
    HttpClient,
    RetryPolicy,
    UrllibHttpClient,
)

if TYPE_CHECKING:
    from omnia.core.components.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

#: How long an uninstall waits for the engine to let its port go before deleting its files.
_ENGINE_EXIT_SECONDS = 10.0
#: The states in which the row shows no address: nothing is installed, or it is coming or going.
_UNADDRESSED = frozenset(
    {SetupState.NOT_INSTALLED, SetupState.INSTALLING, SetupState.UNINSTALLING}
)


class OmniaInferRuntime:
    """omnia-infer as Omnia's managed local runtime (ADR-049); also its :class:`ServingWaker`."""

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
        # The state machine (its lock held only for an instant) and the op lock (see above).
        self._state = SetupTracker(self._fresh_state)
        self._op_lock = threading.Lock()
        self._probe = GatewayProbe(
            self._http, lambda token: self._installer.replace_token(token)
        )
        self._cancel = threading.Event()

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

    def _key(self) -> RuntimeKey:
        return RuntimeKey(self._repo)

    def _served(self) -> ServedEndpoints:
        return ServedEndpoints(self._repo)

    # --- reading ----------------------------------------------------------------------
    def status(self) -> RuntimeStatus:
        """The row's state, read-only: never starts, stops or restarts anything."""
        choice = self._settings().read()
        listening = self._listening(choice.port)
        with self._state.lock:
            setup = self._state.reconciled(choice.desired, self._installed, listening)
            state = setup.state()
            failure, notice, allowed = setup.failure, setup.notice, setup.allowed()
            progress = self._state.progress if state in BUSY else None
        stale = state not in _UNADDRESSED and not self._manager.is_current(SPEC)
        failed_update = failure is not None and failure.phase == "update"
        allowed = allowed_while_stale(allowed, stale=stale, failed_update=failed_update)
        # Installed: the address it serves on and its key, to add it in Keys (ADR-068).
        address = "" if state in _UNADDRESSED else self._served().address()
        return RuntimeStatus(
            state=state,
            allowed=allowed,
            desired=choice.desired,
            port=choice.port,
            failure=failure,
            notice=notice,
            progress=progress,
            address=address,
            key=self._key().read() if address else "",
            platform=f"{platform.system()} {platform.machine()}".strip(),
            update_needed=stale and state is not SetupState.UPDATING,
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
        keys = [self._key().read()]
        return RuntimeLogs(self._manager).text(max_lines, secrets=keys)

    # --- the learner's actions ----------------------------------------------------------
    def install(self, *, serve: bool = True) -> RuntimeStatus:
        """Install, set up a home with no model and serve (off-thread); no endpoint is added.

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
                # Kept the moment it is adopted: the row shows it even if the first start fails.
                self._key().keep(token)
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
            # The key kept from an earlier install: an endpoint the learner added with it, and
            # any program given it, keep working after a reinstall.
            token = self._key().read() or self._new_token()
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
            raise ProviderError(OLD_STILL_RUNNING)
        # The key the old install was given: other programs given it keep working.
        token = self._key().read() or self._new_token()
        report, left = migration.run(
            token=token,
            port=port,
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
        with self._state.lock:
            if "cancel" not in self._state.ensure().allowed():
                raise InvalidTransition("there is no install to cancel")
        self._cancel.set()

    def update(self) -> RuntimeStatus:
        """Install this Omnia's omnia-infer over an older one, its home (models) kept."""
        self._apply("update")
        with self._op_lock:
            try:
                self._manager.stop(SPEC)
                if self._listening(self._settings().read().port):
                    # stop() spares a gateway it never started (another Anki's): leave its files.
                    raise ProviderError(OLD_STILL_RUNNING)
                if not self._leftover.released(within=_ENGINE_EXIT_SECONDS):
                    _logger.warning("omnia_infer: still held; updating anyway")
                self._installer.setup(self._set_progress, lambda: False)
                self._installer.reinit(port=self._settings().read().port)
            # Boundary: this runs on a thread of its own; any failure becomes the row's.
            except Exception as exc:
                self._fail("update_failed", self._step() or "setup", exc)
                return self.status()
            finally:
                self._set_progress(None)
            running = self._settings().read().desired == RUNNING
            self._apply("update_ok" if running else "updated_stopped")
            if running:
                self._start_locked()
        return self.status()

    def restart(self) -> RuntimeStatus:
        """Start the gateway again (or for the first time since a Stop); ``desired = running``."""
        if not self._installed():  # said before stale, as in _require_wakeable
            raise ProviderError(NOT_INSTALLED_MESSAGE)
        if not self._manager.is_current(SPEC):
            raise ProviderError(UPDATE_NEEDED)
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
        """Replace the key: revoke the old one, adopt a new one, keep it.

        The endpoints in Keys that reached the runtime with the old key are given the new one
        (:meth:`ServedEndpoints.follow`); other programs using the old key get 401 from now on.

        Raises:
            InvalidTransition: The gateway is not running.
            ProviderError: omnia-infer refused the new key.
        """
        with self._state.lock:
            if "new_key" not in self._state.ensure().allowed():
                raise InvalidTransition("a new key needs a running omnia-infer")
        with self._op_lock:
            before = self._key().read()
            token = self._new_token()
            self._installer.replace_token(token)
            self._register(self._settings().read().port, token, key_before=before)
        return self.status()

    def uninstall(self) -> RuntimeStatus:
        """Stop the gateway and remove the venv and home, and forget the port; the key stays for
        the next install, and an endpoint the learner added stays in Keys.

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
                        "uninstall_refused", step="moving", reason=MOVE_UNFINISHED
                    )
                    return self.status()
                left = self._manager.uninstall(SPEC)
            # Boundary: this runs on a thread of its own; the row never stays without buttons.
            except Exception as exc:
                self._fail("uninstall_refused", "", exc)
                return self.status()
            unwritten = self._write_desired("", forget_port=True)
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
            with self._state.lock:
                setup = self._state.reconciled(choice.desired, self._installed, False)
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
                with self._state.lock:
                    failure = self._state.ensure().failure
                raise ProviderError(failure.reason if failure else NOT_ANSWERING)

    def serves(self, base_url: str) -> bool:
        """Whether ``base_url`` is this runtime's address (the hub's question, ADR-068)."""
        return self._served().serves(base_url)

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
        if not self._manager.is_current(SPEC):
            raise ProviderError(UPDATE_NEEDED)

    def _start_locked(self) -> bool:
        """Serve, check, keep the key (the state is STARTING; the op lock is held)."""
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
        token = self._key().read()
        if not token:
            # The store lost it: a new one, kept as soon as it is adopted.
            token = self._new_token()
            self._installer.replace_token(token)
            self._key().keep(token)
        if self._listening(port):
            # Another Anki's gateway, or one this Anki lost track of: same home, same key.
            if self._probe.answers(port, token):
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
        if not self._probe.answers(port, token):
            raise ProviderError(NOT_ANSWERING)
        self._register(port, token)

    def _register(self, port: int, token: str, *, key_before: str = "") -> None:
        """Keep ``token``, and align the endpoints that hold the runtime's key with where it
        serves now (:meth:`ServedEndpoints.follow`; idempotent, after every start). No endpoint
        is added: the learner adds one in Keys (ADR-068)."""
        self._key().keep(token)
        self._served().follow(port=port, key=token, key_before=key_before)

    def _installed(self) -> bool:
        """Installed, and no move from omnia-llm left to finish (its home is not ready)."""
        return self._manager.is_installed(SPEC) and not self._migration.needed()

    def _write_desired(self, desired: str, *, forget_port: bool = False) -> Text:
        """Remember ``desired`` (and forget the port); a config that cannot be written is said,
        never left to wedge the row in a busy state (its reason, else the empty pair).
        """
        try:
            self._settings().set_desired(desired)
            if forget_port:
                self._settings().remember(port=0)
        # Boundary: a full disk or a locked machine.toml must not stop the lifecycle.
        except Exception as exc:
            _logger.warning(
                "omnia_infer: could not remember desired=%r: %s", desired, exc
            )
            return UNSAVED.format(error=exc)
        return NO_TEXT

    def _listening(self, port: int) -> bool:
        return self._ports.listening(port)

    def _apply(self, event: str, **detail: Any) -> SetupState:
        return self._state.apply(event, **detail)

    def _fail(self, event: str, step: str, exc: Exception) -> None:
        self._state.fail(event, step, exc)

    def _set_progress(self, progress: InstallProgress | None) -> None:
        self._state.set_progress(progress)

    def _step(self) -> str:
        return self._state.step()

    def _fresh_state(self) -> SetupState:
        """The state a fresh Anki finds the runtime in (the tracker's first read)."""
        choice = self._settings().read()
        return resolved_state(
            choice.desired, self._installed, self._listening(choice.port)
        )

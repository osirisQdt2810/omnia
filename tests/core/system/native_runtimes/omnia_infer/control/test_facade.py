"""The omnia-infer runtime facade: the lifecycle rule of ADR-049, over fakes and a real repository.

The fakes stand for what would be a process and a socket: the manager records starts and stops
and marks the port up; the HTTP fake answers ``/health`` and a token-checked ``/v1/models`` only
for a port that is up and a key the fake installer adopted. The repository is real, in a
temporary folder, so ``machine.toml``, ``providers.toml`` and the secrets store are what a
learner's machine would hold.
"""

from __future__ import annotations

import os

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage.loader import TomlConfigLoader
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes import registry, wakers
from omnia.core.system.native_runtimes.omnia_infer import control as service_module
from omnia.core.system.native_runtimes.omnia_infer.control import (
    NOT_INSTALLED_MESSAGE,
    STOPPED_MESSAGE,
    OmniaInferRuntime,
)
from omnia.core.system.native_runtimes.omnia_infer.control import (
    facade as runtime_module,
)
from omnia.core.system.native_runtimes.omnia_infer.install.cli import (
    InitReport,
    InstallCancelledError,
)
from omnia.core.system.native_runtimes.omnia_infer.runtime_key import RuntimeKey
from omnia.core.system.native_runtimes.omnia_infer.settings import OmniaInferSettings
from omnia.core.system.native_runtimes.omnia_infer.setup_state import (
    InvalidTransition,
    SetupState,
)
from omnia.core.system.native_runtimes.venvs.files import RuntimeLog

S = SetupState


class _Ports:
    def __init__(self) -> None:
        self.up: set[int] = set()
        self.foreign: set[int] = set()  # held by a program that is not omnia-infer

    def listening(self, port: int) -> bool:
        return port in self.up or port in self.foreign

    def is_free(self, port: int) -> bool:
        return not self.listening(port)

    def pick(self, preferred: int = 8771) -> int:
        port = preferred
        while not self.is_free(port):
            port += 1
        return port


class _Manager:
    def __init__(self, ports: _Ports, tmp_path) -> None:
        self.ports = ports
        self.installed = False
        #: Installed with this Omnia's pin (False: an older omnia-infer, Update is due).
        self.current = True
        self.fail_start = False
        self.calls: list[tuple] = []
        #: What uninstall could not delete (Windows: files an ending process still held).
        self.left_behind: list = []
        self._tmp = tmp_path

    def is_installed(self, spec) -> bool:
        return self.installed

    def is_current(self, spec) -> bool:
        return self.installed and self.current

    def ensure_running(self, spec, *, extra=None, port=None):
        self.calls.append(("ensure_running", dict(extra or {}), port))
        if self.fail_start:
            raise ProviderError(Text("its server exited during startup", "x"))
        self.ports.up.add(port)
        return "127.0.0.1", port

    def stop(self, spec) -> None:
        self.calls.append(("stop",))
        self.ports.up.clear()

    def uninstall(self, spec) -> list:
        self.calls.append(("uninstall",))
        self.ports.up.clear()
        self.installed = False
        return list(self.left_behind)

    def venv_dir(self, spec):
        return self._tmp / "omnia_infer"

    def log(self, spec):
        return RuntimeLog(self._tmp / "logs" / "gateway.log")

    def home_dir(self, spec):
        return self._tmp / "home"

    def process_calls(self) -> list[tuple]:
        return [c for c in self.calls if c[0] in ("ensure_running", "stop")]


class _Http:
    def __init__(self, ports: _Ports) -> None:
        self.ports = ports
        self.accepted: set[str] = set()
        #: What the gateway's /health says it runs.
        self.version = "0.7.0"

    def get_json(self, url, *, params=None, headers=None):
        port = int(url.split(":")[2].split("/")[0])
        if port not in self.ports.up:
            raise ProviderError("connection refused")
        if url.endswith("/health"):
            return {"status": "ok", "version": self.version}
        token = (headers or {}).get("Authorization", "").removeprefix("Bearer ")
        if token not in self.accepted:
            raise ProviderError("HTTP 401", status_code=401)
        return {"data": []}


class _Installer:
    def __init__(self, manager: _Manager, http: _Http) -> None:
        self.manager = manager
        self.http = http
        self.fail: Exception | None = None
        #: A failure in reinit() alone, AFTER setup() has already rewritten the marker.
        self.fail_reinit: Exception | None = None
        self.adopted: list[str] = []
        self.reinits = 0

    def install(self, *, token, port, feedback, cancelled):
        if self.fail is not None:
            raise self.fail
        self.manager.installed = True
        self.replace_token(token)
        return InitReport(port)

    def reinit(self, *, port):
        if self.fail_reinit is not None:
            raise self.fail_reinit
        self.reinits += 1
        return InitReport(port)

    def setup(self, feedback, cancelled):
        """The venv and the pin: an older install is installed over in place."""
        if self.fail is not None:
            raise self.fail
        self.manager.calls.append(("setup",))
        self.manager.current = True

    def replace_token(self, token):
        self.adopted.append(token)
        self.http.accepted = {token}


class _Migration:
    """omnia-llm 0.3's install, as the facade sees it: there or not, moved or failing."""

    def __init__(self, manager: _Manager, installer: _Installer, tmp_path) -> None:
        self.manager = manager
        self.installer = installer
        self.legacy = False
        #: A move began and did not end (production's breadcrumb in the new home).
        self.unfinished = False
        #: Whether an unfinished move's folders can be put back (False: a file still held).
        self.can_put_back = True
        self.fail: Exception | None = None
        self.left: list = []
        self.runs: list[dict] = []
        self._tmp = tmp_path

    def legacy_dir(self):
        return self._tmp / "omnia_llm"

    def needed(self) -> bool:
        return self.legacy and (not self.manager.installed or self.unfinished)

    def put_back_unfinished(self) -> bool:
        if not (self.legacy and self.unfinished):
            return True
        return self.can_put_back

    def run(self, *, token, port, feedback, cancelled):
        self.runs.append({"token": token, "port": port})
        if self.fail is not None:
            raise self.fail
        self.manager.installed = True
        self.legacy = False
        self.unfinished = False
        self.installer.replace_token(token)
        return InitReport(port), list(self.left)


class _Leftover:
    def __init__(self, calls: list[tuple]) -> None:
        self.here = False
        self.clearable = False
        self.releases = True
        self._calls = calls

    def present(self) -> bool:
        return self.here

    def clear(self) -> bool:
        return self.clearable

    def released(self, within: float) -> bool:
        self._calls.append(("released", within))
        return self.releases


class _World:
    """Everything a runtime needs, faked except the repository."""

    def __init__(self, tmp_path) -> None:
        self.tmp = tmp_path
        self.repo = ConfigRepository(TomlConfigLoader(tmp_path / "config"))
        self.ports = _Ports()
        self.manager = _Manager(self.ports, tmp_path)
        self.http = _Http(self.ports)
        self.installer = _Installer(self.manager, self.http)
        self.leftover = _Leftover(self.manager.calls)
        self.migration = _Migration(self.manager, self.installer, tmp_path)
        self._tokens = iter(f"token-{n:02d}-" + "x" * 30 for n in range(100))

    def runtime(self) -> OmniaInferRuntime:
        return OmniaInferRuntime(
            self.repo,
            self.manager,  # type: ignore[arg-type]
            http=self.http,  # type: ignore[arg-type]
            ports=self.ports,  # type: ignore[arg-type]
            installer=self.installer,  # type: ignore[arg-type]
            leftover=self.leftover,  # type: ignore[arg-type]
            migration=self.migration,  # type: ignore[arg-type]
            new_token=lambda: next(self._tokens),
        )

    def desired(self) -> str:
        return OmniaInferSettings(self.repo).read().desired

    def files(self) -> str:
        """Everything Omnia wrote outside the secrets store."""
        config = self.tmp / "config"
        return "".join(
            path.read_text(encoding="utf-8") for path in config.glob("*.toml")
        )


@pytest.fixture
def world(tmp_path, monkeypatch) -> _World:
    import omnia

    # The add-on's user_files, where the gateway keeps downloaded weights (``--models-dir``).
    monkeypatch.setattr(omnia, "addon_user_files_dir", lambda: tmp_path / "user_files")
    return _World(tmp_path)


@pytest.fixture
def running(world) -> OmniaInferRuntime:
    runtime = world.runtime()
    runtime.install()
    assert runtime.status().state is S.RUNNING
    return runtime


class TestInstall:
    def test_a_fresh_machine_is_not_installed(self, world):
        status = world.runtime().status()

        assert status.state is S.NOT_INSTALLED
        assert status.allowed == {"install"}

    def test_an_install_serves_at_once_and_shows_its_address_and_key(self, world):
        status = world.runtime().install()

        assert status.state is S.RUNNING
        assert world.desired() == "running"
        port = OmniaInferSettings(world.repo).read().port
        # Its weights in the add-on's user_files/models, which AnkiWeb updates keep.
        models = str(world.tmp / "user_files" / "models")
        assert world.manager.process_calls() == [
            ("ensure_running", {"models": models}, port)
        ]
        assert status.address == f"http://127.0.0.1:{port}/v1"
        assert RuntimeKey(world.repo).read() == status.key
        assert status.key == world.installer.adopted[-1]

    def test_an_install_leaves_the_endpoints_in_keys_as_they_were(self, world):
        # ADR-068: the learner adds the endpoint; Install adds none and changes none.
        world.repo.add_custom_provider("llm", "mine")
        before = world.repo.raw_section("llm")

        world.runtime().install()

        assert world.repo.raw_section("llm") == before
        assert world.repo.llm_settings().custom_providers() == ["custom:mine"]

    def test_the_key_is_only_in_the_secrets_store(self, world):
        status = world.runtime().install()

        assert status.key
        assert status.key not in world.files()

    def test_a_failed_install_keeps_no_key(self, world):
        world.installer.fail = ProviderError(Text("pip failed", "pip lỗi"))

        status = world.runtime().install()

        assert status.state is S.FAILED
        assert status.failure.phase == "install"
        assert str(status.failure.reason) == "pip failed"
        assert RuntimeKey(world.repo).read() == ""
        assert world.desired() == ""
        assert status.allowed == {"install", "show_log", "uninstall"}

    def test_a_cancelled_install_removes_what_it_fetched(self, world):
        world.installer.fail = InstallCancelledError()

        status = world.runtime().install()

        assert status.state is S.NOT_INSTALLED
        assert ("uninstall",) in world.manager.calls

    def test_cancel_outside_an_install_is_refused(self, running):
        with pytest.raises(InvalidTransition):
            running.cancel()

    def test_a_second_install_while_running_is_refused(self, running):
        with pytest.raises(InvalidTransition):
            running.install()


class TestOpeningTheRowChangesNothing:
    def test_status_never_starts_or_stops_the_server(self, world, running):
        before = list(world.manager.process_calls())

        for _ in range(3):
            running.status()
        world.runtime().status()  # a fresh window, a fresh read

        assert world.manager.process_calls() == before

    def test_address_and_key_are_shown_once_installed_even_stopped(self, running):
        assert running.endpoint() is not None
        shown = running.status()

        status = running.stop()

        assert (status.address, status.key) == (shown.address, shown.key)
        assert running.endpoint() is None  # what a card needs to talk to it: running

    def test_nothing_is_shown_before_an_install(self, world):
        status = world.runtime().status()

        assert (status.address, status.key) == ("", "")


class TestRestartAndStop:
    def test_stop_is_what_writes_stopped(self, world, running):
        assert world.desired() == "running"
        running.status()

        status = running.stop()

        assert status.state is S.STOPPED
        assert world.desired() == "stopped"
        assert ("stop",) in world.manager.calls

    def test_a_request_while_stopped_starts_nothing(self, world, running):
        running.stop()
        calls = len(world.manager.calls)

        with pytest.raises(ProviderError) as caught:
            running.wake()

        assert str(caught.value) == str(STOPPED_MESSAGE)
        assert len(world.manager.calls) == calls

    def test_restart_after_stop_serves_with_the_same_key(self, world, running):
        running.stop()

        status = running.restart()

        assert status.state is S.RUNNING
        assert world.desired() == "running"
        assert status.key == RuntimeKey(world.repo).read()

    def test_restart_while_running_stops_then_starts(self, world, running):
        world.manager.calls.clear()

        status = running.restart()

        assert [c[0] for c in world.manager.calls] == ["stop", "ensure_running"]
        assert status.state is S.RUNNING

    def test_a_failed_restart_is_failed_start_with_the_reason(self, world, running):
        world.manager.fail_start = True

        status = running.restart()

        assert status.state is S.FAILED
        assert status.failure.phase == "start"
        assert "exited during startup" in str(status.failure.reason)
        assert world.desired() == "running"


class TestWaking:
    def test_meant_to_run_with_no_process_a_request_starts_it(self, world, running):
        world.ports.up.clear()  # Anki restarted: no gateway yet
        fresh = world.runtime()
        assert fresh.status().state is S.IDLE
        world.manager.calls.clear()

        fresh.wake()

        assert [c[0] for c in world.manager.calls] == ["ensure_running"]
        assert fresh.status().state is S.RUNNING

    def test_a_running_gateway_is_not_started_again(self, world, running):
        world.manager.calls.clear()

        running.wake()

        assert world.manager.calls == []

    def test_a_crash_shows_failed_run_and_the_next_request_restarts_it(
        self, world, running
    ):
        world.ports.up.clear()

        assert running.status().state is S.FAILED
        assert running.status().failure.phase == "run"

        running.wake()

        assert running.status().state is S.RUNNING

    def test_not_installed_says_install_it(self, world):
        with pytest.raises(ProviderError) as caught:
            world.runtime().wake()

        assert str(caught.value) == str(NOT_INSTALLED_MESSAGE)

    def test_a_start_that_fails_reaches_the_request_as_its_reason(self, world, running):
        world.ports.up.clear()
        world.manager.fail_start = True

        with pytest.raises(ProviderError, match="exited during startup"):
            running.wake()

    def test_the_profile_opening_starts_it_in_the_background(
        self, world, running, monkeypatch
    ):
        world.ports.up.clear()
        threads = []
        real = service_module.in_background

        def recording(action, name):
            thread = real(action, name)
            threads.append(thread)
            return thread

        monkeypatch.setattr(runtime_module, "in_background", recording)
        fresh = world.runtime()

        fresh.resume()
        for thread in threads:
            thread.join(timeout=10)

        assert len(threads) == 1
        assert fresh.status().state is S.RUNNING

    def test_the_profile_opening_leaves_a_stopped_runtime_alone(
        self, world, running, monkeypatch
    ):
        running.stop()
        monkeypatch.setattr(
            runtime_module,
            "in_background",
            lambda *_a: pytest.fail("nothing may start"),
        )

        world.runtime().resume()

    def test_quitting_anki_leaves_desired_running(self, world, running):
        world.ports.up.clear()  # the gateway ended with Anki (stdin closed)

        assert world.desired() == "running"
        assert world.runtime().status().state is S.IDLE

    def test_activate_makes_the_runtime_the_waker_of_both_names(
        self, world, monkeypatch
    ):
        monkeypatch.setitem(registry._instances, "omnia_infer", world.runtime())
        try:
            runtime = service_module.activate(world.repo)

            assert wakers.runtime_waker("omnia_infer") is runtime
            assert wakers.runtime_waker("omnia_llm") is runtime
        finally:
            wakers.unregister_runtime_waker("omnia_infer")
            wakers.unregister_runtime_waker("omnia_llm")

    def test_a_learners_endpoint_at_its_address_wakes_it(
        self, world, running, monkeypatch
    ):
        # ADR-068: no `runtime` mark on the endpoint; its address is what makes it this runtime.
        address = running.status().address
        port = OmniaInferSettings(world.repo).read().port
        world.ports.up.clear()  # Anki just opened: no gateway yet
        monkeypatch.setitem(registry._instances, "omnia_infer", running)
        monkeypatch.setattr(runtime_module, "in_background", lambda action, name: None)
        try:
            service_module.activate(world.repo)
            waker = wakers.endpoint_waker("", address.replace("127.0.0.1", "localhost"))
            elsewhere = wakers.endpoint_waker("", f"http://127.0.0.1:{port + 1}/v1")
            assert waker is running and elsewhere is None
            waker.wake()
        finally:
            wakers.unregister_runtime_waker("omnia_infer")
            wakers.unregister_runtime_waker("omnia_llm")

        assert world.ports.listening(port)
        assert running.status().state is S.RUNNING

    def test_once_uninstalled_its_port_is_forgotten(self, world, running):
        # A server of the learner's own may take the port: it must never be answered
        # "omnia-infer is not installed" (review of #265).
        address = running.status().address

        running.uninstall()

        assert OmniaInferSettings(world.repo).read().port == 0
        assert not running.serves(address)
        assert wakers.endpoint_waker("", address) is None

    def test_a_lost_key_is_made_anew_and_shown_not_pushed(self, world, running):
        address = running.status().address
        mine = world.repo.add_custom_provider("llm", "mine")
        world.repo.set_provider_fields(
            "llm",
            mine,
            [
                ("base_url", "text", address),
                ("api_key", "secret", running.status().key),
            ],
        )
        (world.tmp / "config" / ".secrets" / "runtime.omnia_infer.api_key").unlink()
        running.stop()

        status = running.restart()

        # Nothing proves the endpoint is the runtime's any more (its key is not the runtime's):
        # it is left as the learner made it, and the row shows the new key to copy.
        assert status.state is S.RUNNING and status.key
        assert world.http.accepted == {status.key}
        assert world.repo.llm_settings().subsection(mine).api_key != status.key


class TestTheKeyTheRowShows:
    """Review of #265: a key the row shows is the stored one, whatever happens next."""

    def test_a_failed_first_start_keeps_the_key_it_shows(self, world):
        world.manager.fail_start = True

        status = world.runtime().install()

        assert status.state is S.FAILED
        assert status.address and status.key
        assert RuntimeKey(world.repo).read() == status.key

    def test_the_next_session_serves_that_same_key(self, world):
        world.manager.fail_start = True
        shown = world.runtime().install().key
        world.manager.fail_start = False

        status = world.runtime().restart()  # a new Anki session: a new runtime object

        assert status.state is S.RUNNING
        assert status.key == shown
        assert world.http.accepted == {shown}


class TestPortsAndLeftovers:
    def test_a_port_another_program_took_moves_the_gateway(self, world, running):
        old = OmniaInferSettings(world.repo).read().port
        key = running.status().key
        mine = world.repo.add_custom_provider("llm", "mine")
        world.repo.set_provider_fields(
            "llm",
            mine,
            [
                ("base_url", "text", f"http://localhost:{old}/v1"),
                ("api_key", "secret", key),
            ],
        )
        running.stop()
        # The learner then ran LM Studio on that port and added an endpoint for it.
        world.ports.foreign.add(old)
        lm = world.repo.add_custom_provider("llm", "LM")
        world.repo.set_provider_fields(
            "llm",
            lm,
            [
                ("base_url", "text", f"http://127.0.0.1:{old}/v1"),
                ("api_key", "secret", "lm"),
            ],
        )

        status = running.restart()

        assert status.state is S.RUNNING
        assert status.port != old
        assert OmniaInferSettings(world.repo).read().port == status.port
        # The endpoint that held the runtime's key follows it; LM Studio's stays put.
        llm = world.repo.llm_settings()
        assert llm.subsection(mine).base_url == f"http://127.0.0.1:{status.port}/v1"
        assert status.address == llm.subsection(mine).base_url
        assert llm.subsection(lm).base_url == f"http://127.0.0.1:{old}/v1"

    def test_a_reinstall_on_another_port_carries_the_learners_endpoint(self, world):
        # Review of #265: 8771 was taken at the first install, free at the reinstall.
        world.ports.foreign.add(8771)
        runtime = world.runtime()
        first = runtime.install()
        assert first.address == "http://127.0.0.1:8772/v1"
        mine = world.repo.add_custom_provider("llm", "mine")
        world.repo.set_provider_fields(
            "llm",
            mine,
            [("base_url", "text", first.address), ("api_key", "secret", first.key)],
        )
        runtime.uninstall()
        world.ports.foreign.clear()

        again = runtime.install()

        assert again.address == "http://127.0.0.1:8771/v1"
        endpoint = world.repo.llm_settings().subsection(mine)
        assert (endpoint.base_url, endpoint.api_key) == (again.address, first.key)
        assert runtime.serves(endpoint.base_url)

    def test_a_leftover_engine_that_cannot_be_stopped_gets_a_new_port(
        self, world, running
    ):
        running.stop()
        world.leftover.here = True

        running.restart()

        assert world.installer.reinits == 1

    def test_a_leftover_engine_that_was_stopped_needs_no_new_port(self, world, running):
        running.stop()
        world.leftover.here = world.leftover.clearable = True

        running.restart()

        assert world.installer.reinits == 0

    def test_a_gateway_that_lost_our_key_is_given_it_again(self, world, running):
        world.http.accepted = set()  # tokens.json replaced behind its back
        key = running.status().key

        status = running.restart()

        assert status.state is S.RUNNING
        assert world.installer.adopted[-1] == key


class TestTheMoveFromOmniaLlm:
    """An install omnia-llm 0.3 left on this machine (ADR-010)."""

    @pytest.fixture
    def legacy(self, world):
        world.migration.legacy = True
        world.repo.update_section(
            "omnia_llm",
            {"port": 50331, "mode": "cpu", "model": "qwen3-1.7b-q4_k_m"},
        )
        world.repo.add_custom_provider("llm", "omnia-llm (local)")
        world.repo.set_provider_fields(
            "llm",
            "custom:omnia-llm (local)",
            [
                ("base_url", "text", "http://127.0.0.1:50331/v1"),
                ("api_key", "secret", "old-key-" + "y" * 30),
                ("text_model", "text", "qwen3-1.7b-q4_k_m"),
                ("runtime", "text", "omnia_llm"),
            ],
        )
        return world

    def test_install_moves_it_keeping_port_and_key(self, legacy):
        status = legacy.runtime().install()

        assert legacy.migration.runs == [
            {"token": "old-key-" + "y" * 30, "port": 50331}
        ]
        assert status.state is S.RUNNING
        assert RuntimeKey(legacy.repo).read() == "old-key-" + "y" * 30
        assert status.key == "old-key-" + "y" * 30
        # Its endpoint is the learner's now: neither renamed nor duplicated (ADR-068).
        assert legacy.repo.llm_settings().custom_providers() == [
            "custom:omnia-llm (local)"
        ]
        assert legacy.repo.raw_section("omnia_infer")["desired"] == "running"

    def test_a_failed_move_is_failed_install_and_install_again_retries(self, legacy):
        legacy.migration.fail = ProviderError("init failed: bad")
        runtime = legacy.runtime()

        status = runtime.install()

        assert status.state is S.FAILED and status.failure.phase == "install"
        legacy.migration.fail = None
        assert runtime.install().state is S.RUNNING
        assert len(legacy.migration.runs) == 2

    def test_files_the_move_left_are_said_under_the_running_row(self, legacy, tmp_path):
        legacy.migration.left = [tmp_path / "omnia_llm" / "bin" / "python"]

        status = legacy.runtime().install()

        assert status.state is S.RUNNING
        assert "python" in str(status.notice) or status.notice

    def test_an_unfinished_move_reads_as_not_installed_and_is_kept_on_cancel(
        self, legacy
    ):
        legacy.manager.installed = True  # the venv was built; the move did not end
        legacy.migration.unfinished = True
        runtime = legacy.runtime()

        assert runtime.status().state is S.NOT_INSTALLED
        legacy.migration.fail = InstallCancelledError()
        runtime.install()

        assert len(legacy.migration.runs) == 1  # the move was the one cancelled
        assert ("uninstall",) not in legacy.manager.calls  # its kept files stay

    def test_uninstall_never_deletes_an_unfinished_moves_files(self, legacy):
        legacy.manager.installed = True
        legacy.migration.unfinished = True
        legacy.migration.fail = ProviderError("bin is held")
        runtime = legacy.runtime()
        runtime.install()
        legacy.migration.can_put_back = False

        status = runtime.uninstall()

        assert ("uninstall",) not in legacy.manager.calls
        assert status.state is S.FAILED and status.failure.phase == "install"
        assert "Not uninstalled" in str(status.failure.reason)
        assert status.allowed == {"install", "show_log", "uninstall"}

    def test_an_uninstall_that_breaks_leaves_the_row_its_buttons(self, legacy):
        legacy.manager.installed = True
        legacy.migration.unfinished = True
        legacy.migration.fail = ProviderError("bin is held")
        runtime = legacy.runtime()
        runtime.install()

        def broken() -> bool:
            raise ProviderError("the home is locked")

        legacy.migration.put_back_unfinished = broken  # type: ignore[method-assign]

        status = runtime.uninstall()

        assert status.state is S.FAILED
        assert "the home is locked" in str(status.failure.reason)
        assert status.allowed == {"install", "show_log", "uninstall"}

    def test_uninstall_goes_on_once_the_files_went_back(self, legacy):
        legacy.manager.installed = True
        legacy.migration.unfinished = True
        legacy.migration.fail = ProviderError("bin is held")
        runtime = legacy.runtime()
        runtime.install()

        status = runtime.uninstall()

        assert ("uninstall",) in legacy.manager.calls
        assert status.state is S.NOT_INSTALLED

    def test_install_refuses_to_move_while_the_old_gateway_answers(self, legacy):
        legacy.ports.foreign.add(50331)

        status = legacy.runtime().install()

        assert status.state is S.FAILED and status.failure.phase == "install"
        assert "still running" in str(status.failure.reason)
        assert legacy.migration.runs == []

    def test_a_config_that_cannot_be_written_fails_the_install(
        self, world, monkeypatch
    ):
        from omnia.core.system.native_runtimes.omnia_infer import (
            settings as settings_module,
        )

        def locked(self, **_values):
            raise OSError("machine.toml is locked")

        monkeypatch.setattr(settings_module.OmniaInferSettings, "remember", locked)

        status = world.runtime().install()

        assert status.state is S.FAILED and status.failure.phase == "install"
        assert status.allowed == {"install", "show_log", "uninstall"}

    def test_profile_open_moves_it_when_the_learner_had_it_running(
        self, legacy, monkeypatch
    ):
        legacy.repo.update_section("omnia_llm", {"desired": "running"})
        runtime = legacy.runtime()
        monkeypatch.setitem(registry._instances, "omnia_infer", runtime)
        monkeypatch.setattr(runtime_module, "in_background", lambda f, _n: f())
        try:
            service_module.activate(legacy.repo)
        finally:
            wakers.unregister_runtime_waker("omnia_infer")
            wakers.unregister_runtime_waker("omnia_llm")

        assert len(legacy.migration.runs) == 1
        assert runtime.status().state is S.RUNNING

    def test_profile_open_keeps_a_stopped_one_stopped(self, legacy, monkeypatch):
        legacy.repo.update_section("omnia_llm", {"desired": "stopped"})
        runtime = legacy.runtime()

        runtime.migrate()

        assert len(legacy.migration.runs) == 1
        assert runtime.status().state is S.STOPPED
        assert legacy.manager.process_calls() == []

    def test_profile_open_waits_for_the_learner_on_an_unfinished_install(
        self, legacy, monkeypatch
    ):
        # No desired at all: omnia-llm 0.3.1 failed before it finished.
        runtime = legacy.runtime()
        monkeypatch.setattr(
            runtime_module,
            "in_background",
            lambda *_a: pytest.fail("nothing may start"),
        )

        assert not runtime.needs_move()
        runtime.migrate()

        assert legacy.migration.runs == []
        assert runtime.status().state is S.NOT_INSTALLED

    def test_it_is_postponed_while_the_old_gateway_answers(self, legacy):
        legacy.repo.update_section("omnia_llm", {"desired": "running"})
        legacy.ports.foreign.add(50331)

        legacy.runtime().migrate()

        assert legacy.migration.runs == []

    def test_activate_keeps_the_old_endpoint_and_copies_its_key(
        self, legacy, monkeypatch
    ):
        # ADR-068: it is no longer created or updated, never removed for the learner; its key
        # becomes the runtime's, so deleting it in Keys loses nothing.
        legacy.migration.legacy = False
        monkeypatch.setitem(registry._instances, "omnia_infer", legacy.runtime())
        try:
            service_module.activate(legacy.repo)
        finally:
            wakers.unregister_runtime_waker("omnia_infer")
            wakers.unregister_runtime_waker("omnia_llm")

        assert legacy.repo.llm_settings().custom_providers() == [
            "custom:omnia-llm (local)"
        ]
        legacy.repo.remove_custom_provider("llm", "custom:omnia-llm (local)")
        assert RuntimeKey(legacy.repo).read() == "old-key-" + "y" * 30


class TestAConfigThatCannotBeWritten:
    """A full disk or a locked machine.toml never leaves the row busy with no buttons."""

    @pytest.fixture
    def locked(self, monkeypatch):
        from omnia.core.system.native_runtimes.omnia_infer import (
            settings as settings_module,
        )

        def refuse(self, desired):
            raise OSError("machine.toml is locked")

        monkeypatch.setattr(settings_module.OmniaInferSettings, "set_desired", refuse)

    def test_stop_still_ends_stopped(self, running, locked):
        assert running.stop().state is S.STOPPED

    def test_uninstall_still_ends_not_installed_and_says_why(self, running, locked):
        status = running.uninstall()

        assert status.state is S.NOT_INSTALLED
        assert "could not be saved" in str(status.notice)

    def test_restart_still_starts(self, world, running, locked):
        running._settings = lambda: _Unwritable(world.repo)  # type: ignore[method-assign]

        assert running.restart().state is S.RUNNING


class _Unwritable(OmniaInferSettings):
    def set_desired(self, desired: str) -> None:
        raise OSError("locked")


class TestKeys:
    def test_new_key_revokes_adopts_and_reaches_the_learners_endpoint(
        self, world, running
    ):
        old = running.status().key
        mine = world.repo.add_custom_provider("llm", "mine")
        world.repo.set_provider_fields(
            "llm",
            mine,
            [
                ("base_url", "text", running.status().address),
                ("api_key", "secret", old),
            ],
        )

        status = running.new_key()

        assert status.key != old
        assert world.http.accepted == {status.key}
        assert RuntimeKey(world.repo).read() == status.key
        assert world.repo.llm_settings().subsection(mine).api_key == status.key

    def test_new_key_needs_a_running_server(self, world, running):
        running.stop()

        with pytest.raises(InvalidTransition):
            running.new_key()

    def test_the_log_masks_the_key(self, world, running):
        key = running.status().key
        log = world.tmp / "logs" / "gateway.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(f"Authorization: Bearer {key}\nready\n", encoding="utf-8")

        text = running.log_text()

        assert key not in text
        assert "ready" in text


class TestReviewNotes:
    def test_a_reinstall_adopts_the_key_it_kept(self, world, running):
        # The learner's endpoint, made with that key, keeps working (ADR-068).
        old = running.status().key
        running.uninstall()  # the key stays

        status = running.install()

        assert status.key == old
        assert world.installer.adopted[-1] == old
        assert RuntimeKey(world.repo).read() == old

    def test_a_stopped_state_says_press_restart_even_if_desired_disagrees(
        self, world, running
    ):
        running.stop()
        OmniaInferSettings(world.repo).set_desired("running")  # a hand-edited file

        with pytest.raises(ProviderError) as caught:
            running.wake()

        assert str(caught.value) == str(STOPPED_MESSAGE)

    def test_the_log_shows_the_two_models_logged_last(self, world, running):
        logs = world.tmp / "home" / "state" / "logs"
        logs.mkdir(parents=True)
        for age, name in enumerate(["old", "whisper-small.en", "qwen3"]):
            path = logs / f"{name}.log"
            path.write_text(f"{name} ready\n", encoding="utf-8")
            os.utime(path, (1_000 + age, 1_000 + age))

        text = running.log_text()

        assert "== qwen3 ==" in text and "== whisper-small.en ==" in text
        assert "== old ==" not in text


class TestUninstall:
    def test_uninstall_stops_removes_and_keeps_the_learners_endpoint(
        self, world, running
    ):
        mine = world.repo.add_custom_provider("llm", "mine")

        status = running.uninstall()

        assert status.state is S.NOT_INSTALLED
        assert ("uninstall",) in world.manager.calls
        assert world.desired() == ""
        assert world.repo.llm_settings().custom_providers() == [mine]
        assert (status.address, status.key) == ("", "")

    def test_it_waits_for_the_engine_between_the_stop_and_the_delete(
        self, world, running
    ):
        """Windows: the engine ends a moment after the stop, holding its files until then."""
        world.manager.calls.clear()

        status = running.uninstall()

        assert [c[0] for c in world.manager.calls] == ["stop", "released", "uninstall"]
        assert status.notice == ""

    def test_an_engine_that_never_lets_go_does_not_block_the_uninstall(
        self, world, running
    ):
        world.leftover.releases = False

        assert running.uninstall().state is S.NOT_INSTALLED

    def test_files_left_behind_are_named_under_the_row(self, world, running):
        """Not a silent "not installed" with 28 MB of llama.cpp still on disk."""
        world.manager.left_behind = [
            world.tmp / "omnia_infer" / "home" / "llama-server.exe"
        ]

        status = running.uninstall()

        assert status.state is S.NOT_INSTALLED
        assert "1 file in" in status.notice
        assert str(world.tmp / "omnia_infer") in status.notice
        assert status.payload()["notice"] == str(status.notice)

    def test_the_next_install_clears_that_notice(self, world, running):
        world.manager.left_behind = [world.tmp / "omnia_infer" / "x.dll"]
        running.uninstall()
        world.manager.left_behind = []

        status = running.install()

        assert status.state is S.RUNNING and status.notice == ""

    def test_the_kept_endpoint_answers_not_installed(self, world, running):
        running.uninstall()

        with pytest.raises(ProviderError) as caught:
            running.wake()

        assert str(caught.value) == str(NOT_INSTALLED_MESSAGE)


class TestAnOlderInstall:
    """An omnia-infer installed by an older Omnia pin: said, updated in place, never "running"
    as if current."""

    def test_the_row_says_update_and_offers_it(self, world, running):
        world.manager.current = False

        status = running.status()

        assert "update" in status.allowed
        assert "press Update" in status.payload()["update"]

    def test_a_current_install_offers_no_update(self, running):
        status = running.status()

        assert "update" not in status.allowed and status.payload()["update"] == ""

    def test_update_installs_over_it_keeping_the_home_and_serves_again(
        self, world, running
    ):
        world.manager.current = False

        status = running.update()

        assert status.state is S.RUNNING
        assert ("uninstall",) not in world.manager.calls
        assert ("setup",) in world.manager.calls and world.installer.reinits == 1
        assert status.payload()["update"] == ""

    def test_a_failed_update_is_tried_again_never_uninstalled(self, world, running):
        world.manager.current = False
        world.installer.fail = ProviderError(Text("pip failed", "x"))

        status = running.update()

        assert status.state is S.FAILED
        assert status.allowed == {"update", "show_log", "uninstall"}
        assert world.manager.installed and ("uninstall",) not in world.manager.calls

    def test_a_reinit_failure_after_a_successful_setup_still_offers_update(
        self, world, running
    ):
        # setup() succeeds and rewrites the marker (is_current() reads True again), but
        # reinit() then fails: `stale` alone would read False and drop "update" from the
        # FAILED(update) row, leaving only Uninstall — which deletes the learner's models.
        world.manager.current = False
        world.installer.fail_reinit = ProviderError(Text("port in use", "x"))

        status = running.update()

        assert status.state is S.FAILED
        assert "update" in status.allowed
        assert ("uninstall",) not in world.manager.calls

    def test_a_stale_install_offers_neither_restart_nor_new_key(self, world, running):
        world.manager.current = False

        status = running.status()

        assert status.allowed == {"update", "stop", "show_log", "uninstall"}

    def test_restart_refuses_a_stale_install_and_starts_nothing(self, world, running):
        world.manager.current = False
        world.manager.calls.clear()

        with pytest.raises(ProviderError, match="press Update"):
            running.restart()
        assert world.manager.process_calls() == []

    def test_restart_of_an_uninstalled_runtime_says_install_not_update(self, world):
        runtime = world.runtime()

        with pytest.raises(ProviderError) as caught:
            runtime.restart()
        assert str(caught.value) == str(NOT_INSTALLED_MESSAGE)

    def test_a_failure_before_the_setup_still_ends_the_update(
        self, world, running, monkeypatch
    ):
        # The stop, the settings read and the engine wait sit inside update()'s boundary:
        # a failure there must end FAILED(update), never leave the row stuck updating.
        world.manager.current = False

        def broken_stop(spec):
            raise OSError("access denied")

        monkeypatch.setattr(world.manager, "stop", broken_stop)

        status = running.update()

        assert status.state is S.FAILED
        assert status.failure.phase == "update"
        assert "update" in status.allowed

    def test_update_refuses_while_a_foreign_gateway_still_holds_the_port(
        self, world, running
    ):
        # A second Anki, or one a crash left: stop(SPEC) is a no-op for a gateway this
        # manager never tracked, so the port is still listening right after it returns.
        world.manager.current = False
        port = OmniaInferSettings(world.repo).read().port
        world.ports.foreign.add(port)

        status = running.update()

        assert status.state is S.FAILED
        assert "still running" in status.failure.reason
        assert ("setup",) not in world.manager.calls and world.installer.reinits == 0

    def test_a_request_is_told_to_update_and_starts_nothing(self, world):
        runtime = world.runtime()
        runtime.install()
        runtime.stop()
        runtime.restart()
        world.manager.stop(None)
        world.manager.current = False
        world.manager.calls.clear()

        with pytest.raises(ProviderError, match="press Update"):
            runtime.wake()
        assert world.manager.process_calls() == []

    def test_an_old_gateway_is_not_taken_for_ours(self, world, running):
        world.http.version = "0.6.4"
        port = OmniaInferSettings(world.repo).read().port

        assert running._probe.health(port, world.installer.adopted[-1]) == "other"

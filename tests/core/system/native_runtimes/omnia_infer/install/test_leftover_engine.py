"""An engine a killed gateway left behind: found from the home's config, stopped only if ours."""

from __future__ import annotations

import signal

from omnia.core.system.native_runtimes.omnia_infer.install.leftover_engine import (
    LeftoverEngine,
)


class _Runner:
    def __init__(self, *, listening=(), lsof="/usr/sbin/lsof", pids=b"", command=b""):
        self.listening = list(listening)
        self._lsof = lsof
        self._pids = pids
        self._command = command
        self.captures: list[list[str]] = []

    def is_listening(self, host, port, timeout=1.0):
        return self.listening.pop(0) if self.listening else False

    def which(self, exe):
        return self._lsof

    def run_capture(self, argv, *, input=None, timeout=None, merge_stderr=False):
        self.captures.append(list(argv))
        if argv[0] == "ps":
            return 0, self._command
        return 0, self._pids


def _home(tmp_path, port=50123):
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.toml").write_text(
        f'[server]\nport = 8771\n\n[[models]]\nid = "m"\nport = {port}\n',
        encoding="utf-8",
    )
    return home


def _engine(home, runner, killed, **kwargs):
    clock = iter(range(0, 1000))
    return LeftoverEngine(
        home,
        runner,
        kill=lambda pid, sig: killed.append((pid, sig)),
        posix=True,
        clock=lambda: float(next(clock)),
        sleep=lambda _s: None,
        **kwargs,
    )


class TestFinding:
    def test_the_engine_port_comes_from_the_homes_config(self, tmp_path):
        assert _engine(_home(tmp_path), _Runner(), []).engine_port() == 50123

    def test_no_config_means_no_port_and_nothing_present(self, tmp_path):
        engine = _engine(tmp_path, _Runner(listening=[True]), [])

        assert engine.engine_port() == 0
        assert not engine.present()

    def test_a_listener_on_the_engine_port_is_present(self, tmp_path):
        assert _engine(_home(tmp_path), _Runner(listening=[True]), []).present()


class TestClearing:
    def test_our_leftover_is_stopped(self, tmp_path):
        home = _home(tmp_path)
        binary = home / "bin" / "llama.cpp" / "b12977-cpu" / "llama-server"
        command = f"{binary} --port 50123".encode()
        runner = _Runner(listening=[False], pids=b"4242\n", command=command)
        killed: list[tuple[int, int]] = []

        assert _engine(home, runner, killed).clear() is True
        assert killed == [(4242, signal.SIGTERM)]
        assert runner.captures[0][1:] == ["-nP", "-iTCP:50123", "-sTCP:LISTEN", "-t"]

    def test_a_leftover_that_ignores_sigterm_is_killed(self, tmp_path):
        home = _home(tmp_path)
        command = str(home / "bin" / "llama.cpp" / "x" / "llama-server").encode()
        runner = _Runner(listening=[True] * 6 + [False], pids=b"4242", command=command)
        killed: list[tuple[int, int]] = []

        assert _engine(home, runner, killed).clear() is True
        # Windows has no SIGKILL; the code falls back to SIGTERM there, as this does.
        hard = getattr(signal, "SIGKILL", signal.SIGTERM)
        assert [sig for _, sig in killed] == [signal.SIGTERM, hard]

    def test_a_process_that_is_not_ours_is_never_touched(self, tmp_path):
        runner = _Runner(pids=b"999", command=b"/usr/bin/some-other-server")
        killed: list[tuple[int, int]] = []

        assert _engine(_home(tmp_path), runner, killed).clear() is False
        assert killed == []

    def test_without_lsof_nothing_is_cleared(self, tmp_path):
        killed: list[tuple[int, int]] = []

        assert _engine(_home(tmp_path), _Runner(lsof=None), killed).clear() is False
        assert killed == []

    def test_windows_has_nothing_to_clear(self, tmp_path):
        home = _home(tmp_path)
        engine = LeftoverEngine(home, _Runner(pids=b"1"), posix=False)

        assert engine.clear() is False


class TestReleased:
    """An uninstall waits for the engine to let its port go before deleting its files."""

    def test_a_free_port_is_released_at_once(self, tmp_path):
        runner = _Runner(listening=[False])

        assert _engine(_home(tmp_path), runner, []).released(within=10) is True

    def test_it_waits_for_an_engine_that_is_still_ending(self, tmp_path):
        """Windows: the engine ends through its job object a moment after the stop."""
        runner = _Runner(listening=[True, True, False])

        assert _engine(_home(tmp_path), runner, []).released(within=10) is True
        assert runner.listening == []  # it looked until the port was free

    def test_it_gives_up_at_its_bound(self, tmp_path):
        runner = _Runner(listening=[True] * 100)

        assert _engine(_home(tmp_path), runner, []).released(within=3) is False

    def test_with_no_engine_port_there_is_nothing_to_wait_for(self, tmp_path):
        runner = _Runner(listening=[True])

        assert _engine(tmp_path, runner, []).released(within=10) is True
        assert runner.listening == [True]  # never asked

    def test_it_never_stops_anything_itself(self, tmp_path):
        killed: list[tuple[int, int]] = []
        runner = _Runner(listening=[True] * 100, pids=b"4242")

        _engine(_home(tmp_path), runner, killed).released(within=3)

        assert killed == [] and runner.captures == []

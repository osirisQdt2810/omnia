"""Tests for one run of the gate from the environment (:class:`GateRun`)."""

from __future__ import annotations

from review_gate.__main__ import GateRun
from review_gate.pull_request import PullRequestApi

HEAD = "4f2c9a1e8b7d6c5f4e3d2c1b0a9f8e7d6c5b4a39"


class TestGateRun:
    def run(self, monkeypatch, tmp_path, **settings) -> str:
        output = tmp_path / "output"
        environ = {
            "HEAD_SHA": HEAD,
            "REPO": "example/repo",
            "PR": "7",
            "GITHUB_OUTPUT": str(output),
            **settings,
        }
        monkeypatch.setattr(
            PullRequestApi, "publish_report", lambda self, body, head: None
        )
        assert GateRun(environ).run() == 0
        return output.read_text()

    def test_blocking_still_exits_zero_and_reaches_the_outputs(
        self, monkeypatch, tmp_path
    ):
        # The caller fails its job on `verdict`; the gate itself never fails on BLOCKING.
        out = self.run(monkeypatch, tmp_path, REVIEW_CHAIN="nonsense")
        assert out == "verdict=BLOCKING\nsource=none\n"

    def test_claude_in_the_chain_defers(self, monkeypatch, tmp_path):
        out = self.run(monkeypatch, tmp_path, REVIEW_CHAIN="claude,off")
        assert out == "verdict=DEFERRED\nsource=claude\n"

    def test_timings_come_from_the_environment(self):
        run = GateRun(
            {
                "HEAD_SHA": HEAD,
                "REPO": "example/repo",
                "PR": "7",
                "GATE_IDLE_MINUTES": "2",
                "GATE_POLL_SECONDS": "5",
            }
        )
        poller = run.poller()
        assert (poller.idle, poller.busy, poller.interval) == (120, 1200, 5)

    def test_an_unknown_reviewer_fails_loudly(self, monkeypatch, tmp_path, capsys):
        out = self.run(monkeypatch, tmp_path, REVIEW_CHAIN="cubcik,off")
        assert out == "verdict=APPROVE\nsource=off\n"
        printed = capsys.readouterr().out
        assert "::error::REVIEW_CHAIN: **unknown reviewer** 'cubcik'" in printed
        assert "registered: " in printed and "cubic" in printed

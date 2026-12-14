"""Tests for one comment-started round from the environment (:class:`RoundRun`)."""

from __future__ import annotations

import json

from review_gate.pull_request import PullRequestApi
from review_gate.rounds.__main__ import RoundRun


class TestRoundRun:
    def run(self, tmp_path, monkeypatch, event: str, payload: dict) -> list:
        path = tmp_path / "event.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        calls: list = []
        monkeypatch.setattr(
            PullRequestApi, "_gh", staticmethod(lambda *a, **k: calls.append(a) or "{}")
        )
        environ = {
            "GITHUB_EVENT_NAME": event,
            "GITHUB_EVENT_PATH": str(path),
            "REPO": "example/repo",
        }
        assert RoundRun(environ).run() == 0
        return calls

    def test_the_gates_own_reply_calls_nothing(self, tmp_path, monkeypatch, capsys):
        payload = {
            "action": "created",
            "pull_request": {"number": 7},
            "comment": {
                "in_reply_to_id": 1,
                "author_association": "NONE",
                "user": {"login": "github-actions[bot]", "type": "Bot"},
            },
        }
        calls = self.run(tmp_path, monkeypatch, "pull_request_review_comment", payload)
        assert calls == []
        assert "Nothing to do: a bot's comment" in capsys.readouterr().out

    def test_a_closed_pr_is_left_alone(self, tmp_path, monkeypatch, capsys):
        payload = {
            "action": "created",
            "issue": {"number": 7, "pull_request": {"url": "u"}},
            "comment": {
                "id": 3,
                "body": "/review",
                "author_association": "OWNER",
                "user": {"login": "maintainer", "type": "User"},
            },
        }
        monkeypatch.setattr(
            PullRequestApi, "pull", lambda self: {"state": "closed", "head": {}}
        )
        self.run(tmp_path, monkeypatch, "issue_comment", payload)
        assert "closed or a draft" in capsys.readouterr().out

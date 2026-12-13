"""Tests for the local Tech debt list (:mod:`scripts.dev.tech_debt_touched`)."""

from __future__ import annotations

import subprocess
import sys

import pytest

from scripts.dev.tech_debt_touched import ROOT, TechDebtTouched, main

for _action in ("tech-debt", "review-gate"):
    _path = str(ROOT / ".github" / "actions" / _action)
    if _path not in sys.path:
        sys.path.insert(0, _path)

from tech_debt.github import TechDebtApi  # noqa: E402
from tech_debt.item import DebtItem  # noqa: E402
from tech_debt.ledger import DebtLedger  # noqa: E402

POOL = DebtItem("Name it.", "src/app/pool.py", "3", "Minor", "coderabbit", "u", 7)


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def checkout(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "learner@example.com")
    git(tmp_path, "config", "user.name", "learner")
    (tmp_path / "src" / "app").mkdir(parents=True)
    (tmp_path / "src" / "app" / "pool.py").write_text("a\n")
    (tmp_path / "README.md").write_text("a\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "base")
    git(tmp_path, "checkout", "-q", "-b", "topic")
    git(tmp_path, "remote", "add", "origin", "github-alias:example/repo.git")
    return tmp_path


class TestTheCheckout:
    def test_changed_files_include_commits_and_uncommitted_edits(self, checkout):
        (checkout / "README.md").write_text("b\n")
        git(checkout, "commit", "-qam", "readme")
        (checkout / "src" / "app" / "pool.py").write_text("b\n")
        assert TechDebtTouched(checkout).changed("main") == [
            "README.md",
            "src/app/pool.py",
        ]

    def test_the_repo_comes_from_the_origin_remote(self, checkout):
        assert TechDebtTouched(checkout).repo() == "example/repo"
        git(checkout, "remote", "set-url", "origin", "https://github.com/a/b")
        assert TechDebtTouched(checkout).repo() == "a/b"


class TestTheReport:
    def test_it_lists_the_open_items_in_the_changed_files(self, checkout, monkeypatch):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([POOL])
        monkeypatch.setattr(
            TechDebtApi,
            "find_issue",
            lambda self: {"number": 5, "body": ledger.render()},
        )
        touched = TechDebtTouched(checkout)
        assert touched.report("example/repo", "main").startswith(
            "No open Tech debt item"
        )
        (checkout / "src" / "app" / "pool.py").write_text("b\n")
        assert touched.report("example/repo", "main").endswith(f"Fixes td:{POOL.id}\n")

    def test_no_issue_and_errors_are_said(self, checkout, monkeypatch, capsys):
        monkeypatch.setattr(TechDebtApi, "find_issue", lambda self: None)
        assert "has no open Tech debt issue" in TechDebtTouched(checkout).report(
            "example/repo", "main"
        )
        monkeypatch.setattr(
            TechDebtApi, "find_issue", lambda self: {"number": 5, "body": ""}
        )
        assert main(["--repo", "example/repo", "--base", "no-such-ref"]) == 1
        assert "tech_debt_touched: CalledProcessError" in capsys.readouterr().err

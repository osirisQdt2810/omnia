"""Tests for reading a PR's diff from git (:class:`PullRequestChanges`).

Against a real throwaway repository: what matters is that the base is found the way CI has it
(the event payload, then ``origin/<base ref>``, then ``origin/main``) and that without one every
file is a review file.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from scripts.ci.pr_changes import PullRequestChanges


def _git(root, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _write(root, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


BODY = "".join(f"VALUE_{i} = {i}\n" for i in range(20))


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository whose ``origin/main`` is the base and HEAD is a refactor of it."""
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)
    monkeypatch.delenv("GITHUB_BASE_REF", raising=False)
    _git(tmp_path, "init", "-q", "-b", "work")
    _write(tmp_path, "pkg/moved.py", "import os\n" + BODY)
    _write(tmp_path, "pkg/imports.py", "from pkg.old import (\n    a,\n)\n" + BODY)
    _write(tmp_path, "pkg/code.py", "import os\n" + BODY)
    _write(tmp_path, "docs/guide.md", "see pkg/old\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _git(tmp_path, "rev-parse", "HEAD")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", base)
    (tmp_path / "pkg/new").mkdir()
    _git(tmp_path, "mv", "pkg/moved.py", "pkg/new/moved.py")
    _write(
        tmp_path, "pkg/imports.py", "from pkg.new import (\n    a,\n    b,\n)\n" + BODY
    )
    _write(tmp_path, "pkg/code.py", "import sys\n" + BODY.replace("= 3", "= 4"))
    _write(tmp_path, "docs/guide.md", "see pkg/new\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "refactor")
    return tmp_path


class TestPullRequestChanges:
    def test_it_classifies_the_diff_against_origin_main(self, repo):
        assert PullRequestChanges(repo).mechanical() == {
            "pkg/moved.py",
            "pkg/new/moved.py",
            "pkg/imports.py",
        }

    def test_the_event_payload_base_comes_first(
        self, repo, tmp_path_factory, monkeypatch
    ):
        # The event's base is HEAD itself: nothing changed, so nothing is mechanical.
        event = tmp_path_factory.mktemp("event") / "event.json"
        head = _git(repo, "rev-parse", "HEAD")
        event.write_text(json.dumps({"pull_request": {"base": {"sha": head}}}), "utf-8")
        monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
        changes = PullRequestChanges(repo)
        assert changes.candidates()[0] == head
        assert changes.base() == head
        assert changes.mechanical() == set()

    def test_the_base_ref_names_the_remote_branch(self, repo, monkeypatch):
        monkeypatch.setenv("GITHUB_BASE_REF", "release")
        assert PullRequestChanges(repo).candidates() == [
            "origin/release",
            "origin/main",
        ]
        # origin/release is unknown: the next candidate is used.
        assert PullRequestChanges(repo).base() == _git(repo, "rev-parse", "origin/main")

    def test_no_base_means_every_file_is_reviewed(self, repo):
        _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
        assert PullRequestChanges(repo).base() is None
        assert PullRequestChanges(repo).mechanical() == set()

    def test_sources_skip_what_git_does_not_have(self, repo):
        found = PullRequestChanges(repo).sources(["HEAD:docs/guide.md", "HEAD:nope.py"])
        assert found == {"HEAD:docs/guide.md": "see pkg/new\n"}

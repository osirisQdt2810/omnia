"""Tests for the incremental review plan (:class:`ReviewPlan`).

A ``carried`` shard is APPROVED with no Claude run, so it must be the narrowest case: an
APPROVE marker whose commit is still in the branch and none of whose shard files changed since.
Everything else reruns: a BLOCKING marker always, a rewritten history from scratch.
"""

from __future__ import annotations

import subprocess

import pytest

from scripts.ci.review_marker import ReviewMarker
from scripts.ci.review_plan import GitHistory, ReviewPlan, ShardReview

OLD = "a" * 40
FILES = ["src/omnia/gui/window.py", "tests/gui/test_window.py"]


class _FakeHistory:
    """A history where ``ancestors`` are behind HEAD and ``changed`` differ since each."""

    def __init__(self, ancestors: set[str], changed: set[str] = frozenset()) -> None:
        self.ancestors = ancestors
        self.changed = set(changed)
        self.asked: list[str] = []

    def is_ancestor(self, sha: str) -> bool:
        return sha in self.ancestors

    def changed_since(self, sha: str) -> set[str]:
        self.asked.append(sha)
        return self.changed


def _plan(history: _FakeHistory, verdict: str | None) -> ShardReview:
    marker = (
        None
        if verdict is None
        else ReviewMarker("gui", OLD, verdict, 11, "previous findings")
    )
    return ReviewPlan(history).review_of("gui", FILES, marker)


class TestTheModes:
    def test_an_approved_shard_with_nothing_changed_is_carried(self):
        review = _plan(_FakeHistory({OLD}, {"README.md"}), "APPROVE")
        assert (review.mode, review.files) == ("carried", ())
        assert review.as_json() == {
            "mode": "carried",
            "files": 0,
            "sha": OLD,
            "previous": "APPROVE",
            "reason": f"carried from {OLD}",
        }

    def test_an_approved_shard_with_a_changed_file_is_a_delta(self):
        review = _plan(_FakeHistory({OLD}, {FILES[1], "README.md"}), "APPROVE")
        assert (review.mode, review.files) == ("delta", (FILES[1],))
        assert review.as_json() == {
            "mode": "delta",
            "files": 1,
            "sha": OLD,
            "previous": "APPROVE",
        }

    def test_a_blocked_shard_with_nothing_changed_still_reruns_as_a_delta(self):
        review = _plan(_FakeHistory({OLD}), "BLOCKING")
        assert (review.mode, review.files) == ("delta", ())

    def test_no_marker_is_a_full_review(self):
        history = _FakeHistory({OLD})
        review = _plan(history, None)
        assert (review.mode, review.files) == ("full", tuple(FILES))
        assert review.as_json() == {"mode": "full", "files": 2}
        assert history.asked == []

    def test_a_marker_no_longer_in_the_branch_is_a_full_review(self):
        # A force-push or a rebase dropped the reviewed commit: "changed since" means nothing.
        history = _FakeHistory(set(), set())
        review = _plan(history, "APPROVE")
        assert (review.mode, review.files) == ("full", tuple(FILES))
        assert history.asked == []

    def test_a_failed_diff_is_a_full_review(self):
        class _Broken(_FakeHistory):
            def changed_since(self, sha: str) -> set[str]:
                raise RuntimeError("bad object")

        assert _plan(_Broken({OLD}), "APPROVE").mode == "full"

    def test_plan_keeps_the_shard_order(self):
        markers = {"gui": ReviewMarker("gui", OLD, "APPROVE")}
        reviews = ReviewPlan(_FakeHistory({OLD})).plan(
            {"plugins": ["p.py"], "gui": FILES}, markers
        )
        assert [(name, r.mode) for name, r in reviews.items()] == [
            ("plugins", "full"),
            ("gui", "carried"),
        ]


class TestTheDeltaInputs:
    def test_a_delta_writes_its_files_and_the_previous_comment(self, tmp_path):
        _plan(_FakeHistory({OLD}, {FILES[0]}), "BLOCKING").write(tmp_path)
        assert (tmp_path / "gui.delta.txt").read_text(
            encoding="utf-8"
        ) == f"{FILES[0]}\n"
        assert (tmp_path / "gui.previous.md").read_text(
            encoding="utf-8"
        ) == "previous findings"

    def test_a_missing_previous_comment_is_said_so(self, tmp_path):
        marker = ReviewMarker("gui", OLD, "BLOCKING")
        ReviewPlan(_FakeHistory({OLD})).review_of("gui", FILES, marker).write(tmp_path)
        assert "not found" in (tmp_path / "gui.previous.md").read_text(encoding="utf-8")

    @pytest.mark.parametrize("verdict", [None, "APPROVE"])
    def test_other_modes_write_nothing(self, tmp_path, verdict):
        _plan(_FakeHistory({OLD}), verdict).write(tmp_path)
        assert list(tmp_path.iterdir()) == []


class TestGitHistory:
    """Against a real throwaway repository: the ancestry rule is git's, not ours."""

    @staticmethod
    def _git(root, *args: str) -> str:
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    def _commit(self, root, name: str) -> str:
        (root / name).write_text(name, encoding="utf-8")
        self._git(root, "add", name)
        self._git(root, "commit", "-q", "-m", name)
        return self._git(root, "rev-parse", "HEAD")

    def test_ancestry_and_changes_follow_the_branch(self, tmp_path):
        self._git(tmp_path, "init", "-q")
        first = self._commit(tmp_path, "a.txt")
        reviewed = self._commit(tmp_path, "b.txt")
        self._commit(tmp_path, "c.txt")
        history = GitHistory(tmp_path)

        assert history.is_ancestor(reviewed)
        assert history.changed_since(reviewed) == {"c.txt"}

        # Rewrite history: the reviewed commit is no longer behind HEAD.
        self._git(tmp_path, "reset", "-q", "--hard", first)
        self._commit(tmp_path, "d.txt")
        assert not history.is_ancestor(reviewed)
        assert not history.is_ancestor("f" * 40)
        with pytest.raises(RuntimeError):
            history.changed_since("f" * 40)


class TestTheAreas:
    def test_a_marker_under_other_areas_is_reviewed_in_full(self):
        marker = ReviewMarker("gui", OLD, "APPROVE", config="aaaaaaaaaaaa")
        review = ReviewPlan(_FakeHistory({OLD}), "bbbbbbbbbbbb").review_of(
            "gui", FILES, marker
        )
        assert review.mode == ReviewPlan.FULL

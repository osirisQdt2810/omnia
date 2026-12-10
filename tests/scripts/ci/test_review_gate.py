"""The review gate (``.github/actions/review-gate/review_gate.py``), fed recorded API shapes.

The script is the composite action's, loaded by path: the one copy every repo's pipeline runs.
The fixtures in ``.github/actions/review-gate/fixtures/`` hold what the check-run, review, issue-comment
and review-thread reads return in each case: a head skipped by config, an open Minor thread, an
outdated open Major, every thread resolved, only nitpicks, a review in progress, no activity, a
rate-limit notice, a review of an older head only, and a clean walkthrough without a check.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone

import pytest

from tests.conftest import REPO_ROOT

ACTION = REPO_ROOT / ".github" / "actions" / "review-gate"
FIXTURES = ACTION / "fixtures"
#: Before every recorded comment: a notice written after this is "recent".
SINCE = datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)
HEAD = "4f2c9a1e8b7d6c5f4e3d2c1b0a9f8e7d6c5b4a39"


def _load_review_gate():
    """The action's gate script, loaded by path: it is a file, not a package."""
    spec = importlib.util.spec_from_file_location(
        "review_gate", ACTION / "review_gate.py"
    )
    module = importlib.util.module_from_spec(spec)
    # Registered first: a dataclass resolves its annotations through its module's entry.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


GATE = _load_review_gate()


class Recorded:
    """One fixture: the head and what each read returned."""

    def __init__(self, name: str) -> None:
        self.data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
        self.head = self.data["head"]
        self.calls = 0

    def check_runs(self, sha):
        self.calls += 1
        return self.data["check_runs"]

    def reviews(self):
        return self.data["reviews"]

    def issue_comments(self):
        return self.data["issue_comments"]

    def review_threads(self):
        return self.data["review_threads"]

    def args(self):
        return (
            self.head,
            self.check_runs(self.head),
            self.reviews(),
            self.issue_comments(),
            self.review_threads(),
        )


def reading(name: str, since=SINCE):
    return GATE.CodeRabbitReading(*Recorded(name).args(), since)


class TestCodeRabbitsVerdict:
    def test_a_head_skipped_by_config_blocks(self):
        outcome = reading("skipped_by_config").judge()
        assert outcome.verdict == GATE.BLOCKING and outcome.reason.startswith("config:")

    def test_paused_reviews_block_at_once(self):
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "body": f"> [!NOTE]\n> ## Reviews paused\n> \n> commit {HEAD}\n",
        }
        outcome = GATE.CodeRabbitReading(HEAD, [], [], [notice], []).judge()
        assert outcome.verdict == GATE.BLOCKING and outcome.reason.startswith("config:")

    def test_a_pause_naming_the_head_by_its_short_sha_blocks(self):
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "body": f"> ## Reviews paused\n> \n> - **Commit**: [{HEAD[:7]}](<link>)\n",
        }
        assert (
            GATE.CodeRabbitReading(HEAD, [], [], [notice], []).judge().verdict
            == GATE.BLOCKING
        )

    def test_a_pause_about_another_commit_is_ignored(self):
        notice = {
            "user": {"login": "coderabbitai[bot]"},
            "updated_at": "2026-12-10T14:00:00Z",
            "body": "> ## Reviews paused\n> \n> - **Commit**: [0a1b2c3](<link>)\n",
        }
        assert GATE.CodeRabbitReading(HEAD, [], [], [notice], [], SINCE).judge() is None

    def test_an_open_minor_thread_blocks_and_is_listed(self):
        outcome = reading("reviewed_unresolved_minor").judge()
        assert outcome.verdict == GATE.BLOCKING
        (finding,) = outcome.findings
        assert (finding.severity, finding.title) == ("Minor", "Typo in the docstring.")
        assert finding.url.endswith("#discussion_r101")

    def test_an_outdated_open_major_still_blocks(self):
        outcome = reading("outdated_major").judge()
        assert outcome.verdict == GATE.BLOCKING
        assert outcome.findings[0].where.endswith("(outdated)")

    def test_all_threads_resolved_approves(self):
        assert reading("all_resolved").judge().verdict == GATE.APPROVE

    def test_nitpicks_and_other_peoples_threads_approve(self):
        assert reading("nitpick_only").judge().verdict == GATE.APPROVE

    def test_a_clean_walkthrough_counts_where_there_is_no_check(self):
        assert reading("no_check_clean_walkthrough").judge().verdict == GATE.APPROVE

    def test_a_rate_limit_notice_falls_through(self):
        outcome = reading("rate_limit").judge()
        assert outcome is not None and not outcome.decided
        assert "Rate limit exceeded" in outcome.reason

    def test_in_progress_no_activity_and_an_older_head_are_pending(self):
        for name in ("in_progress", "no_activity", "older_head"):
            assert reading(name).judge() is None, name
        assert reading("in_progress").in_progress()
        assert not reading("no_activity").in_progress()

    def test_an_old_limit_notice_not_naming_the_head_is_ignored(self):
        assert reading("rate_limit", since=None).judge() is None

    @pytest.mark.parametrize(
        "label, blocks",
        [
            (
                '**<picture><img src="x/major-16.svg" alt=""></picture> Major** · **Q**',
                "Major",
            ),
            (
                '**<picture><img src="x/amber-16.svg" alt=""></picture> Minor** · **Q**',
                "Minor",
            ),
            ("_⚠️ Potential issue_ | _🔴 Critical_", "Critical"),
            (
                '**<picture><img src="x/neutral-16.svg" alt=""></picture> Trivial** · **Q**',
                "",
            ),
            ("_🧹 Nitpick_ | _🔵 Trivial_", ""),
            ("**Minor: a bold title, not a label.**", ""),
        ],
    )
    def test_severity_labels(self, label, blocks):
        assert GATE.SeverityLabel.blocking(f"<!-- generated -->\n\n{label}\n") == blocks


class FakeTime:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def poll(api, time, sleep=None):
    return GATE.CodeRabbitPoller(
        api, api.head, clock=time.clock, sleep=sleep or time.sleep, now=lambda: SINCE
    )()


class TestThePoller:
    def test_a_skipped_head_blocks_without_waiting(self):
        time = FakeTime()
        assert poll(Recorded("skipped_by_config"), time).verdict == GATE.BLOCKING
        assert time.sleeps == []

    def test_no_activity_falls_through_after_8_minutes(self):
        time, api = FakeTime(), Recorded("no_activity")
        outcome = poll(api, time)
        assert not outcome.decided and "8 min" in outcome.reason
        assert set(time.sleeps) == {20} and api.calls == 25

    def test_a_review_still_running_after_12_minutes_blocks(self):
        # Reviewing is not an outage: never fall through to an unreviewed merge.
        time = FakeTime()
        outcome = poll(Recorded("in_progress"), time)
        assert outcome.verdict == GATE.BLOCKING and "still reviewing" in outcome.reason
        assert time.now == 12 * 60

    def test_the_busy_budget_starts_with_the_activity_but_stops_at_the_cap(self):
        time, api = FakeTime(), Recorded("no_activity")
        busy = Recorded("in_progress")

        def sleep(seconds):
            time.sleep(seconds)
            if time.now >= 7 * 60:
                api.data = busy.data

        assert poll(api, time, sleep).verdict == GATE.BLOCKING
        assert time.now == 13 * 60

    def test_a_review_arriving_later_decides(self):
        time, api = FakeTime(), Recorded("in_progress")
        done = Recorded("reviewed_unresolved_minor")

        def sleep(seconds):
            time.sleep(seconds)
            if time.now >= 200:
                api.data = done.data

        assert poll(api, time, sleep).verdict == GATE.BLOCKING

    def test_an_api_error_falls_through(self):
        class Broken(Recorded):
            def review_threads(self):
                raise GATE.ApiError("HTTP 502")

        outcome = poll(Broken("no_activity"), FakeTime())
        assert not outcome.decided and "HTTP 502" in outcome.reason


class TestTheChain:
    def reviewers(self, claude=False, coderabbit=None):
        found = GATE.ReviewChain.builtin(claude)
        found["coderabbit"] = lambda: coderabbit or GATE.Outcome.fall_through(
            "timed out"
        )
        return found

    def test_the_default_is_coderabbit_then_off(self):
        assert GATE.ReviewChain("").entries == ["coderabbit", "off"]

    def test_a_coderabbit_verdict_decides(self):
        result = GATE.ReviewChain("coderabbit,off").run(
            self.reviewers(coderabbit=GATE.Outcome(GATE.BLOCKING, "1 Major"))
        )
        assert (result.verdict, result.source) == (GATE.BLOCKING, "coderabbit")

    def test_a_coderabbit_fall_through_reaches_off(self):
        result = GATE.ReviewChain(" CodeRabbit , off").run(self.reviewers())
        assert (result.verdict, result.source) == (GATE.APPROVE, "off")

    @pytest.mark.parametrize("chain", ["gemini,off", ",off", "nonsense,off"])
    def test_gemini_empty_and_unknown_entries_fall_through(self, chain):
        assert GATE.ReviewChain(chain).run(self.reviewers()).source == "off"

    def test_claude_defers_unless_switched_off(self):
        chain = GATE.ReviewChain("claude,off")
        assert chain.run(self.reviewers(claude=True)).verdict == GATE.DEFERRED
        assert chain.run(self.reviewers(claude=False)).source == "off"

    def test_nothing_deciding_is_blocking(self):
        result = GATE.ReviewChain("coderabbit,gemini").run(self.reviewers())
        assert (result.verdict, result.source) == (GATE.BLOCKING, "none")

    def test_the_report_names_verdict_source_and_findings(self):
        finding = GATE.Finding("Minor", "Typo.", "https://example.com/c/1", "a.py:3")
        chain = GATE.ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: GATE.Outcome(GATE.BLOCKING, "1 Minor", (finding,))}
        )
        text = GATE.GateReport(result, HEAD, chain.entries).markdown()
        assert (
            "**Verdict:** BLOCKING · **Source:** `coderabbit` · head `4f2c9a1`" in text
        )
        assert "- **Minor** `a.py:3`: [Typo.](https://example.com/c/1)" in text


class TestFindingOrigins:
    def report(self, commit):
        finding = GATE.Finding(
            "Major", "Leak.", "https://example.com/c/2", "b.py:9", commit
        )
        chain = GATE.ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: GATE.Outcome(GATE.BLOCKING, "1 open", (finding,))}
        )
        return GATE.GateReport(result, HEAD, chain.entries).markdown()

    def test_each_finding_names_the_review_that_raised_it(self):
        text = self.report("0a1b2c3")
        assert "— from CodeRabbit's review of `0a1b2c3`, still unresolved" in text

    def test_older_findings_only_are_announced(self):
        note = "Newest review: no blocking findings; the items below are older and still open."
        assert note in self.report("0a1b2c3")
        assert note not in self.report(HEAD[:7])

    def test_a_thread_records_the_commit_it_was_raised_on(self):
        outcome = reading("outdated_major").judge()
        assert outcome.findings[0].commit == "0a1b2c3"


class TestTheEntryPoint:
    @pytest.mark.parametrize(
        "value, deferred",
        [("off", False), ("OFF", False), (" Off ", False), ("", True), ("on", True)],
    )
    def test_claude_review_off_is_case_insensitive(
        self, monkeypatch, tmp_path, value, deferred
    ):
        output = tmp_path / "output"
        for name, setting in {
            "HEAD_SHA": HEAD,
            "REPO": "example/repo",
            "PR": "7",
            "REVIEW_CHAIN": "claude,off",
            "CLAUDE_REVIEW": value,
            "GITHUB_OUTPUT": str(output),
        }.items():
            monkeypatch.setenv(name, setting)
        monkeypatch.setattr(
            GATE.PullRequestApi, "upsert_report", lambda self, body: None
        )
        assert GATE.main() == 0
        assert ("verdict=DEFERRED" in output.read_text()) is deferred


class TestBlockingStillExitsZero:
    def test_the_outputs_reach_the_caller(self, monkeypatch, tmp_path):
        # The caller fails its job on `verdict`; the script itself never fails on BLOCKING.
        output = tmp_path / "output"
        for name, setting in {
            "HEAD_SHA": HEAD,
            "REPO": "example/repo",
            "PR": "7",
            "REVIEW_CHAIN": "gemini",
            "GITHUB_OUTPUT": str(output),
        }.items():
            monkeypatch.setenv(name, setting)
        monkeypatch.setattr(
            GATE.PullRequestApi, "upsert_report", lambda self, body: None
        )
        assert GATE.main() == 0
        assert "verdict=BLOCKING\nsource=none" in output.read_text()


class TestTheApi:
    def test_pages_back_to_back_are_flattened(self):
        pages = '[{"id": 1}]\n[{"id": 2}][]'
        assert GATE.PullRequestApi.flatten(pages) == [{"id": 1}, {"id": 2}]

    def test_garbage_is_an_api_error(self):
        with pytest.raises(GATE.ApiError):
            GATE.PullRequestApi.flatten("<html>502</html>")

    def test_threads_pages_are_joined_and_errors_raise(self, monkeypatch):
        page = (
            '{"data": {"repository": {"pullRequest": {"reviewThreads": '
            '{"pageInfo": {"hasNextPage": false}, "nodes": [{"isResolved": true}]}}}}}'
        )
        monkeypatch.setattr(
            GATE.PullRequestApi, "_gh", staticmethod(lambda *a: page + page)
        )
        assert len(GATE.PullRequestApi("example/repo", 7).review_threads()) == 2
        monkeypatch.setattr(
            GATE.PullRequestApi,
            "_gh",
            staticmethod(lambda *a: '{"errors": [{"message": "x"}]}'),
        )
        with pytest.raises(GATE.ApiError):
            GATE.PullRequestApi("example/repo", 7).review_threads()

    def test_the_report_comment_is_edited_in_place(self, monkeypatch):
        calls = []
        mine = {
            "id": 42,
            "user": {"login": "github-actions[bot]"},
            "body": "<!-- omnia-review-gate -->",
        }

        def gh(*args):
            calls.append(args)
            return json.dumps([mine]) if "--paginate" in args else "{}"

        monkeypatch.setattr(GATE.PullRequestApi, "_gh", staticmethod(gh))
        GATE.PullRequestApi("example/repo", 7).upsert_report("## Review gate\n")
        assert calls[-1][:3] == ("-X", "PATCH", "repos/example/repo/issues/comments/42")

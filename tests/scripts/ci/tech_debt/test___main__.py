"""Tests for one update of the issue (:class:`TechDebtRun`) and its entry point."""

from __future__ import annotations

from tech_debt import __main__ as entry
from tech_debt.__main__ import TechDebtRun
from tech_debt.ledger import DebtLedger
from tech_debt.touched import TouchedDebt

from tests.scripts.ci.tech_debt.recorded import FakeRepo


def run(repo: FakeRepo, numbers=(7,), **options) -> list[str]:
    said: list[str] = []
    assert TechDebtRun(repo, "main", out=said.append, **options).run(numbers) == 0
    return said


def lines(repo: FakeRepo) -> list[str]:
    assert repo.issue is not None
    return [l for l in repo.issue["body"].splitlines() if "<!-- td:" in l]


class TestTheFirstRun:
    def test_it_creates_the_issue_with_every_finding_but_deleted_files(self):
        repo = FakeRepo()
        said = run(repo)
        assert repo.writes == ["create"]
        body = repo.issue["body"]
        assert body.startswith(DebtLedger.MARKER)
        assert len(lines(repo)) == 2 + 4 + 4  # the thread in gone.py is not added
        assert "gone.py" not in body
        assert said[0] == "10 added, 0 fixed, 0 obsolete; 10 open."


class TestIdempotence:
    def test_a_re_run_writes_nothing(self):
        repo = FakeRepo()
        run(repo)
        before = repo.issue["body"]
        said = run(repo)
        assert repo.writes == ["create"]
        assert repo.issue["body"] == before
        assert said[-1] == "Issue #1 is already up to date."


class TestTicking:
    def test_a_merged_pr_naming_fixes_ticks_them(self):
        repo = FakeRepo()
        run(repo)
        first, second = (l.rsplit("td:", 1)[1][:8] for l in lines(repo)[:2])
        repo.pulls[9] = {
            "number": 9,
            "merged_at": "2026-12-11T10:00:00Z",
            "body": f"## Content\n- tidy up\n\nFixes td:{first}\nFixes td:{second}\n",
        }
        said = run(repo, numbers=(9,))
        assert repo.writes == ["create", "update"]
        ticked = [l for l in lines(repo) if l.startswith("- [x]")]
        assert len(ticked) == 2 and all("(fixed in #9)" in l for l in ticked)
        assert said[0] == "0 added, 2 fixed, 0 obsolete; 8 open."

    def test_items_in_files_removed_later_are_ticked_obsolete(self):
        repo = FakeRepo()
        run(repo)
        repo.gone = frozenset({"src/app/relay.py"})
        run(repo, numbers=())
        obsolete = [l for l in lines(repo) if "(obsolete: file removed)" in l]
        assert len(obsolete) == 2 and all("src/app/relay.py" in l for l in obsolete)

    def test_an_unmerged_pr_adds_nothing(self):
        repo = FakeRepo()
        repo.pulls[7]["merged_at"] = None
        said = run(repo)
        assert said[0] == "#7 is not merged: nothing to collect."
        assert lines(repo) == []


class TestOptions:
    def test_a_source_filter_and_a_dry_run(self):
        repo = FakeRepo()
        said = run(repo, sources=("coderabbit",), dry_run=True)
        assert repo.writes == []
        assert said[0].startswith("6 added")
        assert "· claude ·" not in said[-1]

    def test_more_than_fifteen_open_items_asks_for_a_cleanup(self):
        repo = FakeRepo()
        repo.pulls[8] = dict(repo.pulls[7], number=8)
        repo.sources = lambda n: FakeRepo().sources(7) if n == 7 else _renamed()
        said = run(repo, numbers=(7, 8))
        assert any("open a cleanup PR" in s for s in said)


def _renamed():
    threads, reviews, comments = FakeRepo().sources(7)
    for node in threads:
        node["path"] = node["path"].replace("src/app", "src/other")
    for review in reviews:
        review["body"] = review["body"].replace("src/app", "src/other")
    for comment in comments:
        comment["body"] = comment["body"].replace("src/app", "src/other")
    return threads, reviews, comments


class TestTheTouchedMode:
    def test_it_syncs_the_sticky_comment_with_the_items_in_the_changed_files(
        self, monkeypatch, capsys
    ):
        repo = FakeRepo()
        run(repo)
        synced = {}
        monkeypatch.setattr(entry, "TechDebtApi", lambda name: repo)
        repo.changed_files = lambda number: ["src/app/relay.py"]

        def sync(number, marker, body):
            synced.update(number=number, marker=marker, body=body)
            return "posted"

        repo.sync_comment = sync
        assert (
            entry.main(["--mode", "touched"], {"REPO": "example/repo", "PR": "8"}) == 0
        )
        assert synced["number"] == 8 and synced["marker"] == TouchedDebt.MARKER
        assert synced["body"].count("Fixes td:") == 2  # the relay.py thread and nitpick
        assert "Tech debt comment on #8: posted." in capsys.readouterr().out

    def test_without_an_issue_the_comment_goes(self, monkeypatch):
        repo = FakeRepo()
        synced = {}
        repo.changed_files = lambda number: ["src/app/relay.py"]
        repo.sync_comment = lambda number, marker, body: synced.setdefault("b", body)
        assert entry.touched(repo, 8) is None
        assert synced == {"b": None}


class TestTheEntryPoint:
    def test_any_error_is_a_warning_and_exit_zero(self, monkeypatch, capsys):
        def broken(self, number):
            raise RuntimeError("HTTP 502")

        monkeypatch.setattr(entry.TechDebtApi, "pull", broken)
        assert entry.main([], {"REPO": "example/repo", "PR": "7"}) == 0
        assert "::warning::Tech debt: not updated (RuntimeError: HTTP 502)" in (
            capsys.readouterr().out
        )

    def test_seeding_reads_the_last_merged_prs_and_skips_some(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(
            entry.TechDebtApi, "merged_pulls", lambda self, n: [53, 55, 61]
        )
        monkeypatch.setattr(
            entry.TechDebtRun,
            "run",
            lambda self, numbers: seen.setdefault("n", numbers) and 0,
        )
        assert (
            entry.main(["--repo", "example/repo", "--seed", "50", "--skip", "55"], {})
            == 0
        )
        assert seen["n"] == [53, 61]

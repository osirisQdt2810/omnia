"""Tests for one update of the issue (:class:`TechDebtRun`) and its entry point."""

from __future__ import annotations

from tech_debt import __main__ as entry
from tech_debt.__main__ import TechDebtRun
from tech_debt.issue import DebtIndex
from tech_debt.touched import TouchedDebt

from tests.scripts.ci.tech_debt.recorded import FakeRepo, recorded


def run(repo: FakeRepo, numbers=(7,), **options) -> list[str]:
    said: list[str] = []
    assert TechDebtRun(repo, "main", out=said.append, **options).run(numbers) == 0
    return said


def lines(repo: FakeRepo) -> list[str]:
    return [l for body in repo.bodies() for l in body.splitlines() if "<!-- td:" in l]


class TestTheFirstRun:
    def test_it_creates_the_issue_and_one_comment_with_every_finding_but_deleted_files(
        self,
    ):
        repo = FakeRepo()
        said = run(repo)
        assert repo.writes == ["create", "post", "update"]
        (comment,) = repo.bodies()
        assert comment.startswith(
            "<!-- tech-debt-pr=7 -->\n### From #7 (Warm-up lanes): 10 items\n"
        )
        assert len(lines(repo)) == 2 + 4 + 4  # the thread in gone.py is not added
        assert "gone.py" not in comment
        body = repo.issue["body"]
        assert body.startswith(f"{DebtIndex.MARKER}\n**10 open** of 10 items.")
        assert "<!-- td:" not in body
        assert (
            "[#7 (Warm-up lanes)](https://github.com/example/repo/issues/1#issuecomment-900): 10 open of 10"
            in body
        )
        assert said[0] == "10 added, 0 fixed, 0 obsolete; 10 open."


class TestAnUntrustedPoster:
    def test_the_body_keeps_its_checklist_when_the_comments_would_not_be_read_back(
        self,
    ):
        # td:1e5cc0fb: a local run under a login the next run does not trust.
        repo = FakeRepo()
        repo.issue = {
            "number": 1,
            "title": "Tech debt",
            "body": "- [ ] **Old.** — `a.py`",
        }
        repo.poster = "someone-else"
        said = run(repo)
        assert "update" not in repo.writes
        assert repo.issue["body"] == "- [ ] **Old.** — `a.py`"
        assert any("posted as someone-else" in line for line in said)


class TestARefusedWrite:
    def test_the_other_comments_are_written_and_the_index_is_left(self):
        from review_gate.pull_request import ApiError

        repo = FakeRepo()
        run(repo)
        first = lines(repo)[0].rsplit("td:", 1)[1][:8]
        repo.pulls[9] = {
            "number": 9,
            "title": "Tidy",
            "merged_at": "2026-12-11T10:00:00Z",
            "body": f"Fixes td:{first}\n",
        }
        before = repo.issue["body"]

        def refuse(comment_id, body):
            raise ApiError("HTTP 403")

        repo.edit_comment = refuse
        said = run(repo, numbers=(9,))
        assert repo.issue["body"] == before
        assert any("could not write Tech debt comment" in line for line in said)
        assert any("issue body is left unchanged" in line for line in said)


class TestAConcurrentEdit:
    def test_a_comment_edited_since_it_was_read_is_not_overwritten(self):
        repo = FakeRepo()
        run(repo)
        first = lines(repo)[0].rsplit("td:", 1)[1][:8]
        repo.pulls[9] = {
            "number": 9,
            "title": "Tidy",
            "merged_at": "2026-12-11T10:00:00Z",
            "body": f"Fixes td:{first}\n",
        }
        read = repo.comment
        edited = {"body": "a person's edit"}
        repo.comment = lambda comment_id: {**read(comment_id), **edited}
        said = run(repo, numbers=(9,))
        assert "edit" not in repo.writes[3:]
        assert any("edited since this run read it" in line for line in said)


class TestIdempotence:
    def test_a_re_run_writes_nothing(self):
        repo = FakeRepo()
        run(repo)
        before = (repo.issue["body"], repo.bodies())
        said = run(repo)
        assert repo.writes == ["create", "post", "update"]
        assert (repo.issue["body"], repo.bodies()) == before
        assert said[-1] == "Issue #1 is already up to date."


class TestTicking:
    def test_a_merged_pr_naming_fixes_ticks_them_in_their_comment(self):
        repo = FakeRepo()
        run(repo)
        first, second = (l.rsplit("td:", 1)[1][:8] for l in lines(repo)[:2])
        repo.pulls[9] = {
            "number": 9,
            "title": "Tidy",
            "merged_at": "2026-12-11T10:00:00Z",
            "body": f"## Content\n- tidy up\n\nFixes td:{first}\nFixes td:{second}\n",
        }
        said = run(repo, numbers=(9,))
        assert repo.writes == ["create", "post", "update", "edit", "update"]
        ticked = [l for l in lines(repo) if l.startswith("- [x]")]
        assert len(ticked) == 2 and all("(fixed in #9)" in l for l in ticked)
        assert said[0] == "0 added, 2 fixed, 0 obsolete; 8 open."
        assert ": 8 open of 10" in repo.issue["body"]

    def test_a_seed_applies_each_prs_fixes_before_the_next_prs_findings(self):
        scratch = FakeRepo()
        run(scratch)
        first = lines(scratch)[0].rsplit("td:", 1)[1][:8]
        repo = FakeRepo()
        recorded_sources = repo.sources
        repo.sources = lambda n: recorded_sources(7 if n == 9 else n)
        repo.pulls[8] = {
            "number": 8,
            "title": "Fix",
            "merged_at": "2026-12-11T10:00:00Z",
            "body": f"Fixes td:{first}\n",
        }
        repo.pulls[9] = {
            "number": 9,
            "title": "Again",
            "merged_at": "2026-12-12T10:00:00Z",
            "body": "",
        }
        run(repo, numbers=(9, 8, 7))  # newest first, as --seed lists them
        assert any(
            f"recurrence of td:{first} (fixed in #8)" in line for line in lines(repo)
        )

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


class TestRecordedComments:
    def test_regressions_hand_ticks_and_strangers_on_a_recorded_issue(self):
        repo = FakeRepo()
        repo.issue = {"number": 1, "title": "Tech debt", "body": ""}
        repo.comments = recorded("debt_comments")
        hand_ticked = repo.comments[0]["body"].splitlines()[4]
        said = run(repo)
        # 10 findings: 2 open already (not added), 2 back as recurrences; the gone.py
        # item of #6 is ticked obsolete.
        assert said[0] == "8 added, 0 fixed, 1 obsolete; 10 open."
        new = repo.bodies()[-1]
        assert new.startswith(
            "<!-- tech-debt-pr=7 -->\n### From #7 (Warm-up lanes): 8 items"
        )
        assert "recurrence of td:d9369e27 (fixed in #6)" in new
        assert "recurrence of td:d4d9d8cc (ticked by hand)" in new
        assert hand_ticked in repo.bodies()[0].splitlines()
        assert repo.comments[1]["body"] == recorded("debt_comments")[1]["body"]
        assert repo.writes == ["edit", "post", "update"]


class TestTheMigration:
    def test_a_legacy_issue_body_moves_into_comments_once(self, monkeypatch):
        legacy = recorded("legacy_issue")
        repo = FakeRepo()
        repo.issue = legacy["issue"]
        repo.pulls.update({int(n): p for n, p in legacy["pulls"].items()})
        old_ids = [
            l.rsplit("td:", 1)[1][:8]
            for l in repo.issue["body"].splitlines()
            if "<!-- td:" in l
        ]
        said = run(repo, numbers=())
        assert (
            said[0]
            == "3 moved from the issue body, 0 added, 0 fixed, 0 obsolete; 2 open."
        )
        assert [b.splitlines()[1] for b in repo.bodies()] == [
            "### From #3 (Preview input): 2 items",
            "### From #4 (Poller timeout): 1 item",
        ]
        assert [l.rsplit("td:", 1)[1][:8] for l in lines(repo)] == old_ids
        assert "<!-- td:" not in repo.issue["body"]
        writes = list(repo.writes)
        run(repo, numbers=())
        assert repo.writes == writes

    def test_the_migrate_flag_collects_no_pr(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(
            entry.TechDebtRun,
            "run",
            lambda self, numbers: seen.update(n=numbers) or 0,
        )
        assert entry.main(["--repo", "example/repo", "--migrate"], {}) == 0
        assert seen["n"] == []


class TestOptions:
    def test_a_source_filter_and_a_dry_run(self):
        repo = FakeRepo()
        said = run(repo, sources=("coderabbit",), dry_run=True)
        assert repo.writes == []
        assert said[0].startswith("6 added")
        printed = "\n".join(said)
        assert "<!-- tech-debt-pr=7 -->" in printed and "· claude ·" not in printed
        assert printed.endswith("- #7 (Warm-up lanes): 6 open of 6\n")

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

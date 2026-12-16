"""Update the "Tech debt" issue (``python -m tech_debt``, from the action's folder).

In CI, after a PR merges, it reads ``REPO``, ``PR``, ``DEFAULT_BRANCH`` (default ``main``) and
``GH_TOKEN`` from the environment the action sets. Locally, ``--seed N`` fills the issue once
from the ``N`` most recently merged PRs (``--repo owner/name``; ``--source coderabbit`` keeps
one source, ``--skip 55`` leaves a PR out, ``--dry-run`` prints the comments and the body
instead of writing them), and ``--migrate`` collects no PR: it moves the issue's old body
checklist into per-PR comments and rewrites the body as the index (any run does that first;
idempotent). With ``--mode touched`` (on an open PR) it instead posts, edits or deletes the PR's one
sticky comment listing the open items in the files the PR changes (:class:`TouchedDebt`). It
always exits 0: a tech-debt failure is logged as a warning and never fails the caller's
pipeline.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from review_gate.pull_request import ApiError
from tech_debt.collect import TechDebtExporter
from tech_debt.github import TechDebtApi
from tech_debt.issue import DebtLedger
from tech_debt.item import DebtItem
from tech_debt.touched import TouchedDebt


class TechDebtRun:
    """One update of the issue from some merged PRs."""

    def __init__(
        self,
        api: TechDebtApi,
        branch: str,
        dry_run: bool = False,
        sources: Sequence[str] = TechDebtExporter.SOURCES,
        out: Callable[[str], None] = print,
    ) -> None:
        self._api = api
        self._branch = branch
        self._dry_run = dry_run
        self._sources = tuple(sources)
        self._out = out
        self._exists: dict[str, bool] = {}
        self._pulls: dict[int, dict[str, Any]] = {}

    def run(self, numbers: Sequence[int]) -> int:
        """Collect the PRs' findings and fixes into the issue; return 0.

        Each PR's findings are added, then its fixes ticked, one PR at a time in merge
        order: a finding fixed by one PR and reported again by a later one comes back as a
        recurrence, as it does when the PRs are collected one run each.
        """
        merged: list[tuple[str, list[DebtItem], list[tuple[str, int]]]] = []
        for number in numbers:
            pull = self._pull(number)
            if not pull.get("merged_at"):
                self._out(f"#{number} is not merged: nothing to collect.")
                continue
            items = TechDebtExporter(number).collect(*self._api.sources(number))
            fixes = [(i, number) for i in DebtLedger.fixes(pull.get("body") or "")]
            merged.append((str(pull["merged_at"]), items, fixes))
        issue, ledger = self._api.ledger()
        moved = ledger.migrate(self.title)
        added: list[DebtItem] = []
        fixed: list[str] = []
        for _when, items, fixes in sorted(merged, key=lambda entry: entry[0]):
            # A finding in a file that is already gone is never added (nothing to fix).
            added += ledger.add(
                (
                    i
                    for i in items
                    if i.source in self._sources and (not i.path or self.exists(i.path))
                ),
                self.title,
            )
            fixed += ledger.tick_fixed(fixes)
        obsolete = ledger.tick_obsolete(self.exists)
        opened = len(ledger.open_items())
        moving = f"{moved} moved from the issue body, " if moved else ""
        self._out(
            f"{moving}{len(added)} added, {len(fixed)} fixed, {len(obsolete)} obsolete;"
            f" {opened} open."
        )
        if opened > DebtLedger.CLEANUP_AT:
            self._out(
                f"::notice::More than {DebtLedger.CLEANUP_AT} tech-debt items are open:"
                " open a cleanup PR."
            )
        if self._dry_run:
            for comment in ledger.comments():
                if comment.changed:
                    self._out(comment.render())
            self._out(ledger.body())
            return 0
        self._write(issue, ledger)
        return 0

    def title(self, number: int) -> str:
        """The title of PR ``number`` (read once), for its comment's heading."""
        if not number:
            return "no PR named"
        return self._pull(number).get("title") or ""

    def _pull(self, number: int) -> dict[str, Any]:
        if number not in self._pulls:
            self._pulls[number] = self._api.pull(number)
        return self._pulls[number]

    def _write(self, issue: dict[str, Any] | None, ledger: DebtLedger) -> None:
        """Post the new comments, edit the changed ones, then rewrite the index.

        A write GitHub refuses, or an edit of a comment changed since it was read, is a warning
        and the next comment is still written; the index is then left as it is (it would describe a state the comments do not hold), and the
        next run tries the refused write again.
        """
        if issue is None:
            issue = self._api.create_issue(ledger.body())
            self._out(f"Created issue #{issue.get('number')}.")
        number = issue["number"]
        writes = 0
        untrusted = ""
        refused = 0
        for comment in ledger.comments():
            try:
                if comment.id is None:
                    posted = self._api.post_comment(number, comment.render())
                    if not DebtLedger.trusted(posted, self._api.authors):
                        untrusted = (posted.get("user") or {}).get("login") or "?"
                    comment.posted(posted)
                elif comment.changed:
                    # GitHub takes no version precondition: an edit made since this run
                    # read the comment (a person's tick) is kept, and the next run redoes it.
                    now = self._api.comment(comment.id).get("body") or ""
                    if now.replace("\r\n", "\n") != comment.read_body:
                        raise ApiError("edited since this run read it")
                    comment.posted(self._api.edit_comment(comment.id, comment.render()))
                else:
                    continue
            except ApiError as error:
                refused += 1
                self._out(
                    f"::warning::could not write Tech debt comment {comment.id or '(new)'}:"
                    f" {error}"
                )
                continue
            writes += 1
        body = ledger.body()
        if refused:
            self._out(
                f"::warning::{refused} Tech debt comment(s) were not written; the issue"
                " body is left unchanged until a run writes them."
            )
        elif untrusted:
            # The next run reads no comment of this login, so an index replacing the old
            # checklist would hide the items those comments hold: keep the body as it is.
            self._out(
                f"::warning::Tech debt comments were posted as {untrusted}, whose comments"
                " are not read back; the issue body is left unchanged."
            )
        elif body != (issue.get("body") or "").replace("\r\n", "\n"):
            self._api.update_issue(number, body)
            writes += 1
        self._out(
            f"Updated issue #{number} ({writes} write(s))."
            if writes
            else f"Issue #{number} is already up to date."
        )

    def exists(self, path: str) -> bool:
        """Whether ``path`` exists on the default branch (asked once per path)."""
        if path not in self._exists:
            self._exists[path] = self._api.exists(path, self._branch)
        return self._exists[path]


def touched(api: TechDebtApi, number: int) -> str:
    """Sync PR ``number``'s sticky comment with the open items in its files; return what
    was done."""
    issue, ledger = api.ledger()
    body = None
    if issue is not None:
        debt = TouchedDebt(ledger, issue.get("number"))
        body = debt.comment(api.changed_files(number))
    return api.sync_comment(number, TouchedDebt.MARKER, body)


def main(
    argv: Sequence[str] | None = None, environ: Mapping[str, str] = os.environ
) -> int:
    """Run for the merged PR the environment names, ``--seed`` from the last N, or
    ``--migrate`` alone."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="python -m tech_debt")
    parser.add_argument("--repo", default=environ.get("REPO", ""))
    parser.add_argument("--seed", type=int, default=0, metavar="N")
    parser.add_argument("--source", action="append", choices=TechDebtExporter.SOURCES)
    parser.add_argument("--skip", action="append", type=int, default=[], metavar="PR")
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mode", choices=("collect", "touched"), default="collect")
    args = parser.parse_args(argv)
    try:
        api = TechDebtApi(args.repo)
        if args.mode == "touched":
            done = touched(api, int(environ["PR"]))
            print(f"Tech debt comment on #{environ['PR']}: {done}.")
            return 0
        if args.migrate:
            numbers = []
        elif args.seed:
            numbers = api.merged_pulls(args.seed)
        else:
            numbers = [int(environ["PR"])]
        run = TechDebtRun(
            api,
            environ.get("DEFAULT_BRANCH") or "main",
            args.dry_run,
            args.source or TechDebtExporter.SOURCES,
        )
        return run.run([n for n in numbers if n not in args.skip])
    except Exception as error:
        print(f"::warning::Tech debt: not updated ({type(error).__name__}: {error})")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

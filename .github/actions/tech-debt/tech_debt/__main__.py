"""Update the "Tech debt" issue (``python -m tech_debt``, from the action's folder).

In CI, after a PR merges, it reads ``REPO``, ``PR``, ``DEFAULT_BRANCH`` (default ``main``) and
``GH_TOKEN`` from the environment the action sets. Locally, ``--seed N`` fills the issue once
from the ``N`` most recently merged PRs (``--repo owner/name``; ``--source coderabbit`` keeps
one source, ``--skip 55`` leaves a PR out, ``--dry-run`` prints the body instead of writing
it). With ``--mode touched`` (on an open PR) it instead posts, edits or deletes the PR's one
sticky comment listing the open items in the files the PR changes (:class:`TouchedDebt`). It
always exits 0: a tech-debt failure is logged as a warning and never fails the caller's
pipeline.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Mapping, Sequence

from tech_debt.collect import FindingCollector
from tech_debt.github import TechDebtApi
from tech_debt.item import DebtItem
from tech_debt.ledger import DebtLedger
from tech_debt.touched import TouchedDebt


class TechDebtRun:
    """One update of the issue from some merged PRs."""

    def __init__(
        self,
        api: TechDebtApi,
        branch: str,
        dry_run: bool = False,
        sources: Sequence[str] = ("coderabbit", "claude"),
        out: Callable[[str], None] = print,
    ) -> None:
        self._api = api
        self._branch = branch
        self._dry_run = dry_run
        self._sources = tuple(sources)
        self._out = out
        self._exists: dict[str, bool] = {}

    def run(self, numbers: Sequence[int]) -> int:
        """Collect the PRs' findings and fixes into the issue; return 0."""
        items: list[DebtItem] = []
        fixes: list[tuple[str, int]] = []
        for number in numbers:
            pull = self._api.pull(number)
            if not pull.get("merged_at"):
                self._out(f"#{number} is not merged: nothing to collect.")
                continue
            items += FindingCollector(number).collect(*self._api.sources(number))
            fixes += [(i, number) for i in DebtLedger.fixes(pull.get("body") or "")]
        issue = self._api.find_issue()
        ledger = DebtLedger((issue.get("body") or "") if issue else DebtLedger.HEADER)
        # A finding in a file that is already gone is never added (nothing left to fix).
        added = ledger.add(
            i
            for i in items
            if i.source in self._sources and (not i.path or self.exists(i.path))
        )
        fixed = ledger.tick_fixed(fixes)
        obsolete = ledger.tick_obsolete(self.exists)
        body = ledger.render()
        self._out(
            f"{len(added)} added, {len(fixed)} fixed, {len(obsolete)} obsolete;"
            f" {len(ledger.open_items())} open."
        )
        if len(ledger.open_items()) > DebtLedger.CLEANUP_AT:
            self._out(
                f"::notice::More than {DebtLedger.CLEANUP_AT} tech-debt items are open:"
                " open a cleanup PR."
            )
        if self._dry_run:
            self._out(body)
        elif issue is None:
            created = self._api.create_issue(body)
            self._out(f"Created issue #{created.get('number')}.")
        elif body != (issue.get("body") or "").replace("\r\n", "\n"):
            self._api.update_issue(issue["number"], body)
            self._out(f"Updated issue #{issue['number']}.")
        else:
            self._out(f"Issue #{issue['number']} is already up to date.")
        return 0

    def exists(self, path: str) -> bool:
        """Whether ``path`` exists on the default branch (asked once per path)."""
        if path not in self._exists:
            self._exists[path] = self._api.exists(path, self._branch)
        return self._exists[path]


def touched(api: TechDebtApi, number: int) -> str:
    """Sync PR ``number``'s sticky comment with the open items in its files; return what
    was done."""
    issue = api.find_issue()
    body = None
    if issue is not None:
        debt = TouchedDebt(issue.get("body") or "", issue.get("number"))
        body = debt.comment(api.changed_files(number))
    return api.sync_comment(number, TouchedDebt.MARKER, body)


def main(
    argv: Sequence[str] | None = None, environ: Mapping[str, str] = os.environ
) -> int:
    """Run for the merged PR the environment names, or ``--seed`` from the last N."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="python -m tech_debt")
    parser.add_argument("--repo", default=environ.get("REPO", ""))
    parser.add_argument("--seed", type=int, default=0, metavar="N")
    parser.add_argument("--source", action="append", choices=("coderabbit", "claude"))
    parser.add_argument("--skip", action="append", type=int, default=[], metavar="PR")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mode", choices=("collect", "touched"), default="collect")
    args = parser.parse_args(argv)
    try:
        api = TechDebtApi(args.repo)
        if args.mode == "touched":
            done = touched(api, int(environ["PR"]))
            print(f"Tech debt comment on #{environ['PR']}: {done}.")
            return 0
        numbers = api.merged_pulls(args.seed) if args.seed else [int(environ["PR"])]
        run = TechDebtRun(
            api,
            environ.get("DEFAULT_BRANCH") or "main",
            args.dry_run,
            args.source or ("coderabbit", "claude"),
        )
        return run.run([n for n in numbers if n not in args.skip])
    except Exception as error:
        print(f"::warning::Tech debt: not updated ({type(error).__name__}: {error})")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

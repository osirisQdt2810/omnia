"""Print the open Tech debt items in the files this branch changes (``python -m
scripts.dev.tech_debt_touched``).

The same list the PR pipeline's sticky comment shows (the Tech debt action's ``--mode
touched``), for the current branch against ``origin/main`` (its merge base, uncommitted changes
included), so a local session sees it before it pushes. ``--repo owner/name`` overrides the
repo read from the ``origin`` remote; ``--base`` the branch compared with. Reads the issue and its
per-PR comments with the maintainer's ``gh`` login; prints nothing to fix when no open item applies.

Stdlib only; it reuses the ``tech_debt`` package beside the action in ``.github/actions/``.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from scripts.console import Utf8Console

#: The repository this script belongs to.
ROOT = Path(__file__).resolve().parents[2]


class TechDebtTouched:
    """One checkout: the files its branch changes and the repo whose issue it reads."""

    REMOTE = re.compile(r"[:/](?P<repo>[^/:]+/[^/]+?)(?:\.git)?/?$")

    def __init__(self, root: Path = ROOT) -> None:
        self._root = root

    def changed(self, base: str) -> list[str]:
        """Return the files changed since the branch left ``base``, uncommitted included (a
        renamed file under both names, as the PR's file list gives it)."""
        fork = self._git("merge-base", base, "HEAD").strip()
        names = self._git("diff", "--name-only", "--no-renames", fork).splitlines()
        return [line for line in names if line]

    def repo(self) -> str:
        """Return ``owner/name`` of the ``origin`` remote."""
        url = self._git("remote", "get-url", "origin").strip()
        found = self.REMOTE.search(url)
        if not found:
            raise ValueError(f"cannot read owner/name from the origin remote {url!r}")
        return found["repo"]

    def report(self, repo: str, base: str) -> str:
        """Return the lines to print for ``repo``'s issue and this branch."""
        for action in ("tech-debt", "review-gate"):
            path = str(self._root / ".github" / "actions" / action)
            if path not in sys.path:
                sys.path.insert(0, path)
        from tech_debt.github import TechDebtApi
        from tech_debt.touched import TouchedDebt

        issue, ledger = TechDebtApi(repo).ledger()
        if issue is None:
            return f"{repo} has no open Tech debt issue.\n"
        text = TouchedDebt(ledger).text(self.changed(base))
        return text or "No open Tech debt item in the files this branch changes.\n"

    def _git(self, *args: str) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=self._root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        return done.stdout


def main(argv: Sequence[str] | None = None) -> int:
    """Print the list; exit 1 when git or the issue cannot be read."""
    Utf8Console.enable()
    parser = argparse.ArgumentParser(prog="python -m scripts.dev.tech_debt_touched")
    parser.add_argument("--repo", default="")
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args(argv)
    checkout = TechDebtTouched()
    try:
        print(checkout.report(args.repo or checkout.repo(), args.base), end="")
    except Exception as error:  # git, the remote, or an API error from tech_debt
        print(f"tech_debt_touched: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

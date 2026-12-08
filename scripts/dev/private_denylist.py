"""Block a commit that would publish a private word (the ``private-denylist`` pre-commit hook).

The words live in ``archive/private-denylist.txt``, one per line (``#`` starts a comment). The
file is git-ignored and exists only on the maintainer's machines, so the hook does nothing
anywhere else (CI, a fresh clone). Looked up in this checkout first, then in the main worktree,
so a ``git worktree`` shares the one list.

Two hook stages call it:

- ``pre-commit``: ``python3 -m scripts.dev.private_denylist`` reads the lines the staged diff
  adds (a line that removes a word is the fix, not the leak);
- ``commit-msg``: ``python3 -m scripts.dev.private_denylist <message file>`` reads the message.

A match is reported by file, line and the word's number in the list, never by the word, so the
hook's own output is safe to paste. Matching is case-insensitive and whole-word.

Stdlib only: pre-commit runs it with the system interpreter (``language: system``).
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from scripts.console import Utf8Console

#: Where the list lives, relative to a worktree's root.
DENYLIST = Path("archive") / "private-denylist.txt"


class PrivateDenylist:
    """The private words, and where a text or a staged diff contains one."""

    def __init__(self, words: list[str]) -> None:
        self._patterns = [
            re.compile(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", re.IGNORECASE)
            for word in words
        ]

    @classmethod
    def read(cls, path: Path) -> PrivateDenylist:
        """Read the list at ``path``: one word per line, ``#`` comments and blanks skipped."""
        lines = path.read_text(encoding="utf-8").splitlines()
        return cls([w for w in (line.split("#")[0].strip() for line in lines) if w])

    @staticmethod
    def locate(root: Path) -> Path | None:
        """Return the list for the checkout at ``root``: its own, else the main worktree's.

        The main worktree is the one the shared git directory belongs to: its parent, or for a
        submodule (whose git directory sits in the parent's ``.git/modules/``) the folder its
        ``core.worktree`` names.
        """
        candidates = [root / DENYLIST]
        common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if common:
            shared = Path(common)
            worktree = _git(
                root, "config", "--file", str(shared / "config"), "core.worktree"
            )
            main_root = (shared / worktree).resolve() if worktree else shared.parent
            candidates.append(main_root / DENYLIST)
        return next((path for path in candidates if path.is_file()), None)

    def matches(self, text: str) -> list[int]:
        """Return the 1-based numbers of the listed words ``text`` contains."""
        return [n for n, rx in enumerate(self._patterns, 1) if rx.search(text)]

    @staticmethod
    def added_lines(diff: str) -> Iterator[tuple[str, int, str]]:
        """Yield ``(path, line number, text)`` for every line a ``-U0`` diff adds."""
        path, number = "", 0
        for line in diff.splitlines():
            if line.startswith("+++ "):
                path = line[4:].removeprefix("b/")
            elif line.startswith("@@"):
                found = re.search(r"\+(\d+)", line)
                number = int(found.group(1)) if found else 0
            elif line.startswith("+"):
                yield path, number, line[1:]
                number += 1

    def problems_in_diff(self, diff: str) -> list[str]:
        """Describe every added line that holds a listed word."""
        return [
            f"{path}:{number}: word #{n}"
            for path, number, text in self.added_lines(diff)
            for n in self.matches(text)
        ]

    def problems_in_paths(self, paths: Iterable[str]) -> list[str]:
        """Describe every staged path that holds a listed word (a rename or a binary too)."""
        return [
            f"{path}: the path has word #{n}"
            for path in paths
            for n in self.matches(path)
        ]

    def problems_in_message(self, message: str) -> list[str]:
        """Describe every line of a commit message that holds a listed word."""
        return [
            f"commit message line {number}: word #{n}"
            for number, line in enumerate(message.splitlines(), 1)
            if not line.startswith("#")  # git's own comment lines are not committed
            for n in self.matches(line)
        ]


def _git(root: Path, *args: str) -> str:
    """Return git's trimmed output in ``root``, or an empty string when the command fails."""
    done = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False
    )
    return done.stdout.strip() if done.returncode == 0 else ""


def _staged(root: Path, *args: str) -> str:
    """Return ``git diff --cached <args>`` in ``root``; empty when git fails."""
    done = subprocess.run(
        ["git", "-c", "core.quotePath=false", "diff", "--cached", "--no-color", *args],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return done.stdout.decode("utf-8", errors="replace") if done.returncode == 0 else ""


def main(argv: list[str]) -> int:
    """Run the hook; ``argv`` is the commit-message file at the commit-msg stage, else empty."""
    Utf8Console.enable()
    root = Path.cwd()
    path = PrivateDenylist.locate(root)
    if path is None:
        return 0
    denylist = PrivateDenylist.read(path)
    if argv:
        problems = denylist.problems_in_message(
            Path(argv[0]).read_text(encoding="utf-8")
        )
    else:
        paths = _staged(root, "--name-only", "-z", "--diff-filter=ACMR").split("\0")
        problems = denylist.problems_in_paths(filter(None, paths))
        problems += denylist.problems_in_diff(_staged(root, "-U0"))
    if not problems:
        return 0
    print(
        f"Private words from {DENYLIST} would be committed (numbered as in that file):"
    )
    for problem in problems:
        print(f"  {problem}")
    print("Replace them with neutral stand-ins (CLAUDE.md, 'Privacy in public repos').")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

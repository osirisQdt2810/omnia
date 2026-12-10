"""The review gate: the repo variable ``REVIEW_CHAIN`` tried in order, for one PR head.

Run by the composite action beside this file (``action.yml``), which every repo's PR pipeline
uses: Omnia as ``./.github/actions/review-gate``, the others as
``osirisQdt2810/omnia/.github/actions/review-gate@<sha>``. This is the ONLY copy of the gate.

The chain is a comma list such as ``coderabbit,off`` (empty: :attr:`ReviewChain.DEFAULT`):

- ``claude``: the Claude review jobs decide (DEFERRED), when ``CLAUDE_REVIEW`` is not ``off``;
  when it is, the entry is unavailable and falls through;
- ``coderabbit``: CodeRabbit's review of the head (:class:`CodeRabbitPoller`, which never posts
  a command). BLOCKING at once when CodeRabbit skipped or paused the head (a config problem).
  Once its check is SUCCESS for the head: BLOCKING while a thread it opened and labelled
  Critical, Major or Minor is unresolved, outdated ones included (:class:`ReviewThread`),
  APPROVE once none is (:class:`CodeRabbitReading`). It falls through ONLY when CodeRabbit is
  unavailable: a rate/usage-limit notice, an API error, or no activity on the head in 8
  minutes. A review still running 12 minutes after it started (13 at most) is BLOCKING;
- ``gemini``: not wired yet, always falls through;
- ``off``: APPROVE, no review.

An unknown or empty entry falls through. When every entry falls through the gate is BLOCKING
(fails closed), with the source ``none``.

Inputs come from the environment the action sets: ``REPO``, ``PR``, ``HEAD_SHA``,
``REVIEW_CHAIN``, ``CLAUDE_REVIEW``, ``GH_TOKEN`` (for ``gh``) and the timings
``GATE_IDLE_MINUTES``, ``GATE_BUSY_MINUTES``, ``GATE_CAP_MINUTES``, ``GATE_POLL_SECONDS``.
Writes ``verdict`` and ``source`` to ``$GITHUB_OUTPUT`` and the report to
``$GITHUB_STEP_SUMMARY``, and posts the report as the PR's one gate comment, edited in place.
Exits 0 even on BLOCKING: the caller fails its job on the ``verdict`` output.

Stdlib only, Python 3.10+: it runs on the runner's own ``python3``, before anything is
installed. Tested by ``tests/scripts/ci/test_review_gate.py`` against the recorded API shapes
in ``fixtures/``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

APPROVE = "APPROVE"
BLOCKING = "BLOCKING"
#: The chain reached ``claude``: the Claude review job decides, the gate does not.
DEFERRED = "DEFERRED"


@dataclass(frozen=True)
class Finding:
    """One open review thread marked Critical, Major or Minor."""

    severity: str
    title: str
    url: str
    #: ``path:line`` of the comment.
    where: str = ""
    #: The short SHA of the commit whose review raised it.
    commit: str = ""

    def render(self) -> str:
        """Return the finding as one Markdown list item, saying which review raised it."""
        place = f" `{self.where}`" if self.where else ""
        origin = (
            f" — from CodeRabbit's review of `{self.commit}`, still unresolved"
            if self.commit
            else ""
        )
        return f"- **{self.severity}**{place}: [{self.title}]({self.url}){origin}"


@dataclass(frozen=True)
class Outcome:
    """One chain entry's answer: a verdict, or ``None`` to fall through to the next entry."""

    verdict: str | None
    reason: str
    #: The Critical/Major/Minor comments behind a BLOCKING verdict.
    findings: tuple[Finding, ...] = ()

    @classmethod
    def fall_through(cls, reason: str) -> Outcome:
        """Return the answer of an entry that could not decide."""
        return cls(None, reason)

    @property
    def decided(self) -> bool:
        """Whether this entry settled the gate (APPROVE, BLOCKING or DEFERRED)."""
        return self.verdict is not None


Item = dict[str, Any]


class ApiError(Exception):
    """A GitHub API call failed."""


class PullRequestApi:
    """The GitHub REST endpoints of one PR the gate needs."""

    MARKER = "<!-- omnia-review-gate -->"
    AUTHOR = "github-actions[bot]"

    def __init__(self, repo: str, number: int) -> None:
        self._repo = repo
        self._number = number

    THREADS = """
query($owner: String!, $name: String!, $number: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved isOutdated path line originalLine
          comments(first: 1) {
            nodes { author { login } body url originalCommit { abbreviatedOid } }
          }
        }
      }
    }
  }
}
"""

    def check_runs(self, sha: str) -> list[Item]:
        """Return the check runs on commit ``sha``."""
        pages = self._list(f"commits/{sha}/check-runs")
        return [run for page in pages for run in page.get("check_runs") or []]

    def reviews(self) -> list[Item]:
        """Return the PR's reviews."""
        return self._list(f"pulls/{self._number}/reviews")

    def issue_comments(self) -> list[Item]:
        """Return the PR's conversation comments."""
        return self._list(f"issues/{self._number}/comments")

    def review_threads(self) -> list[Item]:
        """Return the PR's review threads (GraphQL nodes), every page."""
        owner, _, name = self._repo.partition("/")
        pages = self.flatten(
            self._gh(
                "graphql",
                "--paginate",
                "-f",
                f"query={self.THREADS}",
                "-f",
                f"owner={owner}",
                "-f",
                f"name={name}",
                "-F",
                f"number={self._number}",
            )
        )
        threads: list[Item] = []
        for page in pages:
            if page.get("errors"):
                raise ApiError(f"GraphQL: {page['errors']}"[:300])
            pull = ((page.get("data") or {}).get("repository") or {}).get("pullRequest")
            if not pull:
                raise ApiError("GraphQL: no pull request in the answer")
            threads += pull["reviewThreads"]["nodes"]
        return threads

    def upsert_report(self, body: str) -> None:
        """Post the gate's report, or edit the one an earlier run posted."""
        body = f"{self.MARKER}\n{body}"
        existing = [
            c
            for c in self.issue_comments()
            if (c.get("user") or {}).get("login") == self.AUTHOR
            and self.MARKER in (c.get("body") or "")
        ]
        if existing:
            path = f"repos/{self._repo}/issues/comments/{existing[-1]['id']}"
            self._gh("-X", "PATCH", path, "-f", f"body={body}")
        else:
            path = f"repos/{self._repo}/issues/{self._number}/comments"
            self._gh("-X", "POST", path, "-f", f"body={body}")

    def _list(self, path: str) -> list[Item]:
        return self.flatten(self._gh("--paginate", f"repos/{self._repo}/{path}"))

    @staticmethod
    def flatten(text: str) -> list[Item]:
        """Return the items of ``gh api --paginate`` output: one JSON value per page.

        A page that is an array contributes its items; one that is an object, itself.
        """
        decoder = json.JSONDecoder()
        items: list[Item] = []
        index = 0
        text = text.strip()
        try:
            while index < len(text):
                value: Any
                value, index = decoder.raw_decode(text, index)
                items.extend(value if isinstance(value, list) else [value])
                while index < len(text) and text[index].isspace():
                    index += 1
        except json.JSONDecodeError as error:
            raise ApiError(f"unreadable API output: {error}") from error
        return items

    @staticmethod
    def _gh(*args: str) -> str:
        try:
            done = subprocess.run(
                ["gh", "api", *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ApiError(str(error)) from error
        if done.returncode != 0:
            raise ApiError(
                (done.stderr or done.stdout).strip()[:300] or "gh api failed"
            )
        return done.stdout


class SeverityLabel:
    """Finds a blocking severity label (Critical, Major, Minor) in a finding's opening lines."""

    #: The severity right after its badge image (``</picture> Major**``), its emoji
    #: (``_🟠 Major_``) or a ``|`` label separator, or alone in bold (``** Major**``); never a
    #: bold title that merely starts with the word. Not ``\b`` after the word: ``_`` (italic)
    #: is a word character.
    PATTERN = re.compile(
        r"(?:</picture>\s*(Critical|Major|Minor)\s*\*\*)"
        r"|(?:(?:🔴|🟠|🟡|\|)\s*[_*]*\s*(Critical|Major|Minor)(?![a-z]))"
        r"|(?:\*\*\s*(Critical|Major|Minor)\s*\*\*)",
        re.IGNORECASE,
    )
    #: Only the opening lines carry the labels; the prose below may say "a major refactor".
    OPENING_LINES = 3

    @classmethod
    def blocking(cls, text: str) -> str:
        """Return ``Critical``, ``Major`` or ``Minor`` from ``text``'s opening lines; else empty."""
        opening = [line for line in text.splitlines() if line.strip()]
        for line in opening[: cls.OPENING_LINES]:
            found = cls.PATTERN.search(line)
            if found:
                return next(group for group in found.groups() if group).capitalize()
        return ""


class ReviewThread:
    """One GraphQL review thread, judged as a blocking finding or not."""

    #: CodeRabbit's login: ``coderabbitai`` in GraphQL, ``coderabbitai[bot]`` in REST.
    BOTS = frozenset({"coderabbitai", "coderabbitai[bot]"})
    TITLE = re.compile(r"\*\*(.+?)\*\*")

    def __init__(self, node: Item) -> None:
        self._node = node
        comments = (node.get("comments") or {}).get("nodes") or []
        self._first: Item = comments[0] if comments else {}

    def blocking(self) -> Finding | None:
        """Return the thread as a finding when it is open, CodeRabbit's, and labelled to block."""
        if self._node.get("isResolved"):
            return None
        if ((self._first.get("author") or {}).get("login") or "") not in self.BOTS:
            return None
        body = self._first.get("body") or ""
        severity = SeverityLabel.blocking(body)
        if not severity:
            return None
        line = self._node.get("line") or self._node.get("originalLine") or ""
        where = f"{self._node.get('path') or ''}:{line}".rstrip(":")
        if self._node.get("isOutdated"):
            where += " (outdated)"
        commit = (self._first.get("originalCommit") or {}).get("abbreviatedOid") or ""
        return Finding(
            severity, self._title(body), self._first.get("url") or "", where, commit
        )

    @classmethod
    def _title(cls, body: str) -> str:
        """Return the comment's title: its first line that is all bold, past the label line."""
        for line in body.splitlines():
            found = cls.TITLE.fullmatch(line.strip())
            if found and "<" not in found[1]:
                return found[1].strip()[:120]
        return "(untitled comment)"


class CodeRabbitReading:
    """CodeRabbit's output for one head commit, judged as APPROVE, BLOCKING or fall-through."""

    BOT = "coderabbitai[bot]"
    CHECK = "CodeRabbit"
    COVERED = re.compile(r'"coveredCommitId":"([0-9a-f]{40})"')
    #: Notices are callouts (``> ## Rate limit exceeded``): only ``>`` lines are read, so a
    #: walkthrough's summary or a heading about a rate limiter or an upgrade is not one.
    LIMIT = re.compile(r"rate limit|review limit|usage limit|upgrade", re.IGNORECASE)
    #: Skipped or paused by configuration: CodeRabbit will not review the head until told.
    SKIPPED = re.compile(
        r"^>\s*#+\s*(?:Review skipped|Reviews? paused)", re.IGNORECASE | re.MULTILINE
    )
    PROCESSING = "Currently processing new changes"
    CONFIG = (
        "config: CodeRabbit skipped this commit (or paused its reviews); fix"
        " .coderabbit.yaml or comment `@coderabbitai review`"
    )

    def __init__(
        self,
        head: str,
        check_runs: list[Item],
        reviews: list[Item],
        issue_comments: list[Item],
        threads: list[Item],
        since: datetime | None = None,
    ) -> None:
        self._head = head
        self._checks = [
            run
            for run in check_runs
            if run.get("name") == self.CHECK and run.get("head_sha", head) == head
        ]
        self._reviews = [r for r in reviews if self._by_bot(r)]
        self._comments = [c for c in issue_comments if self._by_bot(c)]
        self._threads = [ReviewThread(node) for node in threads]
        #: A limit notice counts when it names the head or was written after this.
        self._since = since

    def judge(self) -> Outcome | None:
        """Return the verdict for the head, a fall-through, or ``None`` while it is pending."""
        if self._skipped():
            return Outcome(BLOCKING, self.CONFIG)
        if self._reviewed():
            findings = tuple(f for f in (t.blocking() for t in self._threads) if f)
            if findings:
                reason = f"{len(findings)} unresolved Critical/Major/Minor CodeRabbit thread(s)"
                return Outcome(BLOCKING, reason, findings)
            return Outcome(
                APPROVE, "reviewed this head; no unresolved Critical/Major/Minor thread"
            )
        outage = self._outage()
        if outage:
            return Outcome.fall_through(f"no review: {outage}")
        return None

    def in_progress(self) -> bool:
        """Whether CodeRabbit is reviewing the head right now."""
        if any(run.get("status") in ("queued", "in_progress") for run in self._checks):
            return True
        return any(
            self.PROCESSING in c.get("body", "") and self._about_head(c)
            for c in self._comments
        )

    def _skipped(self) -> bool:
        if any(self._concluded(run, "skipped") for run in self._checks):
            return True
        return any(
            self.SKIPPED.search(c.get("body") or "") and self._about_head(c)
            for c in self._comments
        )

    def _reviewed(self) -> bool:
        if self._checks:
            return any(self._concluded(run, "success") for run in self._checks)
        if any(
            r.get("commit_id") == self._head and (r.get("body") or "").strip()
            for r in self._reviews
        ):
            return True
        return any(self._head in self.COVERED.findall(body) for body in self._bodies())

    def _outage(self) -> str:
        for run in self._checks:
            if run.get("status") == "completed" and run.get("conclusion") in (
                "failure",
                "cancelled",
                "timed_out",
                "action_required",
            ):
                return f"the CodeRabbit check ended {run['conclusion']}"
        for comment in self._comments:
            body = comment.get("body") or ""
            if not self._about_head(comment):
                continue
            for line in body.splitlines():
                text = line.strip()
                if text.startswith(">") and self.LIMIT.search(text):
                    return (
                        "CodeRabbit is not reviewing: "
                        + text.lstrip("#> ").strip()[:200]
                    )
        return ""

    def _about_head(self, comment: Item) -> bool:
        """Whether a notice is about the head: it names the head (full or short SHA) or was
        written after the gate started (a notice edited in place may name no commit)."""
        body = comment.get("body") or ""
        short = re.compile(rf"\b{self._head[:7]}[0-9a-f]*\b")
        return self._head in body or bool(short.search(body)) or self._recent(comment)

    def _bodies(self) -> list[str]:
        return [c.get("body") or "" for c in self._comments]

    @staticmethod
    def _concluded(run: Item, conclusion: str) -> bool:
        return run.get("status") == "completed" and run.get("conclusion") == conclusion

    def _recent(self, comment: Item) -> bool:
        stamp = comment.get("updated_at") or comment.get("created_at")
        if self._since is None or not stamp:
            return False
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")) >= self._since

    @classmethod
    def _by_bot(cls, item: Item) -> bool:
        return (item.get("user") or {}).get("login") == cls.BOT


class PullRequestReader(Protocol):
    """What the poller reads of one PR; each call may raise :class:`ApiError`."""

    def check_runs(self, sha: str) -> list[Item]: ...

    def reviews(self) -> list[Item]: ...

    def issue_comments(self) -> list[Item]: ...

    def review_threads(self) -> list[Item]: ...


class CodeRabbitPoller:
    """Polls one PR until CodeRabbit answers for ``head``, or gives up."""

    def __init__(
        self,
        api: PullRequestReader,
        head: str,
        idle: float = 8 * 60,
        busy: float = 12 * 60,
        cap: float = 13 * 60,
        interval: float = 20,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._api = api
        self._head = head
        self.idle = idle
        self.busy = busy
        #: The whole wait never runs past this, so the job (20 minutes) can always report.
        self.cap = cap
        self.interval = interval
        self._clock = clock
        self._sleep = sleep
        self._now = now

    def __call__(self) -> Outcome:
        """Return CodeRabbit's verdict for the head, or a fall-through."""
        since = self._now()
        start = self._clock()
        active: float | None = None
        while True:
            try:
                reading = CodeRabbitReading(
                    self._head,
                    self._api.check_runs(self._head),
                    self._api.reviews(),
                    self._api.issue_comments(),
                    self._api.review_threads(),
                    since,
                )
            except ApiError as error:
                return Outcome.fall_through(f"no review: GitHub API error: {error}")
            outcome = reading.judge()
            if outcome is not None:
                return outcome
            waited = self._clock() - start
            if active is None and reading.in_progress():
                active = waited
            if active is None and waited >= self.idle:
                minutes = round(self.idle / 60)
                return Outcome.fall_through(
                    f"no review: no CodeRabbit activity on {self._head[:7]} in {minutes} min"
                )
            if active is not None and waited >= min(active + self.busy, self.cap):
                # Reviewing is not an outage: never merge a head CodeRabbit is still reading.
                return Outcome(
                    BLOCKING,
                    f"CodeRabbit is still reviewing {self._head[:7]}; re-run the gate once its"
                    " check finishes (toggle the automerge label)",
                )
            self._sleep(self.interval)


Reviewer = Callable[[], Outcome]


@dataclass(frozen=True)
class GateResult:
    """The gate's verdict, the entry that decided it, and what every tried entry answered."""

    verdict: str
    source: str
    outcome: Outcome
    #: ``(entry, outcome)`` for every entry tried, in order.
    trail: tuple[tuple[str, Outcome], ...]


class ReviewChain:
    """An ordered list of reviewer names, run against the reviewers available."""

    DEFAULT = "coderabbit,off"

    def __init__(self, text: str) -> None:
        self.entries = [
            entry.strip().lower() for entry in (text or self.DEFAULT).split(",")
        ]

    @staticmethod
    def builtin(claude_enabled: bool) -> dict[str, Reviewer]:
        """Return the reviewers that need nothing from GitHub: ``claude``, ``gemini``, ``off``."""

        def claude() -> Outcome:
            if not claude_enabled:
                return Outcome.fall_through("CLAUDE_REVIEW is off")
            return Outcome(DEFERRED, "the Claude review jobs decide")

        return {
            "claude": claude,
            "gemini": lambda: Outcome.fall_through(
                "Gemini review is not available yet"
            ),
            "off": lambda: Outcome(APPROVE, "review switched off"),
        }

    def run(self, reviewers: Mapping[str, Reviewer]) -> GateResult:
        """Try each entry in order; return the first decision, or BLOCKING when none decided."""
        trail: list[tuple[str, Outcome]] = []
        for entry in self.entries:
            reviewer = reviewers.get(entry)
            if reviewer is None:
                outcome = Outcome.fall_through(f"unknown chain entry {entry!r}")
            else:
                outcome = reviewer()
            trail.append((entry or "(empty)", outcome))
            if outcome.decided:
                assert outcome.verdict is not None
                return GateResult(outcome.verdict, entry, outcome, tuple(trail))
        last = Outcome(BLOCKING, "no entry of the review chain could decide")
        return GateResult(BLOCKING, "none", last, tuple(trail))


class GateReport:
    """One run's result, rendered for the PR comment and ``$GITHUB_STEP_SUMMARY``."""

    def __init__(self, result: GateResult, head: str, chain: list[str]) -> None:
        self._result = result
        self._head = head
        self._chain = chain

    def markdown(self) -> str:
        """Return the report: verdict, source, why, the findings and the chain's trail."""
        result = self._result
        lines = [
            "## Review gate",
            "",
            f"**Verdict:** {result.verdict} · **Source:** `{result.source}`"
            f" · head `{self._head[:7]}` · chain `{','.join(self._chain)}`",
            "",
            result.outcome.reason,
        ]
        findings = result.outcome.findings
        if findings:
            lines += ["", "### Critical / Major / Minor findings", ""]
            if not any(f.commit and self._head.startswith(f.commit) for f in findings):
                lines += [
                    "Newest review: no blocking findings; the items below are older and"
                    " still open.",
                    "",
                ]
            lines += [finding.render() for finding in findings]
        lines += ["", "<details><summary>Chain</summary>", ""]
        for entry, outcome in result.trail:
            answer = outcome.verdict or "fell through"
            lines.append(f"- `{entry}`: {answer} ({outcome.reason})")
        lines += ["", "</details>"]
        return "\n".join(lines) + "\n"


def _append(variable: str, text: str) -> None:
    path = os.environ.get(variable)
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)


def _minutes(variable: str, default: float) -> float:
    return float(os.environ.get(variable) or default) * 60


def main() -> int:
    """Run the chain, publish the verdict; return the exit code."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    head = os.environ["HEAD_SHA"]
    api = PullRequestApi(os.environ["REPO"], int(os.environ["PR"]))
    chain = ReviewChain(os.environ.get("REVIEW_CHAIN", ""))
    # Case-insensitive, like the workflow's own `vars.CLAUDE_REVIEW != 'off'` job guards.
    claude_review = os.environ.get("CLAUDE_REVIEW", "").strip().lower()
    reviewers = ReviewChain.builtin(claude_review != "off")
    reviewers["coderabbit"] = CodeRabbitPoller(
        api,
        head,
        idle=_minutes("GATE_IDLE_MINUTES", 8),
        busy=_minutes("GATE_BUSY_MINUTES", 12),
        cap=_minutes("GATE_CAP_MINUTES", 13),
        interval=float(os.environ.get("GATE_POLL_SECONDS") or 20),
    )
    result = chain.run(reviewers)
    report = GateReport(result, head, chain.entries).markdown()
    print(report)
    _append("GITHUB_OUTPUT", f"verdict={result.verdict}\nsource={result.source}\n")
    _append("GITHUB_STEP_SUMMARY", report)
    try:
        api.upsert_report(report)
    except ApiError as error:
        print(f"::warning::could not post the gate comment: {error}")
    if result.verdict == BLOCKING:
        # Exit 0 all the same: the caller fails its job on the `verdict` output, so the
        # outputs always reach Auto-merge.
        print(
            f"::error::Review gate: BLOCKING ({result.source}): {result.outcome.reason}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

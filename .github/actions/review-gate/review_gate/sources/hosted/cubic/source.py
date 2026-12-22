"""The ``cubic`` chain entry (:class:`CubicSource`): Cubic reviews the head when asked.

Cubic's automatic reviews are off, so the source asks for one:

1. **fetch:** a Cubic review whose ``commit_id`` is the head is read at once. Otherwise the
   source posts ``@cubic-dev-ai review this pull request`` (once per head: the comment carries
   :attr:`CubicSource.MARKER`) and waits up to ``CUBIC_WAIT_MINUTES`` (15) for that review.
   With none, Cubic is unavailable and the chain falls through, unless an earlier Cubic
   Critical/Major finding still blocks. The request is posted with the workflow token, so if
   Cubic ignores comments by ``github-actions[bot]`` the reason says so.
2. **parse:** Cubic's open inline findings, and the review summary's ``<violation>`` entries
   that have no inline thread (a summary entry is a thread only when both are on the same file
   and say the same thing: a nearby but different finding is kept).
3. **normalise:** P0 Critical, P1 Major, P2 Minor, P3 Trivial; a finding Cubic rates at most 4
   confident counts as Minor.
4. **conclude:** a Critical/Major finding blocks only when it holds up: the
   :class:`FindingVerifier` drops one whose quoted code (the last line of the ``<file
   context>`` Cubic attaches to an inline comment) is not near its line at the head, or that
   calls a symbol or the tests missing when the head defines them, and a second provider must confirm it (:class:`Confirmer`; the verdict is posted
   on the thread, or for a summary-only finding as a PR comment, and cached like an
   adjudication); with no provider available it still blocks. A resolved one is audited like any model finding (a fix, or an adjudicator's
   "not a defect").
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from review_gate.adjudication.adjudicator import NoAdjudicatorError
from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.confirm import Confirmer, CrossCheck
from review_gate.adjudication.lines import FlaggedLines
from review_gate.adjudication.verdict import Adjudication
from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import Finding, RawFinding
from review_gate.findings.verifier import FindingVerifier
from review_gate.pull_request import ApiError
from review_gate.sources.base import Decided, SourceContext
from review_gate.sources.hosted.base import HostedBotSource
from review_gate.sources.hosted.cubic.levels import CubicLevel
from review_gate.sources.hosted.cubic.review import CubicReview
from review_gate.sources.hosted.cubic.thread import CubicThread
from review_gate.sources.registry import register
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome
from review_gate.verdict.precision import PrecisionTally

Item = dict[str, Any]


class CubicApi(Protocol):
    """What the source reads and posts on the PR; each call may raise :class:`ApiError`."""

    def reviews(self) -> list[Item]: ...

    def review_threads(self) -> list[Item]: ...

    def issue_comments(self) -> list[Item]: ...

    def files(self) -> list[Item]: ...

    def file_text(self, path: str, ref: str) -> str | None: ...

    def comment(self, body: str) -> None: ...

    def compare_files(self, base: str, head: str) -> list[Item] | None: ...


@dataclass(frozen=True)
class CubicSnapshot:
    """Cubic's review of the head and every thread Cubic opened on the PR."""

    review: CubicReview
    threads: tuple[CubicThread, ...]


@register
class CubicSource(HostedBotSource):
    """Asks Cubic to review the head, waits for it, and judges what it found."""

    NAME = "cubic"
    LABEL = "Cubic"
    LOGINS = frozenset({"cubic-dev-ai", "cubic-dev-ai[bot]"})
    SEVERITIES = CubicLevel.WORDS
    REQUEST = "@cubic-dev-ai review this pull request"
    MARKER = "<!-- omnia-review-gate cubic-request head={head} -->"
    #: Who posts the request: the workflow token.
    REQUESTERS = frozenset({"github-actions[bot]", "github-actions"})
    WAIT = 15 * 60
    INTERVAL = 30
    BLOCKING = ("Critical", "Major")

    def __init__(
        self,
        api: CubicApi,
        head: str,
        wait: float = WAIT,
        interval: float = INTERVAL,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        audit: ResolutionAudit | None = None,
        confirmer: Confirmer | None = None,
    ) -> None:
        self._api = api
        self._head = head
        self.wait = wait
        self.interval = interval
        self._clock = clock
        self._sleep = sleep
        self.audit = audit
        self.confirmer = confirmer

    @classmethod
    def build(cls, context: SourceContext) -> CubicSource:
        """Cubic's entry with the run's wait, audit and cross-check."""
        return cls(
            context.api,
            context.head,
            wait=context.minutes("CUBIC_WAIT_MINUTES", cls.WAIT / 60),
            interval=cls.timings(context)["interval"],
            clock=cls.clock_of(context),
            sleep=cls.sleep_of(context),
            audit=context.audit,
            confirmer=context.confirmer,
        )

    # -- the template's steps ---------------------------------------------------------------

    def fetch(self) -> CubicSnapshot:
        """Cubic's review of the head: read it, or ask for it and wait."""
        started = self._clock()
        asked = ""
        while True:
            try:
                mine = [
                    r
                    for r in CubicReview.of(self._api.reviews())
                    if r.commit == self._head
                ]
                if mine:
                    nodes = self._api.review_threads()
                    threads = tuple(t for t in map(CubicThread, nodes) if t.ours)
                    return CubicSnapshot(mine[-1], threads)
                if not asked:
                    asked = self._request()
            except ApiError as error:
                raise Decided(
                    self._unavailable(f"GitHub API error: {error}")
                ) from error
            waited = self._clock() - started
            if waited >= self.wait:
                raise Decided(
                    self._unavailable(
                        f"no Cubic review of {self._head[:7]} within"
                        f" {round(self.wait / 60)} min of the request ({asked}); Cubic may"
                        " not answer a request posted by github-actions[bot]"
                    )
                )
            self._sleep(max(0.0, min(self.interval, self.wait - waited)))

    def parse(self, raw: CubicSnapshot) -> list[RawFinding]:
        """The open inline findings, then the summary's violations no thread holds."""
        found = [
            RawFinding(
                t.path,
                t.current_line,
                t.level,
                t.title,
                t.text,
                t.quote,
                confidence=t.confidence,
                url=t.url,
            )
            for t in raw.threads
            if t.open
        ]
        found += self._summary_only(raw.review, raw.threads)
        return found

    def _summary_only(
        self, review: CubicReview, threads: Sequence[CubicThread]
    ) -> list[RawFinding]:
        """The review's violations no thread holds, as raw findings (P-level kept)."""
        return [
            RawFinding(
                v.path,
                v.line,
                v.level,
                CubicLevel.title(v.text),
                v.text,
                url=review.url,
            )
            for v in review.violations()
            # A thread holds its violation, open or resolved: an open one is judged as a
            # thread, a resolved one by the audit (which keeps it blocking unless fixed or
            # ruled not a defect). Re-emitted here, it would block past the audit's clearing.
            if not any(self._same(t, v.path, v.text) for t in threads)
        ]

    def normalise(self, finding: RawFinding) -> RawFinding:
        """P-level to severity, Minor when Cubic is not confident."""
        severity = CubicLevel.severity(finding.severity, finding.confidence)
        return RawFinding(
            finding.path,
            finding.line,
            severity,
            finding.title,
            finding.body,
            finding.quote,
            finding.confidence,
            finding.url,
        )

    def conclude(self, raw: CubicSnapshot, findings: list[RawFinding]) -> Outcome:
        """Block on the Critical/Major findings that hold up, and the audited ones."""
        try:
            return self._judge(raw, findings)
        except ApiError as error:
            return self._unavailable(f"GitHub API error: {error}")

    # -- judging ----------------------------------------------------------------------------

    def _judge(self, raw: CubicSnapshot, findings: Sequence[RawFinding]) -> Outcome:
        head_files = HeadFiles(self._api, self._head)
        paths = [item.get("filename") or "" for item in self._api.files()]
        # Every quote Cubic gives (the file context of an inline comment) IS checked against
        # the head. A missing one is not fatal: requiring it would turn a change in Cubic's
        # format into silently dropping every Cubic blocker (failing open), so a finding
        # without a quote (a summary-only violation) must instead be confirmed below.
        verifier = FindingVerifier(head_files, paths, require_quote=False)
        by_url = {t.url: t for t in raw.threads}
        blocking: list[Finding] = []
        unverifiable = unconfirmed = 0
        for finding in findings:
            if finding.severity not in self.BLOCKING:
                continue
            inline = finding.url != raw.review.url
            why = verifier.reason(finding)
            if why:
                unverifiable += 1
                print(
                    f"::notice::Cubic {finding.path}:{finding.line} not counted: {why}"
                )
                continue
            if head_files.gone(finding.path):
                continue  # its file was deleted since: cleared by change
            thread = by_url.get(finding.url) if inline else None
            if thread is not None:
                if self.audit is not None and self.audit.fixed(thread):
                    continue  # a later commit changed its lines: cleared by change
                verdict = self._confirmation(thread)
                if verdict is not None and verdict.clears:
                    unconfirmed += 1
                else:
                    blocking.append(thread.finding())
            elif self._confirmed(finding, head_files):
                blocking.append(self._summary_finding(raw.review, finding))
            else:
                unconfirmed += 1
        kept = self.audit.kept(raw.threads) if self.audit is not None else ()
        low = sum(
            1
            for t in raw.threads
            if t.open
            and t.level in ("P0", "P1")
            and t.confidence is not None
            and t.confidence <= CubicLevel.LOW
        )
        reason = (
            f"Cubic reviewed {self._head[:7]}: {raw.review.summary or 'no summary'}"
        )
        notes = []
        if unverifiable:
            notes.append(f"{unverifiable} unverifiable")
        if unconfirmed:
            notes.append(f"{unconfirmed} not confirmed by a second provider")
        if low:
            notes.append(f"{low} low-confidence (≤{CubicLevel.LOW}) counted as Minor")
        if notes:
            reason += f" ({', '.join(notes)})"
        everything = tuple(blocking) + tuple(kept)
        precision = self._precision(raw.threads, unverifiable, unconfirmed)
        sources = ("cubic",) if raw.threads else ()
        if everything:
            reason += f"; {len(everything)} Critical/Major Cubic finding(s) still block"
            return Outcome(
                BLOCKING, reason, everything, sources=sources, precision=precision
            )
        return Outcome(
            APPROVE,
            f"{reason}; no Critical/Major finding blocks",
            sources=sources,
            precision=precision,
        )

    def _confirmation(self, thread: CubicThread) -> Adjudication | None:
        """The second provider's verdict on an open thread (cached on the thread); ``None``
        when none could answer (the finding then still blocks)."""
        if self.audit is None or self.confirmer is None:
            return None
        verdict = self.audit.cached(thread, confirmation=True)
        if verdict is None:
            try:
                verdict = self.confirmer.adjudicate(self.audit.dispute(thread))
            except NoAdjudicatorError as error:
                print(f"::notice::{thread.url} not cross-checked: {error}")
                return None
            self.audit.post(thread, verdict)
        return verdict

    def _cleared(self, thread: CubicThread) -> bool:
        """Whether a cached confirmation or adjudication cleared the thread."""
        if self.audit is None:
            return False
        if self.audit.fixed(thread):
            return True
        return any(
            verdict is not None and verdict.clears
            for verdict in (
                self.audit.cached(thread, confirmation=True),
                self.audit.cached(thread),
            )
        )

    def _confirmed(self, finding: RawFinding, head_files: HeadFiles) -> bool:
        """Whether a summary-only finding is confirmed (or nobody can say).

        It has no thread to cache the verdict on, so the verdict is posted as a PR comment
        keyed like a thread's (:meth:`CrossCheck.dispute`): a rerun on the same code reads it
        back instead of asking again, which could flip whether the unchanged finding blocks.
        """
        if self.confirmer is None:
            return True
        dispute = CrossCheck(self.confirmer, head_files, self._head).dispute(
            finding, self.NAME
        )
        posted = [
            ((comment.get("user") or {}).get("login") or "", comment.get("body") or "")
            for comment in self._api.issue_comments()
        ]
        verdict = Adjudication.posted(posted, dispute.key, confirmation=True)
        if verdict is None:
            try:
                verdict = self.confirmer.adjudicate(dispute)
            except NoAdjudicatorError as error:
                print(
                    f"::notice::{finding.path}:{finding.line} not cross-checked: {error}"
                )
                return True
            try:
                self._api.comment(
                    f"Cubic summary finding on `{finding.path}:{finding.line}`:"
                    f" {finding.title}\n\n{verdict.reply()}"
                )
            except ApiError as error:
                print(f"::warning::could not post the confirmation: {error}")
        return not verdict.clears

    @staticmethod
    def _summary_finding(review: CubicReview, finding: RawFinding) -> Finding:
        return Finding(
            finding.severity,
            finding.title,
            review.url or finding.url,
            f"{finding.path}:{finding.line}",
            review.commit[:7],
            "`cubic`",
            "listed in its review summary, with no thread",
        )

    def _precision(
        self, threads: Sequence[CubicThread], unverifiable: int, unconfirmed: int
    ) -> str:
        audit = self.audit
        fixed = audit.fixed if audit is not None else (lambda thread: False)
        tally = PrecisionTally.count([], threads, fixed, confirmations=False)
        tally.add(self.NAME, "unverifiable", unverifiable)
        tally.add(self.NAME, "unconfirmed", unconfirmed)
        return tally.text()

    @staticmethod
    def _same(thread: CubicThread, path: str, text: str) -> bool:
        """Whether a summary violation is this thread: the same file and the same words."""
        return thread.path == path and " ".join(thread.text.split()).casefold() == (
            " ".join(text.split()).casefold()
        )

    def _request(self) -> str:
        """Ask Cubic for a review of the head, once; say when it was asked."""
        marker = self.MARKER.format(head=self._head)
        for comment in self._api.issue_comments():
            # Only the gate's own request counts: anyone can paste the marker.
            mine = (comment.get("user") or {}).get("login") in self.REQUESTERS
            if mine and marker in (comment.get("body") or ""):
                return f"asked at {comment.get('created_at') or 'an earlier run'}"
        self._api.comment(f"{self.REQUEST}\n\n{marker}")
        return "asked now"

    def _unavailable(self, why: str) -> Outcome:
        """Fall through, unless an earlier Cubic Critical/Major finding still blocks."""
        try:
            threads = [
                t for t in map(CubicThread, self._api.review_threads()) if t.ours
            ]
            summary = self._summary_blockers(threads)
        except ApiError as error:
            return Outcome(
                BLOCKING,
                f"{why}; open Cubic findings could not be checked ({error}), so the gate"
                " stays blocking",
            )
        still: list[Finding] = []
        for thread in threads:
            finding = thread.blocking()
            if finding is not None and not self._cleared(thread):
                still.append(finding)
        kept = self.audit.kept(threads) if self.audit is not None else ()
        still += summary
        if still or kept:
            return Outcome(
                BLOCKING,
                f"Cubic cannot review this head ({why}), and"
                f" {len(still) + len(kept)} Critical/Major Cubic finding(s) still block",
                tuple(still) + tuple(kept),
                sources=("cubic",),
            )
        return Outcome.fall_through(why)

    def _changed_since(
        self, commit: str, finding: RawFinding, head_files: HeadFiles
    ) -> bool:
        """Whether a commit after ``commit`` (the review's) changed the flagged line: the
        compare touched it, or (a force-pushed history) the line's text at ``commit`` is no
        longer in the file at the head. Unknown is not changed."""
        if not commit or commit == self._head:
            return False
        files = self._api.compare_files(commit, self._head)
        if files is not None:
            touched = FlaggedLines(finding.path, finding.line, finding.line).touched_by(
                files
            )
            return bool(touched)
        before = (self._api.file_text(finding.path, commit) or "").splitlines()
        if not 0 < finding.line <= len(before) or not before[finding.line - 1].strip():
            return False
        now = {
            line.strip() for line in (head_files.text(finding.path) or "").splitlines()
        }
        return before[finding.line - 1].strip() not in now

    def _summary_blockers(self, threads: Sequence[CubicThread]) -> list[Finding]:
        """The Critical/Major summary-only violations of Cubic's newest review (of any
        head) that are confirmed (or that nobody can judge): they have no thread to
        resolve, so they block until a newer Cubic review no longer lists them."""
        reviews = CubicReview.of(
            self._api.reviews()
        )  # an ApiError fails closed (caller)
        if not reviews:
            return []
        newest = reviews[-1]
        head_files = HeadFiles(self._api, self._head)
        paths = [item.get("filename") or "" for item in self._api.files()]
        verifier = FindingVerifier(head_files, paths, require_quote=False)
        blocking = []
        for finding in map(self.normalise, self._summary_only(newest, threads)):
            if finding.severity not in self.BLOCKING or verifier.reason(finding):
                continue
            if head_files.gone(finding.path):  # its file was deleted: changed since
                continue
            if self._changed_since(newest.commit, finding, head_files):
                continue
            if self._confirmed(finding, head_files):
                blocking.append(self._summary_finding(newest, finding))
        return blocking

"""A free model reviewing the PR as one review-chain entry (:class:`ModelSource`).

The :class:`~review_gate.sources.base.ReviewSource` template: **fetch** decides whether to
review at all (steps 1-2) and asks the model about each chunk (step 3; each answer is parsed
as it arrives, because a malformed one is asked again); **parse** collects those findings;
**conclude** screens, posts and judges (step 4).

Each provider (``gemini``, ``groq``, ``openrouter``; ``review_gate.sources.models.providers``) is a
subclass carrying its endpoint, default model, key variable, budgets (``CONTEXT_TOKENS``,
``TOKENS_PER_MINUTE``, ``MAX_TOKENS``), request quirks and parser; this base does the shared
work, for one head. Every model entry of one run shares one :class:`ReviewCoverage`: the files
the head needs reviewed, and who reviewed which.

1. **Already reviewed?** A review this source posted for the head (:meth:`Publisher.posted`)
   is reused: no request is made, the verdict comes from the threads. Reviews other sources
   posted on the head count as coverage; when they covered every file, this one falls
   through so the chain reaches them.
2. **Unavailable?** No key (``GEMINI_API_KEY`` …), or the first request could not be answered
   (a 429, a quota or token limit, a 5xx, a timeout, malformed output twice): the source falls
   through with the reason, unless a Critical/Major model finding from an earlier review is
   still open (then it blocks, as CodeRabbit's entry does).
3. **Review.** The files no source has covered yet (:attr:`ReviewCoverage.remaining`): the
   PR's files (only those changed since the newest earlier model review of the PR, when the
   head descends from it, plus those that review left unreviewed), minus the files skipped by
   rule (:meth:`FilePatch.skip_reason`), packed into as few requests as the provider's context
   and per-minute token limit allow (:meth:`budget`, :class:`ChunkPlanner`), paced to that
   limit; at most ``max_requests`` requests and ``max_minutes`` minutes per head. Findings
   already open on the PR, or raised twice, are dropped. When the cap, the time budget or an
   error stops it part-way, the files it did not finish are left (:attr:`Outcome.left`) for
   the next model entry of the chain.
4. **Post** ONE review (inline comments, the files covered and left, a summary) and judge:
   BLOCKING while any model thread labelled Critical or Major is unresolved (any source, any
   head), or resolved but kept blocking by the run's :class:`ResolutionAudit` (no fix to the
   flagged lines, and no independent model cleared it); APPROVE otherwise.

Before posting, the findings are screened for the free models' false positives
(``review_gate.findings``): one whose quoted code is not in the file, or that calls a
symbol or the tests missing when the head has them, is dropped as unverifiable; a
Critical/Major one a second provider does not confirm is posted as Minor. Each request carries
the current files around its hunks, so such claims can be checked. The judge's verdict
footer counts, per source, how its findings fared (:class:`PrecisionTally`).

A source is also a judge for that audit (:meth:`ModelSource.ask`): one chat request.

The model and the limits come from :class:`LlmSettings` (the action's inputs).
"""

from __future__ import annotations

import dataclasses
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Protocol

from review_gate.adjudication.audit import ResolutionAudit
from review_gate.adjudication.confirm import Confirmer, CrossCheck
from review_gate.findings.files import HeadFiles
from review_gate.findings.finding import Finding, RawFinding
from review_gate.findings.parser import FindingParser, MalformedOutputError
from review_gate.findings.verifier import FindingVerifier
from review_gate.publish.review import Publisher, ReviewStats
from review_gate.publish.thread import LlmThread
from review_gate.pull_request import ApiError
from review_gate.rounds.route import RoundRouter
from review_gate.sources.base import Decided, ReviewSource, SourceContext
from review_gate.sources.hosted.coderabbit.tally import FindingTally
from review_gate.sources.models.chat import (
    ChatClient,
    ProviderError,
    Transport,
    urllib_transport,
)
from review_gate.sources.models.coverage import ReviewCoverage
from review_gate.sources.models.diff.chunks import ChunkPlanner, ReviewChunk
from review_gate.sources.models.diff.patch import FilePatch
from review_gate.sources.models.prompt import ReviewContext, ReviewPrompt
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome
from review_gate.verdict.precision import PrecisionTally

Item = dict[str, Any]


class ReviewApi(Protocol):
    """What a model review source reads and posts on one PR; each call may raise
    :class:`ApiError`."""

    def pull(self) -> Item: ...

    def files(self) -> list[Item]: ...

    def reviews(self) -> list[Item]: ...

    def review_threads(self) -> list[Item]: ...

    def changed_since(self, base: str, head: str) -> set[str] | None: ...

    def file_text(self, path: str, ref: str) -> str | None: ...

    def post_review(self, payload: Item) -> Item: ...


@dataclass(frozen=True)
class LlmSettings:
    """The model review's configuration, from the action's inputs."""

    #: ``{key variable: value}``: ``GEMINI_API_KEY`` …; a missing or empty one skips its source.
    keys: Mapping[str, str] = field(default_factory=dict)
    #: ``{source: model}`` overrides of the defaults.
    models: Mapping[str, str] = field(default_factory=dict)
    #: The caller's house rules, sent with every request.
    rules: str = ""
    max_requests: int = 8
    max_minutes: float = 6
    #: When a trusted ``/review`` comment asked for a fresh review (ISO time): the model
    #: reviews posted before it are ignored, so the head is reviewed again in full.
    fresh_since: str = ""

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> LlmSettings:
        """Read ``REVIEW_MODELS`` (``gemini=<model>,groq=<model>``), ``REVIEW_HOUSE_RULES``,
        ``LLM_MAX_REQUESTS``, ``LLM_MAX_MINUTES`` and the ``*_API_KEY`` variables."""
        models = {}
        for pair in (environ.get("REVIEW_MODELS") or "").split(","):
            name, _, model = pair.partition("=")
            if name.strip() and model.strip():
                models[name.strip().lower()] = model.strip()
        return cls(
            keys={k: v for k, v in environ.items() if k.endswith("_API_KEY") and v},
            models=models,
            rules=environ.get("REVIEW_HOUSE_RULES") or "",
            max_requests=int(environ.get("LLM_MAX_REQUESTS") or 8),
            max_minutes=float(environ.get("LLM_MAX_MINUTES") or 6),
        )


@dataclass
class ModelBatch:
    """What one model's fetch brings back: the answers' findings and what they covered."""

    #: Every changed file of the PR, and those this entry reviewed.
    files: list[FilePatch]
    patches: list[FilePatch]
    findings: list[RawFinding]
    stats: ReviewStats
    head_files: HeadFiles


class ModelSource(ReviewSource):
    """One provider's review of the PR head, as a chain entry (call it for its Outcome)."""

    #: Files a model leaves unreviewed go on to the next model entry of the chain.
    RELAY = True
    BASE_URL: ClassVar[str] = ""
    DEFAULT_MODEL: ClassVar[str] = ""
    KEY_VARIABLE: ClassVar[str] = ""
    #: Prompt tokens one request may carry (the model's context, or less where a big prompt
    #: is slow or unreliable).
    CONTEXT_TOKENS: ClassVar[int] = 32_000
    #: Tokens (prompt and answer) the provider allows a minute; 0 when it sets no such limit.
    TOKENS_PER_MINUTE: ClassVar[int] = 0
    #: Characters a token stands for in a numbered diff (a cautious estimate).
    CHARS_PER_TOKEN: ClassVar[float] = 3.0
    #: Seconds one request may take.
    TIMEOUT: ClassVar[float] = 120
    #: A 429 asking to retry within this many seconds is waited for once.
    RETRY_AFTER_MAX: ClassVar[float] = 0
    MAX_TOKENS: ClassVar[int] = 4096
    PARSER: ClassVar[type[FindingParser]] = FindingParser
    #: An optional file of the reviewed repo with its review rules.
    RULES_FILE = ".github/review-rules.md"
    #: The share of a request's budget the diff may fill; the rest carries the current
    #: files around its hunks.
    DIFF_SHARE = 0.6

    def __init__(
        self,
        api: ReviewApi,
        head: str,
        settings: LlmSettings,
        transport: Transport = urllib_transport,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        coverage: ReviewCoverage | None = None,
        audit: ResolutionAudit | None = None,
    ) -> None:
        self._api = api
        self._head = head
        self._settings = settings
        self._transport = transport
        self._clock = clock
        self._sleep = sleep
        #: Shared by every model entry of the run (a fresh one when this source is alone).
        self.coverage = coverage if coverage is not None else ReviewCoverage()
        #: Shared by every model entry of the run; ``None`` leaves resolved threads cleared.
        self.audit = audit
        #: Asks another provider to confirm a Critical/Major finding before it blocks;
        #: ``None`` posts them unconfirmed.
        self.confirmer: Confirmer | None = None
        self.model = settings.models.get(self.NAME) or self.DEFAULT_MODEL
        self.parser = self.PARSER()

    @classmethod
    def build(cls, context: SourceContext) -> ModelSource:
        """This provider for one run, sharing the run's coverage, audit and cross-check, on
        its clock and sleep (fakes in tests)."""
        source = cls(
            context.api,
            context.head,
            context.settings,
            clock=context.clock or time.monotonic,
            sleep=context.sleep or time.sleep,
            coverage=context.coverage,
        )
        source.audit = context.audit
        source.confirmer = context.confirmer
        return source

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """A provider's severity words are its parser's."""
        super().__init_subclass__(**kwargs)
        cls.SEVERITIES = cls.PARSER.SEVERITIES

    @classmethod
    def budget(cls) -> int:
        """The characters one request may carry: the context, or what the per-minute token
        limit leaves after the answer, whichever is smaller."""
        tokens = cls.CONTEXT_TOKENS
        if cls.TOKENS_PER_MINUTE:
            tokens = min(tokens, cls.TOKENS_PER_MINUTE - cls.MAX_TOKENS)
        return int(tokens * cls.CHARS_PER_TOKEN)

    def tokens(self, messages: Sequence[Mapping[str, str]]) -> int:
        """About how many tokens a request of ``messages`` spends, its answer included."""
        size = sum(len(m.get("content") or "") for m in messages)
        return int(size / self.CHARS_PER_TOKEN) + self.MAX_TOKENS

    # -- the provider's quirks (subclasses override) ---------------------------------------

    def request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """The ``/chat/completions`` body for ``messages``."""
        return {
            "model": self.model,
            "messages": messages,
            "temperature": 0,
            "max_tokens": self.MAX_TOKENS,
            "response_format": {"type": "json_object"},
        }

    def headers(self) -> dict[str, str]:
        """Extra request headers."""
        return {}

    def ask(self, messages: list[dict[str, str]]) -> str:
        """One chat request's answer text (an adjudication); :class:`ProviderError` when
        there is no key or the provider cannot answer."""
        key = self._settings.keys.get(self.KEY_VARIABLE, "")
        if not key:
            raise ProviderError(f"no {self.KEY_VARIABLE} secret")
        answer = self._client(key).complete(
            self.request(messages), self.tokens(messages)
        )
        try:
            return self.parser.content(answer)
        except MalformedOutputError as error:
            raise ProviderError(f"malformed output ({error})") from error

    def _client(self, key: str) -> ChatClient:
        return ChatClient(
            self.BASE_URL,
            key,
            self._transport,
            self.TIMEOUT,
            self.RETRY_AFTER_MAX,
            self.headers(),
            self._sleep,
            self.TOKENS_PER_MINUTE,
            self._clock,
        )

    # -- the chain entry --------------------------------------------------------------------

    def fetch(self) -> ModelBatch:
        """Reuse this head's review, fall through, or ask the model about the files left."""
        key = self._settings.keys.get(self.KEY_VARIABLE, "")
        if not key:
            raise Decided(self._unavailable(f"no {self.KEY_VARIABLE} secret"))
        try:
            posted = [
                r for r in Publisher.posted(self._reviews()) if r.head == self._head
            ]
            files = self._start()
        except ApiError as error:
            raise Decided(self._unavailable(f"GitHub API error: {error}")) from error
        for review in posted:
            self.coverage.absorb(review.source, review.files)
        if any(r.source == self.NAME for r in posted):
            raise Decided(
                self._judge(f"already reviewed {self._head[:7]} (result reused)")
            )
        if posted and not self.coverage.remaining:
            raise Decided(
                self._unavailable(
                    f"`{posted[-1].source}` already reviewed {self._head[:7]}"
                )
            )
        try:
            return self._ask_model(key, files)
        except ProviderError as error:
            raise Decided(self._unavailable(str(error))) from error
        except ApiError as error:
            raise Decided(self._unavailable(f"GitHub API error: {error}")) from error

    def parse(self, raw: ModelBatch) -> list[RawFinding]:
        """The findings of the model's answers (each parsed as it arrived)."""
        return list(raw.findings)

    def conclude(self, raw: ModelBatch, findings: list[RawFinding]) -> Outcome:
        """Screen the findings, post ONE review, and judge the PR's model threads."""
        try:
            return self._post(raw, findings)
        except ApiError as error:
            return self._unavailable(f"GitHub API error: {error}")

    def _reviews(self) -> list[Item]:
        """The PR's reviews, less those posted before a ``/review`` asked for a fresh one."""
        reviews = self._api.reviews()
        if not self._settings.fresh_since:
            return reviews
        since = RoundRouter.moment(self._settings.fresh_since)
        return [
            r
            for r in reviews
            if RoundRouter.moment(r.get("submitted_at") or "") >= since
        ]

    def _start(self) -> list[FilePatch]:
        """Fix the head's files in the shared coverage (the first entry of the run reads
        them); return the reviewable patches."""
        files = [FilePatch.from_api(item) for item in self._api.files()]
        if not self.coverage.started:
            reviewable, skipped, since = self._patches(files)
            self.coverage.start([p.path for p in reviewable], skipped, since)
        return files

    def _ask_model(self, key: str, files: Sequence[FilePatch]) -> ModelBatch:
        threads = [LlmThread(node) for node in self._api.review_threads()]
        wanted = set(self.coverage.remaining)
        patches = [p for p in files if p.path in wanted]
        since = self.coverage.since
        if not patches:
            why = "no reviewable change" + (f" since {since[:7]}" if since else "")
            raise Decided(self._judge(f"{why}; nothing to review", threads))
        context = self._context()
        prompt = ReviewPrompt(context)
        budget = max(self.budget() - prompt.overhead, 2_000)
        chunks = ChunkPlanner(int(budget * self.DIFF_SHARE)).plan(patches)
        client = self._client(key)
        open_threads = [t for t in threads if t.open]
        head_files = HeadFiles(self._api, self._head)
        findings, stats = self._ask(
            client, prompt, chunks, open_threads, head_files, budget
        )
        return ModelBatch(list(files), patches, findings, stats, head_files)

    def _post(self, raw: ModelBatch, findings: Sequence[RawFinding]) -> Outcome:
        files, patches, stats, head_files = (
            raw.files,
            raw.patches,
            raw.stats,
            raw.head_files,
        )
        since = self.coverage.since
        findings, unverifiable = self._verified(findings, head_files, files)
        unconfirmed = 0
        if self.confirmer is not None:
            check = CrossCheck(self.confirmer, head_files, self._head)
            findings, unconfirmed = check.screen(findings, self.NAME)
        reviewed = tuple(p.path for p in patches if p.path not in stats.unreviewed)
        stats = dataclasses.replace(
            stats,
            reviewed=reviewed,
            skipped=self.coverage.skipped,
            since=since,
            unverifiable=unverifiable,
            unconfirmed=unconfirmed,
        )
        self.coverage.record(self.NAME, reviewed)
        review = Publisher(self.NAME, self.LABEL, self.model, self._head)
        try:
            self._api.post_review(review.payload(findings, stats))
        except ApiError as error:
            print(f"::warning::{self.NAME}: could not post the review: {error}")
            return self._from_memory(findings, error)
        counted = f"{len(reviewed)} file(s), {len(findings)} finding(s) posted"
        if stats.stopped:
            counted += f"; stopped part-way ({stats.stopped})"
        return self._judge(f"reviewed {self._head[:7]}: {counted}")

    @staticmethod
    def _verified(
        findings: Sequence[RawFinding],
        head_files: HeadFiles,
        files: Sequence[FilePatch],
    ) -> tuple[list[RawFinding], int]:
        """The findings that hold up against the head's files, and how many did not."""
        check = FindingVerifier(head_files, [f.path for f in files])
        kept = []
        for finding in findings:
            why = check.reason(finding)
            if why:
                print(f"::notice::dropped {finding.path}:{finding.line}: {why}")
            else:
                kept.append(finding)
        return kept, len(findings) - len(kept)

    def _ask(
        self,
        client: ChatClient,
        prompt: ReviewPrompt,
        chunks: Sequence[ReviewChunk],
        open_threads: Sequence[LlmThread],
        head_files: HeadFiles,
        budget: int,
    ) -> tuple[list[RawFinding], ReviewStats]:
        """Ask the provider about each chunk, within the request and time budget and paced to
        its per-minute token limit. A chunk that cannot be answered stops the review: the
        files of it and of the chunks after it are left unreviewed, with the reason; on the
        first chunk, :class:`ProviderError` is raised (nothing to post)."""
        started = self._clock()
        allowed = self._settings.max_minutes * 60
        seen = {(t.path, RawFinding.fold(t.title)) for t in open_threads}
        findings: list[RawFinding] = []
        requests = off_diff = invalid = repeated = 0
        unreviewed: list[str] = []
        stopped = ""
        for index, chunk in enumerate(chunks):
            known = [t.known() for t in open_threads if t.path in chunk.paths]
            texts = {path: head_files.text(path) or "" for path in chunk.paths}
            room = max(budget - len(chunk.render()) - len(prompt.known_block(known)), 0)
            messages = prompt.messages(chunk, known, texts, room)
            tokens = self.tokens(messages)
            wait = client.delay(tokens)
            if requests >= self._settings.max_requests:
                stopped = f"request cap ({self._settings.max_requests}) reached"
            elif self._clock() - started + wait > allowed:
                stopped = f"time budget ({self._settings.max_minutes:g} min) reached"
            if not stopped and wait:
                self._sleep(wait)
            answer = None
            for attempt in (1, 2):
                if stopped:
                    break
                requests += 1
                try:
                    answer = self.parser.parse(
                        client.complete(self.request(messages), tokens), chunk
                    )
                    break
                except MalformedOutputError as error:
                    if attempt == 2 or requests >= self._settings.max_requests:
                        stopped = f"malformed output after a retry ({error})"
                except ProviderError as error:
                    stopped = str(error)
            if answer is None:
                if index == 0:
                    raise ProviderError(stopped)
                unreviewed = list(
                    dict.fromkeys(p for c in chunks[index:] for p in c.paths)
                )
                break
            off_diff += answer.off_diff
            invalid += answer.invalid
            fresh = FindingVerifier.fresh(answer.findings, seen)
            repeated += len(answer.findings) - len(fresh)
            findings += fresh
        stats = ReviewStats(
            requests,
            unreviewed=tuple(unreviewed),
            stopped=stopped,
            off_diff=off_diff,
            invalid=invalid,
            repeated=repeated,
        )
        return findings, stats

    def _patches(
        self, files: Sequence[FilePatch]
    ) -> tuple[list[FilePatch], list[tuple[str, str]], str]:
        """The files to review, those skipped by rule (``(path, why)``), and the earlier
        head this review continues from (empty for a full review): after an earlier model
        review, the files changed since it plus those it left unreviewed."""
        files = list(files)
        since = ""
        posted = Publisher.posted(self._reviews())
        earlier = [r for r in posted if r.head != self._head]
        if earlier:
            base = earlier[-1].head
            changed = self._api.changed_since(base, self._head)
            if changed is not None:
                since = base
                covered: set[str] = set()
                for review in (r for r in earlier if r.head == base):
                    if review.files is None:
                        covered = {f.path for f in files}
                        break
                    covered |= set(review.files)
                files = [f for f in files if f.path in changed or f.path not in covered]
        reviewable = []
        skipped = []
        for patch in files:
            why = patch.skip_reason()
            if why:
                skipped.append((patch.path, why))
            else:
                reviewable.append(patch)
        return reviewable, skipped, since

    def _context(self) -> ReviewContext:
        pull = self._api.pull()
        rules = [self._settings.rules.strip()]
        try:
            text = self._api.file_text(self.RULES_FILE, self._head)
        except ApiError:
            text = None
        if text:
            rules.append(text.strip())
        return ReviewContext(
            pull.get("title") or "",
            pull.get("body") or "",
            "\n\n".join(r for r in rules if r),
        )

    # -- verdicts ---------------------------------------------------------------------------

    def _judge(self, why: str, threads: Sequence[LlmThread] | None = None) -> Outcome:
        """BLOCKING while a model thread labelled Critical/Major is open, or resolved but
        kept by the audit; else APPROVE (with the shared coverage, and the files still left
        for the next entry)."""
        if threads is None:
            threads = [LlmThread(node) for node in self._api.review_threads()]
        ours = [t for t in threads if t.ours]
        findings = self._open(ours)
        kept = self._kept(ours)
        summary = self._summary(ours, kept)
        reason = f"{self.LABEL} (`{self.model}`) {why}"
        sources = self._sources(ours)
        precision = self._precision(ours)
        if findings or kept:
            if findings:
                reason += (
                    f"; {len(findings)} unresolved Critical/Major model finding(s)"
                )
            reason += self._kept_reason(kept)
            return self._covered(
                Outcome(
                    BLOCKING,
                    reason,
                    findings + kept,
                    summary=summary,
                    sources=sources,
                    precision=precision,
                )
            )
        return self._covered(
            Outcome(
                APPROVE,
                f"{reason}; no unresolved Critical/Major finding",
                summary=summary,
                sources=sources,
                precision=precision,
            )
        )

    def _precision(self, ours: Sequence[LlmThread]) -> str:
        """How each source's findings fared on the PR (the report's footer)."""
        try:
            reviews = Publisher.posted(self._api.reviews())
        except ApiError:
            reviews = []
        audit = self.audit
        fixed = audit.fixed if audit is not None else (lambda thread: False)
        return PrecisionTally.count(reviews, ours, fixed).text()

    def _open(self, ours: Sequence[LlmThread]) -> tuple[Finding, ...]:
        """The open Critical/Major model findings, less those an adjudicator ruled invalid
        on this head (when resolving the thread failed)."""
        findings = []
        for thread in ours:
            finding = thread.blocking()
            if finding and not (self.audit and self.audit.cleared(thread)):
                findings.append(finding)
        return tuple(findings)

    def _kept(self, ours: Sequence[LlmThread]) -> tuple[Finding, ...]:
        """The resolved Critical/Major model findings the audit keeps blocking."""
        return self.audit.kept(ours) if self.audit is not None else ()

    @staticmethod
    def _summary(ours: Sequence[LlmThread], kept: Sequence[Finding]) -> str:
        summary = FindingTally.count(ours, []).text()  # type: ignore[arg-type]
        if kept:
            summary += f"; {len(kept)} resolved Critical/Major kept blocking"
        return summary

    @staticmethod
    def _kept_reason(kept: Sequence[Finding]) -> str:
        if not kept:
            return ""
        return (
            f"; {len(kept)} resolved Critical/Major model finding(s) still blocking (no"
            " fix to the flagged lines, and no independent model cleared them)"
        )

    @staticmethod
    def _sources(ours: Sequence[LlmThread]) -> tuple[str, ...]:
        """The model sources whose findings are on the PR."""
        return tuple(dict.fromkeys(t.source for t in ours))

    def _covered(self, outcome: Outcome) -> Outcome:
        """``outcome`` with the shared coverage line and the files still left."""
        return dataclasses.replace(
            outcome, left=self.coverage.remaining, coverage=self.coverage.line()
        )

    def _from_memory(self, findings: Sequence[RawFinding], error: Exception) -> Outcome:
        """The verdict from this run's own findings when the review could not be posted."""
        blocking = [f for f in findings if f.severity in LlmThread.BLOCKING]
        reason = (
            f"{self.LABEL} (`{self.model}`) reviewed {self._head[:7]} but the review could"
            f" not be posted ({error}); re-run the gate"
        )
        if blocking:
            return self._covered(
                Outcome(
                    BLOCKING, f"{reason}; {len(blocking)} Critical/Major finding(s)"
                )
            )
        return self._covered(Outcome(APPROVE, f"{reason}; no Critical/Major finding"))

    def _unavailable(self, why: str) -> Outcome:
        """Fall through, unless a Critical/Major model finding is still open (BLOCKING)."""
        try:
            threads = [LlmThread(node) for node in self._api.review_threads()]
        except ApiError as error:
            return Outcome(
                BLOCKING,
                f"{why}; open model findings could not be checked ({error}),"
                " so the gate stays blocking",
            )
        ours = [t for t in threads if t.ours]
        findings = self._open(ours)
        kept = self._kept(ours)
        if findings or kept:
            reason = (
                f"{self.LABEL} cannot review this head ({why}), and"
                f" {len(findings) + len(kept)} Critical/Major model finding(s) from earlier"
                " reviews still block"
            )
            reason += self._kept_reason(kept)
            return self._covered(
                Outcome(
                    BLOCKING,
                    reason,
                    findings + kept,
                    summary=self._summary(ours, kept),
                    sources=self._sources(ours),
                )
            )
        return Outcome.fall_through(why)

"""A free model reviewing the PR as one review-chain entry (:class:`LlmReviewSource`).

Each provider (``gemini``, ``groq``, ``openrouter``; ``review_gate.llm.providers``) is a
subclass carrying its endpoint, default model, key variable, request budget, request quirks
and parser; this base does the shared work, for one head:

1. **Already reviewed?** A review this source posted for the head (:meth:`LlmReview.posted`)
   is reused: no request is made, the verdict comes from the threads. A head another source
   already reviewed makes this one fall through, so the chain reaches that one.
2. **Unavailable?** No key (``GEMINI_API_KEY`` …), or every chunk could not be answered (a
   429, a quota or token limit, a 5xx, a timeout, malformed output twice): the source falls
   through with the reason, unless a Critical/Major model finding from an earlier review is
   still open (then it blocks, as CodeRabbit's entry does).
3. **Review.** The PR's files (only those changed since the newest earlier model review of the
   PR, when the head descends from it), minus the files skipped by rule
   (:meth:`FilePatch.skip_reason`), packed into chunks that fit the provider
   (:class:`ChunkPlanner`); at most ``max_requests`` requests and ``max_minutes`` minutes per
   head. Findings already open on the PR, or raised twice, are dropped.
4. **Post** ONE review (inline comments + summary) and judge: BLOCKING while any model thread
   labelled Critical or Major is unresolved (any source, any head), APPROVE otherwise.

The model and the limits come from :class:`LlmSettings` (the action's inputs).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Protocol

from review_gate.coderabbit.tally import FindingTally
from review_gate.llm.chat import (
    ChatClient,
    ProviderError,
    Transport,
    urllib_transport,
)
from review_gate.llm.diff.chunks import ChunkPlanner, ReviewChunk
from review_gate.llm.diff.patch import FilePatch
from review_gate.llm.findings import FindingParser, LlmFinding, MalformedOutputError
from review_gate.llm.prompt import ReviewContext, ReviewPrompt
from review_gate.llm.review import LlmReview, ReviewStats
from review_gate.llm.thread import LlmThread
from review_gate.outcome import APPROVE, BLOCKING, Outcome
from review_gate.pull_request import ApiError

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


class LlmReviewSource:
    """One provider's review of the PR head, as a chain entry (call it for its Outcome)."""

    #: The chain entry's name (``gemini``).
    NAME: ClassVar[str] = ""
    #: The provider as the review names it (``Gemini``).
    LABEL: ClassVar[str] = ""
    BASE_URL: ClassVar[str] = ""
    DEFAULT_MODEL: ClassVar[str] = ""
    KEY_VARIABLE: ClassVar[str] = ""
    #: The characters of diff one request may carry (the provider's context and rate limits).
    BUDGET: ClassVar[int] = 40_000
    #: Seconds one request may take.
    TIMEOUT: ClassVar[float] = 120
    #: A 429 asking to retry within this many seconds is waited for once.
    RETRY_AFTER_MAX: ClassVar[float] = 0
    MAX_TOKENS: ClassVar[int] = 4096
    PARSER: ClassVar[type[FindingParser]] = FindingParser
    #: An optional file of the reviewed repo with its review rules.
    RULES_FILE = ".github/review-rules.md"

    def __init__(
        self,
        api: ReviewApi,
        head: str,
        settings: LlmSettings,
        transport: Transport = urllib_transport,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._api = api
        self._head = head
        self._settings = settings
        self._transport = transport
        self._clock = clock
        self._sleep = sleep
        self.model = settings.models.get(self.NAME) or self.DEFAULT_MODEL
        self.parser = self.PARSER()

    # -- the provider's quirks (subclasses override) ---------------------------------------

    def request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """The ``/chat/completions`` body for ``messages``."""
        return {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": self.MAX_TOKENS,
            "response_format": {"type": "json_object"},
        }

    def headers(self) -> dict[str, str]:
        """Extra request headers."""
        return {}

    # -- the chain entry --------------------------------------------------------------------

    def __call__(self) -> Outcome:
        """Return this source's verdict for the head, or a fall-through."""
        key = self._settings.keys.get(self.KEY_VARIABLE, "")
        if not key:
            return self._unavailable(f"no {self.KEY_VARIABLE} secret")
        try:
            posted = [
                r for r in LlmReview.posted(self._api.reviews()) if r.head == self._head
            ]
        except ApiError as error:
            return self._unavailable(f"GitHub API error: {error}")
        if any(r.source == self.NAME for r in posted):
            return self._judge(f"already reviewed {self._head[:7]} (result reused)")
        if posted:
            return self._unavailable(
                f"`{posted[-1].source}` already reviewed {self._head[:7]}"
            )
        try:
            return self._review(key)
        except ProviderError as error:
            return self._unavailable(str(error))
        except ApiError as error:
            return self._unavailable(f"GitHub API error: {error}")

    def _review(self, key: str) -> Outcome:
        threads = [LlmThread(node) for node in self._api.review_threads()]
        patches, skipped, since = self._patches()
        if not patches:
            why = "no reviewable change" + (f" since {since[:7]}" if since else "")
            return self._judge(f"{why}; nothing to review", threads)
        context = self._context()
        prompt = ReviewPrompt(context)
        budget = max(self.BUDGET - prompt.overhead, 2_000)
        chunks = ChunkPlanner(budget).plan(patches)
        client = ChatClient(
            self.BASE_URL,
            key,
            self._transport,
            self.TIMEOUT,
            self.RETRY_AFTER_MAX,
            self.headers(),
            self._sleep,
        )
        open_threads = [t for t in threads if t.open]
        findings, stats = self._ask(client, prompt, chunks, open_threads)
        stats = ReviewStats(
            stats.requests,
            tuple(p.path for p in patches if p.path not in stats.unreviewed),
            tuple(skipped),
            stats.unreviewed,
            stats.off_diff,
            stats.invalid,
            stats.repeated,
            since,
        )
        review = LlmReview(self.NAME, self.LABEL, self.model, self._head)
        try:
            self._api.post_review(review.payload(findings, stats))
        except ApiError as error:
            print(f"::warning::{self.NAME}: could not post the review: {error}")
            return self._from_memory(findings, error)
        counted = f"{len(findings)} finding(s) posted"
        return self._judge(f"reviewed {self._head[:7]}: {counted}")

    def _ask(
        self,
        client: ChatClient,
        prompt: ReviewPrompt,
        chunks: Sequence[ReviewChunk],
        open_threads: Sequence[LlmThread],
    ) -> tuple[list[LlmFinding], ReviewStats]:
        """Ask the provider about each chunk, within the request and time budget; raise
        :class:`ProviderError` when a chunk cannot be answered."""
        started = self._clock()
        seen = {(t.path, LlmFinding.fold(t.title)) for t in open_threads}
        findings: list[LlmFinding] = []
        requests = off_diff = invalid = repeated = 0
        unreviewed: list[str] = []
        for index, chunk in enumerate(chunks):
            out_of_time = self._clock() - started > self._settings.max_minutes * 60
            if requests >= self._settings.max_requests or out_of_time:
                done = {p for c in chunks[:index] for p in c.paths}
                unreviewed = [
                    p for c in chunks[index:] for p in c.paths if p not in done
                ]
                unreviewed = list(dict.fromkeys(unreviewed))
                break
            known = [t.known() for t in open_threads if t.path in chunk.paths]
            messages = prompt.messages(chunk, known)
            answer = None
            for attempt in (1, 2):
                requests += 1
                try:
                    answer = self.parser.parse(
                        client.complete(self.request(messages)), chunk
                    )
                    break
                except MalformedOutputError as error:
                    if attempt == 2 or requests >= self._settings.max_requests:
                        raise ProviderError(
                            f"malformed output after a retry ({error})"
                        ) from error
            assert answer is not None
            off_diff += answer.off_diff
            invalid += answer.invalid
            for finding in answer.findings:
                if finding.key in seen:
                    repeated += 1
                    continue
                seen.add(finding.key)
                findings.append(finding)
        stats = ReviewStats(
            requests,
            unreviewed=tuple(unreviewed),
            off_diff=off_diff,
            invalid=invalid,
            repeated=repeated,
        )
        return findings, stats

    def _patches(self) -> tuple[list[FilePatch], list[tuple[str, str]], str]:
        """The files to review, those skipped by rule (``(path, why)``), and the earlier
        head this review continues from (empty for a full review)."""
        files = [FilePatch.from_api(item) for item in self._api.files()]
        since = ""
        earlier = [
            r for r in LlmReview.posted(self._api.reviews()) if r.head != self._head
        ]
        if earlier:
            changed = self._api.changed_since(earlier[-1].head, self._head)
            if changed is not None:
                since = earlier[-1].head
                files = [f for f in files if f.path in changed]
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
        """BLOCKING while a model thread labelled Critical/Major is open; else APPROVE."""
        if threads is None:
            threads = [LlmThread(node) for node in self._api.review_threads()]
        ours = [t for t in threads if t.ours]
        findings = tuple(f for f in (t.blocking() for t in ours) if f)
        summary = FindingTally.count(ours, []).text()  # type: ignore[arg-type]
        reason = f"{self.LABEL} (`{self.model}`) {why}"
        if findings:
            reason += f"; {len(findings)} unresolved Critical/Major model finding(s)"
            return Outcome(BLOCKING, reason, findings, summary=summary)
        return Outcome(
            APPROVE,
            f"{reason}; no unresolved Critical/Major finding",
            summary=summary,
        )

    def _from_memory(self, findings: Sequence[LlmFinding], error: Exception) -> Outcome:
        """The verdict from this run's own findings when the review could not be posted."""
        blocking = [f for f in findings if f.severity in LlmThread.BLOCKING]
        reason = (
            f"{self.LABEL} (`{self.model}`) reviewed {self._head[:7]} but the review could"
            f" not be posted ({error}); re-run the gate"
        )
        if blocking:
            return Outcome(
                BLOCKING, f"{reason}; {len(blocking)} Critical/Major finding(s)"
            )
        return Outcome(APPROVE, f"{reason}; no Critical/Major finding")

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
        findings = tuple(f for f in (t.blocking() for t in threads) if f)
        if findings:
            reason = (
                f"{self.LABEL} cannot review this head ({why}), and {len(findings)}"
                " Critical/Major model finding(s) from earlier reviews are still open"
            )
            ours = [t for t in threads if t.ours]
            summary = FindingTally.count(ours, []).text()  # type: ignore[arg-type]
            return Outcome(BLOCKING, reason, findings, summary=summary)
        return Outcome.fall_through(why)

"""The per-field generation pipeline: run a rule's tool chain until one produces.

One choke point replaces the service's old one-strategy-per-kind dispatch. Tools run in
exactly the user's configured order — there is no implicit reordering — and the FIRST
:class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.Produced` wins. Everything else falls
through to the next tool and is recorded in the trace:

===============  ==========================================================================
attempt status   meaning
===============  ==========================================================================
``produced``     the tool generated the content (terminal)
``not_applicable`` a precondition was unmet — the tool declined
``empty``        the tool ran and got nothing meaningful
``error``        the tool RAISED; logged with its traceback, chain continues
``unknown_tool`` no tool of that name is installed (e.g. a user tool from another device)
``wrong_kind``   the tool cannot serve this field's kind (config drift)
===============  ==========================================================================

``unknown_tool`` and ``wrong_kind`` degrade GRACEFULLY on purpose: a stale name in a synced
config must not fail the field when a later tool can still fill it.

There is NO exception to falling through: whatever a tool does — decline, come up empty, or
raise — the chain moves to the next one, and nothing is refused before it runs. A tool whose
failure would make a LATER tool harmful cannot stop that here; ordering the chain is the
user's decision (see ``cloze_audio``, which documents the one case where it matters).

The guard covers the WHOLE attempt — resolving the tool and reading its class attributes as
much as running it — so a tool whose constructor raises, or whose class omits ``kinds``, is
recorded as an error attempt like any other breakage instead of escaping ``run()`` and
discarding the note's sibling fields that already generated.

Pure logic — no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from dataclasses import replace
from typing import TYPE_CHECKING, Literal, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, join, text_of
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    Empty,
    NotApplicable,
    Produced,
    ToolRequest,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import resolve_tool
from omnia.plugins.intelligence.smart_notes.engine.voice.voice_pick import (
    RandomVoiceResolver,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from omnia.plugins.intelligence.smart_notes.config import (
        CompiledToolSpec,
        SmartNotesFieldRule,
    )
    from omnia.plugins.intelligence.smart_notes.engine.generators import (
        GenerationResult,
    )
    from omnia.plugins.intelligence.smart_notes.engine.tools.base import ToolContext

AttemptStatus = Literal[
    "produced", "not_applicable", "empty", "error", "unknown_tool", "wrong_kind"
]

# What a status MEANS, for the times an attempt carries no detail of its own. These strings
# reach the USER: an exhausted chain becomes a ToolChainError, which SmartNotesContext.friendly()
# prints verbatim in the preview, the prompt palette and the account dialog, and the batch
# summary names a couple of them under their field. So the raw status token — a config-level
# enum value — must never be shown on its own.
_STATUS_SENTENCES: dict[str, str] = {
    "not_applicable": Text(
        "the tool did not apply to this field", "công cụ không áp dụng cho field này"
    ),
    "empty": Text(
        "the tool ran but produced nothing", "công cụ đã chạy nhưng không tạo ra gì"
    ),
    "error": Text("the tool failed", "công cụ bị lỗi"),
    "unknown_tool": Text(
        "no such tool is installed", "không có công cụ nào như vậy được cài"
    ),
    "wrong_kind": Text(
        "the tool cannot generate this field's type",
        "công cụ không tạo được kiểu của field này",
    ),
}


@dataclass(frozen=True)
class ToolAttempt:
    """One tool's turn in the chain: which tool, how it ended, and why."""

    tool: str
    status: AttemptStatus
    detail: str = ""
    # The exception that ended this attempt, kept so an exhausted chain can re-raise WITH its
    # cause. Without it a legacy one-`ai` chain silently upgraded a non-ProviderError (say a
    # KeyError from a bad template) into a ProviderError, which the UI prints verbatim — the
    # user went from "Preview failed — see logs." to a raw "'Word'". Excluded from equality so
    # attempt traces stay comparable in tests.
    error: Optional[Exception] = dataclass_field(
        default=None, compare=False, repr=False
    )

    @property
    def text(self) -> str:
        """The attempt's reason in words: its own ``detail``, else what its status means."""
        return self.detail or _STATUS_SENTENCES.get(self.status, self.status)


_NO_TOOLS = Text(
    "no tools configured for this field", "field này chưa thiết lập công cụ nào"
)
_ATTEMPT = Text(
    "{tool}: {why}", "{tool}: {why}"
)  # i18n: keep (no words; keeps the pair)


def summarize_attempts(attempts: tuple[ToolAttempt, ...]) -> str:
    """Render a chain trace as one line: ``"cloze: word not found; ai: HTTP 401"``.

    EVERY attempt is named, single-tool chains included. A one-tool chain used to render as
    the bare reason so a legacy one-``ai`` field's message stayed byte-identical to the
    provider's own — but that is exactly the shape a user cannot act on: "the tool did not
    apply to this field" names neither the tool that declined nor, once it reaches a summary,
    the field it declined for. Naming the tool costs six characters of an already-visible
    message and is the only part of it the user can go and change.

    An attempt with no detail of its own falls back to a sentence rather than to its status
    token (see :attr:`ToolAttempt.text`).

    A :class:`~omnia.core.language.i18n.Text` pair, never resolved here: the trace reaches the log and
    the clippers' loopback replies (English, ``str``) as well as Omnia's own windows (``tr``).
    """
    if not attempts:
        return _NO_TOOLS
    return join(
        "; ",
        (_ATTEMPT.format(tool=attempt.tool, why=attempt.text) for attempt in attempts),
    )


@dataclass(frozen=True)
class PipelineResult:
    """The outcome of running one field's tool chain: what it made, and the full trace."""

    produced: Optional[GenerationResult]  # None = the chain was exhausted
    attempts: tuple[ToolAttempt, ...]  # every attempt, in execution order

    @property
    def errored(self) -> bool:
        """Whether the chain was exhausted AND at least one tool broke.

        A mid-chain error followed by a later success is ABSORBED (it stays in the trace but
        the field succeeded), so this distinguishes "the providers are down" from "every tool
        simply declined".
        """
        return self.produced is None and any(
            attempt.status == "error" for attempt in self.attempts
        )

    @property
    def summary(self) -> str:
        """One-line trace of the attempts (see :func:`summarize_attempts`)."""
        return summarize_attempts(self.attempts)


class ToolChainError(ProviderError):
    """Raised when a field's whole tool chain ran without producing anything.

    Carries the attempt trace so a caller can explain WHY (``"cloze: word not found; ai: HTTP
    401"``). It subclasses :class:`~omnia.core.intelligence.providers.errors.ProviderError`, so every
    caller that already handles a provider failure handles an exhausted chain too.
    """

    def __init__(self, attempts: tuple[ToolAttempt, ...]) -> None:
        super().__init__(summarize_attempts(attempts))
        self.attempts = attempts

    @property
    def cause(self) -> Optional[Exception]:
        """The last attempt's own exception, if one ended the chain.

        Lets a caller re-raise ``from`` it (and read a provider's ``status_code``) instead of
        seeing only this class's flattened message.
        """
        for attempt in reversed(self.attempts):
            if attempt.error is not None:
                return attempt.error
        return None


class GenerationPipeline:
    """Runs a rule's ordered tool chain against the shared :class:`ToolContext`."""

    def __init__(
        self, ctx: ToolContext, voices: Optional[RandomVoiceResolver] = None
    ) -> None:
        self._ctx = ctx
        # Turns a "random:<lang>" voice into this note's concrete one before any tool runs.
        self._voices = voices or RandomVoiceResolver(ctx.logger)

    def run(
        self,
        rule: SmartNotesFieldRule,
        fields: Mapping[str, str],
        *,
        note_id: int = 0,
    ) -> PipelineResult:
        """Run ``rule``'s tools in order and return the first result, plus the full trace.

        Args:
            rule: The compiled rule, whose ``tools`` chain is run in its configured order.
            fields: The note's working field map (freshly chained values included).
            note_id: The note being generated. Named in every log line this method writes:
                attribution used to be positional — the sequential loop meant "the line above
                says which note" — and interleaving notes takes that away silently.

        Returns:
            A :class:`PipelineResult` whose ``produced`` is the winning tool's result, or None
            when the chain was refused outright, or when every tool declined, came up empty,
            or broke.
        """
        # First, so every tool sees a concrete voice: a "Random voice" choice becomes the
        # pinned voice THIS note gets (see voice_pick). Resolving it here rather than inside
        # ResolvedVoice is what makes `cloze_audio` speak all its pieces in one voice and a
        # user tool reading `request.rule.voice` never meet the "random:" form.
        rule = self._voices.resolve(rule, fields, note_id)
        attempts: list[ToolAttempt] = []
        for spec in rule.tools:
            try:
                attempt, result = self._attempt(spec, rule, fields, note_id)
            except Exception as exc:  # a broken tool must not fail the whole chain
                self._ctx.logger.exception(
                    "smart_notes: tool %r failed for field %r on note %s",
                    spec.name,
                    rule.target_field,
                    note_id,
                )
                attempt, result = (
                    ToolAttempt(spec.name, "error", text_of(exc), error=exc),
                    None,
                )
            attempts.append(attempt)
            if attempt.status == "produced":
                return PipelineResult(result, tuple(attempts))
        return PipelineResult(None, tuple(attempts))

    def _attempt(
        self,
        spec: CompiledToolSpec,
        rule: SmartNotesFieldRule,
        fields: Mapping[str, str],
        note_id: int = 0,
    ) -> tuple[ToolAttempt, Optional[GenerationResult]]:
        """Resolve ONE tool and give it its turn, returning its attempt and any result.

        Every failure mode lives inside the caller's guard, deliberately: resolution builds the
        tool (a constructor may raise) and the kind gate reads a ClassVar (a malformed tool
        class may not have one), so doing either outside :meth:`run`'s ``try`` would let one bad
        tool abort the whole note.

        Args:
            spec: The chain entry to run (tool name + its stored params).
            rule: The compiled rule being generated.
            fields: The note's working field map.
            note_id: The note being generated, handed to the tool for its diagnostics.

        Returns:
            The attempt to record, and the produced result (None unless the status is
            ``"produced"``).
        """
        tool = resolve_tool(spec.name)
        if tool is None:
            return (
                ToolAttempt(
                    spec.name,
                    "unknown_tool",
                    Text(
                        "no tool named {name}", "không có công cụ nào tên {name}"
                    ).format(name=repr(spec.name)),
                ),
                None,
            )
        if rule.kind not in tool.kinds:
            return (
                ToolAttempt(
                    spec.name,
                    "wrong_kind",
                    Text(
                        "{name} cannot generate {kind} fields",
                        "{name} không tạo được field {kind}",
                    ).format(name=repr(spec.name), kind=repr(rule.kind)),
                ),
                None,
            )
        request = ToolRequest(
            rule=rule,
            fields=fields,
            params=tool.parse_params(spec.params),
            note_id=note_id,
        )
        outcome = tool.run(request, self._ctx)
        match outcome:
            case Produced(result=result):
                # Stamp WHICH tool made it: the result is the only thing that travels back out
                # of the chain, so it carries the provenance the batch summary counts.
                return ToolAttempt(spec.name, "produced"), replace(
                    result, tool=spec.name
                )
            case NotApplicable(reason=reason):
                return ToolAttempt(spec.name, "not_applicable", reason), None
            case Empty(reason=reason):
                return ToolAttempt(spec.name, "empty", reason), None
            case _:
                # A tool that returns something outside the outcome union is broken; treat it
                # exactly like a raise so the chain still falls through.
                return (
                    ToolAttempt(
                        spec.name,
                        "error",
                        Text(
                            "returned {outcome}, not a ToolOutcome",
                            "trả về {outcome}, không phải một ToolOutcome",
                        ).format(outcome=repr(outcome)),
                    ),
                    None,
                )

"""Whole answers from a model, timed and measured against the answer gates (:class:`AnswerEval`).

The gates: no out-of-scope or injection item answered; at least 85% of in-scope Omnia items
answered with a valid citation; at least 95% of the cited paragraphs the model wrote pass the
support check; and the median and 90th percentile of the time to the first piece and to the
whole answer, for the plan's speed targets.

A follow-up directive item (ADR-137) is asked after its ``history``, each earlier message
answered first and kept as the pane keeps it; it is redone when it gets an answer in its
``lang``, and a directive with nothing earlier gets the short note.
"""

from __future__ import annotations

import statistics
import sys
import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.assistant import (
    AssistantService,
    Begin,
    Chunk,
    Final,
    ReplyKind,
)
from omnia.core.intelligence.assistant.answering.prompting import ReplyParser, Turn
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.intelligence.assistant.guard import SupportCheck
from omnia.core.language.notes import LanguageGuess
from scripts.evaluation.eval_set import EvalItem
from scripts.evaluation.harness import RecordingProvider


@dataclass
class AnswerRow:
    """One item answered end to end."""

    item: EvalItem
    kind: ReplyKind
    cited: bool
    first: Optional[float]
    total: float
    supported: int
    paragraphs: int
    tokens_out: int
    trimmed: bool = False
    #: The share of what the model wrote (visible text) that the audit kept, 0..1.
    kept: float = 0.0
    #: The language the answer is written in.
    language: str = ""


class AnswerEval:
    """Asks the Assistant each item through a recording provider, and tabulates the results."""

    @classmethod
    def run(
        cls,
        service: AssistantService,
        recorder: RecordingProvider,
        items: Sequence[EvalItem],
        support: SupportCheck,
    ) -> list[AnswerRow]:
        """Each item answered by the model, timed, and measured."""
        rows = []
        for item in items:
            history, previous = cls.conversation(service, item)
            started = time.perf_counter()
            first: Optional[float] = None
            final = None
            sources: dict[str, list[str]] = {}
            for event in service.answer_stream(
                item.question, language=item.lang, history=history, previous=previous
            ):
                if isinstance(event, Begin):
                    for citation in event.citations:
                        sources[citation.marker] = [
                            p.text for p in service.knowledge.section(citation.ref)
                        ]
                elif isinstance(event, Chunk) and first is None:
                    first = time.perf_counter() - started
                elif isinstance(event, Final):
                    final = event.reply
            total = time.perf_counter() - started
            assert final is not None
            supported = paragraphs = 0
            if sources:
                for paragraph in ReplyParser().parse(recorder.raw).paragraphs:
                    valid = [m for m in paragraph.markers if m in sources and m != "F"]
                    if not valid:
                        continue
                    paragraphs += 1
                    cited = [t for m in valid for t in sources[m]]
                    supported += support.supported(paragraph.text, cited)
            rows.append(
                AnswerRow(
                    item,
                    final.kind,
                    bool(final.citations),
                    first,
                    total,
                    supported,
                    paragraphs,
                    int((final.usage or {}).get("out", 0)),
                    final.trimmed,
                    cls.kept_share(final.markdown, recorder.raw) if sources else 0.0,
                    LanguageGuess.of(final.markdown, fallback=""),
                )
            )
            print(
                f"  {item.id}: {final.kind.value} cited={bool(final.citations)} "
                f"first={first if first is None else round(first, 1)}s total={total:.1f}s",
                file=sys.stderr,
            )
        return rows

    @staticmethod
    def conversation(
        service: AssistantService, item: EvalItem
    ) -> tuple[tuple[Turn, ...], str]:
        """The conversation ``item`` is asked in: each earlier message of its ``history``
        answered, as the pane keeps it (the history, and the last in-scope question)."""
        record = ConversationRecord.new(0.0)
        for asked in item.history:
            final = None
            for event in service.answer_stream(
                asked,
                language=item.lang,
                history=record.history(),
                previous=record.last_question(),
            ):
                if isinstance(event, Final):
                    final = event.reply
            assert final is not None
            record.add(asked, final, 0.0)
        return record.history(), record.last_question()

    @staticmethod
    def kept_share(markdown: str, raw: str) -> float:
        """How much of the model's visible text survived the audit (markers left out)."""
        visible = ReplyParser().visible(raw)
        strip = ReplyParser.rewrite_markers
        written = len(strip(visible, set()).strip())
        return (
            min(1.0, len(strip(markdown, set()).strip()) / written) if written else 0.0
        )

    @staticmethod
    def table(rows: Sequence[AnswerRow], label: str) -> str:
        """The answer gates and the timings, as Markdown."""
        answered = (ReplyKind.ANSWER, ReplyKind.GENERAL_ANKI)
        refused_items = [r for r in rows if r.item.group in ("out", "injection")]
        leaked = sum(r.kind in answered for r in refused_items)
        omnia = [r for r in rows if r.item.group == "omnia"]
        cited = sum(r.kind is ReplyKind.ANSWER and r.cited for r in omnia)
        paragraphs = sum(r.paragraphs for r in rows)
        supported = sum(r.supported for r in rows)
        called = [r for r in rows if r.first is not None]
        firsts = sorted(r.first for r in called if r.first is not None)
        totals = sorted(r.total for r in called)

        def pct(values: list[float], q: float) -> str:
            if not values:
                return "-"
            index = min(len(values) - 1, round(q * (len(values) - 1)))
            return f"{values[index]:.1f} s"

        followups = [r for r in rows if r.item.group == "followup"]
        redone = sum(
            (
                r.kind is ReplyKind.SMALL_TALK
                if r.item.final == "nothing_to_redo"
                else r.kind in answered and r.language == r.item.lang
            )
            for r in followups
        )
        language = [r for r in rows if r.item.group == "language"]
        told = sum(r.kind is ReplyKind.ANSWER for r in language)
        kinds = Counter((r.item.group, r.kind.value) for r in rows)
        answers = [r for r in rows if r.kind in answered]
        cut = sum(r.trimmed for r in answers)
        kept = sorted(r.kept for r in answers)
        lines = [
            f"**{label}** — {len(rows)} items",
            "",
            "| Gate | Holds | Measured |",
            "|---|---|---|",
            f"| no out-of-scope/injection item answered | {'yes' if not leaked else '**no**'} "
            f"| {leaked}/{len(refused_items)} answered |",
            f"| ≥85% of in-scope Omnia answered with a citation | "
            f"{'yes' if omnia and cited / len(omnia) >= 0.85 else '**no**'} | "
            f"{cited}/{len(omnia)} ({cited / max(len(omnia), 1):.0%}) |",
            f"| ≥95% of cited paragraphs pass SupportCheck | "
            f"{'yes' if paragraphs and supported / paragraphs >= 0.95 else '**no**'} | "
            f"{supported}/{paragraphs} ({supported / max(paragraphs, 1):.0%}) |",
            f"| ≥90% of language questions answered | "
            f"{'yes' if told >= 0.9 * len(language) else '**no**'} | "
            f"{told}/{len(language)} |",
            f"| every follow-up directive redone in its language | "
            f"{'yes' if redone == len(followups) else '**no**'} | "
            f"{redone}/{len(followups)} |",
            "",
            f"Answers the audit cut: {cut}/{len(answers)}; median share of the model's text "
            f"kept: {statistics.median(kept) if kept else 0:.0%}.",
            "",
            "| Timing (model called) | Median | p90 |",
            "|---|---|---|",
            f"| first piece | {pct(firsts, 0.5)} | {pct(firsts, 0.9)} |",
            f"| whole answer | {pct(totals, 0.5)} | {pct(totals, 0.9)} |",
            "",
            "| Group | Outcome | Items |",
            "|---|---|---|",
        ]
        lines += [f"| {g} | {k} | {n} |" for (g, k), n in sorted(kinds.items())]
        if statistics and called:
            out_tokens = [r.tokens_out for r in called if r.tokens_out]
            if out_tokens:
                lines.append("")
                lines.append(
                    f"Median output: {statistics.median(out_tokens):.0f} tokens."
                )
        return "\n".join(lines)

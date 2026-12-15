"""What a batch did, as the one-line summary a learner reads (:class:`BatchSummary`)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from omnia.core.language.i18n import t, tr

if TYPE_CHECKING:
    pass


# How many named examples ("<field> needs <prereq>", "<field> — <chain trace>") the summary
# tooltip carries per category before it falls back to the count alone. The tooltip is read in
# passing, so this stays small on purpose.
MAX_EXAMPLES = 2


# How much of one example's detail survives. A chain trace can run to a provider's full error
# body; past this the reader is scrolling a tooltip instead of reading it.
_MAX_EXAMPLE_CHARS = 90


def _example(field_name: str, detail: str) -> str:
    """Render one "<field> — <why>" example, clipped so a tooltip stays a tooltip."""
    # Resolved HERE, where Omnia shows it: the engine hands the chain's reason on as a pair.
    text = " ".join(tr(detail).split()) or t("produced nothing", "không tạo ra gì")
    if len(text) > _MAX_EXAMPLE_CHARS:
        text = text[: _MAX_EXAMPLE_CHARS - 1].rstrip() + "…"
    return f"{field_name} — {text}"


def merge_examples(into: list[str], examples: list[str]) -> None:
    """Add ``examples`` to ``into``, deduplicated and bounded by :data:`MAX_EXAMPLES`.

    A batch is many notes of ONE note type, so the same field fails the same way on note after
    note; without the dedupe the two slots would both go to the first field and every other
    failing field would be invisible behind the count.
    """
    for example in examples:
        if example not in into and len(into) < MAX_EXAMPLES:
            into.append(example)


@dataclass
class BatchSummary:
    """Counts of how a batch resolved (for the closing summary tooltip)."""

    processed: int = 0
    failed: int = 0
    skipped: int = 0
    blocked: int = 0
    # A few "<field> needs <prereq>" strings for the blocked fields, so the summary can say WHICH
    # field was blocked and by what (the count alone is not actionable). Bounded when rendered.
    blocked_examples: list[str] = field(default_factory=list)
    # Notes that WERE generatable but ended up with nothing generated (every field blocked,
    # skipped, or declined by every tool in its chain). Notes whose type has no config never get
    # here — they are dropped before generation — so this really means "we tried, and there was
    # nothing to make", which is what lets the integration gateway discard a clip that would
    # only ever hold the captured word.
    #
    # A note that produced nothing because something BROKE is excluded and listed in
    # ``errored_note_ids`` instead: breakage is transient (a provider outage, an expired key),
    # and throwing the user's capture away over it would lose work that one retry would recover.
    # That applies to a whole-note failure AND to a note whose every field errored — the latter
    # used to be discarded, which is the gap this split closes.
    empty_note_ids: list[int] = field(default_factory=list)
    # Notes kept for a retry: they generated nothing, but at least one field ERRORED, so
    # "nothing to make here" is not established. Never discarded.
    errored_note_ids: list[int] = field(default_factory=list)
    # Per-field generation errors across all notes (a single field raising), distinct from
    # ``failed`` (a whole note that could not be processed/written at all).
    field_failures: int = 0
    # A few "<field> — <chain trace>" strings for the two lists below. A bare count says a
    # field failed somewhere in a note type with twenty of them; the trace says which field it
    # was and which tool in its chain gave up, which is the whole of what the reader can act on.
    error_examples: list[str] = field(default_factory=list)
    unfilled_examples: list[str] = field(default_factory=list)
    # Fields whose tool chain ran to the end and produced nothing WITHOUT anything breaking —
    # every tool simply declined. Counted apart from ``field_failures`` because nothing is
    # wrong: there was just nothing to make (a cloze whose word isn't in the sentence).
    unfilled: int = 0
    # Fields a NON-FIRST tool produced, i.e. the chain fell back. A deterministic first tool
    # that quietly stops matching would otherwise push every field to the (paid) LLM with no
    # sign of it anywhere but the log.
    tool_fallbacks: int = 0
    # Every note that FAILED, for a retry: the whole note broke, a field it asked for could not
    # be made after the chain's fallbacks, or its write did not land. A note is either here or
    # a success, which is what lets a long job say "296 generated · 4 failed".
    failed_note_ids: list[int] = field(default_factory=list)
    cancelled: bool = False

    def message(self) -> str:
        """Render the reference-style "Processed N, M failed, K skipped" summary."""
        parts = [
            t(
                "Processed {count} note(s)",
                "Đã xử lý {count} note",
                count=self.processed,
            )
        ]
        if self.failed:
            parts.append(t("{count} failed", "{count} lỗi", count=self.failed))
        if self.skipped:
            parts.append(t("{count} skipped", "{count} bỏ qua", count=self.skipped))
        if self.blocked:
            # Name the first blocked field(s) and what they were waiting for: "1 blocked" alone
            # leaves the user with no idea which field, or that the fix is a config one (the
            # prerequisite field is usually just switched off).
            parts.append(
                t(
                    "{count} blocked — missing prerequisites",
                    "{count} bị chặn — thiếu field cần có trước",
                    count=self.blocked,
                )
                + _suffix(self.blocked_examples)
            )
        if self.field_failures:
            parts.append(
                t(
                    "{count} field error(s)",
                    "{count} field bị lỗi",
                    count=self.field_failures,
                )
                + _suffix(self.error_examples)
            )
        if self.unfilled:
            parts.append(
                t(
                    "{count} field(s) had no applicable tool",
                    "{count} field không có công cụ nào áp dụng được",
                    count=self.unfilled,
                )
                + _suffix(self.unfilled_examples)
            )
        if self.tool_fallbacks:
            parts.append(
                t(
                    "{count} field(s) fell back to a later tool",
                    "{count} field chuyển sang công cụ kế tiếp",
                    count=self.tool_fallbacks,
                )
            )
        if self.errored_note_ids:
            # Says WHY a run that generated nothing still left notes behind — otherwise a user
            # with auto-discard on sees clips accumulating during an outage with no explanation.
            parts.append(
                t(
                    "kept {count} note(s) for retry",
                    "giữ lại {count} note để thử lại",
                    count=len(self.errored_note_ids),
                )
            )
        prefix = t("Cancelled — ", "Đã hủy — ") if self.cancelled else ""
        return prefix + ", ".join(parts) + "."


def failure_examples(failed: list[Any], kind: str) -> list[str]:
    """The bounded "<field> — <why>" examples among ``failed`` of one kind.

    ``kind`` is matched as "error" vs everything else, mirroring ``FailedField.kind``: a chain
    that BROKE is a different report from one where every tool simply declined.
    """
    wanted = [item for item in failed if (item.kind == "error") == (kind == "error")]
    return [_example(item.field, item.error) for item in wanted[:MAX_EXAMPLES]]


def _suffix(examples: list[str]) -> str:
    """Render the bounded "(<example>; <example>)" tail of a summary part, or ""."""
    detail = "; ".join(examples[:MAX_EXAMPLES])
    return f" ({detail})" if detail else ""

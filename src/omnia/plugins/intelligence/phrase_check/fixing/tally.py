"""What a "Fix phrases…" run did, counted, and said in one line (:class:`FixTally`).

The counts and the sentence live together so whoever shows them cannot report "3 changed" while
dropping the skips and the failures — which is exactly the reassurance a batch over a learner's
notes must not give.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from omnia.core.language.i18n import Text, join
from omnia.plugins.intelligence.phrase_check.fixing.policy import FieldFix


@dataclass(frozen=True)
class FixTally:
    """How many notes a run changed, skipped and failed, and the first reason it failed.

    A note with two rules counts once per rule: each rule is its own field to fix.
    """

    changed: int = 0
    skipped: int = 0
    failed: int = 0
    #: The first failure's reason (``""`` when none failed): the one a learner can act on.
    first_failure: str = ""
    #: Whether the learner stopped the run before every note was checked.
    stopped: bool = False

    def counted(self, fix: FieldFix) -> FixTally:
        """This tally with ``fix`` counted."""
        if fix.status == FieldFix.CHANGED:
            return replace(self, changed=self.changed + 1)
        if fix.status == FieldFix.FAILED:
            return replace(
                self,
                failed=self.failed + 1,
                first_failure=self.first_failure or fix.reason,
            )
        return replace(self, skipped=self.skipped + 1)

    def written(self, written: int, stale: int) -> FixTally:
        """This tally once the write ran: ``stale`` planned changes were left alone.

        A note edited between the check and the write keeps the learner's edit, so its planned
        change is a skip, not a change.
        """
        return replace(
            self,
            changed=min(written, self.changed),
            skipped=self.skipped + stale,
        )

    def message(self, undo: str) -> Text:
        """The run in one line: the three counts, the way back, a stop and the first failure.

        Args:
            undo: How Undo is reached here (``Ctrl+Z`` or ``⌘Z``), named only when something
                was written.
        """
        parts = [
            Text(
                "Phrase Check: {changed} changed, {skipped} skipped, {failed} failed.",
                "Phrase Check: {changed} đã sửa, {skipped} bỏ qua, {failed} lỗi.",
            ).format(changed=self.changed, skipped=self.skipped, failed=self.failed)
        ]
        if self.changed:
            parts.append(
                Text("{undo} undoes it.", "{undo} để hoàn tác.").format(undo=undo)
            )
        if self.stopped:
            parts.append(
                Text("Stopped before the last note.", "Đã dừng trước note cuối cùng.")
            )
        if self.first_failure:
            parts.append(
                Text("First failure: {reason}.", "Lỗi đầu tiên: {reason}.").format(
                    reason=self.first_failure
                )
            )
        return join(" ", parts)

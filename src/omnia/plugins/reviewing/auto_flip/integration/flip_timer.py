"""The one step Auto Flip has pending — a flip or a grade — and its countdown ring."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core import anki_compat
from omnia.plugins.reviewing.auto_flip.countdown import (
    build_countdown_js,
    clear_countdown_js,
    mark_countdown_cancelled_js,
)


class FlipTimer:
    """At most one pending step, armed for one reviewer side.

    Args:
        show_ring: Whether an armed step draws the countdown ring on the card.
    """

    def __init__(self, *, show_ring: bool = True) -> None:
        self.show_ring = show_ring
        self.timer: Optional[Any] = None
        self.action: Optional[Callable[[], None]] = None
        self.delay: int = 0
        # Which side is armed or awaiting audio ("question" | "answer" | None).
        self.pending_side: Optional[str] = None
        # The first Enter while a step is pending cancels it; the second acts for real.
        self.enter_cancelled = False

    @property
    def armed(self) -> bool:
        """A step is counting down."""
        return self.timer is not None

    def schedule(self, ms: int, action: Callable[[], None]) -> None:
        """Replace any pending step with ``action`` in ``ms`` (now, when ``ms`` <= 0)."""
        self.cancel()
        self.action, self.delay = action, ms
        if ms <= 0:
            action()
        else:
            self.timer = anki_compat.run_after(ms, action)
            if self.show_ring:
                anki_compat.reviewer_eval(build_countdown_js(ms / 1000))

    def cancel(self) -> None:
        """Drop the pending step, the side it was for, the Enter cancel, and the ring."""
        if self.timer is not None:
            self.timer.stop()
            self.timer = None
        self.action = None
        self.pending_side = None
        self.enter_cancelled = False
        # No-op when not reviewing; tears down any visible countdown ring.
        anki_compat.reviewer_eval(clear_countdown_js())

    def hold(self) -> None:
        """Stop the pending countdown but keep the side it was for (unlike :meth:`cancel`)."""
        if self.timer is not None:
            self.timer.stop()
            self.timer = None
            self.action = None
            anki_compat.reviewer_eval(clear_countdown_js())
            self.pending_side = anki_compat.reviewer_side() or self.pending_side

    def cancel_by_enter(self) -> None:
        """The first Enter: stop the step and mark the ring cancelled, without acting."""
        self.enter_cancelled = True
        if self.timer is not None:
            self.timer.stop()
        self.timer = None
        self.action = None
        anki_compat.reviewer_eval(mark_countdown_cancelled_js())

    def new_side(self, side: str) -> None:
        """A side is presented: the previous side's Enter cancel no longer applies."""
        self.enter_cancelled = False
        self.pending_side = side

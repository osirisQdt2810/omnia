"""Which failed requests are retried, and how long to wait between tries (:class:`RetryPolicy`)."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional


def parse_retry_after(headers: Any) -> Optional[float]:
    """Return the ``Retry-After`` delay in seconds, or None when absent/non-numeric.

    Only the delta-seconds form is honored (the form these APIs use for 429/503); the rarer
    HTTP-date form falls back to the caller's backoff (returns None).
    """
    if headers is None:
        return None
    value = headers.get("Retry-After")
    if value is None:
        return None
    value = str(value).strip()
    if value.isdigit():
        return float(value)
    return None


@dataclass
class RetryPolicy:
    """Exponential-backoff-with-jitter retry on transient HTTP failures.

    Adapted from vio-ai's shared HTTP retry: retries 429 + 5xx responses and network
    errors. Collaborators (``sleep``, ``jitter``) are injected so it's testable without
    real delays.
    """

    max_attempts: int = 3
    base_delay: float = 0.5
    max_delay: float = 8.0
    retriable_statuses: tuple[int, ...] = (429, 500, 502, 503, 504)
    sleep: Callable[[float], None] = time.sleep
    jitter: Callable[[], float] = field(default=lambda: random.uniform(0, 1.0))

    def delay_for(self, attempt: int) -> float:
        """Return the backoff delay (seconds) before retry ``attempt`` (0-indexed)."""
        return min(self.base_delay * (2**attempt) + self.jitter(), self.max_delay)

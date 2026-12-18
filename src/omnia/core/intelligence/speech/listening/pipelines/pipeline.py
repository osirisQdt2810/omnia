"""What every listening pipeline is: a surface's way of taking a spoken turn (no ``aqt``).

A pipeline drives the shared stages (the live listener and its turn detector) for one kind of
surface: :mod:`.hands_free` opens one listen that ends by itself, watched by two clocks;
:mod:`.dictation` records a pressed turn, ends it on a pause and transcribes it. Each is its own
subpackage beside this contract.

Every pipeline numbers its takes: each listen (or press) is a take, and anything that arrives
for an earlier one (a late event of the listener, a timer, a background result) is dropped by
comparing its take with :attr:`ListenPipeline.take`. Main thread only.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ListenPipeline(ABC):
    """One surface's spoken turns over the shared listening stages."""

    def __init__(self) -> None:
        self._take = 0

    @property
    def take(self) -> int:
        """The number of the take in progress (or of the last one)."""
        return self._take

    @property
    @abstractmethod
    def phase(self) -> str:
        """Where the take is (``idle`` when none runs)."""

    @abstractmethod
    def cancel(self) -> None:
        """Drop the take in progress, if any; nothing of it is reported after this."""

    def _next_take(self) -> int:
        """Start a new take: every callback of the ones before it is dropped from now on."""
        self._take += 1
        return self._take

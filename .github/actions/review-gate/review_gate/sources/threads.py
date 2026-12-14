"""The PR's review threads read as findings of the sources whose findings live in threads
(:class:`SourceThreads`): the model sources' and Cubic's.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from review_gate.findings.thread import SourceThread
from review_gate.publish.thread import LlmThread
from review_gate.sources.hosted.cubic.thread import CubicThread

Item = dict[str, Any]


class SourceThreads:
    """Reads GraphQL thread nodes as the thread kinds the gate audits."""

    KINDS: tuple[type[SourceThread], ...] = (LlmThread, CubicThread)

    @classmethod
    def read(cls, nodes: Sequence[Item]) -> list[SourceThread]:
        """Every node one of :attr:`KINDS` claims, as that kind (others dropped)."""
        found: list[SourceThread] = []
        for node in nodes:
            for kind in cls.KINDS:
                thread = kind(node)
                if thread.ours:
                    found.append(thread)
                    break
        return found

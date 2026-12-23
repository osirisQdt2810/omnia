"""Word Lookup tests: Anki's ``SearchNode``, faked, for every test here.

A lookup hands Anki a ``SearchNode`` tree, so Anki escapes what the learner selected. The shared
Anki stubs carry no ``SearchNode``, and the one the sync export tests install keeps only a deck
and a note type; every Word Lookup test gets this recording stand-in instead, put back after it.
"""

from __future__ import annotations

import sys
from typing import Any

import pytest


class FakeSearchNode:
    """Stand-in for ``anki.collection.SearchNode``: keeps the one thing it was built with.

    ``kind`` is the keyword (``literal_text``, ``note``, ``parsable_text``, ``group``) and
    ``value`` what was passed with it, so a test reads back exactly what Anki would be asked.
    """

    class Group:
        """Stand-in for ``SearchNode.Group``: the nodes and how they are joined."""

        class Joiner:
            AND = "AND"
            OR = "OR"

        def __init__(self, *, nodes: list[Any], joiner: str) -> None:
            self.nodes = list(nodes)
            self.joiner = joiner

    def __init__(self, **built: Any) -> None:
        ((self.kind, self.value),) = built.items()


@pytest.fixture(autouse=True)
def search_node(monkeypatch: pytest.MonkeyPatch) -> type[FakeSearchNode]:
    """Install :class:`FakeSearchNode` as ``anki.collection.SearchNode`` for one test."""
    monkeypatch.setattr(
        sys.modules["anki.collection"], "SearchNode", FakeSearchNode, raising=False
    )
    return FakeSearchNode

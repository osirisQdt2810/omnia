"""Topic tags: ``topic::llm-serving::rag-basics`` as a path, and every path of a note's tags.

Pure: no ``aqt``/``anki`` import.

A topic is a tag under the topic prefix (``topic`` by default). Its segments after the prefix
are its path; every shorter path is a GROUP of it (``topic::llm-serving`` groups every topic
under it), so tagging notes deeper never needs a second tag. Matching ignores case, as Anki's
tag search does; the label keeps the case the tag was written in.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Optional

#: Anki's tag hierarchy separator.
SEPARATOR = "::"


@dataclass(frozen=True, order=True)
class TopicPath:
    """One topic: its path below the prefix.

    Attributes:
        segments: The path, lower-cased (what identifies it).
        written: The same segments as the tag wrote them (for the label only).
    """

    segments: tuple[str, ...]
    written: tuple[str, ...] = field(default=(), compare=False, hash=False)

    @classmethod
    def of(cls, *written: str) -> TopicPath:
        """The topic with these segments, as written."""
        return cls(tuple(w.lower() for w in written), tuple(written))

    @classmethod
    def from_key(cls, key: str) -> TopicPath:
        """The topic a :attr:`key` names (the map's lazy requests carry keys)."""
        return cls.of(*[part for part in key.split(SEPARATOR) if part])

    @property
    def key(self) -> str:
        """``llm-serving::rag-basics``: one string per topic."""
        return SEPARATOR.join(self.segments)

    @property
    def label(self) -> str:
        """The last segment as a reader would say it: ``RAG-basics`` reads ``RAG basics``."""
        last = (self.written or self.segments)[-1]
        return last.replace("-", " ").replace("_", " ")

    @property
    def depth(self) -> int:
        """How many segments it has (1 for a top-level topic)."""
        return len(self.segments)

    @property
    def parent(self) -> Optional[TopicPath]:
        """The group it sits in, or None at the top."""
        if len(self.segments) < 2:
            return None
        return TopicPath(self.segments[:-1], self.written[:-1])

    def ancestors(self) -> tuple[TopicPath, ...]:
        """This topic first, then each group it sits in, outward."""
        found: list[TopicPath] = []
        node: Optional[TopicPath] = self
        while node is not None:
            found.append(node)
            node = node.parent
        return tuple(found)

    def contains(self, other: TopicPath) -> bool:
        """Whether ``other`` is this topic or sits under it."""
        return other.segments[: len(self.segments)] == self.segments

    @staticmethod
    def leaves(topics: Iterable[TopicPath]) -> frozenset[TopicPath]:
        """The topics that are not a group of another one in ``topics``.

        A note tagged both ``a`` and ``a::b`` is about ``a::b``: gating it by the whole ``a``
        too would ask more of it than its own topic does.
        """
        given = set(topics)
        return frozenset(
            topic
            for topic in given
            if not any(other != topic and topic.contains(other) for other in given)
        )


class TopicParser:
    """Reads the topics of Anki's tag strings, each distinct string once.

    Args:
        prefix: The tag prefix topics sit under (``topic``); a bare prefix tag is no topic.
    """

    def __init__(self, prefix: str = "topic") -> None:
        self._prefix = prefix.strip().strip(":").lower() or "topic"
        self._cache: dict[str, frozenset[TopicPath]] = {}

    @property
    def prefix(self) -> str:
        """The prefix, lower-cased."""
        return self._prefix

    def parse(self, tags: str) -> frozenset[TopicPath]:
        """Every topic in a note's tags (Anki's space-separated string)."""
        cached = self._cache.get(tags)
        if cached is not None:
            return cached
        found = set()
        for tag in tags.split():
            parts = tag.split(SEPARATOR)
            if parts[0].lower() != self._prefix:
                continue
            segments = [part for part in parts[1:] if part]
            if segments:
                found.add(TopicPath.of(*segments))
        topics = frozenset(found)
        self._cache[tags] = topics
        return topics

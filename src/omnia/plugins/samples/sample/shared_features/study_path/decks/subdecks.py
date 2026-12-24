"""The sub-deck each topic's lessons sit in, per group: :class:`TopicSubdecks`.

Pure: no ``aqt``/``anki`` import.

A learner who keeps one sub-deck per topic under a section's learn stage deck
(``…::02 Storage::1 Learn::03 Replication``) wants that topic's practice beside it, under the same
name: ``…::02 Storage::2 Interview::03 Replication``. Nothing names the topic's sub-deck but the
cards already in it, so the map is read from the learn cards, again on every dry run: per topic
and group, the sub-deck (the first segment below the learn stage deck) holding most of the
topic's single-topic lessons. A tie goes to the name that sorts first, so a dry run never changes
its mind between two looks at the same collection.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import Optional

from omnia.plugins.samples.sample.shared_features.study_path.decks.layout import (
    DeckLayout,
    parts,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath


class TopicSubdecks:
    """Where each topic's lessons sit below its group's learn stage deck.

    Args:
        layout: Where the groups and their stage decks are.
        lessons: One ``(topics, home deck name)`` per learn card in play.
    """

    def __init__(
        self,
        layout: DeckLayout,
        lessons: Iterable[tuple[frozenset[TopicPath], str]],
    ) -> None:
        self._counts: dict[tuple[TopicPath, str], Counter[str]] = {}
        for topics, home in lessons:
            if len(topics) != 1:
                continue  # a lesson on several topics says nothing of one topic's deck
            place = layout.place(home)
            if place.role is not Role.LEARN or not place.group:
                continue
            below = parts(home)[len(parts(place.group)) + 1 :]
            if below:
                (topic,) = topics
                self._counts.setdefault((topic, place.group), Counter())[below[0]] += 1

    def of(self, topic: TopicPath, group: str) -> Optional[str]:
        """The sub-deck name ``topic``'s lessons sit in under ``group``, or None for none."""
        counts = self._counts.get((topic, group))
        if not counts:
            return None
        return min(counts, key=lambda name: (-counts[name], name))

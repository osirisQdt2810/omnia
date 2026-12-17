"""Groups and stage decks, read from deck names at any depth: :class:`DeckLayout`.

Pure: no ``aqt``/``anki`` import.

A STAGE deck is a deck named like one of the stages the learner set (``1 Learn``, ``2 Practice``,
``3 Mock``, and ``9 Track Mock`` for a mock of a whole track; the number in front and the case do
not matter). The deck it sits in is its GROUP: a track, a section of a track, or deeper still,
since nothing here assumes how many levels a learner keeps::

    Interview::01 Serving::02 RAG::2 Practice      group Interview::01 Serving::02 RAG
    Interview::01 Serving::9 Track Mock            group Interview::01 Serving (a track's mock)

With a tracks deck set (``Interview``) every deck under it is a group, staged or not yet, and
its children are the TRACKS; without one, any deck holding a stage deck is a group, and so is
every deck above it but the top-level one (a track holding only sections has no stage deck of
its own; the top-level deck holds the tracks).

A card is placed by its topic (``topic::serving::rag::chunking``): the deepest group whose path
reads like the topic's first segments (``01 Serving::02 RAG`` ~ ``serving::rag``, the numbers in
front dropped). Its role then names the stage deck of that group.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Optional

from omnia.plugins.samples.sample_library.study_path.rules import Role
from omnia.plugins.samples.sample_library.study_path.topics import TopicPath

#: Anki's deck path separator.
SEPARATOR = "::"
_LEADING_NUMBER = re.compile(r"^\s*\d+[\s.\-_)]*")
_NOT_A_WORD = re.compile(r"[^0-9a-z]+")


def slug(name: str) -> str:
    """A name reduced for matching: lower case, words joined by dashes, no number in front."""
    plain = _LEADING_NUMBER.sub("", name).casefold()
    return _NOT_A_WORD.sub("-", plain).strip("-")


def parts(name: str) -> list[str]:
    """A deck name's segments (``A::B`` -> ``["A", "B"]``)."""
    return [part for part in name.split(SEPARATOR) if part]


@dataclass(frozen=True)
class DeckPlace:
    """Where one deck sits.

    Attributes:
        group: The group it is a stage deck of, or the group it is (None: outside every one).
        role: The role of its stage, or None for a deck that is no stage deck.
        stage: The stage deck's own name, as written (``""`` for none).
    """

    group: Optional[str] = None
    role: Optional[Role] = None
    stage: str = ""


@dataclass(frozen=True)
class DeckLayout:
    """Where the groups and their stage decks are.

    Attributes:
        tracks_deck: The deck whose children are the tracks (``""``: none; any deck holding a
            stage deck is a group).
        stage_names: Each role's stage deck name, in every group.
        track_mock: The stage deck of a mock of a whole track (``""``: a track's mock goes in
            its ordinary mock deck).
    """

    tracks_deck: str
    stage_names: Mapping[Role, str]
    track_mock: str = ""
    _root: tuple[str, ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_root", tuple(parts(self.tracks_deck)))

    def stage_of(self, name: str) -> Optional[Role]:
        """The role whose stage deck is called ``name`` (one segment), or None."""
        wanted = slug(name)
        if not wanted:
            return None
        if self.track_mock and slug(self.track_mock) == wanted:
            return Role.MOCK
        for role, stage in self.stage_names.items():
            if stage and slug(stage) == wanted:
                return role
        return None

    def place(self, deck_name: str) -> DeckPlace:
        """Where a deck sits: the group it belongs to and its stage, at any depth."""
        segments = parts(deck_name)
        root = list(self._root)
        if root and (len(segments) <= len(root) or segments[: len(root)] != root):
            return DeckPlace()
        first = len(root) + 1 if root else 1
        for index in range(first, len(segments)):
            role = self.stage_of(segments[index])
            if role is not None:
                return DeckPlace(
                    SEPARATOR.join(segments[:index]), role, segments[index]
                )
        if root:
            return DeckPlace(SEPARATOR.join(segments))
        return DeckPlace()

    def relative(self, group: str) -> list[str]:
        """A group's segments below the tracks deck (all of them without one)."""
        return parts(group)[len(self._root) :]

    def is_track(self, group: str, groups: Iterable[str] = ()) -> bool:
        """Whether ``group`` is a track: a child of the tracks deck; without one, a group that
        holds other groups."""
        if self._root:
            return len(self.relative(group)) == 1
        prefix = group + SEPARATOR
        return any(other.startswith(prefix) for other in groups)

    def target(self, group: str, role: Role, *, track: bool = False) -> str:
        """The stage deck of ``role`` in ``group`` (its full name); a mock of a whole track
        (``track``) goes in the track's mock deck when there is one."""
        if role is Role.MOCK and track and self.track_mock:
            return f"{group}{SEPARATOR}{self.track_mock}"
        return f"{group}{SEPARATOR}{self.stage_names[role]}"

    def groups(self, deck_names: Iterable[str]) -> set[str]:
        """Every group the decks name: each deck under the tracks deck; without one, each stage
        deck's group and every deck above it but the top-level one."""
        found = set()
        for name in deck_names:
            group = self.place(name).group
            if not group:
                continue
            found.add(group)
            if not self._root:
                segments = parts(group)
                found.update(
                    SEPARATOR.join(segments[:cut]) for cut in range(2, len(segments))
                )
        return found

    def groups_for_topic(self, topic: TopicPath, groups: Iterable[str]) -> list[str]:
        """The deepest groups whose path reads like the topic's first segments, sorted.

        With a tracks deck, a group's path below it must match from the track down; without
        one, its last segments are matched (so a deck around the tracks does not matter).
        """
        best: list[str] = []
        depth = 0
        for group in groups:
            matched = self.matched(group, topic)
            if matched > depth:
                best, depth = [group], matched
            elif matched and matched == depth:
                best.append(group)
        return sorted(best)

    def matched(self, group: str, topic: TopicPath) -> int:
        """How many of the topic's segments ``group`` matches (0: it does not)."""
        wanted = [slug(s) for s in topic.segments]
        if self._root:
            rel = [slug(s) for s in self.relative(group)]
            return len(rel) if rel and rel == wanted[: len(rel)] else 0
        segments = [slug(s) for s in parts(group)]
        for length in range(min(len(segments), len(wanted)), 0, -1):
            if segments[-length:] == wanted[:length]:
                return length
        return 0

    def name(self, group: str) -> str:
        """A group's own name (the last segment of its path)."""
        return parts(group)[-1] if group else ""

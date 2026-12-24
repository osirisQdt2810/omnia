"""Organise decks: which deck each card belongs in, and the move (always previewed first).

A learner keeps groups of decks as deep as they like (a track, its sections) and a stage deck
per role in each (``Interview::01 Track::02 Section::{1 Learn, 2 Interview, 3 Mock}``, and
``Interview::01 Track::9 Track Mock`` for a whole track's mock). The decks are where to study;
the roles, not the decks, decide what opens. Organise moves the cards of the note types Study
Path is on into their stage decks: moved, never re-created, so their history and schedule stay.
Practice goes one level deeper, beside its topic's lessons (``2 Interview::03 Replication`` next
to ``1 Learn::03 Replication``), and practice on several topics in ``2 Interview::99
Cross-topic``.

- ``layout``: :class:`DeckLayout`, groups and stage decks read from deck names (pure).
- ``likeness``: :class:`NameLikeness`, how well a deck's name spells a topic tag (pure).
- ``topic_map``: :class:`TopicDeckMap`, which group each topic names, by name or cards (pure).
- ``subdecks``: :class:`TopicSubdecks`, the sub-deck each topic's lessons sit in, so its
  practice goes beside them under the same name (pure).
- ``organiser``: :class:`DeckOrganiser` and its :class:`MovePlan`, the dry run (pure).
- ``mover``: :class:`DeckMover`, the move, re-planned and checked inside the op.
"""

from omnia.plugins.samples.sample.shared_features.study_path.decks.layout import (
    SEPARATOR,
    DeckLayout,
    DeckPlace,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.mover import (
    DeckMover,
    StalePlanError,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks.organiser import (
    CardPlacement,
    DeckOrganiser,
    MovePlan,
)

__all__ = [
    "SEPARATOR",
    "CardPlacement",
    "DeckLayout",
    "DeckMover",
    "DeckOrganiser",
    "DeckPlace",
    "MovePlan",
    "StalePlanError",
]

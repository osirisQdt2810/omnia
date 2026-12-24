"""The learner's own collection as the Assistant may read it: read-only, size-bounded facts.

ADR-058. Sent to the chosen model only while the learner shares their collection ("Use my
collection"); card field contents only when they also allow them, and only for a question
about a card's contents. Never media, never a review log beyond aggregate counts, never a
write.

* :mod:`.view` — :class:`CollectionView`, every read the Assistant makes (its agent's
  tools' too, ADR-070), and its rows;
* :mod:`.anki_view` — :class:`AnkiCollectionView`, that port over Anki (``anki_compat``);
* :mod:`.name_resolver` — :class:`NameResolver`, the deck and note type names a question uses;
* :mod:`.applicability` — :class:`FeatureApplicability`, the features acting on a deck or note
  type, and the grading order;
* :mod:`.snapshot` — :class:`CollectionSnapshot`, the facts and the lines they are sent as,
  and :class:`SnapshotBuilder`, the reads, then the facts within a size;
* :mod:`.context` — :class:`CollectionContext`, one question's reads, on the
  collection thread;
* :mod:`.card_on_screen` — :class:`CardOnScreen`, the card the reviewer shows as a question about
  it sends it, and :class:`CardQuestion` (ADR-146: sent because the learner asked about it,
  whether or not they share their collection);
* :class:`CollectionIndex` (in ``knowledge.retrieval``) — the learner's card templates and
  notes as passages found by relevance (ADR-069).

Seven modules: at the package limit, so the next one splits it first.

Pure: no ``aqt``/``anki`` at import.

Modules:

- ``anki_view``: The Assistant's read port over a real Anki collection, through ``anki_compat``.
- ``applicability``: Which of Omnia's switched-on features act on a deck or a note type, and
  how.
- ``card_on_screen``: The card on the learner's screen, and a question about it.
- ``context``: The learner's collection, as one question may read it: read-only, on
  the collection thread.
- ``view``: What the Assistant may read from the learner's collection: a narrow,
  read-only port.
- ``name_resolver``: Which of the learner's decks and note types a question names, however it is
  typed.
- ``snapshot``: The collection facts one question is answered with: what the model reads,
  verbatim, and the builder that gathers them within a size: targeted first, then an overview.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.collection.anki_view import AnkiCollectionView
from omnia.core.intelligence.assistant.collection.applicability import (
    FeatureApplicability,
    FeatureFact,
)
from omnia.core.intelligence.assistant.collection.card_on_screen import (
    CardOnScreen,
    CardQuestion,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.collection.name_resolver import NameResolver
from omnia.core.intelligence.assistant.collection.snapshot import (
    WITHHELD,
    CardFacts,
    CollectionSnapshot,
    DeckFacts,
    Gathered,
    NoteTypeFacts,
    SnapshotBuilder,
)
from omnia.core.intelligence.assistant.collection.view import (
    CardRow,
    CardSchedule,
    CollectionNames,
    CollectionView,
    DeckOptions,
    DeckRow,
    NoteDetail,
    NoteRow,
    NoteTypeRow,
    NoteTypeTemplates,
    TemplateRow,
    TemplateText,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.collection_index import (
    CollectionIndex,
)

__all__ = [
    "WITHHELD",
    "AnkiCollectionView",
    "CardFacts",
    "CardOnScreen",
    "CardQuestion",
    "CardRow",
    "CardSchedule",
    "CollectionContext",
    "CollectionIndex",
    "CollectionNames",
    "CollectionSnapshot",
    "CollectionView",
    "DeckFacts",
    "DeckOptions",
    "DeckRow",
    "FeatureApplicability",
    "FeatureFact",
    "Gathered",
    "NameResolver",
    "NoteDetail",
    "NoteRow",
    "NoteTypeFacts",
    "NoteTypeTemplates",
    "SnapshotBuilder",
    "TemplateRow",
    "TemplateText",
]

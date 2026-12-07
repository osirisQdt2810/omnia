"""What the Assistant knows: the guides as passages, the facts sheet, and the Anki manual's links.

* :mod:`.passage` — :class:`Passage` and :class:`SourceRef`, a piece of a guide and where it is;
* :mod:`.sources` — where passages come from: the bundled guides, the samples' study guides
  (through the Sample Library's ``"sample_library.guides"`` capability, ADR-019), and code;
* :mod:`.knowledge_base` — :class:`KnowledgeBase`, the guides' and the code's indexes, rebuilt
  when a source changes;
* :mod:`.retrieval` — finding the passages a question is about (BM25), pool by pool;
* :mod:`.fact_sheet` — :class:`FactSheet`, the registry's facts and the live setup;
* :mod:`.manual_links` — :class:`AnkiManualLinks`, pages of Anki's manual as links only;
* :mod:`.topics` — :class:`TopicResolver`, the features and samples a question names, and where
  their guides and code are.

Pure: no ``aqt``/``anki``.

Modules:

- ``fact_sheet``: The facts sheet: what Omnia has, read from the registry, and (when shared) how
  it is set up.
- ``knowledge_base``: The Assistant's indexes: the guides, and the code, each rebuilt only when
  its sources changed.
- ``manual_links``: Pages of Anki's own manual, as links only: titles, addresses and the words
  that lead to them.
- ``passage``: A passage: the piece of a guide the Assistant finds, shows the model and cites.
- ``topics``: Which of Omnia's features and samples a question names, and where their guides and
  code are.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.fact_sheet import FactSheet, LiveFacts
from omnia.core.intelligence.assistant.knowledge.manual_links import (
    MANUAL_ROOT,
    AnkiManualLinks,
    ManualLink,
)
from omnia.core.intelligence.assistant.knowledge.passage import (
    Passage,
    SourceKind,
    SourceRef,
)
from omnia.core.intelligence.assistant.knowledge.sources.guides import GuideSource
from omnia.core.intelligence.assistant.knowledge.sources.samples import (
    SampleGuideSource,
)
from omnia.core.intelligence.assistant.knowledge.topics import (
    Topic,
    TopicResolver,
    Topics,
)

__all__ = [
    "MANUAL_ROOT",
    "AnkiManualLinks",
    "FactSheet",
    "GuideSource",
    "LiveFacts",
    "ManualLink",
    "Passage",
    "SampleGuideSource",
    "SourceKind",
    "SourceRef",
    "Topic",
    "TopicResolver",
    "Topics",
]

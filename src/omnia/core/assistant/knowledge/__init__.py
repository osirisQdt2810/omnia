"""What the Assistant knows: the guides as passages, the facts sheet, and the Anki manual's links.

* :mod:`.passage` — :class:`Passage` and :class:`SourceRef`, a piece of a guide and where it is;
* :mod:`.guide_source` — :class:`GuideSource`, the bundled guides, one passage per section;
* :mod:`.sample_source` — :class:`SampleGuideSource`, the samples' study guides, through the
  Sample Library's ``"sample_library.guides"`` capability (ADR-019);
* :mod:`.fact_sheet` — :class:`FactSheet`, the registry's facts and the live setup;
* :mod:`.manual_links` — :class:`AnkiManualLinks`, pages of Anki's manual as links only;
* :mod:`.topics` — :class:`TopicResolver`, the features and samples a question names, and where
  their guides and code are.

The index built over the passages is ``core/assistant/knowledge_base.py``, beside this package:
it needs retrieval, which needs the passages defined here.

Pure: no ``aqt``/``anki``.

Modules:

- ``fact_sheet``: The facts sheet: what Omnia has, read from the registry, and (when shared) how
  it is set up.
- ``guide_source``: The bundled guides (``guidance/``) as passages: one per section, in every
  language they have.
- ``manual_links``: Pages of Anki's own manual, as links only: titles, addresses and the words
  that lead to them.
- ``passage``: A passage: the piece of a guide the Assistant finds, shows the model and cites.
- ``sample_source``: The samples' study guides as passages, through the Sample Library's
  capability (ADR-019).
- ``topics``: Which of Omnia's features and samples a question names, and where their guides and
  code are.
"""

from __future__ import annotations

from omnia.core.assistant.knowledge.fact_sheet import FactSheet, LiveFacts
from omnia.core.assistant.knowledge.guide_source import GuideSource
from omnia.core.assistant.knowledge.manual_links import (
    MANUAL_ROOT,
    AnkiManualLinks,
    ManualLink,
)
from omnia.core.assistant.knowledge.passage import Passage, SourceKind, SourceRef
from omnia.core.assistant.knowledge.sample_source import SampleGuideSource
from omnia.core.assistant.knowledge.topics import Topic, TopicResolver, Topics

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

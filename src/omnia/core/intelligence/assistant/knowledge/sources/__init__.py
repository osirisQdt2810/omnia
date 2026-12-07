"""Where the Assistant's passages come from: the guides, the samples, and code (ADR-069).

* :mod:`.guides` — :class:`GuideSource`, the bundled guides, one passage per section, in every
  language they have;
* :mod:`.samples` — :class:`SampleGuideSource`, the samples' study guides, through the Sample
  Library's capability (ADR-019);
* :mod:`.chunker` — :class:`CodeChunker`, a file cut into functions, classes, rules, sections;
* :mod:`.codebase` — :class:`CodeSource`, the add-on's own ``.py``/``.js``/``.css`` files;
* :mod:`.bundle` — :class:`BundleSource`, omnia-infer and the clippers, from the bundle
  the build ships;
* :mod:`.glossary` — :class:`CodeGlossary`, the code's words for the learner's, added to a
  code search.

Every piece of code is a passage of kind ``code``, cited ``path:symbol``. The index over them is the
knowledge base's code index, apart from the guides' (the scope guard reads the guides' alone).

Pure: no ``aqt``/``anki``.

Modules:

- ``guides``: The bundled guides (``guidance/``) as passages: one per section, in every
  language they have.
- ``samples``: The samples' study guides as passages, through the Sample Library's capability.
- ``codebase``: The add-on's own code as passages.
- ``bundle``: omnia-infer's and the clippers' code, from the bundle the build ships.
- ``chunker``: A file cut into its functions, classes, rules and sections.
- ``glossary``: The code's words for the learner's, added to a code search.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.sources.bundle import BundleSource
from omnia.core.intelligence.assistant.knowledge.sources.chunker import (
    CodeChunker,
    CodePiece,
)
from omnia.core.intelligence.assistant.knowledge.sources.codebase import CodeSource
from omnia.core.intelligence.assistant.knowledge.sources.glossary import CodeGlossary

__all__ = ["BundleSource", "CodeChunker", "CodeGlossary", "CodePiece", "CodeSource"]

"""Source code as knowledge: Omnia's own, and its companion repositories' (ADR-069).

* :mod:`.chunker` — :class:`CodeChunker`, a file cut into functions, classes, rules, sections;
* :mod:`.code_source` — :class:`CodeSource`, the add-on's own ``.py``/``.js``/``.css`` files;
* :mod:`.bundle_source` — :class:`BundleSource`, omnia-infer and the clippers, from the bundle
  the build ships;
* :mod:`.glossary` — :class:`CodeGlossary`, the code's words for the learner's, added to a
  code search.

Every piece is a passage of kind ``code``, cited ``path:symbol``. The index over them is the
knowledge base's code index, apart from the guides' (the scope guard reads the guides' alone).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.assistant.knowledge.code.bundle_source import BundleSource
from omnia.core.assistant.knowledge.code.chunker import CodeChunker, CodePiece
from omnia.core.assistant.knowledge.code.code_source import CodeSource
from omnia.core.assistant.knowledge.code.glossary import CodeGlossary

__all__ = ["BundleSource", "CodeChunker", "CodeGlossary", "CodePiece", "CodeSource"]

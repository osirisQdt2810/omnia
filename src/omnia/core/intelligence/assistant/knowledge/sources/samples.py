"""The samples' study guides as passages, through the Sample Library's capability (ADR-019).

``core`` may not import a plugin, and the guides of the samples are the Sample Library's to
read. The library publishes ``"sample_library.guides"`` (an object whose ``guides()`` returns
:class:`~omnia.core.language.guides.TitledGuide` pages) while it runs; this asks for it by name on every
read, and reads nothing when nobody offers it. The name is pinned by a test on each side
(``plugins/samples/sample_library/publishing/guide_shelf.py`` is the other).
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import Any, ClassVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.sources.guides import GuideSource
from omnia.core.language.guides import TitledGuide

logger = get_logger("assistant")


class SampleGuideSource:
    """Every sample's study guide, cut into passages like any guide.

    Args:
        lookup: ``core.components.services.lookup``: the capability by name, or None.
    """

    CAPABILITY: ClassVar[str] = "sample_library.guides"

    def __init__(self, lookup: Callable[[str], object | None]) -> None:
        self._lookup = lookup
        self._said_absent = False

    def passages(self) -> list[Passage]:
        """Every section of every sample's guide; none while the capability is absent."""
        found: list[Passage] = []
        for guide in self._guides():
            found.extend(GuideSource.cut(guide.document, kind="sample", key=guide.key))
        return found

    def titles(self) -> list[str]:
        """Every sample's title (the scope lexicon names them as Omnia's)."""
        return [guide.title for guide in self._guides()]

    def named(self) -> dict[str, str]:
        """Every sample's title by its id (what a question names a sample's guide by)."""
        return {guide.key: guide.title for guide in self._guides()}

    def fingerprint(self) -> str:
        """What changes when a sample's guide does, or the capability comes or goes."""
        digest = hashlib.sha256()
        for guide in self._guides():
            digest.update(guide.key.encode())
            for language, text in sorted(guide.document.texts.items()):
                digest.update(f"|{language}|{len(text)}|".encode())
                digest.update(text.encode())
        return digest.hexdigest()

    def _guides(self) -> list[TitledGuide]:
        shelf: Any = self._lookup(self.CAPABILITY)
        if shelf is None:
            if not self._said_absent:
                self._said_absent = True
                logger.info(
                    "assistant: no sample guides offered; reading the guides only"
                )
            return []
        self._said_absent = False
        try:
            return [guide for guide in shelf.guides() if isinstance(guide, TitledGuide)]
        # Boundary: a capability that fails costs the sample guides, never the Assistant.
        except Exception:
            logger.exception("assistant: reading the sample guides failed")
            return []

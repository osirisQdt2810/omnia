"""The samples' study guides, offered to readers outside the library (ADR-019).

The Assistant indexes every guide Omnia ships, the samples' study guides included, but
``core`` may not import a plugin. While the library runs it publishes a
:class:`SampleGuideShelf` under ``"sample_library.guides"`` (``core.components.services``); the
Assistant's ``SampleGuideSource`` asks for it by that name. The name is a contract pinned by a
test on each side.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import ClassVar, Optional

from omnia.core.language.guides import GuideDocument, TitledGuide
from omnia.core.language.i18n import DEFAULT_LANGUAGE
from omnia.plugins.samples.sample_library.catalog import SampleCatalog


class SampleGuideShelf:
    """Every listed sample's study guide, as a page with its title.

    Args:
        catalog: Reads the samples; called once, the first time the guides are asked for
            (the library starts with every profile, the Assistant opens rarely).
    """

    #: The capability's name (``core/intelligence/assistant/knowledge/sources/samples.py`` reads it).
    CAPABILITY: ClassVar[str] = "sample_library.guides"

    def __init__(self, catalog: Callable[[], SampleCatalog]) -> None:
        self._read = catalog
        self._catalog: Optional[SampleCatalog] = None

    def guides(self) -> list[TitledGuide]:
        """Each sample that has a study guide: its id, its title and its guide."""
        if self._catalog is None:
            self._catalog = self._read()
        shelf: list[TitledGuide] = []
        for sample in self._catalog.samples():
            if not sample.guides:
                continue
            english = sample.manifest.guide_files.get(DEFAULT_LANGUAGE, "guide.md")
            document = GuideDocument(
                path=f"{sample.id}/{english}",
                directory=sample.directory,
                texts=dict(sample.guides),
            )
            shelf.append(TitledGuide(sample.id, sample.title, document))
        return shelf

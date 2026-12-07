"""The samples' study guides, offered to the Assistant under a pinned capability name."""

from __future__ import annotations

from omnia.core.language.guides import TitledGuide
from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.publishing.guide_shelf import SampleGuideShelf


class TestShelf:
    def test_the_capability_name_is_pinned(self):
        assert SampleGuideShelf.CAPABILITY == "sample_library.guides"

    def test_every_shipped_sample_with_a_guide_is_on_it(self):
        catalog = SampleCatalog(SampleCatalog.default_root())
        reads: list[int] = []

        def read() -> SampleCatalog:
            reads.append(1)
            return catalog

        shelf = SampleGuideShelf(read)
        guides = shelf.guides()
        shelf.guides()

        assert reads == [1]
        with_guides = [s for s in catalog.samples() if s.guides]
        assert [g.key for g in guides] == [s.id for s in with_guides]
        assert all(isinstance(g, TitledGuide) for g in guides)
        first = guides[0]
        assert first.document.path.startswith(f"{first.key}/")
        assert "en" in first.document.texts

"""The samples' study guides, read through the Sample Library's capability (ADR-019)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge import SampleGuideSource
from omnia.core.language.guides import GuideDocument, TitledGuide


class _Shelf:
    def __init__(self, text: str = "# Vocab\n\n## How to study\n\nReview daily.\n"):
        self.text = text

    def guides(self) -> list[TitledGuide]:
        document = GuideDocument("vocab/guide.md", None, {"en": self.text})  # type: ignore[arg-type]
        return [TitledGuide("vocab", "Vocab", document)]


class TestPassages:
    def test_the_capability_name_is_pinned(self):
        assert SampleGuideSource.CAPABILITY == "sample_library.guides"

    def test_offered_guides_become_sample_passages(self):
        shelf = _Shelf()
        source = SampleGuideSource(
            lambda name: shelf if name == SampleGuideSource.CAPABILITY else None
        )

        passages = source.passages()

        assert [(p.ref.kind, p.ref.key, p.ref.title) for p in passages] == [
            ("sample", "vocab", "How to study")
        ]

    def test_no_capability_no_sample_passages(self):
        source = SampleGuideSource(lambda _name: None)

        assert source.passages() == []

    def test_a_failing_capability_costs_only_the_samples(self):
        class _Broken:
            def guides(self):
                raise RuntimeError("bad sample")

        assert SampleGuideSource(lambda _name: _Broken()).passages() == []

    def test_the_fingerprint_follows_the_text(self):
        shelf = _Shelf()
        source = SampleGuideSource(lambda _name: shelf)
        before = source.fingerprint()

        shelf.text += "\nMore.\n"

        assert source.fingerprint() != before

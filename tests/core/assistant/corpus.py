"""Small, hand-written guides for the Assistant's tests, and the shipped corpus, built once."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from omnia.core.assistant.knowledge import GuideSource, SampleGuideSource
from omnia.core.assistant.knowledge_base import KnowledgeBase
from omnia.core.assistant.retrieval import Tokenizer
from omnia.core.guides import GuideCatalog

AUTO_FLIP = """# Auto Flip

Reviews for you.

## What it does

Auto Flip shows the answer after a delay, then presses Good after a second delay.

## Watch out

The question timer starts when the question appears. Pause it with Ctrl+J.
"""

AUTO_FLIP_VI = """# Auto Flip

Ôn giúp bạn.

## Tác dụng

Auto Flip hiện đáp án sau một khoảng chờ, rồi bấm Good.

## Lưu ý

Bộ đếm giờ của câu hỏi bắt đầu khi câu hỏi hiện ra. Tạm dừng bằng Ctrl+J.
"""

OVERDUE = """# Overdue Guard

## What it does

Overdue Guard caps the grade of a very overdue card at Hard or Again.
"""


def write_guides(root: Path) -> GuideCatalog:
    """A guidance root with Auto Flip (EN + VI) and Overdue Guard (EN only)."""
    (root / "auto-flip").mkdir(parents=True, exist_ok=True)
    (root / "auto-flip" / "README.md").write_text(AUTO_FLIP, encoding="utf-8")
    (root / "auto-flip" / "README.vi.md").write_text(AUTO_FLIP_VI, encoding="utf-8")
    (root / "overdue-guard").mkdir(exist_ok=True)
    (root / "overdue-guard" / "README.md").write_text(OVERDUE, encoding="utf-8")
    return GuideCatalog(root)


def shipped_samples() -> SampleGuideSource:
    """The samples' study guides, as the running Sample Library offers them."""
    from omnia.plugins.sample_library.domain.catalog import SampleCatalog
    from omnia.plugins.sample_library.services import SampleGuideShelf

    shelf = SampleGuideShelf(lambda: SampleCatalog(SampleCatalog.default_root()))
    return SampleGuideSource(
        lambda name: shelf if name == SampleGuideShelf.CAPABILITY else None
    )


@lru_cache(maxsize=1)
def shipped_knowledge() -> KnowledgeBase:
    """The real bundled guides and sample guides, indexed (built once per test run)."""
    knowledge = KnowledgeBase(
        [GuideSource(GuideCatalog(GuideCatalog.default_root())), shipped_samples()],
        Tokenizer(),
    )
    knowledge.ensure_built()
    return knowledge

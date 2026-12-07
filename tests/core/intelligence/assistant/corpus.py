"""Small, hand-written guides for the Assistant's tests, and the shipped corpus, built once."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from omnia.core.intelligence.assistant.knowledge import SampleGuideSource
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.language.guides import GuideCatalog
from tests.conftest import SRC_ROOT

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


def shelf_lookup():
    """``core.components.services.lookup`` as the running Sample Library answers it."""
    from omnia.plugins.samples.sample_library.catalog import SampleCatalog
    from omnia.plugins.samples.sample_library.publishing.guide_shelf import (
        SampleGuideShelf,
    )

    shelf = SampleGuideShelf(lambda: SampleCatalog(SampleCatalog.default_root()))
    return lambda name: shelf if name == SampleGuideShelf.CAPABILITY else None


def shipped_samples() -> SampleGuideSource:
    """The samples' study guides, as the running Sample Library offers them."""
    return SampleGuideSource(shelf_lookup())


@lru_cache(maxsize=2)
def shipped_service(code: bool = False):
    """The Assistant wired as the add-on wires it, over the shipped guides (built once).

    With ``code``, Omnia's own source too (``src/omnia``; about two seconds to index, so only
    the tests about code ask for it).
    """
    import omnia.plugins  # noqa: F401  (runs every @register)
    from omnia.core.intelligence.assistant import AssistantService
    from omnia.core.intelligence.assistant.knowledge.sources import CodeSource
    from omnia.core.registry import get_registered

    service = AssistantService.create(
        registry=get_registered(),
        lookup=shelf_lookup(),
        chooser=None,  # type: ignore[arg-type]
        hub=lambda: None,
        code=[CodeSource.omnia(SRC_ROOT / "omnia")] if code else (),
    )
    service.knowledge.ensure_built()
    return service


def shipped_knowledge() -> KnowledgeBase:
    """The real bundled guides and sample guides, indexed."""
    return shipped_service().knowledge


def shipped_guard():
    """The scope guard over the shipped corpus, its lexicon built as the add-on builds it."""
    return shipped_service().guard

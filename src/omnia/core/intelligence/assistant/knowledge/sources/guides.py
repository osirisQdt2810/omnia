"""The bundled guides (``guidance/``) as passages: one per section, in every language they have."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from pathlib import PurePosixPath
from typing import ClassVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.knowledge.passage import (
    Passage,
    SourceKind,
    SourceRef,
)
from omnia.core.language.guides import GuideCatalog, GuideDocument, GuideSections
from omnia.core.language.i18n import LANGUAGE_CODES

logger = get_logger("assistant")

#: A link to a glossary term (``[typing box](../glossary/README.md#typing-box)``), or to a
#: heading of the same page (the glossary's own ``[card](#card)``): read as its words.
_TERM_LINK = re.compile(
    rf"(?<!!)\[([^\[\]]*)\]\((?:(?:\.\./)*{GuideCatalog.GLOSSARY}/[^)\s]*|#[^)\s]*)\)"
)


class GuideSource:
    """Every guide page under the guidance root, cut into passages.

    A page is cut by :class:`~omnia.core.language.guides.GuideSections`, the splitter the guide reader
    draws its tabs with, so a passage's section index is the tab a citation opens. A section
    longer than :attr:`MAX_CHARS` is cut again at paragraph boundaries into passages that keep
    its reference. Both languages are indexed, so a Vietnamese question finds a page that only
    has English, and the reverse. A link to a glossary term is indexed as its words: every guide
    links its terms there, and the address would only crowd the passage.

    Args:
        catalog: The guides (``GuideCatalog.default_root()`` in the add-on).
    """

    #: A section longer than this is cut into several passages (one paragraph at least each).
    MAX_CHARS: ClassVar[int] = 1200

    def __init__(self, catalog: GuideCatalog) -> None:
        self._catalog = catalog

    def passages(self) -> list[Passage]:
        """Every section of every page, in every language; none when the root is missing."""
        found: list[Passage] = []
        for rel in self._pages():
            document = self._catalog.document(rel)
            if document is None:
                continue
            key = PurePosixPath(rel).parts[0] if "/" in rel else ""
            found.extend(self.cut(document, kind="guide", key=key))
        return found

    def fingerprint(self) -> str:
        """What changes when a page is added, removed or edited (paths, sizes, mtimes)."""
        digest = hashlib.sha256()
        root = self._catalog.root
        if not root.is_dir():
            return "no-guides"
        for path in sorted(root.rglob("*.md")):
            try:
                stat = path.stat()
            except OSError:
                continue
            rel = path.relative_to(root).as_posix()
            digest.update(f"{rel}|{stat.st_size}|{stat.st_mtime_ns}\n".encode())
        return digest.hexdigest()

    @classmethod
    def cut(
        cls, document: GuideDocument, *, kind: SourceKind, key: str
    ) -> list[Passage]:
        """``document`` as passages, in every language it has (the sample source's too)."""
        found: list[Passage] = []
        for language in LANGUAGE_CODES:
            text = document.texts.get(language)
            if not text:
                continue
            title, sections = GuideSections.split(_TERM_LINK.sub(r"\1", text))
            for index, section in enumerate(sections):
                ref = SourceRef(
                    kind=kind,
                    key=key,
                    path=document.path,
                    section=index,
                    title=section.title or title,
                    doc_title=title or section.title,
                )
                for part, chunk in enumerate(cls.paragraphs(section.markdown)):
                    found.append(
                        Passage(
                            id=f"{kind}:{document.path}#{index}.{part}@{language}",
                            ref=ref,
                            language=language,
                            text=chunk,
                            part=part,
                        )
                    )
        return found

    def _pages(self) -> Iterable[str]:
        """Every English page under the root, as the catalog names it (translations skipped)."""
        root = self._catalog.root
        if not root.is_dir():
            logger.info("assistant: no guides found at %s", root)
            return []
        pages = []
        for path in sorted(root.rglob("*.md")):
            suffixes = path.name.split(".")
            if len(suffixes) > 2 and suffixes[-2] in LANGUAGE_CODES:
                continue
            pages.append(path.relative_to(root).as_posix())
        return pages

    @classmethod
    def paragraphs(cls, markdown: str) -> list[str]:
        """``markdown`` in pieces of at most :attr:`MAX_CHARS`, cut between paragraphs.

        A paragraph longer than that is a piece of its own (never cut inside). The code
        chunker cuts a repository's Markdown with it too.
        """
        if len(markdown) <= cls.MAX_CHARS:
            return [markdown] if markdown.strip() else []
        chunks: list[str] = []
        current = ""
        for paragraph in markdown.split("\n\n"):
            if current and len(current) + len(paragraph) + 2 > cls.MAX_CHARS:
                chunks.append(current)
                current = ""
            current = f"{current}\n\n{paragraph}" if current else paragraph
        if current.strip():
            chunks.append(current)
        return chunks

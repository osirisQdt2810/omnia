"""A passage: the piece of a guide the Assistant finds, shows the model and cites."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

#: Where a passage comes from: a guide under the guidance root, a sample's study guide, the
#: generated facts sheet, a page of Anki's manual (a link only), the learner's own collection
#: (the facts read for one question, ADR-058), (ADR-069) source code (Omnia's and its
#: companion repositories'), one of the learner's card templates, or one of their notes, and
#: (ADR-070) a deck's numbers as the agent's tools read them.
SourceKind = Literal[
    "guide",
    "sample",
    "facts",
    "manual",
    "collection",
    "code",
    "template",
    "note",
    "deck",
]


@dataclass(frozen=True)
class SourceRef:
    """Which section of which page a passage is, so a citation can open it.

    Attributes:
        kind: :data:`SourceKind`.
        key: Its owner: a guide's folder (``auto-flip``), a sample's id, ``""`` for none.
        path: The page, as its catalog names it (``auto-flip/README.md``): always the English
            file, whichever language the passage is in.
        section: The section's index on the page (``GuideSections.split``): the tab a reader
            opens.
        title: The section's heading ("Watch out").
        doc_title: The page's title ("Auto Flip").
    """

    kind: SourceKind
    key: str
    path: str
    section: int
    title: str
    doc_title: str

    @property
    def label(self) -> str:
        """How a source chip names it: "Auto Flip › Watch out", a code location
        ("core/reviewer/ease_pipeline/fold/folder.py:trace_ease"), "Basic › Card 1 › Front", or a note
        ("Note: bonjour (Basic)")."""
        if self.kind == "code":
            return f"{self.path}:{self.title}" if self.title else self.path
        if self.kind == "note":
            return f"Note: {self.title} ({self.doc_title})"
        if self.title and self.title != self.doc_title:
            return f"{self.doc_title} › {self.title}"
        return self.doc_title or self.title


@dataclass(frozen=True)
class Passage:
    """One piece of a section, in one language.

    A long section is cut at paragraph boundaries into several passages that share its
    :class:`SourceRef`, so a citation of any of them opens the same tab.

    Attributes:
        id: Unique in the knowledge base, stable while the guides do not change.
        ref: The section it is part of.
        language: The language it is written in (``en`` / ``vi``).
        text: Its Markdown.
        part: Which piece of its section it is (0 for the first). A guide's translation is
            cut at the same paragraphs, so the same part in the other language says the same.
    """

    id: str
    ref: SourceRef
    language: str
    text: str
    part: int = 0

    @property
    def chunk(self) -> tuple[str, str, int, int]:
        """The piece of a page it is, whatever its language (two translations share it)."""
        return (self.ref.kind, self.ref.path, self.ref.section, self.part)

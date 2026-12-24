"""Every source one answer may cite, under its marker, and what a citation of it is checked against.

One ledger per question. The sources the prompt carries are entered first (``S1``…, the facts
sheet ``F``, the collection facts ``C``); the agent's tools (ADR-070) then add what they read —
a note, a deck's numbers, a template side, a guide section, a piece of code — under the next
markers, and the model reads each as a ``<source>`` block (:meth:`SourceLedger.block`). The audit
gets the lot: :meth:`SourceLedger.allowed` (each marker's citation) and
:meth:`SourceLedger.support` (what a paragraph citing it is checked against).

* A guide's citation is checked against its whole section, in every language (a Vietnamese
  answer may cite an English page), and opens the guide.
* Anything else — code, a card template, a note, a deck's numbers — is checked against, and its
  chip opens, exactly what the model read of it (cut to the size it was shown at).

A passage entered twice keeps its first marker: a tool that finds a guide section the prompt
already carries cites it as the prompt did, and names it rather than sending it again
(:meth:`SourceLedger.carry`, :meth:`SourceLedger.block`): a search for "Voice Answer" sent back
two sections the prompt held, and their 1,500 characters cut the code search beside it in the
same round to one or two pieces of three. When the second entry reads more of a source the
prompt doesn't carry whole (``get_note`` after ``search_notes`` already entered the same note),
what the audit checks widens to match (:meth:`SourceLedger._widen`): never less than what
:meth:`SourceLedger.block` is about to show the model under that marker.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Optional

from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.intelligence.assistant.reply import Citation

#: Sources whose citation opens a page of their own (their text travels along).
OWN_TEXT = frozenset({"code", "template", "note", "deck"})
#: A source's ``kind`` attribute, as the model reads it, by its passage's kind.
_KIND_NAMES = {
    "guide": "guide",
    "sample": "guide",
    "code": "code",
    "template": "card template",
    "note": "note",
    "deck": "the learner's decks",
}


class SourceLedger:
    """One answer's citable sources (see the module docstring).

    Args:
        section: A guide source's whole section, in every language (``KnowledgeBase.section``).
        cut: How much of a source the model is shown, by default.
        first: The number the next ``S`` marker gets.
    """

    def __init__(
        self,
        section: Callable[[SourceRef], Sequence[Passage]],
        *,
        cut: int,
        first: int = 1,
    ) -> None:
        self._section = section
        self._cut = cut
        self._next = first
        self._allowed: dict[str, Citation] = {}
        self._support: dict[str, list[str]] = {}
        self._markers: dict[str, str] = {}
        self._carried: set[str] = set()

    @staticmethod
    def kind_name(kind: str) -> str:
        """How a source of ``kind`` is named to the model."""
        return _KIND_NAMES.get(kind, "guide")

    def enter(self, passage: Passage, *, marker: str = "", cut: int = 0) -> str:
        """Make ``passage`` citable; returns its marker (its first one, if entered before).

        Args:
            passage: What was read.
            marker: The marker it was given (the prompt numbers its own); the next ``S``
                number when empty.
            cut: How much of it the model is shown (the ledger's default when 0).
        """
        known = self._markers.get(passage.id)
        if known:
            self._widen(known, passage, cut)
            return known
        if not marker:
            marker = f"S{self._next}"
        if marker.startswith("S") and marker[1:].isdigit():
            self._next = max(self._next, int(marker[1:]) + 1)
        read = passage.text[: cut or self._cut]
        own = passage.ref.kind in OWN_TEXT
        self._markers[passage.id] = marker
        self._allowed[marker] = Citation(
            marker,
            passage.ref,
            passage.language,
            text=read if own else "",
            passage=passage.id,
        )
        if own:
            self._support[marker] = [read]
        else:
            section = [p.text for p in self._section(passage.ref)]
            self._support[marker] = section or [passage.text]
        return marker

    def carry(self, passage: Passage, marker: str, *, cut: int = 0) -> str:
        """Enter a passage the prompt shows the model under ``marker``, at the ledger's cut
        (or ``cut``)."""
        self._carried.add(passage.id)
        return self.enter(passage, marker=marker, cut=cut)

    def _widen(self, marker: str, passage: Passage, cut: int) -> None:
        """Re-entering ``passage`` under ``marker``: when a tool reads it again at a wider
        cut (``get_note`` after ``search_notes`` already entered the same note), widen what
        the audit checks a citation of ``marker`` against to match what :meth:`block` is
        about to show the model — never leave the model shown more than the audit allows.
        """
        if passage.ref.kind not in OWN_TEXT:
            return
        read = passage.text[: cut or self._cut]
        if len(read) <= len(self._allowed[marker].text):
            return
        self._allowed[marker] = replace(self._allowed[marker], text=read)
        self._support[marker] = [read]

    def enter_text(self, marker: str, ref: SourceRef, text: str) -> None:
        """Make a whole text citable under its own marker (``F`` the facts, ``C`` the
        collection facts): checked against all of it, opened by its own page."""
        self._allowed[marker] = Citation(marker, ref, "en")
        self._support[marker] = [text]

    def block(self, passage: Passage, *, cut: int = 0) -> str:
        """``passage`` entered, as the ``<source>`` block the model reads: one the prompt
        already shows at least this far is named, not sent again."""
        marker = self.enter(passage, cut=cut)
        if passage.id in self._carried and (cut or self._cut) <= self._cut:
            return self.reference(marker, passage)
        return self.render(marker, passage, cut or self._cut)

    @staticmethod
    def reference(marker: str, passage: Passage) -> str:
        """The ``<source>`` block naming ``passage``, which the prompt's SOURCES hold."""
        title = data(passage.ref.label).replace('"', "'")
        kind = SourceLedger.kind_name(passage.ref.kind)
        return (
            f'<source id="{marker}" kind="{kind}" title="{title}">\n'
            "(in the SOURCES above)\n</source>"
        )

    @staticmethod
    def render(marker: str, passage: Passage, cut: int) -> str:
        """The ``<source>`` block of ``passage`` under ``marker``, its text cut to ``cut``."""
        title = data(passage.ref.label).replace('"', "'")
        kind = SourceLedger.kind_name(passage.ref.kind)
        return (
            f'<source id="{marker}" kind="{kind}" title="{title}">\n'
            f"{data(passage.text[:cut])}\n</source>"
        )

    def allowed(self) -> dict[str, Citation]:
        """Each marker the model may cite, with its source, in the order they were entered."""
        return dict(self._allowed)

    def support(self) -> dict[str, list[str]]:
        """Each marker's texts: what a paragraph citing it must match."""
        return {marker: list(texts) for marker, texts in self._support.items()}

    def cited(self, kind: str) -> tuple[Citation, ...]:
        """Every source of ``kind`` entered, in order."""
        return tuple(c for c in self._allowed.values() if c.ref.kind == kind)

    def marker_of(self, passage_id: str) -> Optional[str]:
        """The marker a passage was entered under, or None."""
        return self._markers.get(passage_id)


def data(text: str) -> str:
    """``text`` with anything tag-like neutralised, so it cannot close its wrapper."""
    return str(text).replace("<", "‹")

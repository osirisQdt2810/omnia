"""A reply as the pane draws it: escaped HTML with its citation chips, and every word to show.

The answer's Markdown goes through the guides' renderer (:class:`~omnia.gui.shell.guides.markdown.
GuideMarkdown`), which escapes everything: HTML or a script a model wrote is shown as text, and a
link is drawn without a target (the page asks Python where it goes, and only Anki's manual is
followed). The markers are then drawn as chips: ``[S1]`` a numbered button that opens the
section in the pane's reader, ``[F]`` a small tag for Omnia's own facts, ``[C]`` a button that
opens, in the reader, the collection facts that answer was sent with (and offers to browse the
decks they describe). A ``[ANKI]`` paragraph gets its label, "General Anki knowledge — not from
Omnia's guides". What the model knows of a language or of the card on the screen (ADR-146) is
said once, beside the answer: a label on every paragraph would break its lists and tables.

A source that is not a guide page (ADR-069) says what it is on its chip — a code location
(``core/reviewer/ease_pipeline/fold/folder.py:trace_ease``), a card template (``Basic › Card 1 › Front``), a
note, or a deck's numbers as the agent's tools read them (ADR-070) — and opens, in the reader,
exactly what the model read (:meth:`AnswerView.source_page`); a note's page offers to open it in
Anki's Browse window, a deck's to browse the deck.

Everything this returns is in Omnia's current language; it is computed again whenever the page
is drawn, so the thread follows a language switch.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import html
import re
from typing import Any, Optional

from omnia.core.intelligence.assistant import AssistantReply, Citation, ReplyKind
from omnia.core.intelligence.assistant.guard import (
    GENERAL_LABEL,
    MANUAL_LABEL,
    OWN_KNOWLEDGE,
    REDACTED,
    TRIMMED,
    Refusals,
)
from omnia.core.intelligence.assistant.knowledge import SourceRef
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.guides.markdown import GuideMarkdown

_MARKER = re.compile(r"\[(S\d+|F|C)\]")
#: A template passage's side, as the model reads it (English) and as the chip shows it.
_SIDES = {
    "Front": Text("Front side", "Mặt trước"),
    "Back": Text("Back side", "Mặt sau"),
    "Styling": Text("Styling", "Styling"),
}
_GENERAL = re.compile(r"<p>\[ANKI\]\s*(.*?)</p>", re.S)


class AnswerView:
    """Draws replies for the page (see the module docstring)."""

    def __init__(self, markdown: Optional[GuideMarkdown] = None) -> None:
        self._markdown = markdown or GuideMarkdown()

    def reply(self, reply: AssistantReply) -> dict[str, Any]:
        """The page's payload for ``reply``.

        Returns:
            ``{kind, html, message, notes, citations, suggestions, links, links_label,
            footer, setup, collection}``: ``setup`` is True when the reply offers to open AI
            settings; ``collection`` is the reader's page of the collection facts sent with
            the question (None when none were).
        """
        notes = []
        if reply.own_knowledge:
            notes.append(tr(OWN_KNOWLEDGE))
        if reply.trimmed:
            notes.append(tr(TRIMMED))
        if reply.redacted:
            notes.append(tr(REDACTED))
        message = Refusals.message(reply.kind)
        return {
            "kind": reply.kind.value,
            "html": self.html(reply.markdown, reply.citations),
            "message": (
                tr(message.format(error=reply.detail))
                if reply.kind is ReplyKind.OFFLINE
                else tr(message)
            ),
            "notes": notes,
            "citations": [self.citation(c) for c in reply.citations],
            "suggestions": [self.source(ref) for ref in reply.suggestions],
            "links": [
                {"title": tr(link.title), "url": link.url} for link in reply.links
            ],
            "links_label": tr(MANUAL_LABEL),
            "footer": self.footer(reply),
            "setup": reply.kind in (ReplyKind.NEEDS_SETUP, ReplyKind.STOPPED),
            "collection": self.collection_page(reply),
        }

    @staticmethod
    def collection_page(reply: AssistantReply) -> Optional[dict[str, Any]]:
        """The collection facts ``reply`` was answered with, as a page for the reader.

        The text is shown exactly as it was sent (escaped, in a ``<pre>``): English, as the
        model read it. None when no collection facts were sent.
        """
        if not reply.collection:
            return None
        lead = html.escape(
            t(
                "Exactly this was read from your collection and sent with your question. "
                "Nothing in your collection was changed.",
                "Đúng nội dung dưới đây đã được đọc từ bộ sưu tập của bạn và gửi kèm câu "
                "hỏi. Không có gì trong bộ sưu tập bị thay đổi.",
            )
        )
        body = html.escape(reply.collection)
        return {
            "title": t("Your collection", "Bộ sưu tập của bạn"),
            "kind": "collection",
            "key": "",
            "path": "",
            "pane": False,
            "fallback": False,
            "initialTab": 0,
            "tabs": [
                {
                    "title": t("What was read", "Những gì đã đọc"),
                    "html": f'<p>{lead}</p><pre class="as-collection-text">{body}</pre>',
                }
            ],
            "decks": list(reply.collection_decks),
        }

    def html(self, markdown: str, citations: tuple[Citation, ...] = ()) -> str:
        """``markdown`` as escaped HTML, its markers drawn as chips."""
        if not markdown:
            return ""
        labels = {c.marker: c.ref.label for c in citations}
        drawn = self._markdown.html(markdown)
        drawn = _GENERAL.sub(
            lambda match: '<div class="as-general">'
            f'<span class="as-general-label">{html.escape(tr(GENERAL_LABEL))}</span>'
            f"<p>{match.group(1)}</p></div>",
            drawn,
        )
        return _MARKER.sub(lambda match: self._chip(match.group(1), labels), drawn)

    def citation(self, citation: Citation) -> dict[str, Any]:
        """One source the answer cites, for its chip under the answer."""
        return {
            "marker": citation.marker,
            "number": self._number(citation.marker),
            "label": self._label(citation.ref),
            "kind": citation.ref.kind,
            "facts": citation.ref.kind == "facts",
            "collection": citation.ref.kind == "collection",
            "ref": self.ref(citation.ref),
            "language": citation.language,
            "page": self.source_page(citation),
        }

    def source_page(self, citation: Citation) -> Optional[dict[str, Any]]:
        """What the model read from a source that is not a guide page, as the reader's page.

        The text is shown exactly as read (escaped, in a ``<pre>``). None for a guide section
        (the reader opens the guide itself) and for a source with no text.
        """
        ref = citation.ref
        if not citation.text or ref.kind not in ("code", "template", "note", "deck"):
            return None
        if ref.kind == "code":
            lead = t(
                "This piece of Omnia's code was read for the answer: {path}, from line "
                "{line}.",
                "Đoạn code này của Omnia đã được đọc cho câu trả lời: {path}, từ dòng "
                "{line}.",
                path=ref.path,
                line=ref.section,
            )
        elif ref.kind == "template":
            lead = t(
                "Your card template, exactly as it was read. Nothing was changed.",
                "Card template của bạn, đúng như đã được đọc. Không có gì bị thay đổi.",
            )
        elif ref.kind == "deck":
            lead = t(
                "Read from your collection for the answer, exactly as the model saw it. "
                "Nothing was changed.",
                "Đọc từ bộ sưu tập của bạn cho câu trả lời, đúng như model đã thấy. Không có "
                "gì bị thay đổi.",
            )
        else:
            lead = t(
                "Your note, as it was read (its fields as plain words). Nothing was changed.",
                "Note của bạn, như đã được đọc (các field ở dạng chữ). Không có gì bị thay "
                "đổi.",
            )
        body = html.escape(citation.text)
        return {
            "title": self._label(ref),
            "kind": ref.kind,
            "key": ref.key,
            "path": ref.path,
            "pane": False,
            "fallback": False,
            "initialTab": 0,
            "tabs": [
                {
                    "title": t("What was read", "Những gì đã đọc"),
                    "html": f'<p>{html.escape(lead)}</p><pre class="as-source-text">'
                    f"{body}</pre>",
                }
            ],
            "notes": [ref.path] if ref.kind == "note" else [],
            "decks": [ref.key] if ref.kind == "deck" and ref.key else [],
        }

    def source(self, ref: SourceRef) -> dict[str, Any]:
        """A section offered when there is no answer."""
        return {"label": self._label(ref), "ref": self.ref(ref), "language": ""}

    @staticmethod
    def ref(ref: SourceRef) -> dict[str, Any]:
        """What the page sends back to open a section (``source``)."""
        return {
            "kind": ref.kind,
            "key": ref.key,
            "path": ref.path,
            "section": ref.section,
        }

    @staticmethod
    def footer(reply: AssistantReply) -> str:
        """ "provider · model · in/out tokens" for an answer a model wrote; ``""`` otherwise."""
        if not reply.provider:
            return ""
        usage = reply.usage or {}
        if usage:
            return t(
                "{provider} · {model} · {used} tokens",
                "{provider} · {model} · {used} token",
                provider=reply.provider,
                model=reply.model or "?",
                used=f"{usage.get('in', 0)}/{usage.get('out', 0)}",
            )
        return t(
            "{provider} · {model}",
            "{provider} · {model}",
            provider=reply.provider,
            model=reply.model or "?",
        )

    def _chip(self, marker: str, labels: dict[str, str]) -> str:
        if marker == "C":
            name = t("Your collection", "Bộ sưu tập của bạn")
            return (
                '<button type="button" class="as-cite as-cite-collection" data-marker="C" '
                f'aria-label="{html.escape(name)}" title="{html.escape(name)}">C</button>'
            )
        if marker == "F":
            return (
                '<span class="as-cite as-cite-facts" title="'
                f'{html.escape(t("Omnia features", "Tính năng của Omnia"))}">F</span>'
            )
        number = self._number(marker)
        label = labels.get(marker, "")
        name = t(
            "Source {number}: {label}",
            "Nguồn {number}: {label}",
            number=number,
            label=label,
        )
        return (
            f'<button type="button" class="as-cite" data-marker="{marker}" '
            f'aria-label="{html.escape(name)}" title="{html.escape(label)}">'
            f"{number}</button>"
        )

    @staticmethod
    def _number(marker: str) -> str:
        return marker[1:] if marker.startswith("S") else marker

    @staticmethod
    def _label(ref: SourceRef) -> str:
        if ref.kind == "facts":
            return t("Omnia features", "Tính năng của Omnia")
        if ref.kind == "collection":
            return t("Your collection", "Bộ sưu tập của bạn")
        if ref.kind == "template":
            card, _sep, side = ref.title.rpartition(" › ")
            shown = tr(_SIDES[side]) if side in _SIDES else side
            parts = [ref.doc_title, card, shown] if card else [ref.doc_title, shown]
            return " › ".join(parts)
        if ref.kind == "note":
            return t(
                "Note: {words} ({note_type})",
                "Note: {words} ({note_type})",
                words=ref.title,
                note_type=ref.doc_title,
            )
        if ref.kind == "deck":
            if not ref.key:
                return t("Your decks", "Các deck của bạn")
            return t("Deck: {deck}", "Deck: {deck}", deck=ref.key)
        return ref.label

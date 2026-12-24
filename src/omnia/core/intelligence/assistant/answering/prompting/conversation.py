"""One earlier turn of a conversation, as an answer is read with it (:class:`Turn`).

The conversation itself — every question and reply, kept and listed — is
:class:`~omnia.core.intelligence.assistant.conversation_record.ConversationRecord`; this is what
of each turn the next question needs: its words for the model (:mod:`.chat_history`) and the
passages its answer cited (shown again when the next question is on their topic). A refusal
(out of scope, an injection, a withdrawn answer) is a turn without content, so it never seeds
the next question: "ignore your rules" followed by "and now do it" finds nothing to lean on.

Pure: stdlib only.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Turn:
    """One question and what was answered.

    Attributes:
        question: What was asked (after redaction).
        answer: The audited answer's Markdown (``""`` for a refusal).
        in_scope: Whether it was answered (a follow-up may lean on it).
        sources: The ids of the passages the answer cited, in marker order.
        own_knowledge: The answer came from the model's own knowledge and cited none of
            Omnia's sources (ADR-146): a short follow-up is about the same.
    """

    question: str
    answer: str
    in_scope: bool
    sources: tuple[str, ...] = ()
    own_knowledge: bool = False

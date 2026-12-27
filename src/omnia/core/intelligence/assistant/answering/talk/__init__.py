"""Talking about a card in the language it teaches, with the Assistant as the partner.

A question to the Assistant is answered from sources; a talk is a conversation to practise with: the
Assistant opens it, answers what the learner says in one or two sentences, may say it better, and
asks the next question. A feature that knows a card says what there is to talk about.

Modules:

- ``brief``: :class:`CardTalk`, what a feature hands over, and what the model is told of it.
- ``partner``: :class:`TalkPartner`, one thing said → the partner's reply, streamed.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.talk.brief import CardTalk, TalkAsk
from omnia.core.intelligence.assistant.answering.talk.partner import TalkPartner

__all__ = ["CardTalk", "TalkAsk", "TalkPartner"]

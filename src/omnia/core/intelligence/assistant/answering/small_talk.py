"""A friendly reply to a greeting, a thanks or an "ok", in the language it was said in (ADR-070).

"hi", "ok" and "cảm ơn" are not questions about Omnia or Anki, and the out-of-scope refusal ("I
can only help with Omnia and Anki") reads as a rebuke for being polite. The scope guard spots
them (``Verdict.SMALL_TALK``); this answers with a short reply that says what the Assistant can
help with — no model called, so it costs nothing and comes at once.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import re

from omnia.core.intelligence.assistant.reply import AssistantReply, ReplyKind
from omnia.core.language.i18n import Text

_HELLO = Text(
    "Hi! I'm the Omnia Assistant. Ask me what an Omnia feature does or how two of them "
    'work together, about one of your decks or words ("how is my word *resilient* '
    'doing?"), or about how Anki works.',
    "Chào bạn! Mình là Trợ lý của Omnia. Bạn có thể hỏi một tính năng của Omnia làm gì "
    'hoặc hai tính năng kết hợp ra sao, về một deck hay một từ của bạn ("từ *resilient* '
    'của tôi học tới đâu rồi?"), hoặc về cách Anki hoạt động.',
)
_THANKS = Text(
    "You're welcome! Ask me anything else about Omnia, your decks or Anki.",
    "Không có chi! Bạn cứ hỏi thêm về Omnia, deck của bạn hay Anki nhé.",
)
_OK = Text(
    "Got it. Ask me anything else about Omnia, your decks or Anki.",
    "Mình hiểu rồi. Bạn cứ hỏi thêm về Omnia, deck của bạn hay Anki nhé.",
)
#: A thanks, folded ("cảm ơn" → "cam on").
_THANKED = re.compile(r"\b(thanks|thank|thx|ty|cam on)\b")
#: A greeting, folded.
_GREETED = re.compile(r"\b(hi|hello|hey|hiya|chao|good morning|good evening)\b")


class SmallTalk:
    """Answers small talk (see the module docstring)."""

    @staticmethod
    def reply(normalised: str, language: str) -> AssistantReply:
        """The reply to ``normalised`` (folded, lowercase) in ``language`` (``en``/``vi``)."""
        if _THANKED.search(normalised):
            words = _THANKS
        elif _GREETED.search(normalised):
            words = _HELLO
        else:
            words = _OK
        text = words.vi if language == "vi" and words.vi else str(words)
        return AssistantReply(ReplyKind.SMALL_TALK, markdown=text)

"""A friendly reply to a greeting, a thanks or an "ok", in the language it was said in (ADR-070).

"hi", "ok" and "cảm ơn" are not questions about Omnia or Anki, and the out-of-scope refusal ("I
can only help with Omnia and Anki") reads as a rebuke for being polite. The scope guard spots
them (``Verdict.SMALL_TALK``); this answers with a short reply that says what the Assistant can
help with — no model called, so it costs nothing and comes at once.

A follow-up directive with nothing before it to redo ("answer in Vietnamese" as the first
message, ADR-137) gets the same kind of reply: a short note that there is no answer to redo yet
(:meth:`SmallTalk.nothing_to_redo`).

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
_NOTHING_TO_REDO = Text(
    "There is no earlier answer to redo yet. Ask me a question about Omnia, your decks or "
    "Anki first, then ask me to answer it again in another language, shorter or simpler.",
    "Chưa có câu trả lời nào trước đó để làm lại. Bạn hãy hỏi mình một câu về Omnia, deck "
    "của bạn hay Anki trước, rồi nhờ mình trả lời lại bằng ngôn ngữ khác, ngắn hơn hoặc dễ "
    "hiểu hơn nhé.",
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
        return SmallTalk._said(words, language)

    @staticmethod
    def nothing_to_redo(language: str) -> AssistantReply:
        """The note for a follow-up directive with no earlier answer, in ``language``."""
        return SmallTalk._said(_NOTHING_TO_REDO, language)

    @staticmethod
    def _said(words: Text, language: str) -> AssistantReply:
        text = words.vi if language == "vi" and words.vi else str(words)
        return AssistantReply(ReplyKind.SMALL_TALK, markdown=text)

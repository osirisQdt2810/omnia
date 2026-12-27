"""Whether a text model's reply is the text it was asked for, or the model talking to itself.

Pure: no ``aqt``/``anki``. A model sometimes answers with its own thinking ("Wait, the prompt asks
for …"), or with a request for what it believes is missing ("Please provide the word …"). Neither
belongs in a note, and nothing after it can tell it from an answer.
"""

from __future__ import annotations

import re

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text


class ReplyCheck:
    """Tells an answer from a model's own thinking.

    A plain sign is enough by itself. A sign that speaks of the task ("rule 3", "final answer:")
    needs one more beside it, since a note may be about prompts or rules. Everyday words ("Wait,
    let me check") prove nothing without one of those, or without many of them in a long text.
    """

    _PLAIN = re.compile(
        r"</?think(?:ing)?>"
        r"|<\|?channel\|?>"
        r"|\bas an ai (?:language )?model\b"
        r"|^\W*please provide (?:me with )?(?:the|a valid) (?:word|sentence)\b"
        r"|^\W*please provide [^.]*\b(?:so (?:that )?i can|like me to) "
        r"(?:analy[sz]e|identify|perform|determine)\b"
        r"|^\W*i (?:cannot|can[’']t|am unable to) (?:fulfill|complete|perform) th(?:is|e)"
        r" (?:request|task)\b"
        r"|^\W*i need to (?:write|provide|identify|give) (?:(?:one|a|an|the) )?(?:more )?"
        r"(?:natural|everyday|primary|part of speech|definition)\b",
        re.IGNORECASE,
    )
    _TASK = tuple(
        re.compile(sign, re.IGNORECASE)
        for sign in (
            r"\bthe (?:prompt|instructions?) (?:asks?|says?|requires?|wants?)\b",
            r"\bthe user (?:has not|hasn[’']t|did not|didn[’']t|wants|asked)\b",
            r"\brule \d+\b",
            r"\btarget word\b|\bthe word is [\"“'‘]",
            r"\bfinal (?:answer|choice|selection|sentence|version)\s*:",
            r"\blet[’']s (?:re-?evaluate|re-?verify|refine|go with)\b",
        )
    )
    _TALK = tuple(
        re.compile(sign, re.IGNORECASE)
        for sign in (
            r"\bwait, ",
            r"\blet(?:[’']s| me) (?:try|check|look|stick|re-?\w+)\b",
            r"\bactually, ",
            r"->|→|=>",
        )
    )
    #: A text longer than this that talks to itself in three ways is no answer either.
    _LONG = 400

    def is_thinking(self, reply: str) -> bool:
        """Whether ``reply`` holds the model's thinking instead of the field's text."""
        text = re.sub(r"\s+", " ", re.sub(r"</?(?!think)[a-z][^>]*>", " ", reply))
        if self._PLAIN.search(text):
            return True
        task = sum(bool(sign.search(text)) for sign in self._TASK)
        talk = sum(bool(sign.search(text)) for sign in self._TALK)
        if task:
            return task + talk >= 2
        return talk >= 3 and len(text) > self._LONG

    def refused(self) -> ProviderError:
        """The error a field gets when the model did it twice."""
        return ProviderError(
            Text(
                "The model wrote down its own thinking instead of the text, twice. Nothing was "
                "saved. Try again, or pick another model for this field.",
                "Model viết ra phần nó tự suy nghĩ thay vì nội dung cần tạo, cả hai lần. Chưa có "
                "gì được lưu. Hãy thử lại, hoặc chọn model khác cho trường này.",
            )
        )

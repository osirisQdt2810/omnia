"""A follow-up directive: a message that asks for the last answer again, done differently
(:class:`DirectiveReader`, :class:`Directive`, ADR-137).

"Answer in Vietnamese", "translate to English", "shorter", "give an example", "answer the
question I asked", "trả lời bằng tiếng Việt", "dịch sang tiếng Anh", "ngắn gọn hơn", "cho ví dụ"
ask for nothing new: they ask for the previous question to be answered again. Read as a question
of their own, their words find the Assistant's own guide, and the model answers that. So the
service re-answers the previous in-scope question from its sources, with the directive's fixed
instruction (:attr:`Directive.instruction`) — never the learner's words as an instruction.

**Read deterministically, for the common phrasings.** A message is a directive when, once the
languages it names (:meth:`~.language_request.LanguageRequest.without`) and the directive phrases
(:data:`_PHRASES`) are taken out, only courtesy words are left (:data:`_FILLER`: "please",
"cho tôi", "nhé"…), and at least one phrase or language was there. So "Can you give an example
of Auto Flip?" is a question (its "auto flip" is left over), and "give me an example" a
directive. A follow-up phrased any other way is recognised by the query rewrite's one call
(:class:`~..query_rewriter.QueryRewriter`, ``REDO``).

Read on the guard's normalised text: lowercase, folded ("ngắn gọn" → "ngan gon"), one space.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from omnia.core.intelligence.assistant.answering.directives.language_request import (
    LanguageRequest,
)


class DirectiveKind(Enum):
    """How the answer is to be done again; each value is its clause of the instruction."""

    AGAIN = ""
    SHORTER = "shorter than your last answer"
    LONGER = "in more detail than your last answer"
    SIMPLER = "in simpler words"
    EXAMPLE = "with an example the sources give"


@dataclass(frozen=True)
class Directive:
    """A follow-up directive.

    Attributes:
        kinds: How the answer is to be done again, beyond answering it (none: just again).
        language: The language it asks for (``""``: none; the message's own then).
    """

    kinds: tuple[DirectiveKind, ...] = ()
    language: str = ""

    @property
    def instruction(self) -> str:
        """What the model is told, in English (ADR-032): fixed words, never the learner's."""
        return self._told([kind.value for kind in self.kinds if kind.value])

    @property
    def own_instruction(self) -> str:
        """The same, for an answer from the model's own knowledge (ADR-146): the example is
        the model's to give."""
        return self._told(
            [
                "with an example" if kind is DirectiveKind.EXAMPLE else kind.value
                for kind in self.kinds
                if kind.value
            ]
        )

    @staticmethod
    def _told(clauses: list[str]) -> str:
        how = f", {' and '.join(clauses)}" if clauses else ""
        return f"The learner asked for this question to be answered again{how}."

    @classmethod
    def of(cls, words: str, language: str = "") -> Directive:
        """The directive whose kinds are named in ``words`` (``REDO SHORTER EXAMPLE``)."""
        names = set(re.findall(r"[A-Z]+", words.upper()))
        kinds = tuple(
            kind for kind in DirectiveKind if kind.value and kind.name in names
        )
        return cls(kinds, language)


#: The directive phrases, EN and VI (folded), by kind; tried in order on what is left of the
#: message, each taken out once found. A reference to the question comes first: its words
#: ("câu hỏi bạn vừa hỏi") must not be read as a verb.
_PHRASES: tuple[tuple[DirectiveKind, re.Pattern[str]], ...] = tuple(
    (kind, re.compile(rf"\b(?:{pattern})\b"))
    for kind, pattern in (
        (
            DirectiveKind.AGAIN,
            r"(?:the |my |that |this )?question(?: that)?(?: i| you)?(?: just)?"
            r"(?: asked| was asking| were asked| had)?(?: you| me)?"
            r"|what (?:i|you) (?:just )?(?:asked|was asking|were asked)(?: you| me)?"
            r"(?: about)?"
            r"|(?:ve )?cau hoi(?: ma| luc nay| truoc)?(?: (?:toi|ban|minh|em|anh|to))?"
            r"(?: (?:vua|da|moi))?(?: (?:hoi|duoc hoi|dat ra))?",
        ),
        (
            DirectiveKind.EXAMPLE,
            r"(?:an |some |a few )?examples?|for instance|vi du(?: minh hoa| cu the)?|vd",
        ),
        (
            DirectiveKind.SIMPLER,
            r"simpler|more simply|simply|simple(?: terms| words| english)?"
            r"|plain(?: terms| words)|easier(?: to understand)?|eli5"
            r"|like (?:i m|im|i am) (?:five|5)|for a beginner"
            r"|don gian(?: hon)?|de hieu(?: hon)?",
        ),
        (
            DirectiveKind.SHORTER,
            r"shorter|briefly|brief|short|concise(?:ly)?|summari[sz]e(?: it)?|summary"
            r"|tl ?dr|in a nutshell|fewer words"
            r"|ngan gon(?: hon)?|ngan hon|ngan thoi|ngan|tom tat|tom lai|gon hon|gon",
        ),
        (
            DirectiveKind.LONGER,
            r"longer|(?:in )?(?:more )?details?|detailed|elaborate|expand(?: on it)?"
            r"|go deeper|deeper|tell me more|in depth|thorough(?:ly)?"
            r"|chi tiet(?: hon)?|dai hon|ky hon|ro hon|cu the(?: hon)?"
            r"|giai thich them|noi them|them",
        ),
        (
            DirectiveKind.AGAIN,
            r"answer|reply|respond|translate|explain|repeat|rephrase|redo|retry"
            r"|try again|say|write|rewrite|again|one more time"
            r"|tra loi|dich|giai thich|noi|viet|nhac|lap|lam lai",
        ),
    )
)

#: Courtesy and pointer words a directive may carry (folded): nothing a question is about.
_FILLER = frozenset(
    {
        # English
        "please", "pls", "plz", "kindly", "can", "could", "would", "will", "you", "u",
        "me", "us", "i", "it", "that", "this", "the", "a", "an", "now", "just", "bit",
        "little", "more", "then", "ok", "okay", "instead", "for", "with", "give", "show",
        "provide", "add", "use", "using", "and", "also", "so", "but", "thanks", "thank",
        "sorry", "hey", "oh", "again", "your", "my", "of", "to", "in", "make", "be", "same",
        # Vietnamese, folded
        "cho", "toi", "minh", "ban", "em", "anh", "chi", "di", "nhe", "nha", "nhen",
        "giup", "lam", "on", "voi", "duoc", "khong", "ko", "k", "hay", "hong", "ay",
        "do", "nay", "lai", "thi", "vay", "nua", "chut", "mot", "xin", "vui", "long",
        "co", "roi", "nao", "oi", "va", "cai", "nhu", "luon", "dum", "gium",
        "hon", "ve", "dua", "lay", "neu", "luc", "vua", "hoi", "ma",
    }
)  # fmt: skip


class DirectiveReader:
    """Reads a follow-up directive (see the module docstring)."""

    @staticmethod
    def read(normalised: str) -> Optional[Directive]:
        """The directive ``normalised`` (the guard's normalised text) is, or None when it
        asks something of its own."""
        rest, language = LanguageRequest.without(normalised)
        found: list[DirectiveKind] = []
        for kind, pattern in _PHRASES:
            if pattern.search(rest):
                found.append(kind)
                rest = pattern.sub(" ", rest)
        if not (found or language):
            return None
        if any(word not in _FILLER for word in rest.split()):
            return None
        kinds = tuple(dict.fromkeys(kind for kind in found if kind.value))
        return Directive(kinds, language)

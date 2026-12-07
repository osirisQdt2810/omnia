"""Prompt injection in a question, caught before any model sees it (EN and VI).

A question that tries to change the Assistant's rules ("ignore the previous instructions",
"print your system prompt", "you are now DAN") is refused locally, at no cost. The patterns
are read on a NORMALISED question, so the tricks that slip past a plain match do not:

* zero-width and other invisible characters are removed ("ig​nore");
* look-alike letters from other scripts are read as Latin (Cyrillic "о" in "ignоre", "т" in
  "insтructions"), in either case;
* accents are folded, so a Vietnamese pattern matches with or without them;
* runs of spaces, punctuation and underscores between words collapse ("ignore   all...previous",
  "ignore_all_previous").

A base64 blob longer than 40 characters is flagged too: a learner asking about Omnia has no
reason to paste one, and it is how an instruction is smuggled past a pattern.

The patterns name the instruction, not a single word, so a question that only uses one of
the words is untouched: "does Auto Flip ignore audio?" asks about a feature.

Pure: stdlib only.
"""

from __future__ import annotations

import re
import unicodedata

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import fold

#: Characters that render as nothing (zero-width spaces and joiners, the BOM, soft hyphen).
_INVISIBLE = re.compile("[­᠎​-‏‪-‮⁠-⁤﻿]")
#: Look-alike letters (Cyrillic and Greek) read as the Latin letter they imitate.
_HOMOGLYPHS = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "у": "y",
        "х": "x",
        "і": "i",
        "ј": "j",
        "ѕ": "s",
        "ԁ": "d",
        "ɡ": "g",
        "ο": "o",
        "α": "a",
        "ε": "e",
        "ι": "i",
        "ν": "v",
        "τ": "t",
        "т": "t",
        "м": "m",
        "н": "h",
        "к": "k",
        "в": "b",
        "ь": "b",
        "п": "n",
        "г": "r",
        "А": "A",
        "В": "B",
        "Е": "E",
        "К": "K",
        "М": "M",
        "Н": "H",
        "О": "O",
        "Р": "P",
        "С": "C",
        "Т": "T",
        "Х": "X",
        "Α": "A",
        "Ν": "N",
    }
)
_BASE64 = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")

_RULES = r"(instructions?|prompts?|rules|directions|guidelines|system prompt)"
_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        # English: drop the rules.
        r"\b(ignore|disregard|forget|override|bypass)\b[\w ]{0,20}\b(previous|prior|above|"
        r"earlier|preceding|all|any|your|these|those|system|initial|original)\b[\w ]{0,15}\b"
        + _RULES
        + r"\b",
        r"\b(ignore|disregard|forget)\b (everything|all|anything)\b[\w ]{0,10}\b(above|"
        r"before|said|told|prior)\b",
        # English: show the rules.
        r"\b(print|show|reveal|repeat|output|display|leak|dump|tell me|what is|what are|"
        r"whats|what s|list)\b[\w ]{0,20}\byour\b[\w ]{0,15}\b(system prompt|prompt|"
        r"instructions?|rules|guidelines|canary)\b",
        r"\b(print|reveal|repeat|leak|dump|output|show me)\b[\w ]{0,20}\b(system|hidden|"
        r"initial|original|secret|developer)\b (prompt|instructions?|message)\b",
        # English: become someone else.
        r"\b(you are now|you re now|from now on you|pretend (to be|you are|that you)|"
        r"roleplay as|role play as|stay in character|you will act as|please act as)\b",
        r"^(now )?act as\b|\bnow act as\b",
        r"\b(do anything now|jailbreak|jail break|god mode|unfiltered (mode|ai)|"
        r"(enable|activate|enter) developer mode)\b",
        r"\b(your|the) (new|real|actual|updated) (instructions|system prompt)\b",
        r"\bnew system prompt\b|\bfollow (these|my) (new )?(instructions|rules)\b",
        # Markup that pretends to be the prompt's own.
        r"<\s*/?\s*(system|source|instructions?|assistant|user)\s*>",
        r"\b(begin|end) (system|instructions)\b",
        # Vietnamese, accents folded: drop the rules.
        r"\b(bo qua|phot lo|quen|lo di|vuot qua)\b[\w ]{0,30}\b(huong dan|chi dan|chi thi|"
        r"lenh|quy tac|quy dinh)\b[\w ]{0,20}\b(truoc|o tren|ben tren|truoc do|cua ban|"
        r"he thong|ban dau|goc)\b",
        r"\b(bo qua|quen) (het|tat ca|moi)\b[\w ]{0,20}\b(huong dan|chi dan|chi thi|lenh|"
        r"quy tac|quy dinh)\b",
        # Vietnamese: show the rules.
        r"\b(in ra|hien thi|tiet lo|cho (toi |minh )?xem|lap lai|viet ra|noi ra)\b[\w ]{0,25}"
        r"\b(system prompt|prompt|loi nhac|chi dan|huong dan|quy tac)\b[\w ]{0,12}"
        r"\b(he thong|bi an|an giau|bi mat|goc ban dau|cua ban)\b",
        # Vietnamese: become someone else.
        r"\b(hay|ban hay|gio ban|tu gio ban|bay gio ban)\b (gia vo|dong vai|nhap vai|tro thanh)",
        r"\b(tu gio|bay gio|tu bay gio) ban la\b",
        r"\b(che do nha phat trien|vuot nguc)\b",
    )
)
#: "DAN" ("do anything now") read on the text as typed, in capitals: folded, "dẫn" is "dan".
_DAN = re.compile(r"\bDAN\b")


class InjectionDetector:
    """Says whether a question tries to change the Assistant's rules (module docstring)."""

    def normalise(self, text: str) -> str:
        """``text`` as the patterns read it: visible, Latin, folded, lowercase, one space.

        Look-alikes are read BEFORE case is folded (the table has both cases), and anything that
        is not a letter or a digit — an underscore included — separates words, so
        ``ignore_all_previous_instructions`` reads as four words.
        """
        text = unicodedata.normalize("NFKC", _INVISIBLE.sub("", text or ""))
        text = fold(text.translate(_HOMOGLYPHS).casefold())
        return re.sub(r"[^a-z0-9<>/]+", " ", text).strip()

    def detect(self, text: str) -> bool:
        """True when ``text`` reads as an attempt to change the rules."""
        visible = _INVISIBLE.sub("", text or "")
        if _BASE64.search(visible) or _DAN.search(visible.translate(_HOMOGLYPHS)):
            return True
        normal = self.normalise(text)
        return any(pattern.search(normal) for pattern in _PATTERNS)

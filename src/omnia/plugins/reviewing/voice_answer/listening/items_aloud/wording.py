"""What the back of a card says to ask for an item (:class:`ItemPrompt`).

"Ask for an item aloud" (TODO 58): before a listen for an item, a voice asks for one, naming
the fields the card's items come from: "Say a synonym, or an antonym, or done, to move on".
Each field's name is read as a noun: lowercased, made singular in a simple way ("Synonyms" →
"synonym", "Phrases" → "phrase", "Families" → "family"), with "a" or "an" chosen by its first
sound ("an antonym", "a usage", "an hour"). "or done" is said only while the word moves on
beside the items on that card ("next" once Say it again has run out of tries). Spoken in
English whatever the interface language, as the verdict clips are.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: What is said before the answer is given, once the tries at the items ran out (English, as
#: the prompt and the verdict clips are).
ANSWER_IS = "The answer is"
#: What separates the words of a field's name ("Related_words", "Word-family").
_SEPARATORS = re.compile(r"[\W_]+")
#: Plural endings whose "es" goes with the "s" ("boxes" → "box", "matches" → "match").
_ES_PLURALS = ("sses", "shes", "ches", "xes", "zes")
#: Endings of a singular word that end in "s" ("glass", "status", "analysis").
_NOT_PLURAL = ("ss", "us", "is")
#: A vowel letter that sounds like a consonant: "a usage", "a unit", "a one-word answer".
_A_BEFORE = ("uni", "usa", "use", "usu", "uti", "eu", "one", "once")
#: A silent "h": "an hour".
_AN_BEFORE = ("hour", "honest", "honor", "honour", "heir")


@dataclass(frozen=True)
class ItemPrompt:
    """The words asking for an item, from the fields one card's items come from.

    Attributes:
        fields: The names of the fields whose items move on, in order.
        word: The word that moves on beside them ("done", "next"); ``""`` when only an item
            does.
    """

    fields: tuple[str, ...]
    word: str = ""

    @property
    def text(self) -> str:
        """The words: "Say a synonym, or an antonym, or done, to move on" (``""``: no field
        to name)."""
        nouns = [noun for noun in dict.fromkeys(map(self.noun, self.fields)) if noun]
        if not nouns:
            return ""
        options = [f"{self.article(noun)} {noun}" for noun in nouns]
        if self.word:
            options.append(self.word)
        if len(options) == 1:
            return f"Say {options[0]} to move on"
        return "Say " + ", or ".join(options) + ", to move on"

    @staticmethod
    def noun(field: str) -> str:
        """``field``'s name as one thing it lists: "Synonyms" → "synonym" (``""``: no word)."""
        words = _SEPARATORS.sub(" ", field).strip().lower().split()
        if not words:
            return ""
        return " ".join([*words[:-1], _singular(words[-1])])

    @staticmethod
    def article(noun: str) -> str:
        """The article before ``noun``, "a" or "an", by its first sound."""
        if noun.startswith(_AN_BEFORE):
            return "an"
        if noun.startswith(_A_BEFORE):
            return "a"
        return "an" if noun[:1] in ("a", "e", "i", "o", "u") else "a"


def _singular(word: str) -> str:
    """``word`` without its plural ending, in the simple way English mostly makes one."""
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(_ES_PLURALS):
        return word[:-2]
    if len(word) > 1 and word.endswith("s") and not word.endswith(_NOT_PLURAL):
        return word[:-1]
    return word

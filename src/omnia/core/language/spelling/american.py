"""One English word spelled the British or the American way (pure).

"theatre" and "theater" are one word, and which one a speech model writes says nothing about what
was said; scored by spelling they fall under a strict Word match. :class:`Spellings` says whether
two words are one word in two spellings, and the scorer gives such a pair the score of two forms
of one word.

Each word is brought to its American spelling: by the endings that change regularly (``-our``,
``-ise``, ``-yse``, a doubled ``l``), then by the listed ones, whose pattern would also join two
different words ("timbre" / "timber", "log" / "logue", "fell" / "fel"). What the patterns make of
every word of the pronouncing dictionary is checked in the tests.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from functools import lru_cache

#: Words a pattern would change into another word: "amour" / "amor", "devour" / "devor", and
#: "analyses", the plural of "analysis" too.
KEPT = frozenset({"amour", "amours", "analyses", "devour", "devours", "devoured"})

#: What comes before a British ``-re``.
_RE = (
    r"\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|"
    r"sepulch|mit|goit|reconnoit|scept|saltpet"
)

#: ``(British, American)``, applied in order. A syllable must come before a regular ending, so
#: "four", "prise" and "rolling" are left alone.
RULES: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(british), american)
    for british, american in (
        # --- Listed: the whole word.
        (r"^axe$", "ax"),
        (r"^jewellery$", "jewelry"),
        (r"^omelette(?=s?$)", "omelet"),
        (r"^programme(?=s?$)", "program"),
        (r"^speciality$", "specialty"),
        (r"^specialities$", "specialties"),
        (r"^tyre(?=s?$)", "tire"),
        (r"^whisky$", "whiskey"),
        (r"^disc(?=s?$)", "disk"),
        (r"^kerb(?=s?$)", "curb"),
        (r"^appal(?=s?$)", "appall"),
        # --- Listed: how the word starts.
        (r"^acknowledgement", "acknowledgment"),
        (r"^ageing", "aging"),
        (r"^aluminium", "aluminum"),
        (r"^artefact", "artifact"),
        (r"^cheque", "check"),
        (r"^cos(?=(y|ier|iest|ily|iness)$)", "coz"),
        (r"^doughnut", "donut"),
        (r"^draught", "draft"),
        (r"^(distil|enrol|enthral|fulfil|instil)(?!l)", r"\1l"),
        (r"^grey", "gray"),
        (r"^instalment", "installment"),
        (r"^judgement", "judgment"),
        (r"^(def|off|pret)ence", r"\1ense"),
        (r"^licence", "license"),
        (r"^mould(?=(s|ed|ing|ings|er|ers|y|ier)?$)", "mold"),
        (r"^moult(?=(s|ed|ing)?$)", "molt"),
        (r"^moustache", "mustache"),
        (r"^plough", "plow"),
        (r"^practis(?=(e|es|ed|ing)$)", "practic"),
        (r"^pyjama", "pajama"),
        (r"^sceptic", "skeptic"),
        (r"^(sk|w)ilful", r"\1illful"),
        (r"^smoulder", "smolder"),
        (r"^sulph", "sulf"),
        (r"^tranquillity", "tranquility"),
        (r"^woollen", "woolen"),
        (r"^yoghurt", "yogurt"),
        # --- Listed: -ae- and -oe- for -e-.
        (r"^(an|gyn|leuk)ae(?=m|sth|c)", r"\1e"),
        (r"^(arch|orthop|encyclop|p)ae(?=olog|d)", r"\1e"),
        (r"^haem", "hem"),
        (r"^aesthet", "esthet"),
        (r"^mediaeval", "medieval"),
        (r"^diarrhoea", "diarrhea"),
        (r"^foet(?=(us|uses|al)$)", "fet"),
        (r"^oe(?=strogen|sophag)", "e"),
        (r"^manoeuvre(?=s?$)", "maneuver"),
        (r"^manoeuvred$", "maneuvered"),
        (r"^manoeuvring$", "maneuvering"),
        # --- Listed: -re and -ogue.
        (rf"^({_RE})re(?=s?$)", r"\1er"),
        (rf"^({_RE})red$", r"\1ered"),
        (rf"^({_RE})ring$", r"\1ering"),
        (r"^(ana|cata|dia|mono|pro|epi|trave|homo)logue(?=s?$)", r"\1log"),
        (r"^(cata|dia)logu(?=(ed|er|ers|ing)$)", r"\1log"),
        # --- Regular endings.
        (
            r"([aeiouy][a-z]*)our(?=(s|ed|ing|er|ers|able|ably|al|ally|ful|fully|less|ite|"
            r"ites|hood|hoods|ist|ists|y|ly)?$)",
            r"\1or",
        ),
        (
            r"([aeiouy][a-z]*[^aeiouy])is(?=(e|es|ed|er|ers|ing|able|ation|ations)$)",
            r"\1iz",
        ),
        (r"([aeiouy][a-z]*l)ys(?=(e|es|ed|er|ers|ing)$)", r"\1yz"),
        (
            r"([aeiouy][a-z]*[aeo]|penci|stenci|counci|devi|tranqui)ll"
            r"(?=(ed|ing|ings|er|ers|or|ors|ist|ists|ous|ously)$)",
            r"\1l",
        ),
    )
)


class Spellings:
    """Which words are one word, spelled the British and the American way."""

    def same(self, a: str, b: str) -> bool:
        """Whether ``a`` and ``b`` (lower case) are two spellings of one word."""
        return a != b and american(a) == american(b)


@lru_cache(maxsize=4096)
def american(word: str) -> str:
    """``word`` in its American spelling (itself, when it has only one)."""
    if word not in KEPT:
        for british, spelling in RULES:
            word = british.sub(spelling, word)
    return word

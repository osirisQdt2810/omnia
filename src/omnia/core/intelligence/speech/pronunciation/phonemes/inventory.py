"""Sounds as comparable units: an alphabet's symbols brought to one broad IPA (pure).

Pure: no ``aqt``/``anki``. A phoneme model and the server's G2P each write IPA their own way:
espeak-ng marks stress (``ˈɜː``) and may tie two letters into one sound (``t͡ʃ``); a gruut-trained
model writes r-coloured vowels its own way. :class:`PhonemeInventory` drops what a learner's
comparison should not count (stress and syllable marks, tie bars), maps the variants of one sound
to one symbol, and keeps length (``ɜː`` against ``ɜ`` is a difference worth hearing).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

#: Marks that are not a sound of their own: primary and secondary stress, a syllable break,
#: a linking mark, and the tie bars (above and below).
_MARKS = str.maketrans("", "", "ˈˌ.‿͜͡")
#: One sound written several ways, to the symbol the comparison uses.
_VARIANTS = {
    "ɝ": "ɜː",
    "ɝː": "ɜː",
    "ɚ": "ə",
    "r": "ɹ",
    "ɾ": "t",
    "g": "ɡ",
    "ɐ": "ə",
    "ᵻ": "ɪ",
    "i": "iː",
    "u": "uː",
}
#: One symbol that is two sounds (espeak-ng writes "car" with one ``ɑːɹ``, the CMU dictionary
#: with ``ɑː`` and ``ɹ``): split, so both sides count the same sounds.
_SPLIT = {
    "əl": ("ə", "l"),
    "ɑːɹ": ("ɑː", "ɹ"),
    "ɔːɹ": ("ɔː", "ɹ"),
    "oːɹ": ("oː", "ɹ"),
    "ɪɹ": ("ɪ", "ɹ"),
    "ɛɹ": ("ɛ", "ɹ"),
    "ʊɹ": ("ʊ", "ɹ"),
    "aɪɚ": ("aɪ", "ə"),
}
#: A gruut-trained model's own symbols (``gruut-ipa``), mapped as espeak-ng would write them.
_GRUUT = {
    "ɹ̩": "ɚ",
    "ɑɹ": "ɑːɹ",
    "ɔɹ": "ɔːɹ",
    "eɪ": "eɪ",
    "oʊ": "oʊ",
}


@dataclass(frozen=True)
class Phone:
    """One sound, ready to compare.

    Attributes:
        symbol: As the model or the G2P wrote it.
        key: The broad symbol two sounds are compared by.
        word: The position of the expected word it belongs to (``-1``: a heard sound).
        source: Its position in the list it came from.
    """

    symbol: str
    key: str
    word: int = -1
    source: int = -1


class PhonemeInventory:
    """Brings one alphabet's symbols to broad IPA.

    Args:
        inventory: The alphabet (``espeak-ipa``, ``cmudict-ipa``, ``gruut-ipa``); an unknown one
            is read as espeak's.
    """

    def __init__(self, inventory: str = "espeak-ipa") -> None:
        self.inventory = inventory

    def keys(self, symbol: str) -> tuple[str, ...]:
        """``symbol``'s broad sounds: usually one, two for a symbol that is two (``ɑːɹ``), none
        for a mark that is no sound."""
        bare = symbol.strip().translate(_MARKS)
        if self.inventory == "gruut-ipa":
            bare = _GRUUT.get(bare, bare)
        bare = _VARIANTS.get(bare, bare)
        if not bare:
            return ()
        return tuple(_VARIANTS.get(part, part) for part in _SPLIT.get(bare, (bare,)))

    def units(self, symbols: Sequence[str], word: int = -1) -> tuple[Phone, ...]:
        """``symbols`` as comparable units, marks dropped (``word``: the expected word they
        belong to; ``source``: the symbol each came from)."""
        return tuple(
            Phone(symbol, key, word, index)
            for index, symbol in enumerate(symbols)
            for key in self.keys(symbol)
        )

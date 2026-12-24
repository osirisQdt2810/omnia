"""How far apart two sounds are, so a near miss pairs before an unrelated one (pure).

Pure: no ``aqt``/``anki``. A vowel by its height, its backness, its roundness and whether it is
long or a glide; a consonant by its place, its manner and its voicing. Two vowels, or two
consonants, are 0 (the same) to 1 apart; a vowel and a consonant are never alike.
"""

from __future__ import annotations

#: Vowels: (height 0 close .. 3 open, backness 0 front .. 2 back, rounded, long or a glide).
_VOWELS = {
    "iː": (0, 0, 0, 1),
    "ɪ": (0.5, 0.3, 0, 0),
    "e": (1, 0, 0, 0),
    "eɪ": (1, 0, 0, 1),
    "ɛ": (2, 0, 0, 0),
    "æ": (2.5, 0, 0, 0),
    "a": (3, 0.5, 0, 0),
    "aɪ": (3, 0.5, 0, 1),
    "aʊ": (3, 0.5, 1, 1),
    "ə": (1.5, 1, 0, 0),
    "ɜː": (1.5, 1, 0, 1),
    "ɜ": (1.5, 1, 0, 0),
    "ʌ": (2, 1.5, 0, 0),
    "ɑː": (3, 2, 0, 1),
    "ɑ": (3, 2, 0, 0),
    "ɒ": (3, 2, 1, 0),
    "ɔː": (2, 2, 1, 1),
    "ɔ": (2, 2, 1, 0),
    "ɔɪ": (2, 2, 1, 1),
    "oʊ": (1, 2, 1, 1),
    "əʊ": (1, 1.5, 1, 1),
    "o": (1, 2, 1, 0),
    "oː": (1, 2, 1, 1),
    "ʊ": (0.5, 1.7, 1, 0),
    "uː": (0, 2, 1, 1),
    "ɚ": (1.5, 1, 0, 0),
    "ɑːɹ": (3, 2, 0, 1),
    "ɔːɹ": (2, 2, 1, 1),
    "ɪɹ": (0.5, 0.3, 0, 1),
    "ɛɹ": (2, 0, 0, 1),
    "ʊɹ": (0.5, 1.7, 1, 1),
    "aɪɚ": (3, 0.5, 0, 1),
}
#: Consonants: (place 0 lips .. 6 throat, manner, voiced).
_STOP, _NASAL, _FRICATIVE, _AFFRICATE, _APPROXIMANT = 0, 1, 2, 3, 4
_CONSONANTS = {
    "p": (0, _STOP, 0),
    "b": (0, _STOP, 1),
    "m": (0, _NASAL, 1),
    "w": (0, _APPROXIMANT, 1),
    "f": (1, _FRICATIVE, 0),
    "v": (1, _FRICATIVE, 1),
    "θ": (2, _FRICATIVE, 0),
    "ð": (2, _FRICATIVE, 1),
    "t": (3, _STOP, 0),
    "d": (3, _STOP, 1),
    "n": (3, _NASAL, 1),
    "s": (3, _FRICATIVE, 0),
    "z": (3, _FRICATIVE, 1),
    "l": (3, _APPROXIMANT, 1),
    "ɹ": (3.5, _APPROXIMANT, 1),
    "ʃ": (4, _FRICATIVE, 0),
    "ʒ": (4, _FRICATIVE, 1),
    "tʃ": (4, _AFFRICATE, 0),
    "dʒ": (4, _AFFRICATE, 1),
    "j": (4.5, _APPROXIMANT, 1),
    "k": (5, _STOP, 0),
    "ɡ": (5, _STOP, 1),
    "ŋ": (5, _NASAL, 1),
    "h": (6, _FRICATIVE, 0),
    "ʔ": (6, _STOP, 0),
    "x": (5, _FRICATIVE, 0),
}


#: What a swap within one class costs, in edits (a sound missing or extra is 1): the first, plus
#: the second times how far apart the two are.
SWAP_NEAR, SWAP_SPREAD = 0.4, 0.5


class PhoneFeatures:
    """Distances between broad IPA sounds (:class:`~.inventory.PhonemeInventory`'s keys)."""

    def is_vowel(self, key: str) -> bool:
        """Whether ``key`` is a vowel (an unknown symbol with a vowel letter counts)."""
        return key in _VOWELS or (
            key not in _CONSONANTS and any(c in "aeiouəɛɪʊɔæʌɑɜ" for c in key)
        )

    def distance(self, a: str, b: str) -> float:
        """0 for the same sound, up to 1 for unalike ones of one class; 1 across classes or
        for a symbol it does not know."""
        if a == b:
            return 0.0
        if a in _VOWELS and b in _VOWELS:
            ha, ba, ra, la = _VOWELS[a]
            hb, bb, rb, lb = _VOWELS[b]
            return min(
                1.0,
                (
                    abs(ha - hb) / 3
                    + abs(ba - bb) / 2
                    + abs(ra - rb) * 0.5
                    + abs(la - lb) * 0.25
                )
                / 2,
            )
        if a in _CONSONANTS and b in _CONSONANTS:
            pa, ma, va = _CONSONANTS[a]
            pb, mb, vb = _CONSONANTS[b]
            return min(
                1.0, (abs(pa - pb) / 6 + (ma != mb) * 0.6 + (va != vb) * 0.3) / 1.4
            )
        return 1.0

    def swap(self, a: str, b: str) -> float:
        """What hearing ``b`` for ``a``, two vowels or two consonants, costs in edits: 0 for the
        same sound, else 0.4 to 0.9, the nearer the cheaper."""
        return 0.0 if a == b else SWAP_NEAR + SWAP_SPREAD * self.distance(a, b)

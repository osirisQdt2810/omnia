"""What a phoneme model heard against what the answer should sound like, worded (pure).

Pure: no ``aqt``/``anki``. :class:`SoundComparison` brings both sides of a
:class:`~omnia.core.intelligence.providers.stt.phonemes.PhonemeTranscript` to broad IPA
(:class:`~.inventory.PhonemeInventory`), lines them up (:class:`~.aligner.PhonemeAligner`) and
groups the differences by the expected word they fall in ("serve: /ɜː/ heard as /oʊ/, extra /t/").
A word the server's G2P did not know has no expected sounds: it is shown as such and left out of
the alignment. Diagnostic only: nothing here grades a card.

    SoundDiff     one difference, and its sentence
    WordSounds    one expected word: its sounds, what was heard there, its differences
    SoundCheck    every word's row, and the alignment they came from
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.providers.stt.phonemes import PhonemeTranscript
from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MISSING,
    SUBSTITUTED,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.aligner import (
    PhonemeAligner,
    PhonemeAlignment,
    PhonemePair,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.inventory import (
    Phone,
    PhonemeInventory,
)
from omnia.core.language.i18n import Text, tr

_SENTENCES = {
    SUBSTITUTED: Text(
        "/{expected}/ heard as /{heard}/", "/{expected}/ nghe thành /{heard}/"
    ),
    MISSING: Text("/{expected}/ not heard", "không nghe thấy /{expected}/"),
    EXTRA: Text("extra /{heard}/", "thừa /{heard}/"),
}


@dataclass(frozen=True)
class SoundDiff:
    """One difference: ``op`` (sub, miss, extra), the sounds (``""`` where none), the word."""

    op: str
    expected: str
    heard: str
    word: str

    def sentence(self) -> str:
        """``"/ɜː/ heard as /oʊ/"``, ``"/t/ not heard"`` or ``"extra /t/"``, in Omnia's
        language."""
        return tr(_SENTENCES[self.op].format(expected=self.expected, heard=self.heard))


@dataclass(frozen=True)
class WordSounds:
    """One word of the answer.

    Attributes:
        word: As written.
        expected: The sounds it should have (empty: the server's G2P did not know it).
        heard: The sounds heard where it was expected, extras included.
        diffs: Its differences, in order.
    """

    word: str
    expected: tuple[str, ...] = ()
    heard: tuple[str, ...] = ()
    diffs: tuple[SoundDiff, ...] = ()

    @property
    def known(self) -> bool:
        return bool(self.expected)


@dataclass(frozen=True)
class SoundCheck:
    """A take's sounds against the answer's: a row per expected word, and every heard sound."""

    words: tuple[WordSounds, ...]
    heard: tuple[str, ...]
    alignment: PhonemeAlignment

    @property
    def diffs(self) -> tuple[SoundDiff, ...]:
        return tuple(diff for row in self.words for diff in row.diffs)


class SoundComparison:
    """Compares a phoneme transcript's heard sounds with its reference's.

    Args:
        inventory_of: The inventory for an alphabet's name.
        aligner: Lines the two sides up.
    """

    def __init__(
        self,
        inventory_of: Callable[[str], PhonemeInventory] = PhonemeInventory,
        aligner: Optional[PhonemeAligner] = None,
    ) -> None:
        self._inventory_of = inventory_of
        self._aligner = aligner or PhonemeAligner()

    def compare(self, transcript: PhonemeTranscript) -> SoundCheck:
        reference = self._inventory_of(
            transcript.reference_inventory or transcript.inventory
        )
        expected: list[Phone] = []
        for index, row in enumerate(transcript.reference):
            expected.extend(reference.units(row.phonemes, index))
        heard = self._inventory_of(transcript.inventory).units(transcript.heard)
        alignment = self._aligner.align(expected, heard)
        owners = self._owners(alignment.pairs)
        rows = []
        for index, row in enumerate(transcript.reference):
            mine = [
                pair
                for pair, owner in zip(alignment.pairs, owners, strict=True)
                if owner == index
            ]
            rows.append(
                WordSounds(
                    row.word,
                    tuple(
                        pair.expected.key for pair in mine if pair.expected is not None
                    ),
                    tuple(pair.heard.key for pair in mine if pair.heard is not None),
                    tuple(
                        SoundDiff(
                            pair.op,
                            pair.expected.key if pair.expected else "",
                            pair.heard.key if pair.heard else "",
                            row.word,
                        )
                        for pair in mine
                        if pair.op in _SENTENCES
                    ),
                )
            )
        return SoundCheck(tuple(rows), tuple(phone.key for phone in heard), alignment)

    @staticmethod
    def _owners(pairs: tuple[PhonemePair, ...]) -> list[int]:
        """The expected word each step belongs to: its own sound's word, and for an extra sound
        the word before it (the first word for one before any); ``-1`` with no word at all.
        """
        owners: list[int] = []
        last = -1
        for pair in pairs:
            if pair.expected is not None:
                last = pair.expected.word
            owners.append(last)
        first = next((owner for owner in owners if owner >= 0), -1)
        return [owner if owner >= 0 else first for owner in owners]

"""Pack the CMU Pronouncing Dictionary into the file Omnia looks words up in.

Reads ``cmudict.dict`` (https://github.com/cmusphinx/cmudict, BSD 2-Clause) and writes
``core/intelligence/speech/pronunciation/dictionary/cmudict.txt.gz``: one line per word, each
pronunciation in broad IPA with one character per sound and no stress. Words are spelled as Voice
Answer's cleaner writes them: the apostrophe of a possessive dropped, contractions left out (it
spells them out). The archive has no timestamp, so the same dictionary gives the same bytes.

Usage:
    python -m scripts.dev.pronunciations <path to cmudict.dict>
"""

from __future__ import annotations

import gzip
import re
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType

from scripts import REPO_ROOT


class PronunciationPack:
    """Rewrites CMUdict's lines and packs them."""

    TARGET = (
        REPO_ROOT / "src/omnia/core/intelligence/speech/pronunciation/dictionary"
        "/cmudict.txt.gz"
    )
    #: CMUdict's sounds (ARPABET) as one IPA character each.
    SOUNDS: Mapping[str, str] = MappingProxyType(
        {
            "AA": "ɑ",
            "AE": "æ",
            "AH": "ʌ",
            "AO": "ɔ",
            "AW": "W",
            "AY": "I",
            "B": "b",
            "CH": "ʧ",
            "D": "d",
            "DH": "ð",
            "EH": "ɛ",
            "ER": "ɚ",
            "EY": "A",
            "F": "f",
            "G": "ɡ",
            "HH": "h",
            "IH": "ɪ",
            "IY": "i",
            "JH": "ʤ",
            "K": "k",
            "L": "l",
            "M": "m",
            "N": "n",
            "NG": "ŋ",
            "OW": "O",
            "OY": "Y",
            "P": "p",
            "R": "ɹ",
            "S": "s",
            "SH": "ʃ",
            "T": "t",
            "TH": "θ",
            "UH": "ʊ",
            "UW": "u",
            "V": "v",
            "W": "w",
            "Y": "j",
            "Z": "z",
            "ZH": "ʒ",
        }
    )
    #: Endings the cleaner spells out ("don't" is "do not"), so never looked up.
    CONTRACTIONS = ("n't", "'re", "'ve", "'ll", "'m", "'d")
    _WORD = re.compile(r"([^\W\d_]+(?:'[^\W\d_]+)?)(?:\(\d+\))?")

    def lines(self, source: Iterable[str]) -> list[bytes]:
        """``source``'s words with their pronunciations, in byte order."""
        said: dict[str, dict[str, None]] = {}
        for line in source:
            written, *sounds = line.split("#")[0].split() or [""]
            match = self._WORD.fullmatch(written)
            if match is None or match[1].endswith(self.CONTRACTIONS):
                continue
            word = match[1].replace("'", "")
            ipa = "".join(self.SOUNDS[sound.rstrip("012")] for sound in sounds)
            said.setdefault(word, {})[ipa] = None
        # By word, not by line: a longer word's next letter may sort before the space.
        return [
            " ".join((word, *said[word])).encode("utf-8")
            for word in sorted(said, key=str.encode)
        ]

    def write(self, source: Path, target: Path = TARGET) -> None:
        """Pack ``source`` into ``target``."""
        with source.open(encoding="utf-8") as text:
            data = b"".join(line + b"\n" for line in self.lines(text))
        target.write_bytes(gzip.compress(data, 9, mtime=0))


def main() -> None:
    """Pack the dictionary named on the command line."""
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    PronunciationPack().write(Path(sys.argv[1]))


if __name__ == "__main__":
    main()

"""CMUdict packed as the add-on looks words up in it."""

from __future__ import annotations

from scripts.dev.pronunciations import PronunciationPack

_SOURCE = """\
a AH0
a(2) EY1
'bout B AW1 T
aardvark's AA1 R D V AA2 R K S
don't D OW1 N T
abc's EY1 B IY2 S IY2 Z # a comment
a.m. EY2 EH1 M
judge JH AH1 JH
judge(2) JH AH2 JH
u's Y UW1 Z
us AH1 S
"""


class TestTheLines:
    def test_each_word_with_its_pronunciations_in_byte_order(self):
        lines = PronunciationPack().lines(_SOURCE.splitlines())

        assert [line.decode("utf-8") for line in lines] == [
            "a ʌ A!",
            "aardvarks ɑ!ɹdvɑ,ɹks",
            "abcs A!bi,si,z",
            "don't dO!nt",
            "judge ʤʌ!ʤ ʤʌ,ʤ",
            # Its own way first, then the possessive that is written like it.
            "us ʌ!s ju!z",
        ]

    def test_the_same_dictionary_gives_the_same_bytes(self, tmp_path):
        source = tmp_path / "words.dict"
        source.write_text(_SOURCE, encoding="utf-8")
        first, second = tmp_path / "1.gz", tmp_path / "2.gz"
        PronunciationPack().write(source, first)
        PronunciationPack().write(source, second)

        assert first.read_bytes() == second.read_bytes()

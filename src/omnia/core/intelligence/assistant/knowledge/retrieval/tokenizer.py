"""Text as search terms, the same way for a guide and a question, in English and Vietnamese.

The Assistant finds guide sections by their words (BM25, :mod:`.lexical.bm25`), so the guide and the
question must be cut into terms that meet, whatever language and however typed:

* **NFKC, then casefold**: a full-width letter, a ligature and a capital read as the plain letter.
* **Stopwords go first.** Folding first would make the Vietnamese "thẻ" (card) the English
  stopword "the", and every Vietnamese question about cards would lose its subject. A word typed
  without accents is also checked against the folded Vietnamese list, so "lam sao de bat" loses
  its function words as "làm sao để bật" does.
* **Accents count where they were typed.** A guide's Vietnamese word is indexed twice, as written
  ("cân") and folded ("can"); a question's word is searched as typed: with its accents when it
  has them, folded when it was typed without. Folding everything made "giảm cân" (lose weight)
  meet every "căn", "cạn" and "cần" in the guides, and a question about anything else scored
  like one about Omnia; typed without accents, a question still finds the folded form.
* **A plural "s" dropped** from a longer English word, so "cards" finds "card". No other
  stemming: every further rule is a guess, and the guides use few inflections.
* **Adjacent word pairs** (:meth:`Tokenizer.terms`): "auto flip" scores higher where the two
  words stand together than where they are a page apart.

Pure: stdlib only.
"""

from __future__ import annotations

import re
import unicodedata
from itertools import pairwise

_WORD = re.compile(r"\w+", re.UNICODE)

#: English function words: they carry no topic, and every guide has them. "Again" is not one:
#: it is Anki's button.
_EN_STOP_WORDS = """
    a about above after against all am an and any are as at be because been
    before being below between both but by can could did do does doing down during each
    few for from further had has have having he her here hers herself him himself his
    how i if in into is it its itself just me more most my myself no nor not now of off
    on once only or other our ours ourselves out over own same she should so some such
    than that the their theirs them themselves then there these they this those through
    to too under until up very was we were what when where which while who whom why
    will with would you your yours yourself yourselves also get got let lets may might
    must shall us via vs etc ie eg please tell explain show know want need use using
    used way thing things something happen happens happened work works
"""
_EN_STOP = frozenset(_EN_STOP_WORDS.split())

#: Vietnamese function words, with their accents (a syllable each, as Vietnamese is written).
#: "ai" (who) is not one: it is spelled as the English AI, a topic.
_VI_STOP_WORDS = """
    và hoặc là của có cho với trong trên dưới khi thì mà để được bị này kia đó ấy nào
    gì sao làm thế nào như những các một không chưa đã đang sẽ rồi nữa cũng vẫn lại ra
    vào từ đến tới về theo bởi vì nên nếu tôi mình bạn em anh chị ta chúng họ nó ơi nhé
    nhỉ ạ à ừ vâng dạ hãy xin giúp cách gì vậy đâu bao nhiêu lúc nhưng thôi luôn rất
    quá hơn nhất lắm cái chiếc việc điều thể muốn cần biết
"""
_VI_STOP = frozenset(_VI_STOP_WORDS.split())


#: Unaccented words that are English function words or Vietnamese ones, but in Vietnamese typed
#: without accents most often the SUBJECT: "the" is thẻ (card), "so" số (number), "am" âm
#: (sound), "tu" từ (word). Kept as terms when the text reads as unaccented Vietnamese, so "bo the
#: cua toi bi loi" keeps "the"; in English they stay stopwords.
_HOMOGRAPHS = frozenset({"the", "so", "am", "tu"})

#: Words whose final "s" is not a plural: an acronym the guides and the lexicon name as it is.
_KEEP_S = frozenset({"fsrs"})


def fold(text: str) -> str:
    """``text`` without its accents (``đ`` → ``d``), for terms that match however typed."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


#: The Vietnamese stopwords as typed without accents, minus the ones that are an English topic
#: once folded: "ai" (who) is AI, and "vì" (because) is VI, the language switch.
_VI_STOP_FOLDED = frozenset(fold(word) for word in _VI_STOP) - {"ai", "vi"}


class Tokenizer:
    """Cuts text into search terms (see the module docstring)."""

    #: Joins the two words of a pair term; a character no word contains.
    PAIR = "+"

    def words(self, text: str) -> list[str]:
        """A question's content words, in order: as typed (accents kept), no pairs."""
        return [typed for typed, _folded in self._split(text)]

    def terms(self, text: str) -> list[str]:
        """A question's words, then every adjacent pair of them (``auto+flip``)."""
        words = self.words(text)
        return words + self._pairs(words)

    def index_terms(self, text: str, *, pairs: bool = True) -> list[str]:
        """A guide's terms: every word folded and, where it has accents, as written; pairs too.

        What a passage is indexed under, so a question finds it whether it was typed with
        accents or without. Without ``pairs``, the words alone: source code holds so many
        distinct adjacent pairs that indexing them cost Omnia's code about 100 MB (ADR-069).
        """
        split = self._split(text)
        folded = [f for _typed, f in split]
        written = [typed for typed, _f in split]
        terms = folded + (self._pairs(folded) if pairs else [])
        if written != folded:
            terms += [t for t, f in split if t != f]
            if pairs:
                terms += [pair for pair in self._pairs(written) if fold(pair) != pair]
        return terms

    def folded_words(self, text: str) -> list[str]:
        """The content words, every one folded (a comparison that ignores accents)."""
        return [folded for _typed, folded in self._split(text)]

    def _split(self, text: str) -> list[tuple[str, str]]:
        """``(as typed, folded)`` for each content word, in order."""
        normal = unicodedata.normalize("NFKC", text or "").casefold()
        parts = [
            p for word in _WORD.findall(normal) for p in word.replace("_", " ").split()
        ]
        keep = _HOMOGRAPHS if self._vietnamese_unaccented(parts) else frozenset()
        found: list[tuple[str, str]] = []
        for part in parts:
            if part not in keep and self._is_stopword(part):
                continue
            folded = self._stem(fold(part))
            if len(folded) < 2 and not folded.isdigit():
                continue
            typed = folded if part == fold(part) else part
            found.append((typed, folded))
        return found

    def _pairs(self, words: list[str]) -> list[str]:
        return [f"{a}{self.PAIR}{b}" for a, b in pairwise(words)]

    @staticmethod
    def _vietnamese_unaccented(parts: list[str]) -> bool:
        """Whether the words are Vietnamese typed without accents (more of its function words
        than English ones, and no accent anywhere)."""
        if any(part != fold(part) for part in parts):
            return False
        vietnamese = sum(part in _VI_STOP_FOLDED for part in parts)
        english = sum(part in _EN_STOP and part not in _HOMOGRAPHS for part in parts)
        return vietnamese > english

    @staticmethod
    def _is_stopword(word: str) -> bool:
        if word in _EN_STOP or word in _VI_STOP:
            return True
        # Typed without accents: a Vietnamese function word, folded, is still one.
        return word == fold(word) and word in _VI_STOP_FOLDED

    @staticmethod
    def _stem(word: str) -> str:
        if (
            len(word) > 3
            and word.endswith("s")
            and not word.endswith(("ss", "us", "is"))
            and word.isascii()
            and word not in _KEEP_S
        ):
            return word[:-1]
        return word

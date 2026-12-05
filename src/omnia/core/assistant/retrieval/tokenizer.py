"""Text as search terms, the same way for a guide and a question, in English and Vietnamese.

The Assistant finds guide sections by their words (BM25, :mod:`.bm25`), so the guide and the
question must be cut into the SAME terms, whatever language and however typed:

* **NFKC, then casefold**: a full-width letter, a ligature and a capital read as the plain letter.
* **Stopwords go before accents are folded.** Folding first would make the Vietnamese "thẻ"
  (card) the English stopword "the", and every Vietnamese question about cards would lose its
  subject. A word typed without accents is also checked against the folded Vietnamese list, so
  "lam sao de bat" loses its function words as "làm sao để bật" does.
* **Accents folded** (``đ`` → ``d``): "thẻ" and "the" (typed without accents) meet; a Vietnamese
  question finds an English-only page through the protected terms it keeps in English.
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
        """The text's content words, folded, in order (no pairs)."""
        normal = unicodedata.normalize("NFKC", text or "").casefold()
        found: list[str] = []
        for word in _WORD.findall(normal):
            word = word.replace("_", " ").strip()
            for part in word.split():
                if self._is_stopword(part):
                    continue
                term = self._stem(fold(part))
                if len(term) > 1 or term.isdigit():
                    found.append(term)
        return found

    def terms(self, text: str) -> list[str]:
        """The text's content words, then every adjacent pair of them (``auto+flip``)."""
        words = self.words(text)
        pairs = [f"{a}{self.PAIR}{b}" for a, b in pairwise(words)]
        return words + pairs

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

"""Which written words are one word: British or American, short or long, digits or letters.

Pure: no ``aqt``/``anki``. What a learner types or says is right when it is the word asked, however
it is written. The cards of the samples compare the same way in JavaScript
(``docs/samples/shared/words/words.js``); one table of cases in the tests holds both together.

- ``american``: :class:`Spellings`, the British and the American way.
- ``written``: :class:`WrittenWord`, every way of writing a word that counts.
- ``matching``: :class:`WordMatch`, which words of a line were given, in order.
"""

from __future__ import annotations

from omnia.core.language.spelling.american import RULES, Spellings, american
from omnia.core.language.spelling.matching import WordMatch
from omnia.core.language.spelling.written import WrittenWord

__all__ = ["RULES", "Spellings", "WordMatch", "WrittenWord", "american"]

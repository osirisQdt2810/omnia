"""What counts as the same word, once for Python and once for the cards' JavaScript.

``core/language/spelling`` and ``docs/samples/shared/words/words.js`` are twins: both run these.
"""

from __future__ import annotations

#: ``(asked, given)`` that are one word.
SAME = (
    ("he's", "he's"),
    ("he's", "He\u2019s"),
    ("couldn't", "couldnt"),
    ("don't", "don\u2018t"),
    ("OK", "okay"),
    ("20", "twenty"),
    ("twenty-one", "21"),
    ("harbour", "harbor"),
    ("grey,", "gray"),
    ("towards", "Towards"),
    ("open-air", "openair"),
    ("caf\u00e9", "cafe"),
    ("it's", "its"),
    ("centre", "center"),
    ("organised", "organized"),
)
#: ``(asked, given)`` that are not.
OTHER = (
    ("bags", "bag"),
    ("a", "the"),
    ("their", "there"),
    ("filled", "filed"),
    ("devour", "devor"),
    ("two", "too"),
    ("121", "one"),
    ("is", ""),
)
#: ``(the line, what was given, which of its words were, whether there was more)``.
LINES = (
    ("He is here.", "he's here", [True, True, True], False),
    ("He's gone.", "he has gone", [True, True], False),
    ("I can't stay", "I can not stay", [True, True, True], False),
    ("a lamp post fell", "a lamppost fell", [True, True, True, True], False),
    ("the lamppost", "the lamp post", [True, True], False),
    ("When is lunch served?", "when is served", [True, True, False, True], False),
    ("Fine \u2014 go", "fine go now", [True, None, True], True),
    ("I'm 20 & <b>free</b>.", "i am twenty b free b", [True, True, None, True], False),
    ("on and on we go", "on we go", [True, False, False, True, True], False),
    ("Hello", "", [False], False),
    ("Hello", "bye", [False], True),
)

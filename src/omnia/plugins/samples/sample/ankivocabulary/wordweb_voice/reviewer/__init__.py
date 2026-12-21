"""Answer wordweb by voice's reviewer glue: the walk, its grade, what the page is told.

Modules:

- ``walker``: :class:`WordwebReviewer`, the claim, the walk through the blanks, the flip (glue).
- ``grader``: :class:`WordwebGrader`, the card's grade from its blanks, and its words.
- ``page``: :class:`WordwebPage`, what the page is handed and told (pure).
"""

from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer.walker import (
    WordwebReviewer,
)

__all__ = ["WordwebReviewer"]

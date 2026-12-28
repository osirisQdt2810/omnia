"""The Add tapes window.

- ``window``: :class:`AddTapesWindow`, its steps and the work between them.
- ``decks``: :class:`DeckForm`, the deck whose notes become tapes, and what is in it.
- ``doubts``: :class:`DoubtSheet`, the lines the sound says otherwise, and which are corrected.
- ``look``: :func:`notebook`, the cassette player and the notebook of the sample's own cards.
- ``web/``: the page's steps, and the two fonts of the cards.
"""

from __future__ import annotations

from omnia.gui.samples.sample.dictation_notebook.add_tapes.window import AddTapesWindow

__all__ = ["AddTapesWindow"]

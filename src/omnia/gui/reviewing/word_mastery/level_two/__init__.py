"""The settings page's Level 2: what a save writes and the live preview.

``edit`` reads a card template's Level 2 as the page posts it (:class:`LevelTwoEdit`);
``preview`` shows one note's items per target and plays their sounds
(:class:`ItemPreview`). Pure but for playing a sound.
"""

from omnia.gui.reviewing.word_mastery.level_two.edit import LevelTwoEdit
from omnia.gui.reviewing.word_mastery.level_two.preview import ItemPreview

__all__ = ["ItemPreview", "LevelTwoEdit"]

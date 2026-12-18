"""The settings page's Level 2: what a save writes, a custom rule's check, the live preview.

``edit`` reads a card template's Level 2 as the page posts it (:class:`LevelTwoEdit`);
``rules`` checks a target's custom rule on real notes and stores a Python one
(:class:`RuleCheck`); ``preview`` shows one note's items per target and plays their sounds
(:class:`ItemPreview`). Pure but for playing a sound.
"""

from omnia.gui.reviewing.word_mastery.level_two.edit import LevelTwoEdit
from omnia.gui.reviewing.word_mastery.level_two.preview import ItemPreview
from omnia.gui.reviewing.word_mastery.level_two.rules import SKELETONS, RuleCheck

__all__ = ["SKELETONS", "ItemPreview", "LevelTwoEdit", "RuleCheck"]

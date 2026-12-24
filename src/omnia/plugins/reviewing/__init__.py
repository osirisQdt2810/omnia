"""The Reviewing section's plugins: what happens while a card is reviewed.

Auto Flip, Audio Speed, Voice Answer and Memory Stages (``memory_stage``), and Word Sound
(``word_sound``), which gives card templates the sound of a word.
"""

from omnia.core.components.sections import Section, register_section


@register_section
class ReviewingSection(Section):
    """The "Reviewing" section of the settings window."""

    group = "Reviewing"
    facilities = ("word_sound",)

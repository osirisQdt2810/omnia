"""The General section: what belongs to no other section. Today only Word Lookup, the clippers'
loopback service, which has no card.
"""

from omnia.core.components.sections import Section, register_section


@register_section
class GeneralSection(Section):
    """The "General" section of the settings window."""

    group = "General"
    facilities = ("word_lookup",)

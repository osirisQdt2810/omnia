"""The AI section's plugins (Phrase Check); the folder is deliberately not named ``ai``.

Smart Notes belongs to this section too, by its ``group``, but stays at ``plugins/intelligence/smart_notes``:
its config and engine are the user-tool import surface (ADR-039).
"""

from omnia.core.components.sections import Section, register_section


@register_section
class IntelligenceSection(Section):
    """The "AI" section of the settings window."""

    group = "AI"

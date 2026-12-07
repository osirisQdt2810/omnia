"""The Editing section's plugins: keeping notes and fields tidy (Note Maintenance)."""

from omnia.core.components.sections import Section, register_section


@register_section
class EditingSection(Section):
    """The "Editing" section of the settings window."""

    group = "Editing"

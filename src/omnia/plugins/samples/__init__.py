"""The Samples & study section: the Sample Library, which hosts the samples' features."""

from omnia.core.components.sections import Section, register_section


@register_section
class SamplesSection(Section):
    """The "Samples & study" section of the settings window."""

    group = "Samples & study"
    facilities = ("sample_library",)

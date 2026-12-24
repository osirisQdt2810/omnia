"""Word Sound: a card template of any note type asks Omnia for the sound of a word or phrase.

A 🔊 beside a word that has no audio field: the template asks (a ``pycmd``), Omnia answers with
the media file every word's sound is kept in, making it with the default voice when it is
missing, and the template plays it. Always on, with nothing to set (a :class:`SectionFacility`).

:mod:`.saying` holds the ``say`` op and what it needs of Anki.
"""

from __future__ import annotations

from omnia.core.components.sections import SectionFacility
from omnia.core.language.i18n import Text
from omnia.core.plugin import PluginContext
from omnia.core.registry import register
from omnia.plugins.reviewing.word_sound.config import WordSoundSettings
from omnia.plugins.reviewing.word_sound.saying import CardBridge, WordSayer


@register("word_sound")
class WordSoundFacility(SectionFacility):
    """Gives card templates the sound of a word or phrase."""

    name = "Word Sound"
    description = Text(
        "Let a card play the sound of any word on it.",
        "Cho thẻ phát âm thanh của bất kỳ từ nào trên thẻ.",
    )
    group = "Reviewing"
    order = 60
    config_model = WordSoundSettings

    def on_enable(self, ctx: PluginContext) -> None:
        sayer = WordSayer(lambda: ctx.providers, CardBridge())
        ctx.web.add_handler(self.id, "say", sayer.say)

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)

"""A setting a sample feature leans on that belongs to another feature: :class:`SettingElsewhere`.

Idea by Idea times an idea by Auto Flip's seconds and hears it by Voice Answer's rules. Nothing is
set twice, so its own form cannot offer them; it names them instead
(:attr:`~omnia.plugins.samples.sample.feature.SampleFeature.elsewhere`), and its settings list each
one with its value on the note type and the way to the one place it is changed. Declared as data:
a new feature, or a new setting, needs no code of its own.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The owner of Omnia's default models (AI settings): a key is then a kind of model.
DEFAULT_MODELS = "ai"
#: The kinds of model a feature may lean on the default of.
MODEL_KINDS = ("text", "stt", "tts")


@dataclass(frozen=True)
class SettingElsewhere:
    """One setting of another feature.

    Attributes:
        owner: The id of the feature it belongs to, or :data:`DEFAULT_MODELS`.
        key: Its key there, or the kind of model.
        here: What it does for the feature that leans on it, in a few words (a ``Text``).
        name: What it is called here, for a model kind; a setting keeps its own title.
        by_card: Whether each card may have its own; False: the note type's is the one used.
    """

    owner: str
    key: str
    here: str
    name: str = ""
    by_card: bool = True

    @property
    def id(self) -> str:
        """What a sample's declaration calls it (``unused``): ``"voice_answer.mode"``."""
        return f"{self.owner}.{self.key}"

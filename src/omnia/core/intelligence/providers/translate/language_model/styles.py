"""Which prompt style a model gets (:class:`PromptStyles`): by its id, the first match wins."""

from __future__ import annotations

from collections.abc import Sequence

from omnia.core.intelligence.providers.translate.language_model.general import (
    GeneralStyle,
)
from omnia.core.intelligence.providers.translate.language_model.hunyuan import (
    HunyuanStyle,
)
from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    PromptStyle,
)
from omnia.core.intelligence.providers.translate.language_model.translate_gemma import (
    TranslateGemmaStyle,
)


class PromptStyles:
    """The families of models made only for translation, and the style of every other model."""

    _FAMILIES: Sequence[PromptStyle] = (HunyuanStyle(), TranslateGemmaStyle())
    _GENERAL: PromptStyle = GeneralStyle()

    @classmethod
    def of(cls, model: str) -> PromptStyle:
        """The style ``model`` is asked in; the general one when its id names no family."""
        return next(
            (style.of(model) for style in cls._FAMILIES if style.serves(model)),
            cls._GENERAL,
        )

    @classmethod
    def only_translates(cls, model: str) -> bool:
        """Whether ``model``'s id is one of a model made only for translation."""
        return cls.of(model) is not cls._GENERAL

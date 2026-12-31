"""Translating with a language model: any LLM provider, asked in the way its model expects.

- ``translator``: :class:`LanguageModelTranslator`, the provider;
- ``prompt_style``: :class:`PromptStyle`, how one family of models is asked, with what it is
  handed (:class:`TranslationRequest`) and gives back (:class:`Prompt`);
- ``styles``: :class:`PromptStyles`, which style a model id gets;
- ``reply``: :class:`ReplyCleaner`, the translation out of what the model wrote;
- ``text_fence``: :class:`TextFence`, the markers a text to translate stands between.

One subpackage per style: ``general`` (any chat model), ``hunyuan`` and ``translate_gemma`` (models
made only for translation, each with its own published wording).
"""

from __future__ import annotations

from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    Prompt,
    PromptStyle,
    TranslationRequest,
)
from omnia.core.intelligence.providers.translate.language_model.reply import (
    ReplyCleaner,
)
from omnia.core.intelligence.providers.translate.language_model.styles import (
    PromptStyles,
)
from omnia.core.intelligence.providers.translate.language_model.text_fence import (
    TextFence,
)
from omnia.core.intelligence.providers.translate.language_model.translator import (
    LanguageModelTranslator,
)

__all__ = [
    "LanguageModelTranslator",
    "Prompt",
    "PromptStyle",
    "PromptStyles",
    "ReplyCleaner",
    "TextFence",
    "TranslationRequest",
]

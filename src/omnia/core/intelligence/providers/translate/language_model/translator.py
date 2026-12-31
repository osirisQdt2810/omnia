"""Translating with any language model (:class:`LanguageModelTranslator`)."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.provider import LLMProvider
from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    TranslationRequest,
)
from omnia.core.intelligence.providers.translate.language_model.reply import (
    ReplyCleaner,
)
from omnia.core.intelligence.providers.translate.language_model.styles import (
    PromptStyles,
)
from omnia.core.intelligence.providers.translate.provider import (
    Translation,
    TranslationProvider,
)
from omnia.core.intelligence.providers.translate.source_language import SourceLanguage
from omnia.core.language.i18n import Text

#: Low: the same sentence should read the same on Tuesday as it did on Monday.
TEMPERATURE = 0.2

_EMPTY = Text(
    "The model answered with no translation. Try again, or choose another model.",
    "Model trả lời mà không có bản dịch. Hãy thử lại, hoặc chọn model khác.",
)


class LanguageModelTranslator(TranslationProvider):
    """An :class:`LLMProvider` asked to translate, in the wording its model was made for.

    Args:
        llm: The provider that answers, its model already fixed.
        model: That model's id: it decides the wording (:class:`PromptStyles`).
    """

    name = "language_model"

    def __init__(self, llm: LLMProvider, model: str = "") -> None:
        self._llm = llm
        self.model = model

    def translate(
        self, text: str, target: str, source: str = "", *, instructions: str = ""
    ) -> Translation:
        """Return ``text`` in ``target``, asking the model once.

        Raises:
            ProviderError: The call failed, or the reply holds no translation.
        """
        source = source or SourceLanguage.of(text)
        prompt = PromptStyles.of(self.model).prompt(
            TranslationRequest(text, target, source, instructions.strip())
        )
        reply = self._llm.generate_text(
            prompt.user, system=prompt.system or None, temperature=TEMPERATURE
        )
        translated = ReplyCleaner(text).clean(reply)
        if not translated:
            raise ProviderError(_EMPTY)
        return Translation(translated, source)

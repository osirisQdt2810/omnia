"""The wording of the Hunyuan translation models' card (:class:`HunyuanStyle`)."""

from __future__ import annotations

import re

from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    Prompt,
    PromptStyle,
    TranslationRequest,
)


class HunyuanStyle(PromptStyle):
    """One user message, word for word as the model card has it, and no system message.

    The card has no place for the learner's instructions, so they are left out. It also gives a
    Chinese wording for pairs with Chinese in them; its own example uses this one for them too.
    """

    MODELS = re.compile(r"hy-mt|hunyuan-mt")

    def prompt(self, request: TranslationRequest) -> Prompt:
        """The card's sentence, a blank line, then the text."""
        return Prompt(
            f"Translate the following segment into {request.target}, without additional "
            f"explanation.\n\n{request.text}"
        )

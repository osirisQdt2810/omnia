"""The general wording (:class:`GeneralStyle`)."""

from __future__ import annotations

from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    Prompt,
    PromptStyle,
    TranslationRequest,
)
from omnia.core.intelligence.providers.translate.language_model.text_fence import (
    TextFence,
)


class GeneralStyle(PromptStyle):
    """Any chat model: told what to do, and that the text is only data."""

    def serves(self, model: str) -> bool:
        """Every model: this is the style of one no family claims."""
        return True

    def prompt(self, request: TranslationRequest) -> Prompt:
        """The rules as the system message, the text between markers as the user's."""
        rules = [
            f"You are a translator. Translate the user's text into {request.target}.",
            "Reply with the translation only: no comment, no label, no quotation marks added.",
            "Keep the line breaks, names, numbers, links and code as they are.",
            TextFence.RULE,
        ]
        if request.instructions:
            rules.append(f"The reader also asks: {request.instructions}")
        return Prompt(
            user="\n".join(TextFence.around(TextFence.clean(request.text))),
            system="\n".join(rules),
        )

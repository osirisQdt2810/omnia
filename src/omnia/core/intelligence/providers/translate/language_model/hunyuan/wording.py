"""The wording of the Hunyuan translation models' card (:class:`HunyuanStyle`)."""

from __future__ import annotations

import re

from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    Prompt,
    PromptStyle,
    TranslationRequest,
)


class HunyuanStyle(PromptStyle):
    """One user message, word for word as each generation's card has it, and no system message.

    The first ones (Hunyuan-MT, HY-MT1.5) have no place for the learner's instructions, so they are
    left out; from Hy-MT2 on they are a task of their own. The cards also give a Chinese wording
    for pairs with Chinese in them; their own examples use the English one for them too.
    """

    MODELS = re.compile(r"hy-mt|hunyuan-mt")
    #: The generations with one wording for a plain translation and one for the learner's wishes.
    _LATER = re.compile(r"hy-mt[2-9]")

    def __init__(self, model: str = "") -> None:
        self._later = self._LATER.search(model.lower()) is not None

    def of(self, model: str) -> PromptStyle:
        """The style worded for ``model``'s generation."""
        return HunyuanStyle(model)

    def prompt(self, request: TranslationRequest) -> Prompt:
        """The card's sentence, a blank line, then the text."""
        if not self._later:
            return Prompt(
                f"Translate the following segment into {request.target}, without additional "
                f"explanation.\n\n{request.text}"
            )
        if not request.instructions:
            return Prompt(
                f"Translate the following text into {request.target}. Note that you should only "
                "output the translated result without any additional explanation:\n\n"
                f"{request.text}"
            )
        return Prompt(
            f"[Source Text]\n{request.text}\n\n[Translation Tasks]\n"
            f"1. {request.instructions}\n"
            f"2. Translate the [Source Text] into {request.target}."
        )

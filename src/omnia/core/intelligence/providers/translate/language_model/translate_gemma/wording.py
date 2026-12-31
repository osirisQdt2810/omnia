"""TranslateGemma's published wording (:class:`TranslateGemmaStyle`)."""

from __future__ import annotations

import re

from omnia.core.intelligence.providers.translate.language_model.prompt_style import (
    Prompt,
    PromptStyle,
    TranslationRequest,
)
from omnia.core.language.names import LANGUAGE_NAMES


class TranslateGemmaStyle(PromptStyle):
    """One user message naming both languages with their codes, and no system message.

    The wording is the published prompt guide's, two blank lines before the text included. It
    has no place for the learner's instructions, so they are left out. A source language that
    cannot be told is left out too, which the guide does not cover.

    ponytail: plain text only -- a server that applies the model's own chat template wants
    structured content (the two codes beside the text) and refuses this; send that shape when
    such a server has to be supported.
    """

    MODELS = re.compile(r"translate-?gemma")

    def prompt(self, request: TranslationRequest) -> Prompt:
        """The guide's two sentences, two blank lines, then the text."""
        source, target = request.source, request.target
        from_source = f"{self._coded(source)} to " if source else ""
        original = f"original {source} text" if source else "original text"
        following = f"following {source} text" if source else "following text"
        return Prompt(
            f"You are a professional {from_source}{self._coded(target)} translator. Your goal "
            f"is to accurately convey the meaning and nuances of the {original} while adhering "
            f"to {target} grammar, vocabulary, and cultural sensitivities.\n"
            f"Produce only the {target} translation, without any additional explanations or "
            f"commentary. Please translate the {following} into {target}:\n\n\n{request.text}"
        )

    @staticmethod
    def _coded(name: str) -> str:
        """``"Vietnamese (vi)"``; the bare name for a language with no code here."""
        code = LANGUAGE_NAMES.code_of(name)
        return f"{name} ({code})" if code else name

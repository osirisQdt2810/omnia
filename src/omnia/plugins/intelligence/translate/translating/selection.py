"""Translating what was selected (:class:`SelectionTranslator`).

A failure is reported and never remembered, and a model that answered is never asked again:
sampling twice on a poor answer is two charges and a coin flip.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.answers import AnswerCache
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.translate import (
    Translation,
    TranslationProvider,
)
from omnia.core.language.i18n import Text, text_of
from omnia.plugins.intelligence.translate.translating.question import (
    TranslationQuestion,
)

logger = get_logger("translate")

#: The longest selection accepted: a page. The clippers' route holds them to the same number.
MAX_CHARACTERS = 5000


class TranslateError(RuntimeError):
    """A translation that could not be made, with a reason a person can act on.

    ``user_facing`` is the contract with ``word_lookup``, which serves this over HTTP and may not
    import it (ADR-019): it marks the message as one written for a person. Anything without it
    is an internal detail, answered with a flat 500.
    """

    user_facing = True


class SelectionTranslator:
    """Translates one selection, asking the model only when the answer is not already known.

    Args:
        providers: The provider hub as Translate sees it (``translator()``, ``preset_choice()``),
            asked per request: a model changed in settings applies to the next selection.
        cache: Where translations are remembered.
        instructions: The learner's own wishes, handed to the model with the text.
    """

    def __init__(
        self, providers: Any, cache: AnswerCache, *, instructions: str = ""
    ) -> None:
        self._providers = providers
        self._cache = cache
        self._instructions = instructions.strip()

    def translate(
        self, text: str, target: str, *, refresh: bool = False
    ) -> Translation:
        """Translate ``text`` into ``target``.

        Args:
            text: Exactly what was selected.
            target: The language's English name; one Omnia does not know is passed on as it is.
            refresh: Ask again even if the answer is remembered.

        Raises:
            TranslateError: Nothing is selected, it is too long, or the model failed.
        """
        selection = self._checked(text)
        translator = self._translator()
        question = TranslationQuestion(
            text=selection,
            target=target,
            model=f"{self._providers.preset_choice('translate').provider}/{translator.model}",
            instructions=self._instructions,
        )
        if not refresh:
            remembered = self._cache.get(question)
            if remembered is not None and remembered.payload.get("translation"):
                logger.debug("translate: answered from the cache")
                return Translation(
                    str(remembered.payload["translation"]),
                    str(remembered.payload.get("source") or ""),
                )
        translation = self._ask(translator, selection, target)
        self._cache.put(
            question, {"translation": translation.text, "source": translation.source}
        )
        return translation

    @staticmethod
    def _checked(text: str) -> str:
        selection = (text or "").strip()
        if not selection:
            raise TranslateError(
                Text(
                    "There is nothing selected to translate.",
                    "Chưa chọn gì để dịch.",
                )
            )
        if len(selection) > MAX_CHARACTERS:
            raise TranslateError(
                Text(
                    "That is too long to translate at once — {count} characters, and the "
                    "limit is {limit}. Select a shorter part.",
                    "Đoạn này quá dài để dịch một lần — {count} ký tự, giới hạn là "
                    "{limit}. Hãy chọn một phần ngắn hơn.",
                ).format(count=f"{len(selection):,}", limit=f"{MAX_CHARACTERS:,}")
            )
        return selection

    def _translator(self) -> TranslationProvider:
        try:
            translator: TranslationProvider = self._providers.translator()
        except ProviderError as exc:
            raise TranslateError(self._reason(exc)) from exc
        return translator

    def _ask(
        self, translator: TranslationProvider, text: str, target: str
    ) -> Translation:
        try:
            return translator.translate(text, target, instructions=self._instructions)
        except ProviderError as exc:
            raise TranslateError(self._reason(exc)) from exc
        except Exception as exc:
            logger.exception("translate: the model call failed")
            raise TranslateError(
                Text(
                    "Something went wrong asking the model — see the Omnia log.",
                    "Có lỗi khi hỏi model — xem log của Omnia.",
                )
            ) from exc

    @staticmethod
    def _reason(exc: ProviderError) -> Text:
        """The provider's own words, which tell a wrong key from an empty account."""
        detail = text_of(exc).strip()
        if not detail:
            return Text(
                "Could not reach the translation model. Check Tools → Omnia → AI → Settings.",
                "Không kết nối được tới model dịch. Hãy kiểm tra Tools → Omnia → AI → "
                "Cài đặt.",
            )
        return Text(
            "Could not translate that — {detail}", "Không dịch được — {detail}"
        ).format(detail=text_of(exc))

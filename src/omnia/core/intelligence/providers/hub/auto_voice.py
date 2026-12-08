"""The Auto-detect voice map: one ``"provider:voice"`` per language (:class:`AutoVoiceMap`)."""

from __future__ import annotations

from collections.abc import Mapping

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text

_NO_AUTO_VOICE = Text(
    "No Auto-detect voice set for language {lang} — configure it in "
    "Sound → Auto-detect voices.",
    "Chưa đặt giọng tự nhận diện cho ngôn ngữ {lang} — hãy thiết lập trong "
    "Âm thanh → Giọng tự nhận diện.",
)


def split_provider_voice(value: str) -> tuple[str, str]:
    """Split a ``"provider:voice"`` Auto-detect mapping into its parts.

    Splits on the FIRST ``":"`` so a voice id that itself contains a colon stays intact.

    Args:
        value: A ``"<provider>:<voice>"`` string from ``[tts.auto_voices]``.

    Returns:
        ``(provider, voice)``; both empty for a blank value, ``voice`` empty when no colon.
    """
    provider, sep, voice = value.partition(":")
    if not sep:
        return value, ""
    return provider, voice


class AutoVoiceMap:
    """``[tts.auto_voices]``: the voice an Auto-detect field speaks a language in.

    Args:
        mapping: ``{language code: "provider:voice"}``.
    """

    def __init__(self, mapping: Mapping[str, str]) -> None:
        self._mapping = mapping

    def languages(self) -> list[str]:
        """The languages that have a voice, sorted: a mapping with no provider speaks none."""
        return sorted(
            lang
            for lang, value in self._mapping.items()
            if split_provider_voice(value)[0]
        )

    def resolve(self, lang: str, *, reason: object = "") -> tuple[str, str]:
        """Resolve the Auto-detect ``(provider, voice)`` for a language code.

        Looks ``lang`` up in the map and splits the stored ``"provider:voice"``
        string. This is the SOLE source of truth for an Auto-detect field's voice — it never
        consults the catalog or any fetched/cached voice list, so a saved mapping works even on
        a machine that never refreshed voices.

        Args:
            lang: The detected ISO 639-1 language code.
            reason: Why detection produced no code, when that is what happened. Quoted verbatim
                in the error — a caller that swallowed the provider's own message is the only
                thing that knows it, and without it the user is told to configure something
                they already configured.

        Returns:
            ``(provider, voice)`` for ``lang``.

        Raises:
            ProviderError: When ``lang`` has no Auto-detect voice configured.
        """
        mapping = self._mapping
        lang = (lang or "").strip()
        if not lang:
            # The language could not be detected at all — no LLM configured, a provider error,
            # or nothing to detect from. Blaming the Auto-detect map for language '' (which is
            # what this used to do) points the user at the wrong setting entirely.
            if len(mapping) == 1:
                # Exactly one Auto-detect voice is configured, so there is nothing to choose
                # between: use it rather than fail over a detection that was only advisory.
                value = next(iter(mapping.values()))
            else:
                detail = (
                    Text(
                        " Detection failed with: {reason}.",
                        " Lỗi khi nhận diện: {reason}.",
                    ).format(reason=reason)
                    if reason
                    else ""
                )
                raise ProviderError(
                    Text(
                        "Could not detect the language of the text, so no Auto-detect voice "
                        "could be chosen.{detail} Pin a voice on the field, set the field's "
                        "Language, or make sure a text provider is configured for language "
                        "detection.",
                        "Không nhận diện được ngôn ngữ của văn bản nên không chọn được giọng "
                        "tự nhận diện.{detail} Hãy ghim một giọng cho field, đặt Ngôn ngữ cho "
                        "field, hoặc bảo đảm đã cấu hình một nhà cung cấp văn bản để nhận diện "
                        "ngôn ngữ.",
                    ).format(detail=detail)
                )
        else:
            value = mapping.get(lang, "")
        # A present mapping resolves; the voice MAY be empty for a language-only provider (e.g.
        # "google_translate:"), which synthesizes from the language directly.
        if not value or not split_provider_voice(value)[0]:
            raise ProviderError(_NO_AUTO_VOICE.format(lang=repr(lang)))
        provider, voice = split_provider_voice(value)
        return provider, voice

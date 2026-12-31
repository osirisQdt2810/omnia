"""Translate: a selection, in the reader's own language.

Reached only from the clippers: a selection in a browser or on the desktop, through the loopback
service ``word_lookup`` already runs, which finds :data:`TRANSLATE_SERVICE` by name (ADR-019).
Which language it is translated into is the clipper's own setting, sent with each request.

What translates is Omnia's own provider kind (``core/intelligence/providers/translate``, ADR-176):
any language model, or one made only for translation. Its parts: :mod:`.translating` (pure: the
limits, the cache, the call), :mod:`.config` (the settings model). This module is the plugin and
the service it publishes.
"""

from __future__ import annotations

from typing import Any, Optional

# Aliased: ``services`` alone would read as a part of this plugin.
from omnia.core.components import services as core_services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.answers import AnswerCache, AnswerFile
from omnia.core.intelligence.providers.presets import AINeed
from omnia.core.language.i18n import Text
from omnia.core.language.names import LANGUAGE_NAMES
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.intelligence.translate.config import TranslateSettings
from omnia.plugins.intelligence.translate.translating import (
    STORE_FILENAME,
    SelectionTranslator,
    TranslateError,
)

logger = get_logger("translate")

#: ``(text, target, refresh) -> payload``: what ``word_lookup`` answers a clipper with.
TRANSLATE_SERVICE = "translate.translate"

#: What a clipper that names no language gets: the clippers' own default.
_DEFAULT_TARGET = "Vietnamese"


@register("translate")
class TranslatePlugin(FeaturePlugin):
    """Translates a selection a clipper sent."""

    name = "Translate"
    description = Text(
        "Read a selection in your own language, from the clippers.",
        "Đọc phần bạn chọn bằng ngôn ngữ của bạn, từ các clipper.",
    )
    group = "AI"
    tooltip = Text(
        "**What it is**\n"
        "- A translator for the text you select in a browser or on the desktop, through "
        "the Omnia clippers.\n"
        "\n"
        "**What it does**\n"
        "- Select some text and press the clipper's **Translate** button: a panel shows "
        "the translation, and **Copy** takes it.\n"
        "- Each clipper has its own language, Vietnamese until you change it. The panel "
        "can switch to another one.\n"
        "- A translation is remembered on this computer, so asking again is free.\n"
        "\n"
        "**Example**\n"
        "- *It slipped my mind.* reads *Tôi quên mất.*\n"
        "\n"
        "**Tips**\n"
        "- Uses Omnia's text model. A model made only for translation, on a server of "
        "your own, can be chosen in **Model**.",
        "**Đây là gì**\n"
        "- Dịch đoạn chữ bạn chọn trên trình duyệt hoặc trên máy tính, qua các clipper "
        "của Omnia.\n"
        "\n"
        "**Tác dụng**\n"
        "- Chọn một đoạn chữ rồi bấm nút **Translate** của clipper: một khung hiện bản "
        "dịch, và **Copy** sao chép nó.\n"
        "- Mỗi clipper có ngôn ngữ riêng, là tiếng Việt cho tới khi bạn đổi. Ngay trong "
        "khung cũng đổi được sang ngôn ngữ khác.\n"
        "- Bản dịch được nhớ trên máy này, nên hỏi lại không tốn gì.\n"
        "\n"
        "**Ví dụ**\n"
        "- *It slipped my mind.* thành *Tôi quên mất.*\n"
        "\n"
        "**Mẹo**\n"
        "- Dùng model văn bản của Omnia. Ở **Model**, bạn có thể chọn một model chuyên "
        "để dịch trên server của bạn.",
    )
    usage = Text(
        "Set up a text model in AI → Settings, then select a text and click a clipper's "
        "Translate button.",
        "Thiết lập model văn bản trong AI → Cài đặt, rồi bôi đen một đoạn chữ và nhấn nút "
        "Translate của clipper.",
    )
    guide = "translate"
    order = 65
    config_model = TranslateSettings
    ai_needs = (
        AINeed(
            "translate",
            Text("Translates what you select.", "Dịch phần bạn chọn."),
            before="instructions",
        ),
    )

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        core_services.provide(TRANSLATE_SERVICE, self._translate)
        logger.info("translate: ready")

    def on_disable(self, _ctx: PluginContext) -> None:
        core_services.revoke(TRANSLATE_SERVICE)
        self._ctx = None

    def _translate(
        self, text: str, target: str = "", refresh: bool = False
    ) -> dict[str, str]:
        """Translate ``text`` and return what a clipper draws.

        Returns:
            ``{"text", "translation", "target", "source"}``: what was translated, the
            translation, and the two languages' English names (``source`` may be ``""``).

        Raises:
            TranslateError: With a sentence the clipper shows as it is.
        """
        ctx = self._ctx
        if ctx is None:
            raise TranslateError(
                Text("Translate is not running.", "Translate chưa chạy.")
            )
        language = LANGUAGE_NAMES.name_of(
            " ".join((target or "").split()), _DEFAULT_TARGET
        )
        # On the HTTP worker thread: the file, never the collection (answers/store.py).
        store = AnswerFile(ctx.paths.user_files_dir / STORE_FILENAME)
        translation = SelectionTranslator(
            ctx.providers,
            AnswerCache(store.read, store.write),
            instructions=self._settings(ctx).instructions,
        ).translate(text, language, refresh=bool(refresh))
        return {
            "text": text.strip(),
            "translation": translation.text,
            "target": language,
            "source": translation.source,
        }

    def _settings(self, ctx: PluginContext) -> TranslateSettings:
        """The settings as stored now, so a change applies to the next selection."""
        try:
            current = ctx.config.feature_settings(self.id)
        except Exception:
            # Boundary: a section that cannot be read costs the instructions, not the answer.
            logger.exception("translate: could not read the settings")
            current = None
        return (
            current if isinstance(current, TranslateSettings) else TranslateSettings()
        )

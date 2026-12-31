"""Settings for Translate.

One setting. The language a selection is translated into belongs to each clipper, in its own
settings, and the model is chosen in the pane's "Model" row (``AINeed``, stored in
``[ai_presets]``).
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text


class TranslateSettings(PersistedModel):
    """What the learner asks of every translation."""

    instructions: str = Field(
        default="",
        title=Text("Instructions for every translation", "Yêu cầu cho mọi bản dịch"),
        description=Help(
            what=Text(
                "What every translation should follow, in your own words.",
                "Điều mọi bản dịch nên theo, viết bằng lời của bạn.",
            ),
            why=Text(
                "A translation can be right and still not be how you would say it.",
                "Bản dịch có thể đúng mà vẫn không phải cách bạn hay nói.",
            ),
            example=Text(
                "“Use southern Vietnamese words” or “keep technical terms in English”.",
                "“Dùng từ miền Nam” hoặc “giữ thuật ngữ bằng tiếng Anh”.",
            ),
            details=Text("Empty: nothing is asked.", "Để trống: không yêu cầu gì."),
            watch_out=Text(
                "Some models made only for translation do not read it: HY-MT1.5, TranslateGemma.",
                "Vài model chuyên để dịch không đọc phần này: HY-MT1.5, TranslateGemma.",
            ),
        ),
    )

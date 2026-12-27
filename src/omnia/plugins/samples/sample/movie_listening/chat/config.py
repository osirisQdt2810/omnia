"""Scene Chat's settings: who starts, how the learner is corrected, and with which model.

``[scene_chat] note_types`` holds one entry per note type. The panel, its microphone and its width
are the Assistant's.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Help, Text

#: Who starts.
ASSISTANT, LEARNER = "assistant", "learner"
#: When what the learner said is said better.
EACH, ASKED = "each", "asked"
#: The language of hints and corrections, and the name a model knows it by.
ENGLISH, VIETNAMESE = "en", "vi"
_NAMES = {ENGLISH: "English", VIETNAMESE: "Vietnamese"}


class SceneChatNoteType(PersistedModel):
    """One entry of ``[scene_chat] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Chat about a scene", "Trò chuyện về cảnh phim"),
        description=Help(
            what=Text(
                "The card has a mode Chat: the Assistant asks about the scene, and you answer "
                "in English, by voice or by typing.",
                "Thẻ có chế độ Chat: Trợ lý hỏi về cảnh, bạn trả lời bằng tiếng Anh, nói hoặc "
                "gõ.",
            ),
            why=Text(
                "Telling a scene in your own words is the step after understanding it.",
                "Kể lại một cảnh bằng lời của mình là bước tiếp theo sau khi đã hiểu nó.",
            ),
            watch_out=Text(
                "Your words and the scene's lines are sent to the model. Nothing of the chat "
                "is kept.",
                "Lời của bạn và lời thoại của cảnh được gửi tới model. Không có gì trong cuộc "
                "trò chuyện được lưu lại.",
            ),
        ),
    )
    starts: str = Field(
        ASSISTANT,
        requires="enabled",
        choices=(ASSISTANT, LEARNER),
        choice_labels={
            ASSISTANT: Text("The Assistant asks", "Trợ lý hỏi trước"),
            LEARNER: Text("I start", "Tôi nói trước"),
        },
        title=Text("Who starts the chat", "Ai bắt đầu"),
        description=Help(
            what=Text(
                "With a question about the scene, or with whatever you want to say.",
                "Bằng một câu hỏi về cảnh, hoặc bằng điều bạn muốn nói.",
            ),
            why=Text(
                "Start yourself when you would rather tell the scene first.",
                "Tự bắt đầu khi bạn muốn kể lại cảnh trước.",
            ),
        ),
    )
    corrects: str = Field(
        EACH,
        requires="enabled",
        choices=(EACH, ASKED),
        choice_labels={
            EACH: Text("Each answer", "Mỗi câu"),
            ASKED: Text("When I ask", "Khi tôi nhờ"),
        },
        title=Text("Correct my English", "Sửa tiếng Anh của tôi"),
        description=Help(
            what=Text(
                "What you said, said better, on one line before the next question.",
                "Câu bạn vừa nói, viết lại hay hơn, ở một dòng trước câu hỏi kế tiếp.",
            ),
            why=Text(
                "“When I ask” keeps the talk going without a stop.",
                "“Khi tôi nhờ” giúp cuộc trò chuyện không bị ngắt.",
            ),
        ),
    )
    help_in: str = Field(
        ENGLISH,
        requires="enabled",
        choices=(ENGLISH, VIETNAMESE),
        choice_labels={
            ENGLISH: Text("English", "Tiếng Anh"),
            VIETNAMESE: Text("Vietnamese", "Tiếng Việt"),
        },
        title=Text("Hints and corrections in", "Gợi ý và phần sửa bằng"),
        description=Help(
            what=Text(
                "The language a hint and the reason for a correction are written in.",
                "Ngôn ngữ của phần gợi ý và lý do sửa.",
            ),
            why=Text(
                "Vietnamese leaves nothing unclear; English keeps you thinking in English.",
                "Tiếng Việt thì không sợ hiểu nhầm; tiếng Anh thì bạn tiếp tục nghĩ bằng tiếng "
                "Anh.",
            ),
        ),
    )
    aloud: bool = Field(
        False,
        requires="enabled",
        title=Text("Read its answers aloud", "Đọc câu trả lời thành tiếng"),
        description=Help(
            what=Text(
                "A voice reads each answer as it comes, without the corrected sentence.",
                "Một giọng đọc từng câu trả lời ngay khi có, không đọc phần câu đã sửa.",
            ),
            why=Text(
                "It is then a talk you can have without reading.",
                "Khi đó bạn có thể trò chuyện mà không cần đọc.",
            ),
        ),
    )
    voice_model: str = Field(
        "",
        requires="aloud",
        renders_as="model_source",
        model_kind="tts",
        provider_key="voice_provider",
        mode_key="voice_mode",
        voice_key="voice",
        offers_default=True,
        title=Text("Voice of the Assistant", "Giọng của Trợ lý"),
        description=Help(
            what=Text(
                "The sound model and its voice.",
                "Model âm thanh và giọng của nó.",
            ),
            why=Text(
                "Choose an American voice for American films.",
                "Chọn giọng Mỹ cho phim Mỹ.",
            ),
        ),
    )
    model: str = Field(
        "",
        requires="enabled",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        title=Text("Model you talk with", "Model trò chuyện"),
        description=Help(
            what=Text(
                "The text model. With Omnia's default, the one the Assistant itself uses.",
                "Model văn bản. Để mặc định của Omnia thì dùng đúng model của Trợ lý.",
            ),
            why=Text(
                "A fast one keeps the talk going.",
                "Model nhanh giúp cuộc trò chuyện liền mạch.",
            ),
        ),
    )
    #: The other halves of the two choices above, saved with them.
    provider: str = Field("")
    mode: str = Field("")
    voice_provider: str = Field("")
    voice_mode: str = Field("")
    voice: str = Field("")

    @property
    def text_choice(self) -> AIChoice:
        """The model that talks."""
        return AIChoice(self.provider, self.model, self.mode)

    @property
    def sound_choice(self) -> AIChoice:
        """The voice that reads."""
        return AIChoice(
            self.voice_provider, self.voice_model, self.voice_mode, self.voice
        )

    @property
    def help_language(self) -> str:
        """:attr:`help_in` by its English name."""
        return _NAMES.get(self.help_in, _NAMES[ENGLISH])

    def on_page(self) -> dict[str, Any]:
        """What the card's page is told (a template contract)."""
        return {"starts": LEARNER if self.starts == LEARNER else ASSISTANT}


class SceneChatSettings(PersistedModel):
    """Scene Chat's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=SceneChatNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its scenes can be talked about, and how.",
                "Theo từng note type: có trò chuyện về cảnh không, và trò chuyện thế nào.",
            ),
            why=Text(
                "Each note type keeps its own.",
                "Mỗi note type giữ cài đặt riêng của nó.",
            ),
        ),
    )

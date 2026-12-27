"""What a talk about a scene is about (:class:`ChatSubject`). Pure."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from omnia.core.intelligence.assistant.answering.talk import CardTalk, TalkAsk
from omnia.core.language.i18n import Text
from omnia.core.language.notes.tables import FieldRows, clock
from omnia.plugins.samples.sample.movie_listening.chat.config import (
    EACH,
    LEARNER,
    SceneChatNoteType,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (
    NoteLines,
    SceneTalk,
)

#: Asked about a scene whose note holds no question of its own.
OPENING = "What happens in this scene? Tell it in your own words."


@dataclass(frozen=True)
class ChatSubject:
    """One scene to talk about.

    Attributes:
        note_id: Its note.
        fields: The note's fields, as stored.
    """

    note_id: int
    fields: Mapping[str, str]

    def talk(
        self,
        entry: SceneChatNoteType,
        *,
        play: Callable[[], None],
        heard: Callable[[str], None],
        ended: Callable[[], None],
    ) -> CardTalk:
        """The talk as ``entry`` sets it; ``play`` plays the line at work on the card."""
        opening = SceneTalk.read(self.fields.get("Talk", ""))
        asks = "" if entry.starts == LEARNER else opening.asks or OPENING
        return CardTalk(
            note_id=self.note_id,
            title=Text("Chat about “{scene}”", "Trò chuyện về “{scene}”").format(
                scene=self.title
            ),
            about=self.about(opening if asks else SceneTalk("")),
            opening=asks,
            help_in=entry.help_language,
            corrects=entry.corrects == EACH,
            asks=(
                TalkAsk(
                    Text("Give me a hint", "Gợi ý cho tôi"),
                    "Give me a hint: how could I begin my answer, and one or two useful words?",
                ),
                TalkAsk(
                    Text("Easier question", "Câu hỏi dễ hơn"),
                    "Ask me an easier question instead.",
                ),
                TalkAsk(
                    Text("Say it in Vietnamese", "Nói bằng tiếng Việt"),
                    "Say your last question in Vietnamese.",
                ),
                TalkAsk(Text("Play the line", "Phát câu này"), act=play),
            ),
            placeholder=Text(
                "Speak, or type in English…", "Nói, hoặc gõ bằng tiếng Anh…"
            ),
            remark=Text(
                "Your words and this scene's lines go to your text model. It can be wrong. "
                "Nothing here is kept.",
                "Lời của bạn và lời thoại của cảnh này được gửi tới model văn bản của bạn. "
                "Model có thể sai. Không có gì ở đây được lưu lại.",
            ),
            model=entry.text_choice,
            heard=heard,
            ended=ended,
        )

    @property
    def _scene(self) -> list[str]:
        """The Scene field's parts: ``["3 / 24", title, situation]``."""
        return [part.strip() for part in self._text("Scene").split("|")]

    def _text(self, field: str) -> str:
        """``field`` on one line, as it reads."""
        return " ".join(FieldRows.read(self.fields.get(field, "")))

    @property
    def title(self) -> str:
        """The scene's title, or its number."""
        parts = self._scene
        return parts[1] if len(parts) > 1 and parts[1] else parts[0]

    def about(self, opening: SceneTalk) -> str:
        """The film, the situation and the lines, as text."""
        parts = self._scene
        lines = NoteLines.read(self.fields.get("Lines", ""))
        rows = [
            f"A scene from: {self._text('Film')}",
            f"Scene: {self.title}",
            f"Situation: {parts[2]}" if len(parts) > 2 and parts[2] else "",
            f"An answer may begin: {opening.starter}" if opening.starter else "",
            "Its lines, with their times (who says them is not marked):",
            *(f"{clock(line.start, tenths=False)} {line.text}" for line in lines),
        ]
        return "\n".join(row for row in rows if row)

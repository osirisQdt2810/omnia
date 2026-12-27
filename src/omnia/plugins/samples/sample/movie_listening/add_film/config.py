"""Add a Film's settings: one note type's entry, and the feature's section ``[add_film]``."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text
from omnia.core.system.native_runtimes.audio_codec.film import Picture

SMALL, CLEAR, SOUND = "small", "clear", "sound"
#: How each choice writes a clip; measured in ADR-151.
_PICTURES = {SMALL: Picture(480, 40), CLEAR: Picture(640, 38), SOUND: None}


class AddFilmNoteType(PersistedModel):
    """One entry of ``[add_film] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Add films to this note type", "Thêm phim vào note type này"),
        description=Help(
            what=Text(
                "Tools → Omnia: Add a film… makes notes of this note type.",
                "Tools → Omnia: Thêm phim… tạo note thuộc note type này.",
            ),
            why=Text(
                "Each film becomes a deck of scenes you study like any other deck.",
                "Mỗi phim thành một deck gồm nhiều cảnh, học như mọi deck khác.",
            ),
            watch_out=Text(
                "It needs the fields of the Movie Listening sample.",
                "Cần có các field của mẫu Movie Listening.",
            ),
        ),
    )


class AddFilmSettings(PersistedModel):
    """Add a Film's section: who hears, who translates, how a clip is written, and where."""

    speech_model: str = Field(
        "",
        renders_as="model_source",
        model_kind="stt",
        provider_key="speech_provider",
        mode_key="speech_mode",
        offers_default=True,
        title=Text("Model that hears the film", "Model nghe phim"),
        description=Help(
            what=Text(
                "The model that writes a film's lines when it has no subtitle, and that "
                "compares a subtitle with what is said.",
                "Model viết lời thoại khi phim không có phụ đề, và so phụ đề với những gì "
                "nghe được.",
            ),
            why=Text(
                "A bigger model mishears less; a whole film takes it a few minutes.",
                "Model lớn nghe nhầm ít hơn; cả một bộ phim mất vài phút.",
            ),
            details=Text(
                "Whisper and Parakeet models time each word, so the word being said is "
                "marked exactly. With a model that gives no times it is marked by estimate.",
                "Các model Whisper và Parakeet cho mốc giờ từng từ, nên từ đang nói được "
                "đánh dấu chính xác. Với model không cho mốc giờ, từ được đánh dấu theo ước "
                "lượng.",
            ),
            watch_out=Text(
                "A cloud model is sent the film's sound; one on your computer keeps it "
                "there.",
                "Model trên đám mây sẽ nhận âm thanh của phim; model trên máy bạn thì giữ nó "
                "lại.",
            ),
        ),
    )
    #: The other two halves of :attr:`speech_model`'s choice, saved with it.
    speech_provider: str = Field("")
    speech_mode: str = Field("")
    text_model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="text_provider",
        mode_key="text_mode",
        offers_default=True,
        title=Text("Model that translates", "Model dịch"),
        description=Help(
            what=Text(
                "The text model that writes the Vietnamese under each line when the film "
                "has no Vietnamese subtitle.",
                "Model văn bản viết câu tiếng Việt dưới mỗi câu thoại khi phim không có phụ "
                "đề tiếng Việt.",
            ),
            why=Text(
                "It reads the lines around each one, so names and pronouns stay the same.",
                "Nó đọc cả các câu xung quanh, nên tên và cách xưng hô được giữ thống nhất.",
            ),
        ),
    )
    #: The other two halves of :attr:`text_model`'s choice, saved with it.
    text_provider: str = Field("")
    text_mode: str = Field("")
    # A plain string (ADR-010): a value this build does not know reads as the small video.
    picture: str = Field(
        SMALL,
        choices=(SMALL, CLEAR, SOUND),
        choice_labels={
            SMALL: Text("Small video", "Video nhỏ"),
            CLEAR: Text("Clearer video", "Video rõ hơn"),
            SOUND: Text("Sound only", "Chỉ âm thanh"),
        },
        title=Text("Picture of a new film", "Hình của phim mới"),
        description=Help(
            what=Text(
                "What Add a film starts on; you can change it for each film.",
                "Lựa chọn có sẵn khi thêm phim; bạn có thể đổi cho từng phim.",
            ),
            details=Text(
                "Per minute: a small video takes 1 to 2 MB, a clearer one 2 to 3 MB, "
                "sound only 0.3 MB.",
                "Mỗi phút: video nhỏ chiếm 1 đến 2 MB, video rõ hơn 2 đến 3 MB, chỉ âm "
                "thanh 0,3 MB.",
            ),
            why=Text(
                "Every clip syncs to AnkiWeb and to your other devices.",
                "Mọi đoạn phim đều được đồng bộ lên AnkiWeb và về các máy khác của bạn.",
            ),
        ),
    )
    parent_deck: str = Field(
        "",
        renders_as="deck",
        blank_label=Text("(the deck Movie Listening)", "(deck Movie Listening)"),
        title=Text("Deck new films go under", "Deck chứa các phim mới"),
        description=Help(
            what=Text(
                "Each film you add becomes a deck of its own inside this one.",
                "Mỗi phim bạn thêm thành một deck riêng nằm trong deck này.",
            ),
            why=Text(
                "Your films sit beside the other decks you study.",
                "Các phim nằm cạnh những deck khác bạn đang học.",
            ),
            details=Text(
                "A film you added before stays where it is, and its new scenes join it "
                "there.",
                "Phim đã thêm trước đó vẫn ở nguyên chỗ cũ, và các cảnh mới của nó cũng "
                "được thêm vào đó.",
            ),
        ),
    )
    compare: bool = Field(
        True,
        title=Text("Compare a subtitle with the sound", "So phụ đề với âm thanh"),
        description=Help(
            what=Text(
                "With a subtitle, the speech model also hears every clip and says when the "
                "words or their times do not match.",
                "Khi có phụ đề, model giọng nói cũng nghe từng đoạn và báo khi lời hoặc mốc "
                "giờ không khớp.",
            ),
            why=Text(
                "It puts a subtitle that runs early or late right, and times each word.",
                "Nó sửa lại phụ đề bị sớm hoặc trễ, và lấy mốc giờ cho từng từ.",
            ),
            watch_out=Text(
                "Off, only the clips' sound is checked.",
                "Khi tắt, chỉ kiểm tra đoạn phim có tiếng hay không.",
            ),
        ),
    )
    name_scenes: bool = Field(
        True,
        title=Text("Name each scene", "Đặt tên cho từng cảnh"),
        description=Help(
            what=Text(
                "The text model above gives each scene a title and one sentence: who is there "
                "and what is going on.",
                "Model văn bản ở trên đặt cho mỗi cảnh một tên và một câu: ai đang ở đó và "
                "chuyện gì đang diễn ra.",
            ),
            why=Text(
                "You know where you are before the scene starts.",
                "Bạn biết mình đang ở đâu trước khi cảnh bắt đầu.",
            ),
            watch_out=Text(
                "The model is sent the film's lines, also when you have both subtitles.",
                "Model sẽ nhận lời thoại của phim, kể cả khi bạn có đủ hai phụ đề.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=AddFilmNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "The note type a film's scenes are added as.",
                "Note type dùng cho các cảnh của phim được thêm.",
            ),
            why=Text(
                "Movie Listening is set up for it; the first one switched on is used.",
                "Movie Listening đã được thiết lập sẵn; note type đầu tiên được bật sẽ được "
                "dùng.",
            ),
        ),
    )

    @staticmethod
    def picture_of(choice: str) -> Optional[Picture]:
        """How ``choice`` writes a clip; None: the sound alone."""
        return _PICTURES.get(choice, _PICTURES[SMALL])

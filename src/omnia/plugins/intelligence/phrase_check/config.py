"""Settings for the phrase corrector.

Deliberately small. Almost everything about a correction is decided by the phrase and the register
the user picked at the moment they asked; what is left here is what they would not want to answer
twice — which language the phrase is corrected into, and which language the explanations come
back in. Which model to spend is chosen in its pane's "Model" row, as every AI feature's is
(``AINeed``, stored in ``[ai_presets]``); ``model`` stays only for older builds. The rules that
run it on note types, and whether Smart Notes is offered it as a tool, are kept here too.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import LEGACY_FIELD_NOTE, Help, Text
from omnia.plugins.intelligence.phrase_check.saving.card import NOTE_TYPE_NAME
from omnia.plugins.intelligence.phrase_check.saving.library import DEFAULT_DECK
from omnia.plugins.intelligence.phrase_check.wording.correction import (
    DEFAULT_FIXES_SHOWN,
    MAX_FIXES_SHOWN,
    WRITTEN,
)
from omnia.plugins.intelligence.phrase_check.wording.prompt import LANGUAGE_CHOICES

#: What each language choice reads as. The stored value (and what reaches the prompt) stays
#: the English name.
_LANGUAGE_LABELS = {
    "English": Text("English", "Tiếng Anh"),
    "Vietnamese": Text("Vietnamese", "Tiếng Việt"),
    "Chinese": Text("Chinese", "Tiếng Trung"),
    "Japanese": Text("Japanese", "Tiếng Nhật"),
    "Korean": Text("Korean", "Tiếng Hàn"),
    "French": Text("French", "Tiếng Pháp"),
    "German": Text("German", "Tiếng Đức"),
    "Spanish": Text("Spanish", "Tiếng Tây Ban Nha"),
    "Portuguese": Text("Portuguese", "Tiếng Bồ Đào Nha"),
    "Italian": Text("Italian", "Tiếng Ý"),
    "Russian": Text("Russian", "Tiếng Nga"),
    "Thai": Text("Thai", "Tiếng Thái"),
    "Indonesian": Text("Indonesian", "Tiếng Indonesia"),
}


class PhraseCheckSettings(PersistedModel):
    """Settings for checking a phrase a clipper sent.

    Settings only. The cache of remembered corrections deliberately lives in a file under
    ``user_files/`` rather than here — it is per-machine scratch, and this domain syncs.
    """

    # First, because it is the language control people come here for. A dropdown, but stored
    # as ``str`` with ``choices`` rather than a ``Literal``: ADR-010 keeps persisted values read
    # per request open, so a value another build saved ("vi", "Bahasa Indonesia") still loads
    # and still reaches the prompt. Empty means English.
    target_language: str = Field(
        default="English",
        title=Text("Correct into (language)", "Sửa sang (ngôn ngữ)"),
        choices=LANGUAGE_CHOICES,
        choice_labels=_LANGUAGE_LABELS,
        description=Help(
            what=Text(
                "The language your corrected phrase comes back in.",
                "Ngôn ngữ của cụm từ sau khi sửa.",
            ),
            why=Text(
                "Write the phrase in any language; one in another language is "
                "translated into this one.",
                "Bạn viết bằng ngôn ngữ nào cũng được; cụm từ ở ngôn ngữ khác sẽ được "
                "dịch sang ngôn ngữ này.",
            ),
        ),
    )
    # The key stays ``language`` (ADR-010: a synced blob from another device must keep meaning
    # the same thing). Only its label changed — "Explain in" alone read like the target.
    language: str = Field(
        default="English",
        title=Text("Explain in (language)", "Giải thích bằng (ngôn ngữ)"),
        choices=LANGUAGE_CHOICES,
        choice_labels=_LANGUAGE_LABELS,
        description=Help(
            what=Text(
                "Only sets the language the reasons for each fix are written in — the "
                "language you think in.",
                "Chỉ đặt ngôn ngữ dùng để viết lý do cho từng chỗ sửa — ngôn ngữ bạn "
                "suy nghĩ.",
            ),
            why=Text(
                "You understand why a fix was made without a second translation.",
                "Bạn hiểu vì sao một chỗ được sửa mà không phải dịch thêm lần nữa.",
            ),
            watch_out=Text(
                'It does not change the language of the corrected phrase; that is "Correct into (language)".',
                'Nó không đổi ngôn ngữ của cụm từ đã sửa; việc đó là của "Sửa sang (ngôn ngữ)".',
            ),
        ),
    )
    # ``Literal``, not ``str`` + a choices hint. It both validates the value and drives the
    # generic form's dropdown (core/components/config/schema.py reads the annotation, and nothing else).
    # Spelled out rather than ``Literal[SPOKEN, WRITTEN]``, because mypy requires literal values
    # there and rejects the names — so ``test_wiring`` pins these against ``correction.MODES``,
    # which stays the single source of truth everywhere else.
    # The v2 spelling of that hint — ``json_schema_extra`` — is swallowed without error by the
    # Pydantic 1.10 this add-on vendors, so the field rendered as a free-text box: a user could
    # type "speech", have it save without complaint, and get every correction judged in the
    # wrong register with nothing on screen saying so. Which is exactly the failure the two
    # registers exist to prevent, reintroduced through the settings dialog.
    default_mode: Literal["spoken", "written"] = Field(
        default=WRITTEN,
        title=Text("Check the phrase as", "Kiểm tra cụm từ theo"),
        choice_labels={
            "spoken": Text("spoken", "văn nói"),
            "written": Text("written", "văn viết"),
        },
        choice_help={
            "spoken": Text("Conversation", "Cuộc hội thoại"),
            "written": Text("Essays and email", "Bài luận và email"),
        },
        description=Help(
            what=Text(
                "Which register to start in: ``written`` (essays, email) or "
                "``spoken`` (conversation).",
                "Bắt đầu với văn phong nào: văn viết (bài luận, email) hay văn nói "
                "(hội thoại).",
            ),
            why=Text(
                "A corrector with one standard is wrong half the time with total "
                "confidence.",
                "Một bộ sửa chỉ có một chuẩn sẽ sai một nửa số lần mà vẫn hoàn toàn "
                "tự tin.",
            ),
            example=Text(
                "“I ain’t got none” is a mistake in writing and ordinary in speech.",
                "“I ain’t got none” là lỗi khi viết nhưng bình thường khi nói.",
            ),
            details=Text(
                "The panel can switch per phrase; this is only where it opens.",
                "Khung kiểm tra đổi được cho từng cụm từ; đây chỉ là chỗ nó mở ra.",
            ),
        ),
    )
    fixes_shown: int = Field(
        default=DEFAULT_FIXES_SHOWN,
        ge=1,
        le=MAX_FIXES_SHOWN,
        title=Text("Show at most", "Hiện tối đa"),
        description=Help(
            what=Text(
                "How many fixes the correction panel lists at once, most important "
                "first.",
                "Khung sửa liệt kê bao nhiêu chỗ sửa cùng lúc, quan trọng nhất trước.",
            ),
            why=Text(
                "Ten cards for one sentence is a wall nobody reads to the end of, and "
                "the mistake worth learning is usually near the top.",
                "Mười thẻ cho một câu là bức tường không ai đọc hết, và lỗi đáng học "
                "thường nằm gần đầu.",
            ),
            details=Text(
                "The corrected phrase always fixes everything that was found, and a "
                "phrase saved to Anki keeps every fix — this only decides how much of "
                "it is on screen.",
                "Cụm từ đã sửa luôn sửa mọi lỗi tìm thấy, và cụm từ lưu vào Anki giữ "
                "mọi chỗ sửa — cài đặt này chỉ quyết định bao nhiêu hiện trên màn "
                "hình.",
            ),
        ),
    )
    # A deck and a note type are picked from the collection, or named anew: both are created
    # on the first save. Stored by name, as before (ADR-042). Not on this feature's pane any
    # more: each clipper sets its own on the Clippers page (word_lookup's ``features``), and
    # these two are where a clipper saves while its own are empty -- which is how the values
    # saved here before became both clippers' first ones.
    save_deck: str = Field(
        default=DEFAULT_DECK,
        title=Text("Save to deck", "Lưu vào deck"),
        renders_as="deck",
        allow_new=True,
        description=Help(
            what=Text(
                "Where a correction goes when you save it from a clipper.",
                "Nơi một bản sửa được lưu khi bạn lưu nó từ clipper.",
            ),
            why=Text(
                "Keeping them together lets you suspend or delete the lot without "
                "hunting through a deck you care about.",
                "Để chung một chỗ thì bạn tạm ngưng hay xóa cả loạt mà không phải lục "
                "trong một deck bạn quan tâm.",
            ),
            details=(
                Text(
                    "Created if it is not there, sub-decks and all — "
                    "``Parent::Child`` is how Anki spells a deck inside another one.",
                    "Được tạo nếu chưa có, cả các sub-deck — ``Parent::Child`` là "
                    "cách Anki viết một deck nằm trong deck khác.",
                ),
                Text(
                    "A sub-deck of its own by default, because these accumulate.",
                    "Mặc định là một sub-deck riêng, vì chúng tích lại dần.",
                ),
            ),
        ),
    )
    save_note_type: str = Field(
        default=NOTE_TYPE_NAME,
        title=Text("Save as note type", "Lưu với note type"),
        renders_as="note_type",
        allow_new=True,
        description=Help(
            what=Text(
                "The note type saved corrections use. Created on the first save.",
                "Note type mà các bản sửa được lưu dùng. Được tạo ở lần lưu đầu tiên.",
            ),
            why=Text(
                "Your corrections get fields made for them.",
                "Các bản sửa của bạn có field dành riêng cho chúng.",
            ),
            details=Text(
                "Rename it here if you would rather it were called something else; a "
                "note type you renamed in Anki is still recognised, because it is "
                "matched by its fields.",
                "Đổi tên ở đây nếu bạn muốn gọi nó khác đi; note type bạn đã đổi tên "
                "trong Anki vẫn được nhận ra, vì nó được khớp theo các field.",
            ),
            watch_out=Text(
                "If a note type of this name already exists and is not one of "
                "Omnia's, a copy is made rather than writing into it — somebody "
                "else's note type has somebody else's fields.",
                "Nếu đã có một note type trùng tên mà không phải của Omnia, Omnia tạo "
                "một bản sao thay vì ghi vào nó — note type của người khác có field "
                "của người khác.",
            ),
        ),
    )
    # Kept for older builds and read as the first text choice (ADR-024/034); the form no longer
    # offers it — Phrase Check's model is chosen in its pane's "Model" row.
    model: str = Field(
        default="",
        title=Text("Model", "Model"),
        description=LEGACY_FIELD_NOTE,
    )
    # The rules that run Phrase Check on note types: a list of tables, each note type · source
    # field → dest field, what is written and what a filled dest gets (``fixing.rules``). Raw
    # entries (``Any``), read tolerantly where they are used, so one entry another build wrote
    # in a shape this one cannot read never refuses the section (ADR-010). Edited in the pane's
    # own page under the form, never by the form (a list is not one of its rows).
    rules: list[Any] = Field(default_factory=list)
    smart_notes_tool: bool = Field(
        False,
        title=Text("Use as a Smart Notes tool", "Dùng làm công cụ của Smart Notes"),
        description=Help(
            what=Text(
                "Offer “Phrase fix” in Smart Notes' tool list.",
                "Đưa “Sửa câu” vào danh sách công cụ của Smart Notes.",
            ),
            why=Text(
                "On a field, it checks the sentence in a source field and writes the "
                "fixed one there, when a note is added or regenerated.",
                "Trên một field, nó kiểm tra câu trong field nguồn rồi ghi câu đã sửa "
                "vào field đó, khi một note được thêm hoặc tạo lại.",
            ),
            details=Text(
                "A rule below for that note type fills in its source.",
                "Một quy tắc bên dưới cho note type đó sẽ điền sẵn field nguồn.",
            ),
            watch_out=Text(
                "Off: the tool is not offered. A field that already uses it keeps it, "
                "shown as unavailable, and skips it.",
                "Tắt: công cụ không được đưa ra. Field nào đã dùng nó vẫn giữ, hiện "
                "là không dùng được, và bỏ qua nó.",
            ),
        ),
    )

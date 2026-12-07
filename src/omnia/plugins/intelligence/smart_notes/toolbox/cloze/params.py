"""The cloze tool's ``mask`` formats, and what a cloze step is configured with (:class:`ClozeParams`)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text

if TYPE_CHECKING:

    pass


#: ``mask`` values — the four shapes a hidden word can take, described in the module docstring.
#: Picking one is picking the ONLY thing this tool emits; they never combine.
FORMAT_ANKI = "anki"


FORMAT_ANKI_HINT = "anki_hint"


FORMAT_LETTERS_FIRST = "letters_first"


FORMAT_LETTERS_FIRST_LAST = "letters_first_last"


FORMATS = (
    FORMAT_ANKI,
    FORMAT_ANKI_HINT,
    FORMAT_LETTERS_FIRST,
    FORMAT_LETTERS_FIRST_LAST,
)


#: What a fresh field gets. The letter hint, not the markup: it needs no cloze template, so it
#: is the format that works on the note type the user already has.
FORMAT_DEFAULT = FORMAT_LETTERS_FIRST


#: What a value an OLDER release wrote means here (ADR-010: it must keep doing what it did,
#: not fall back to today's default). Both shipped values named a hint STYLE inside the markup,
#: which is why neither maps to a bare-letters format — a note whose template is a cloze one
#: would stop having a card at all.
_LEGACY_FORMATS = {
    "none": FORMAT_ANKI,
    "hint_first_last": FORMAT_ANKI_HINT,
}


#: Human labels for the picker's dropdown, since the stored values are config tokens. Kept short
#: on purpose: they are read inside a half-width control in a two-column grid, and the example is
#: the part that has to survive — hence "word" rather than a real headword.
FORMAT_LABELS = {
    FORMAT_ANKI: Text("Anki cloze — {{c1::word}}", "Cloze của Anki — {{c1::word}}"),
    FORMAT_ANKI_HINT: Text(
        "Anki cloze + hint — {{c1::word::w___d}}",
        "Cloze của Anki + gợi ý — {{c1::word::w___d}}",
    ),
    FORMAT_LETTERS_FIRST: Text("Letters, first — w______", "Chữ cái đầu — w______"),
    FORMAT_LETTERS_FIRST_LAST: Text(
        "Letters, first & last — w_____d", "Chữ cái đầu & cuối — w_____d"
    ),
}


def cloze_format(value: object) -> str:
    """Resolve a stored ``mask`` value to the format this run emits.

    Args:
        value: Whatever the field's params hold — a current format, a value an older release
            wrote, or something a NEWER release added that this build has never heard of.

    Returns:
        One of :data:`FORMATS`: the value itself when it is current, its documented
        predecessor when it is legacy, and :data:`FORMAT_DEFAULT` when it is neither — a
        config from the future must degrade to a working tool, never to an error attempt.
    """
    text = str(value or "").strip()
    if text in FORMATS:
        return text
    return _LEGACY_FORMATS.get(text, FORMAT_DEFAULT)


class ClozeParams(PersistedModel):
    """The ``cloze`` tool's per-field options.

    A :class:`~omnia.core.components.config.base.PersistedModel` (not a strict one) because these live
    inside the field row's persisted chain and therefore sync between devices on different
    Omnia releases: an option a NEWER release added must not turn this tool into an error
    attempt on an older one (ADR-010). Unknown values of a KNOWN option are neutralised where
    they are consumed instead — see :func:`cloze_format`, which maps what older releases wrote
    onto the format that keeps doing what they did.
    """

    sentence_field: str = Field(
        "",
        title=Text("Sentence Field", "Field câu"),
        description=Text(
            "Field holding the sentence to cloze. Blank = the field's first prompt "
            "reference, else the note type's base field.",
            "Field chứa câu cần cloze. Để trống = field đầu tiên mà prompt của field này "
            "tham chiếu, nếu không có thì là field gốc của note type.",
        ),
    )
    word_field: str = Field(
        "",
        title=Text("Word Field", "Field từ"),
        description=Text(
            "Field holding the word to hide. Blank = the note type's base field.",
            "Field chứa từ cần ẩn. Để trống = field gốc của note type.",
        ),
    )
    separate_cards: bool = Field(
        False,
        title=Text("Separate Cards", "Tách thẻ riêng"),
        description=Text(
            "Anki formats only: give each occurrence its own card (c1, c2, …) instead of "
            "hiding them all on c1. The letter formats make text, not cards, so it does "
            "nothing there.",
            "Chỉ với định dạng của Anki: mỗi lần xuất hiện có một thẻ riêng (c1, c2, …) thay "
            "vì ẩn hết trên c1. Các định dạng chữ cái tạo ra văn bản chứ không tạo thẻ, nên "
            "tùy chọn này không có tác dụng ở đó.",
        ),
    )
    mask: str = Field(
        FORMAT_DEFAULT,
        title=Text("Format", "Định dạng"),
        description=Text(
            "Which ONE format the field gets: Anki's {{c1::…}} markup (optionally with a "
            "letter hint), or the word itself replaced by a letter hint.",
            "Field nhận MỘT định dạng nào: markup {{c1::…}} của Anki (có thể kèm gợi ý chữ "
            "cái), hoặc chính từ đó được thay bằng gợi ý chữ cái.",
        ),
        # Not a Literal: the runtime stays tolerant of a value a newer release added (see the
        # class docstring), while the picker still renders a dropdown from this schema enum.
        enum=list(FORMATS),
        # Read by the params form, which would otherwise show the raw config tokens.
        enum_labels=[FORMAT_LABELS[value] for value in FORMATS],
    )

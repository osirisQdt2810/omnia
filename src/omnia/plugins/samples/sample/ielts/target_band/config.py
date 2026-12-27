"""Target Band's settings: the band the learner aims for, and another one for a skill."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: The bands a target may be, as they are stored: plain strings (ADR-010), in half bands.
BANDS = ("5.5", "6", "6.5", "7", "7.5", "8", "8.5", "9")
#: What the Exam cards aim for where nothing is said (each card's own ``TARGET_BAND``).
DEFAULT = "7.5"
#: A skill that aims for the band set above.
AS_ABOVE = ""
_LABELS = {band: Text(band, band) for band in BANDS}  # i18n: keep (numbers)


class TargetBandNoteType(PersistedModel):
    """One entry of ``[target_band] note_types``: the target on ONE skill's Exam card."""

    enabled: bool = Field(
        False,
        title=Text("Aim for my target on the Exam card", "Thẻ Exam theo mục tiêu"),
        description=Help(
            what=Text(
                "The Exam card of this skill uses the band you aim for.",
                "Thẻ Exam của kỹ năng này dùng band bạn nhắm tới.",
            ),
            why=Text(
                "Its back then says how far you are from the band you need, not from 7.5.",
                "Mặt sau khi đó cho biết bạn còn cách band mình cần bao xa, không phải 7.5.",
            ),
            example=Text(
                "Aiming for 6.5: “band 6.5 needs about 26/40”.",
                "Nhắm 6.5: “band 6.5 needs about 26/40”.",
            ),
            watch_out=Text(
                "Off: the card aims for 7.5, as it was made.",
                "Tắt: thẻ nhắm 7.5, như khi được làm ra.",
            ),
        ),
    )
    band: str = Field(
        AS_ABOVE,
        requires="enabled",
        choices=(AS_ABOVE, *BANDS),
        choice_labels={AS_ABOVE: Text("As above", "Như trên"), **_LABELS},
        title=Text("Band for this skill", "Band cho kỹ năng này"),
        description=Help(
            what=Text(
                "Another target for this skill alone.",
                "Một mục tiêu khác cho riêng kỹ năng này.",
            ),
            why=Text(
                "Schools often ask for an overall band and a lowest one in each skill.",
                "Các trường thường yêu cầu band chung và band thấp nhất cho từng kỹ năng.",
            ),
            example=Text(
                "7 overall, but 6.5 is enough in Writing.",
                "Chung là 7, nhưng Writing chỉ cần 6.5.",
            ),
        ),
    )


class TargetBandSettings(PersistedModel):
    """Target Band's section: the band for all four skills, and each skill's entry."""

    target: str = Field(
        DEFAULT,
        choices=BANDS,
        choice_labels=_LABELS,
        title=Text("Band I aim for", "Band tôi nhắm tới"),
        description=Help(
            what=Text(
                "What the four Exam cards measure you against.",
                "Mốc mà bốn thẻ Exam so bạn với nó.",
            ),
            why=Text(
                "Listening and Reading say how many answers that band needs. Writing and "
                "Speaking are graded by it: Good at your target, Hard half a band under it.",
                "Listening và Reading cho biết band đó cần bao nhiêu câu đúng. Writing và "
                "Speaking được chấm theo nó: đạt mục tiêu là Good, kém nửa band là Hard.",
            ),
            example=Text(
                "Aiming for 6.5, a Speaking test you rate 6.5 is Good. Aiming for 7.5, it "
                "is Again.",
                "Nhắm 6.5 thì bài Speaking bạn tự chấm 6.5 là Good. Nhắm 7.5 thì là Again.",
            ),
            watch_out=Text(
                "You rate Writing and Speaking up to band 8, so from 8.5 on they are Hard "
                "at most.",
                "Writing và Speaking tự chấm cao nhất là band 8, nên từ 8.5 trở lên cao nhất "
                "là Hard.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=TargetBandNoteType,
        title=Text("Skills it works on", "Các kỹ năng được áp dụng"),
        description=Help(
            what=Text(
                "Per skill: whether its Exam card aims for your target, or for its own.",
                "Theo từng kỹ năng: thẻ Exam theo mục tiêu chung hay mục tiêu riêng.",
            ),
            why=Text(
                "Few learners need the same band everywhere.",
                "Ít ai cần cùng một band ở mọi kỹ năng.",
            ),
        ),
    )

    def band_for(self, entry: TargetBandNoteType) -> float:
        """The band the skill ``entry`` is for aims at; a stored word that is no band here
        reads as the one above it, then as the default."""
        for band in (entry.band, self.target):
            if band in BANDS:
                return float(band)
        return float(DEFAULT)

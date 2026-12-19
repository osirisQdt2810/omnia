"""Cultivation settings (the plugin's own Pydantic v1 config).

No number is invented in code: every constant is either backed by a reference or tagged
[HEURISTIC] and kept here, where it can be calibrated. The guidance doc lists which is which.

Layout:

* Flat scalars — the start day and the suspended cards, each drawn as a control on the *How it
  counts* tab of Cultivation's page (:mod:`omnia.gui.progress.cultivation`), with the words declared here.
* ``anki`` — a nested tuning table, edited in ``features.toml``; it has no control on purpose.

There is no deck, field or card-type setting on purpose: every deck counts, and the plugin works
out each note's word field and each card type's weight by itself (see :mod:`.tracking.reader`).
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text
from omnia.plugins.progress.cultivation.scoring.realms import (
    ENGLISH_LABELS,
    ENGLISH_THRESHOLDS,
    Ladder,
)
from omnia.plugins.progress.cultivation.scoring.vocab import (
    ACTIVE_RECALL,
    ACTIVE_RECALL_TYPED,
    PASSIVE_RECALL,
    RECOGNITION,
)


class AnkiTuning(PersistedModel):
    """English-domain constants."""

    # μ per modality — ordering from the literature, magnitudes [HEURISTIC].
    weight_recognition: float = 0.6
    weight_passive_recall: float = 0.8
    weight_active_recall: float = 0.9
    weight_active_recall_typed: float = 1.0
    # Health band: FSRS desired retention 0.9; ~85% optimal accuracy (Wilson et al. 2019).
    retention_low: float = 0.80
    retention_high: float = 0.95
    retention_window_days: int = 30
    # Level thresholds in word-equivalents: CEFR bands (Milton 2009) then coverage milestones.
    level_thresholds: list[float] = Field(
        default_factory=lambda: list(ENGLISH_THRESHOLDS)
    )

    def weights(self) -> dict[str, float]:
        """μ keyed by modality."""
        return {
            RECOGNITION: self.weight_recognition,
            PASSIVE_RECALL: self.weight_passive_recall,
            ACTIVE_RECALL: self.weight_active_recall,
            ACTIVE_RECALL_TYPED: self.weight_active_recall_typed,
        }

    def ladder(self) -> Ladder:
        return Ladder.build(self.level_thresholds, ENGLISH_LABELS)


class CultivationSettings(PersistedModel):
    """Settings for the Cultivation feature.

    Keys an older build stored and this one no longer reads (a retired track's tuning) load as
    extras and survive every save: older builds on other devices still read them (ADR-010).
    """

    start_date: str = Field(
        "",
        title=Text("Count words reviewed since", "Tính từ được ôn kể từ ngày"),
        description=Help(
            what=Text(
                "Only words reviewed from this day on count.",
                "Chỉ những từ được ôn từ ngày này trở đi mới được tính.",
            ),
            why=Text(
                "Your progress starts from the day you switched Cultivation on.",
                "Tiến độ của bạn bắt đầu từ ngày bạn bật Cultivation.",
            ),
            details=(
                Text(
                    "Set to the day you switch Cultivation on; 'Start over from "
                    "today' resets it.",
                    "Đặt là ngày bạn bật Cultivation; nút “Bắt đầu lại từ hôm nay” sẽ "
                    "đặt lại nó.",
                ),
                Text(
                    "Move it back to count older history too.",
                    "Lùi ngày về trước để tính cả lịch sử cũ hơn.",
                ),
            ),
        ),
    )
    include_suspended: bool = Field(
        True,
        title=Text(
            "Count suspended and buried cards", "Tính cả thẻ bị tạm hoãn và bị ẩn"
        ),
        description=Help(
            what=Text(
                "Suspended and buried cards count toward your progress.",
                "Thẻ bị tạm hoãn và bị ẩn được tính vào tiến độ của bạn.",
            ),
            why=Text(
                "They still decay, so they still count — unless you untick this.",
                "Chúng vẫn bị quên dần, nên vẫn được tính — trừ khi bạn bỏ chọn mục "
                "này.",
            ),
        ),
    )
    anki: AnkiTuning = Field(default_factory=AnkiTuning)

    def start(self) -> Optional[date]:
        """The counting start day, or None when unset or unreadable."""
        try:
            return date.fromisoformat(self.start_date.strip())
        except ValueError:
            return None

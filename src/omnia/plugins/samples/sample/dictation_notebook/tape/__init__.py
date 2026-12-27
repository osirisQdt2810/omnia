"""Tape & Notebook: how a tape plays, which words are written, how strict the notebook is.

The card does all of it by itself with its own defaults; this feature hands it the learner's
(``window.omniaDictation``), and whether this very card was Good last time, so that it asks every
word from then on.

This module is the feature and nothing else.

Modules and packages:

- ``config``: The settings, for each note type.
- ``reviewer``: What a card's own history says of it (pure), and the way to these settings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.dictation_notebook.tape.config import (
    TapeNotebookNoteType,
    TapeNotebookSettings,
)
from omnia.plugins.samples.sample.dictation_notebook.tape.reviewer import (
    SettingsLink,
    WordsAsked,
)
from omnia.plugins.samples.sample.elsewhere import SettingElsewhere
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.page_facts import PageFacts
from omnia.plugins.samples.sample.registry import register_sample_feature

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("tape_notebook")
class TapeNotebookFeature(SampleFeature):
    """Plays a tape and checks its notebook the learner's way."""

    name = "Tape & Notebook"
    brief = Text(
        "How a tape plays, what you write, and how strictly it is checked.",
        "Băng phát thế nào, bạn chép gì, và được chấm chặt đến đâu.",
    )
    description = Text(
        "Choose what you write, the key phrases or every word, when it is checked, what a blank "
        "shows, when a hint may be asked, and how the tape plays.",
        "Chọn bạn chép gì, các cụm từ chính hay mọi từ, khi nào thì kiểm tra, chỗ trống cho biết "
        "gì, khi nào được xem gợi ý, và băng phát thế nào.",
    )
    usage = Text(
        "Set it here; the next tape you review opens that way.",
        "Đặt ở đây; cuốn băng kế tiếp bạn ôn sẽ mở ra như vậy.",
    )
    elsewhere = (
        SettingElsewhere(
            "answer_grading",
            "choice_good_from",
            Text(
                "The share of words you write yourself.",
                "Tỉ lệ từ bạn tự viết đúng.",
            ),
        ),
        SettingElsewhere(
            "answer_grading",
            "choice_hard_from",
            Text(
                "Under it the tape comes back soon.",
                "Dưới mức này cuốn băng sớm quay lại.",
            ),
        ),
        SettingElsewhere(
            "voice_answer",
            "match_coverage",
            Text(
                "With Voice on: from here a line you say is right.",
                "Khi bật Voice: từ mức này câu bạn nói được tính là đúng.",
            ),
        ),
        SettingElsewhere(
            "auto_flip",
            "delay_question_seconds",
            Text(
                "With Auto on; it waits while you write.",
                "Khi bật Auto; đang viết thì nó chờ.",
            ),
        ),
    )
    guide = "tape-notebook"
    card_mark = 'data-omnia-walk="dictation"'
    config_model = TapeNotebookSettings
    note_type_model = TapeNotebookNoteType

    #: What tells the pages, while the feature runs.
    _facts: ClassVar[Optional[PageFacts]] = None

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        def told(note_type: str) -> Optional[dict[str, Any]]:
            entry = scope.entries.get(note_type)
            return entry.on_page() if isinstance(entry, TapeNotebookNoteType) else None

        def of_card(card: Any) -> dict[str, Any]:
            entry = scope.entries.get(anki_compat.card_note_type_name(card))
            grows = isinstance(entry, TapeNotebookNoteType) and entry.grows
            answers = anki_compat.card_answers(card) if grows else ()
            return {"known": WordsAsked.every(answers)}

        self.detach(ctx)
        TapeNotebookFeature._facts = PageFacts("omniaDictation", told, of_card=of_card)
        TapeNotebookFeature._facts.install()
        ctx.web.add_handler(self.id, "settings", SettingsLink.open)

    def detach(self, ctx: PluginContext) -> None:
        if TapeNotebookFeature._facts is not None:
            TapeNotebookFeature._facts.uninstall()
        TapeNotebookFeature._facts = None
        ctx.web.remove(self.id)

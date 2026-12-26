"""Answer wordweb by voice: the wordweb card's blanks asked aloud and heard, one after another.

AnkiVocabulary's wordweb front shows a word with up to three blanks: its closest synonym (≈),
its opposite (≠) and a word family form in a sentence (⟲), each with its first letter. With this
feature on for the note type, the front plays the definition, then asks the blanks in order:
"Synonym, starts with S", "Opposite, starts with O", then the word family's sentence with a
beep at the gap. Each blank takes only the word whose first letter it shows; a wrong one goes
straight on to the next; a blank the note lacks is skipped. The card's grade is the mean of
the blanks' spoken scores, by Voice Answer's grade bands for spoken answers.

A sample feature (ADR-040) that imports no other feature (ADR-019): each answer is heard through
the core ``SpokenAnswers`` seam, which Voice Answer provides while it is on (ADR-124), with the
card's own Voice Answer settings (listening, Bias recognition, the verdict, the bands). Without
Voice Answer the card stays as the sample draws it. While it is on, Voice Answer's own settings
cannot open the wordweb card, and it cannot be switched on while Voice Answer itself answers
that card by voice.

This module is the feature and nothing else.

Modules and packages:

- ``asking``: The blanks, one showing's walk and mean score, the prompts said (pure).
- ``reviewer``: The reviewer glue: the claim, the walk, the page, the grade.
- ``config``: The settings: one toggle per note type, and its children.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.config import (
    WordwebVoiceNoteType,
    WordwebVoiceSettings,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.reviewer import (
    WordwebReviewer,
)
from omnia.plugins.samples.sample.elsewhere import (
    SettingElsewhere,
)
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import (
    register_sample_feature,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


@register_sample_feature("wordweb_voice")
class WordwebVoiceFeature(SampleFeature):
    """Asks the wordweb card's blanks aloud, hears each answer, and grades from them."""

    name = "Wordweb by voice"
    description = Text(
        "Answer the wordweb card by voice: it asks the synonym, the opposite and the word "
        "family aloud, one after another, and grades the card from what you say.",
        "Trả lời thẻ wordweb bằng giọng nói: thẻ hỏi từ đồng nghĩa, từ trái nghĩa và word "
        "family thành tiếng, lần lượt, và chấm thẻ theo những gì bạn nói.",
    )
    usage = Text(
        "Turn on Voice Answer, then switch this on for AnkiVocabulary and review a wordweb "
        "card: say each word when its blank is asked.",
        "Bật Voice Answer, rồi bật mục này cho AnkiVocabulary và ôn một thẻ wordweb: nói từng "
        "từ khi chỗ trống của nó được hỏi.",
    )
    brief = Text(
        "Asks the wordweb card's blanks aloud and hears your answers.",
        "Đọc từng chỗ trống của thẻ wordweb và nghe bạn trả lời.",
    )
    elsewhere = (
        SettingElsewhere(
            "voice_answer",
            "end_silence_seconds",
            Text(
                "After this pause your word is taken.",
                "Ngừng nói chừng này thì từ của bạn được ghi nhận.",
            ),
            by_card=False,
        ),
        SettingElsewhere(
            "voice_answer",
            "word_match",
            Text(
                "How near a word must be to count.",
                "Từ phải giống tới đâu mới được tính.",
            ),
            by_card=False,
        ),
        SettingElsewhere(
            "voice_answer",
            "good_from",
            Text(
                "From this mean of the blanks the card is Good.",
                "Từ điểm trung bình này, thẻ được Good.",
            ),
            by_card=False,
        ),
    )
    guide = "wordweb-by-voice"
    config_model = WordwebVoiceSettings
    note_type_model = WordwebVoiceNoteType

    @classmethod
    def refusal(cls, note_type: str) -> str:
        return WordwebReviewer.refusal(note_type)

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        WordwebReviewer(self.id, scope).attach(ctx)

    def detach(self, ctx: PluginContext) -> None:
        WordwebReviewer.detach(ctx, self.id)

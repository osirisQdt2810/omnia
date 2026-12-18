"""Conversation View: the whole interview thread a card belongs to, one click away.

Some decks are made of interview *threads*: one interviewer's questions asked in order, with a
long answer split over several notes. Reviewing one of them, the learner wants the conversation
so far. A card whose note is in a thread gets a small 💬 button: in the slot its card template
keeps for it (``<span class="omnia-slot" data-omnia="thread_view">``), else in a corner of the
card area, and a click opens a panel listing the thread's turns, the current one highlighted,
with what the card should not give away yet behind "Show the rest".

A sample feature (ADR-040), not a plugin: the Interview Speaking sample declares it, so it is on
for that sample's note type unless the learner turns it off, and the learner can turn it on for
any other note type in the Sample Library, with the fields that note type reads.

This module is the feature and nothing else;
``gui/samples/sample/interview_speaking/conversation_view/web`` holds its script and stylesheet.

Modules:

- ``spec``: How a collection writes its interview threads (:class:`ThreadSpec`), and the panel's
  ``load`` message, validated (pure).
- ``turns``: A thread's turns in order, and what the panel draws of them (pure).
- ``button``: The button of one card, with the panel's fixed words (pure).
- ``reviewer``: The reviewer glue on the web injector: the button per card and the ``load``
  handler.
- ``config``: The settings models, the feature's and each note type's.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.contract import SampleFeature
from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer import (
    ThreadReviewer,
)
from omnia.plugins.samples.sample.registry import (
    register_sample_feature,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope


# "thread_view" is the persisted id (its config section, card slot and pycmd namespace, from
# when the feature was called Thread View): never renamed (ADR-010, ADR-108).
@register_sample_feature("thread_view")
class ConversationViewFeature(SampleFeature):
    """Shows the interview thread of the card on screen, turn by turn."""

    name = "Conversation View"
    description = Text(
        "Open the whole interview thread a card belongs to, turn by turn, from a "
        "button on the card.",
        "Mở toàn bộ cuộc hội thoại phỏng vấn mà thẻ thuộc về, từng lượt một, từ một "
        "nút trên thẻ.",
    )
    usage = Text(
        "Review a card tagged thread::… of a note type it is on for, and click its 💬 button.",
        "Ôn một thẻ có tag thread::… thuộc note type đang bật tính năng, rồi bấm nút 💬 "
        "của thẻ.",
    )
    guide = "thread-view"
    config_model = ConversationViewSettings
    note_type_model = ConversationViewNoteType
    # Its old switch, [plugins.thread_view] enabled, still decides the default of the sample's
    # own note types until the learner sets one (ADR-040).
    legacy_plugin_id = "thread_view"

    def attach(self, ctx: PluginContext, scope: FeatureScope) -> None:
        # The web injector holds the reviewer's handlers; nothing here needs it again.
        ThreadReviewer(scope).attach(ctx.web, self.id)

    def detach(self, ctx: PluginContext) -> None:
        ThreadReviewer.detach(ctx.web, self.id)

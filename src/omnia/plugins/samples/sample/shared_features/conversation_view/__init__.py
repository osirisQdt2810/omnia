"""Conversation View: the whole interview conversation a card belongs to, one click away.

An interview question rarely comes alone: the interviewer goes deeper, step by step. A card
whose note is part of such a conversation gets a small 💬 button: in the slot its card template
keeps for it (``<span class="omnia-slot" data-omnia="thread_view">``), else in a corner of the
card area. A click opens the whole transcript, Q1 → A1 → Q2 → A2 …, the card's own step
highlighted and its own answer behind "Show the rest" on the question side; each step with its
status dot, R, hiring bar and topic chips, and the steps Study Path still holds dimmed with
why. From there the learner can practise the whole conversation aloud. A mock interview's card
shows its scenario, its rubric to tick and its pushbacks instead.

A conversation is written one of two ways (one interface, ``sources``): notes chained by a
``thread::`` tag in step order (the main path: each follow-up is its own answered note), or one
note whose FollowUps lists the questions that follow it.

A sample feature (ADR-040), not a plugin: the Interview Speaking sample declares it, so it is on
for that sample's note type unless the learner turns it off, and the learner can turn it on for
any other note type in the Sample Library, with the fields that note type reads.

This module is the feature and nothing else;
``gui/samples/sample/shared_features/conversation_view/web`` holds its script and stylesheet.

Modules and packages:

- ``spec``: How a collection writes its conversations (:class:`ThreadSpec`), and the panel's
  ``load`` message, validated (pure).
- ``bar``: The hiring bar a note's ``bar::`` tag gives its question (pure).
- ``sources``: Where a conversation comes from: thread notes, or one note's follow-ups (pure).
- ``transcript``: What the panel shows: steps, progress, a mock's view, a practice step (pure).
- ``button``: The button of one card, with the panel's fixed words (pure).
- ``reviewer``: The reviewer glue on the web injector: the button, the handlers, progress.
- ``config``: The settings models, the feature's and each note type's.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.feature import SampleFeature
from omnia.plugins.samples.sample.registry import (
    register_sample_feature,
)
from omnia.plugins.samples.sample.shared_features.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.shared_features.conversation_view.reviewer import (
    ThreadReviewer,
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
        "Review a card tagged thread::… (or whose note lists FollowUps) of a note type it is "
        "on for, and click its 💬 button.",
        "Ôn một thẻ có tag thread::… (hoặc có note liệt kê FollowUps) thuộc note type đang "
        "bật tính năng, rồi bấm nút 💬 của thẻ.",
    )
    brief = Text(
        "Shows the conversation a card belongs to, behind 💬.",
        "Hiện cuộc hội thoại chứa thẻ này, sau nút 💬.",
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

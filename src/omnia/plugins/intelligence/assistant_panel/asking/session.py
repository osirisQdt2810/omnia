"""The Assistant as the panel borrows it (:class:`PanelAssistant`, glue).

The settings window's own session, answer drawing and microphone, imported when they are first
needed: they come with the whole Assistant, which a review that never opens the panel does not pay
for.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.intelligence.assistant import AssistantReply
from omnia.core.plugin import PluginContext


class UnsavedConversations:
    """A conversation store that keeps nothing: a card's conversation would push the learner's
    own out of the newest 50."""

    def save(self, _record: Any) -> None:
        """Not kept."""


class PanelAssistant:
    """Builds what the panel asks with, from this component's context.

    It stands in for the plugin manager the session reads: the config, the Assistant's own view
    of the providers, the grading order.

    Args:
        ctx: The panel component's context.
    """

    def __init__(self, ctx: PluginContext) -> None:
        self.config = ctx.config
        self.grader_order = ctx.ease.grader_order
        self._providers = ctx.providers

    def provider_view(self, consumer_id: str) -> Any:
        """The providers as ``consumer_id`` chose them."""
        return self._providers.for_plugin(consumer_id)

    def session(self) -> Any:
        """A session that keeps no conversation and answers in the interface language."""
        from omnia.gui.shell.assistant import AssistantSession

        return AssistantSession(
            self,
            store=UnsavedConversations(),  # type: ignore[arg-type]  # keeps nothing
            follow_message=False,
        )

    @staticmethod
    def microphone(session: Any, push: Callable[[str, dict[str, Any]], None]) -> Any:
        """The composer's microphone, over the Assistant's own speech choice."""
        from omnia.gui.shell.assistant import ComposerMic

        return ComposerMic(session.speech, push)

    @staticmethod
    def draw(reply: AssistantReply) -> dict[str, Any]:
        """``reply`` as a page draws it."""
        from omnia.gui.shell.assistant import AnswerView

        return AnswerView().reply(reply)

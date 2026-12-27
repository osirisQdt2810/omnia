"""One thing the learner said → the partner's reply, as events (:class:`TalkPartner`).

The flow of a question without its guards: a talk has a subject of its own and reads nothing but
it, so there is no scope to check and no source to cite. Private-looking text is taken out first,
as everywhere; the reply says who wrote it. Never raises.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.answerer import WROTE_NOTHING
from omnia.core.intelligence.assistant.answering.draft_stream import DraftStream
from omnia.core.intelligence.assistant.answering.model_chat import ModelChat
from omnia.core.intelligence.assistant.answering.prompting import (
    ChatHistory,
    ReplyParser,
    Turn,
)
from omnia.core.intelligence.assistant.answering.talk.brief import CardTalk
from omnia.core.intelligence.assistant.guard import QuestionRedactor
from omnia.core.intelligence.assistant.model_chooser import NEEDS_SETUP, STOPPED
from omnia.core.intelligence.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Begin,
    Chunk,
    Final,
    ReplyKind,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage
from omnia.core.language.i18n import message_of

logger = get_logger("assistant")


class TalkPartner:
    """Keeps up a talk (see the module docstring).

    Args:
        chooser: Picks the model when the talk names none.
        hub: The Assistant's provider view, asked per reply.
    """

    #: The longest reply (tokens), and how much of the talk so far is sent.
    _MOST: ClassVar[int] = 400
    _HISTORY: ClassVar[int] = 3000
    _TEMPERATURE: ClassVar[float] = 0.6

    def __init__(self, chooser: Any, hub: Callable[[], Any]) -> None:
        self._chooser = chooser
        self._hub = hub
        self._parser = ReplyParser()
        self._history = ChatHistory()
        self._redactor = QuestionRedactor()

    def reply(
        self,
        talk: CardTalk,
        said: str,
        *,
        history: Sequence[Turn] = (),
        stop: Callable[[], bool] = lambda: False,
    ) -> Iterator[AnswerEvent]:
        """What the partner answers to ``said``: a ``Begin``, pieces, and one ``Final``."""
        text, redacted = self._redactor.redact(said)
        try:
            llm, label, model, state = self._model(talk)
        except ProviderError as exc:
            yield Final(self._offline(exc))
            return
        if state is not None:
            yield Final(AssistantReply(state, provider=label))
            return
        yield Begin((), label, model)
        draft, usage = DraftStream(self._parser), None
        messages = [
            ChatMessage.system(talk.system()),
            *self._history.fit(history, self._HISTORY),
            ChatMessage.user(text),
        ]
        stream = ModelChat(llm).stream(
            messages, temperature=self._TEMPERATURE, max_tokens=self._MOST
        )
        try:
            for piece in stream:
                if stop():
                    yield Final(AssistantReply(ReplyKind.CANCELLED))
                    return
                usage = piece.usage or usage
                shown = draft.feed(piece.text)
                if shown:
                    yield Chunk(shown)
        except ProviderError as exc:
            logger.warning("assistant: the talk's model failed: %s", exc)
            yield Final(self._offline(exc, label, model))
            return
        # Boundary: the reply's worker has no caller to raise to.
        except Exception:
            logger.exception("assistant: a talk's reply failed")
            yield Final(AssistantReply(ReplyKind.FAILED))
            return
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
        answer = talk.marked(self._parser.visible(draft.raw).strip())
        logger.info("assistant: a talk's reply, %d chars, usage=%s", len(answer), usage)
        if not answer:
            yield Final(self._offline(ProviderError(WROTE_NOTHING), label, model))
            return
        yield Final(
            AssistantReply(
                ReplyKind.ANSWER,
                markdown=answer,
                provider=label,
                model=model,
                usage=usage,
                redacted=redacted,
            )
        )

    def _model(self, talk: CardTalk) -> tuple[Any, str, str, Optional[ReplyKind]]:
        """What answers, its provider's name and model, and why nothing can (None: it can).

        Raises:
            ProviderError: The model could not be built.
        """
        own = talk.model
        if not own.inherits:
            llm = self._hub().llm(provider=own.provider, model=own.model, mode=own.mode)
            return llm, own.provider, own.model, None
        pick = self._chooser.pick()
        refused = {NEEDS_SETUP: ReplyKind.NEEDS_SETUP, STOPPED: ReplyKind.STOPPED}
        if pick.state in refused:
            return None, pick.label, pick.model, refused[pick.state]
        hub = self._hub()
        llm = hub.llm(provider=pick.provider) if pick.provider else hub.llm()
        return llm, pick.label, pick.model, None

    @staticmethod
    def _offline(
        error: ProviderError, provider: str = "", model: str = ""
    ) -> AssistantReply:
        return AssistantReply(
            ReplyKind.OFFLINE,
            detail=message_of(error),
            provider=provider,
            model=model,
        )

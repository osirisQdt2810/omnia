"""The Assistant's conversations for one Omnia window: the open one outlives its page.

``SettingsDialog`` holds one :class:`AssistantSession`. The pane's page is drawn anew when the
language is switched (every frame is let go and rebuilt), and its frame is kept while the window
is open; the session is what survives the redraw: the open conversation, the answer still
streaming, the "Use my collection" choice and the service with its index and its canary.

**Many conversations.** The open one is a
:class:`~omnia.core.intelligence.assistant.conversation_record.ConversationRecord`; each finished
turn saves it (:class:`~omnia.core.intelligence.assistant.conversation_store.ConversationStore`,
one JSON file per conversation in the add-on's own ``user_files/assistant/conversations/``, on
this computer only, the newest 50 kept and every bookmarked one). **New conversation** starts an
empty one (saved with its first turn); the History popover opens, continues or deletes a saved
one (its rows: :class:`~.history.HistoryListing`); the bookmark marks the open one to keep. A
window opens on a new conversation. Its earlier turns are what each question is read with
(``history``).

With "Use my collection" on, each question gets its own
:class:`~omnia.core.intelligence.assistant.collection.CollectionContext`: the answer's worker reads the
collection through it — the facts, and every read the agent's tools make (ADR-070) — on Anki's
collection thread (``anki_compat.query_collection_and_wait``), never on the Qt main thread. The
facts sent come back on the reply, so the ``[C]`` source shows what the question was actually
sent with; a tool's source opens what it read. While the agent works, each tool it runs is a
step line on the page, replaced by the answer. A page attaches itself to hear the session's
pushes and detaches when it goes; an event that arrives while no page is attached updates the
thread, and the next page draws it.

Main thread only, apart from the answer's worker (``AnswerWorker``) and the index's warm-up,
which post back to it.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import (
    AssistantModelChooser,
    AssistantReply,
    AssistantService,
    AssistantSettings,
    Begin,
    Chunk,
    Citation,
    Final,
    ModelPick,
    ReplyKind,
    Step,
)
from omnia.core.intelligence.assistant.answering.prompting import SetupSnapshot
from omnia.core.intelligence.assistant.answering.talk import CardTalk
from omnia.core.intelligence.assistant.collection import (
    CardQuestion,
    CollectionContext,
    CollectionIndex,
)
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.intelligence.assistant.conversation_store import ConversationStore
from omnia.core.intelligence.assistant.guard import QuestionRedactor
from omnia.core.intelligence.assistant.knowledge import LiveFacts
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t, tr
from omnia.core.registry import get_registered, registered_features
from omnia.gui.shell.assistant.answer_view import AnswerView
from omnia.gui.shell.assistant.answer_worker import AnswerWorker
from omnia.gui.shell.assistant.history import HistoryListing

logger = get_logger("assistant")

#: The suggested questions every thread starts with (two more name switched-on features).
SUGGESTED = (
    Text(
        "What happens if I use Memory Stages together with Auto Flip?",
        "Dùng Memory Stages cùng Auto Flip thì chuyện gì xảy ra?",
    ),
    Text(
        "Which features can change the grade of a card?",
        "Những tính năng nào có thể đổi điểm của một thẻ?",
    ),
    Text(
        "How do I copy my decks to another computer?",
        "Làm sao chép deck sang máy tính khác?",
    ),
    Text(
        "How do I run a language model on my own computer?",
        "Làm sao chạy model ngôn ngữ ngay trên máy tính của tôi?",
    ),
    Text(
        "How do I answer a card by voice?",
        "Làm sao trả lời thẻ bằng giọng nói?",
    ),
    Text(
        "What does the Sample Library offer?",
        "Sample Library có những gì?",
    ),
)
_ABOUT = Text("What does {feature} do?", "{feature} có tác dụng gì?")


@dataclass
class _Pending:
    """The question being answered, and what has streamed so far."""

    request: int
    question: str
    #: What the model is asked, when it is not the question shown (a question about a card).
    sent: str = ""
    streamed: str = ""
    citations: tuple[Citation, ...] = ()
    provider: str = ""
    step: str = ""


class AssistantSession:
    """One window's conversations with the Assistant (see the module docstring).

    Args:
        manager: The plugin manager (the config, the provider view, the grader order).
        post: Runs a callback on the main thread (``anki_compat.run_on_main``).
        worker: Runs answers off the main thread (built on ``post`` by default).
        service: The Assistant's service (built on first use by default).
        runtime: The omnia-infer runtime the chooser reads (the process-wide one by default).
        read_collection: Runs ``fn(view)`` against the collection, where it may be read
            (on Anki's collection thread by default; a test hands a stub view).
        store: Where conversations are kept (the add-on's ``user_files`` by default).
        clock: Seconds since the epoch (when a conversation started and was added to).
        follow_message: Answer in the language each question is written in; False: in the
            interface's (the panel about a card, whose prompts are written once; ADR-146).
    """

    def __init__(
        self,
        manager: Any,
        *,
        post: Optional[Callable[[Callable[[], None]], None]] = None,
        worker: Optional[AnswerWorker] = None,
        service: Optional[AssistantService] = None,
        runtime: Any = None,
        read_collection: Optional[Callable[[Callable[[Any], Any]], Any]] = None,
        store: Optional[ConversationStore] = None,
        clock: Callable[[], float] = time.time,
        follow_message: bool = True,
    ) -> None:
        if post is None:
            from omnia.core.system import anki_compat

            post = anki_compat.run_on_main
        self._manager = manager
        self._post = post
        self._worker = worker or AnswerWorker(post)
        self._service = service
        self._runtime = runtime
        self._read_collection = read_collection or _read_collection
        self._store = store
        self._clock = clock
        self._follow_message = follow_message
        self._open = ConversationRecord.new(clock())
        self._pending: Optional[_Pending] = None
        self._view = AnswerView()
        self._listener: Optional[Callable[[str, dict[str, Any]], None]] = None
        self._redactor = QuestionRedactor()
        self._service_lock = threading.Lock()
        # The learner's templates and notes, kept for the window and refreshed per question
        # (only what changed is read again, ADR-069).
        self._index = CollectionIndex(Tokenizer())

    # --- the service --------------------------------------------------------------------
    @property
    def service(self) -> AssistantService:
        """The Assistant's service, built on first use (the guides, the facts, the chooser).

        Under a lock: the warm-up builds it on its own thread, and a question asked at once
        must get the same one rather than a second.
        """
        with self._service_lock:
            if self._service is None:
                repo = self._manager.config
                self._service = AssistantService.create(
                    registry=get_registered(),
                    lookup=services.lookup,
                    chooser=AssistantModelChooser(repo, self._omnia_infer(repo)),
                    hub=lambda: self._manager.provider_view("assistant"),
                    code=AssistantService.shipped_code(),
                )
            return self._service

    def speech(self) -> Any:
        """The speech-to-text provider a spoken question is transcribed with.

        The Assistant's own choice for speech, else Omnia's default (ADR-048): built per
        question, so a settings change applies to the next one.
        """
        return self._manager.provider_view("assistant").stt()

    def live_speech(self) -> Any:
        """The live counterpart of :meth:`speech` (ADR-120): the same choice's model over
        omnia-infer's live transcription, or None when the choice is no endpoint of the
        learner's own. Built per question; cheap (no network)."""
        return self._manager.provider_view("assistant").streaming_stt()

    def model_pick(self) -> ModelPick:
        """The model the next question would be answered by (the composer's Model chip):
        read afresh, so a choice made in AI settings shows at once."""
        repo = self._manager.config
        return AssistantModelChooser(repo, self._omnia_infer(repo)).pick()

    def _omnia_infer(self, repo: Any) -> Any:
        if self._runtime is not None:
            return self._runtime
        try:
            from omnia.core.system.native_runtimes.omnia_infer import default_runtime

            return default_runtime(repo)
        # Boundary: without the runtime the chooser skips the local model, nothing else.
        except Exception:
            logger.exception("assistant: the omnia-infer runtime is unavailable")
            return None

    def warm(
        self, spawn: Optional[Callable[[Callable[[], None]], None]] = None
    ) -> None:
        """Index the guides and the code off the main thread, if they changed (the pane just
        opened)."""
        from omnia.core.system.native_runtimes.omnia_infer import in_background

        def build() -> None:
            try:
                # The service too: building it reads the sample guides from disk, which is no
                # work for the Qt thread.
                self.service.knowledge.ensure_built()
            # Boundary: a warm-up that fails leaves the first question to build the index.
            except Exception:
                logger.exception("assistant: could not index the guides")

        if spawn is not None:
            spawn(build)
        else:
            in_background(build, "omnia-assistant-index")

    # --- the page -----------------------------------------------------------------------
    def attach(self, listener: Callable[[str, dict[str, Any]], None]) -> None:
        """Push this session's events to ``listener(method, payload)`` (the page on screen)."""
        self._listener = listener

    def detach(self, listener: Callable[[str, dict[str, Any]], None]) -> None:
        """Stop pushing to ``listener`` (its page is going); another may have replaced it."""
        if self._listener == listener:
            self._listener = None

    def state(self) -> dict[str, Any]:
        """Everything a freshly drawn page shows, in the current language."""
        pending = None
        if self._pending is not None:
            pending = {
                "request": self._pending.request,
                "question": self._pending.question,
                "streamed": self._pending.streamed,
                "citations": [self._view.citation(c) for c in self._pending.citations],
                "step": self._pending.step,
            }
        return {
            **self._thread(),
            "pending": pending,
            "share": self.settings.share_setup(),
            "cards": self.settings.include_cards(),
            "suggestions": self.suggestions(),
        }

    def _thread(self) -> dict[str, Any]:
        """The open conversation as the page draws it: its id, title, bookmark, turns and
        footer."""
        turns = self._open.turns
        return {
            "conversation": self._open.id,
            "title": self._open.title,
            "bookmarked": self._open.bookmarked,
            "thread": [
                {"question": turn.question, "reply": self._view.reply(turn.reply)}
                for turn in turns
            ],
            "footer": next(
                (
                    self._view.footer(turn.reply)
                    for turn in reversed(turns)
                    if turn.reply.provider
                ),
                "",
            ),
        }

    @property
    def settings(self) -> AssistantSettings:
        """``[assistant]``."""
        return AssistantSettings(self._manager.config)

    def suggestions(self) -> list[str]:
        """The suggested questions: the fixed ones, then two about switched-on features."""
        found = [tr(question) for question in SUGGESTED]
        named = 0
        for plugin_id, cls in sorted(registered_features().items()):
            if named == 2 or not cls.guide:
                continue
            if self._manager.config.is_enabled(plugin_id):
                found.append(tr(_ABOUT.format(feature=cls.name or plugin_id)))
                named += 1
        return found

    # --- asking -------------------------------------------------------------------------
    @property
    def busy(self) -> bool:
        """Whether an answer is still coming."""
        return self._worker.busy

    @property
    def last_reply(self) -> Optional[AssistantReply]:
        """The open conversation's last reply (None before the first)."""
        turns = self._open.turns
        return turns[-1].reply if turns else None

    @property
    def replies(self) -> tuple[AssistantReply, ...]:
        """The open conversation's replies, oldest first."""
        return tuple(turn.reply for turn in self._open.turns)

    @property
    def has_context(self) -> bool:
        """Whether the next question is read with an earlier one (a stopped or refused answer
        leaves nothing to read)."""
        return bool(self._open.history())

    def recall(self, question: str, reply: AssistantReply, *, sent: str = "") -> None:
        """Put an answer kept from before in the open conversation, as if just answered (no
        model is asked), so a follow-up is read with it."""
        sent = self._redactor.redact(sent)[0]
        question = self._redactor.redact(question)[0]
        self._open.add(question, reply, self._clock(), sent=sent)
        self._save()

    def ask(
        self,
        question: str,
        *,
        card: Optional[CardQuestion] = None,
        talk: Optional[CardTalk] = None,
        sent: str = "",
    ) -> dict[str, Any]:
        """Start answering ``question`` (main thread; the answer streams to the page).

        Args:
            question: What the learner asked, as the thread shows it.
            card: It is about the card on the screen (ADR-146): what the guard and the model
                read of it.
            talk: It is said in this talk about the card: the partner answers, not the
                Assistant.
            sent: What the partner is told when it is not ``question`` (a button's words).

        Returns:
            ``{"request": id}``, or ``{"error": …}`` while another answer is still coming.
        """
        if self._worker.busy:
            return {
                "error": t(
                    "Wait for the answer, or press Stop.",
                    "Hãy chờ câu trả lời, hoặc bấm Dừng.",
                )
            }
        text = (question or "").strip()
        if talk is not None:
            return self._say(text, talk, sent)
        try:
            repo = self._manager.config
            settings = self.settings
            share = settings.share_setup()
            setup = SetupSnapshot(repo, get_registered()) if share else None
            live = self._live_facts() if share else None
            collection = (
                self._collection(include_cards=settings.include_cards())
                if share
                else None
            )
        # Boundary: the page must get an answer it can act on, never a silent None that
        # leaves its box closed.
        except Exception:
            logger.exception("assistant: could not start answering")
            return {
                "error": t(
                    "The question could not be asked — see the Omnia log.",
                    "Không gửi được câu hỏi — xem log của Omnia.",
                )
            }
        history = self._open.history()
        previous = self._open.last_question()
        language = i18n.language()

        def run(stop: Callable[[], bool]) -> Any:
            # Built here, on the answer's own thread, when the warm-up has not finished: a
            # question asked at once never holds Anki up.
            return self.service.answer_stream(
                text,
                history=history,
                setup=setup,
                live_facts=live,
                collection=collection,
                language=language,
                previous=previous,
                stop=stop,
                card=card,
                follow_message=self._follow_message,
            )

        request = self._worker.ask(run, self._on_event)
        self._pending = _Pending(request, text, card.prompt() if card else "")
        return {"request": request}

    def _say(self, text: str, talk: CardTalk, sent: str) -> dict[str, Any]:
        """Say something in ``talk``: nothing of the learner's setup or collection is sent."""
        history = self._open.history()
        request = self._worker.ask(
            lambda stop: self.service.talk.reply(
                talk, sent or text, history=history, stop=stop
            ),
            self._on_event,
        )
        self._pending = _Pending(request, text, sent)
        return {"request": request}

    def stop(self) -> None:
        """The learner pressed Stop: the answer ends, and the thread says it was stopped.

        A ``final`` is pushed even when no answer is known to be coming, so a page whose turn
        never started cannot be left waiting with its box closed.
        """
        pending, self._pending = self._pending, None
        request = pending.request if pending is not None else self._worker.request
        self._worker.stop()
        reply = AssistantReply(ReplyKind.CANCELLED)
        if pending is not None:
            self._add(pending, reply)
        self._push(
            "final",
            {
                "request": request,
                "reply": self._view.reply(reply),
                "title": self._open.title,
            },
        )

    # --- conversations ------------------------------------------------------------------
    def new_conversation(self) -> dict[str, Any]:
        """Start an empty conversation (an answer still coming is stopped first); the one
        that was open stays in the list."""
        self._halt()
        self._open = ConversationRecord.new(self._clock())
        return {"conversation": self._open.id}

    def swap(self, record: Optional[ConversationRecord]) -> ConversationRecord:
        """Open ``record`` (None: an empty conversation) in place of the one that is open,
        which is handed back: the panel keeps a card's questions and its talk apart."""
        self._halt()
        before, self._open = (
            self._open,
            record or ConversationRecord.new(self._clock()),
        )
        return before

    def conversations(self) -> dict[str, Any]:
        """The saved conversations, the one last added to first: ``{conversations: [{id,
        title, ago, when, open, bookmarked}]}``."""
        listing = HistoryListing(self._clock())
        return {"conversations": listing.rows(self.store.recent(), self._open.id)}

    def bookmark(self, on: bool) -> dict[str, Any]:
        """Bookmark the open conversation (``on``) or not, and save it: a bookmarked one is
        kept beyond the newest 50. One with no turn yet is not saved, so it cannot be.
        """
        if not self._open.turns:
            return {
                "error": t(
                    "Ask a question first: a conversation is kept from its first answer.",
                    "Hãy hỏi trước: cuộc hội thoại được lưu từ câu trả lời đầu tiên.",
                )
            }
        self._open.bookmarked = on
        self._save()
        return {"conversation": self._open.id, "bookmarked": self._open.bookmarked}

    def open_conversation(self, conversation_id: str) -> dict[str, Any]:
        """Open a saved conversation to read and continue (an answer still coming is
        stopped first): its thread, or ``{"error": …}`` when it is gone."""
        record = self.store.load(conversation_id)
        if record is None:
            return {
                "error": t(
                    "That conversation is no longer saved.",
                    "Cuộc trò chuyện đó không còn được lưu.",
                )
            }
        self._halt()
        self._open = record
        return self._thread()

    def delete_conversation(self, conversation_id: str) -> dict[str, Any]:
        """Delete a saved conversation; deleting the open one starts a new one
        (``cleared``)."""
        self.store.delete(conversation_id)
        cleared = conversation_id == self._open.id
        if cleared:
            self.new_conversation()
        return {
            **self.conversations(),
            "conversation": self._open.id,
            "cleared": cleared,
        }

    @property
    def store(self) -> ConversationStore:
        """Where conversations are kept: the add-on's ``user_files/assistant/conversations``."""
        if self._store is None:
            from omnia import addon_user_files_dir

            self._store = ConversationStore(
                addon_user_files_dir() / "assistant" / "conversations"
            )
        return self._store

    def _halt(self) -> None:
        self._worker.stop()
        self._pending = None

    def _save(self) -> None:
        try:
            self.store.save(self._open)
        # Boundary: a conversation that cannot be saved is still on screen and answered.
        except Exception:
            logger.exception("assistant: could not save the conversation")

    def close(self) -> None:
        """The window is going: stop any answer (every finished turn is already saved)."""
        self._worker.stop()
        self._pending = None
        self._listener = None

    def browse(self, deck: str) -> bool:
        """Open Anki's Browse window on ``deck``, if an answer's collection facts or deck
        sources named it.

        Only a deck one of this thread's answers describes: the page cannot make Omnia open
        anything else. Read-only: Browse shows the cards, it changes nothing.
        """
        named = {
            name for turn in self._open.turns for name in turn.reply.collection_decks
        }
        if deck not in named:
            logger.warning("assistant: refused to browse a deck no answer named")
            return False
        from omnia.core.system import anki_compat

        anki_compat.open_browser(f'deck:"{anki_compat.escape_search_term(deck)}"')
        return True

    def browse_note(self, note_id: str) -> bool:
        """Open Anki's Browse window on a note, if one of this thread's answers cites it.

        Only a note an answer cites: the page cannot make Omnia open anything else.
        Read-only: Browse shows the note, it changes nothing.
        """
        cited = {
            citation.ref.path
            for turn in self._open.turns
            for citation in turn.reply.citations
            if citation.ref.kind == "note"
        }
        if note_id not in cited or not note_id.isdigit():
            logger.warning("assistant: refused to browse a note no answer cited")
            return False
        from omnia.core.system import anki_compat

        anki_compat.open_browser(f"nid:{int(note_id)}")
        return True

    def _collection(self, *, include_cards: bool) -> CollectionContext:
        """One question's collection reads (the registry's features, the grading order)."""
        return CollectionContext.create(
            self._read_collection,
            repo=self._manager.config,
            registry=get_registered(),
            graders=self._manager.grader_order,
            include_cards=include_cards,
            index=self._index,
        )

    def _live_facts(self) -> LiveFacts:
        repo = self._manager.config
        enabled = {}
        for plugin_id in get_registered():
            try:
                enabled[plugin_id] = bool(repo.is_enabled(plugin_id))
            # Boundary: a switch that cannot be read is left out of what is sent.
            except Exception:
                logger.exception("assistant: cannot read whether %s is on", plugin_id)
        return LiveFacts(enabled=enabled, graders=self._manager.grader_order())

    # --- events (main thread) -----------------------------------------------------------
    def _on_event(self, request: int, event: Any) -> None:
        pending = self._pending
        if pending is None or pending.request != request:
            return
        if isinstance(event, Begin):
            pending.citations, pending.provider = event.citations, event.provider
            self._push(
                "begin",
                {
                    "request": request,
                    "citations": [self._view.citation(c) for c in event.citations],
                    "provider": event.provider,
                    "local": event.local,
                },
            )
        elif isinstance(event, Step):
            # The draft so far was the model thinking aloud before a tool: it goes.
            pending.streamed, pending.step = "", tr(event.label)
            pending.citations = event.citations or pending.citations
            self._push(
                "step",
                {
                    "request": request,
                    "label": pending.step,
                    "tool": event.tool,
                    "citations": [self._view.citation(c) for c in pending.citations],
                },
            )
        elif isinstance(event, Chunk):
            pending.streamed += event.text
            self._push("chunk", {"request": request, "text": event.text})
        elif isinstance(event, Final):
            self._finish(pending, event.reply)

    def _finish(self, pending: _Pending, reply: AssistantReply) -> None:
        self._pending = None
        self._add(pending, reply)
        self._push(
            "final",
            {
                "request": pending.request,
                "reply": self._view.reply(reply),
                "footer": self._view.footer(reply),
                "title": self._open.title,
            },
        )

    def _add(self, pending: _Pending, reply: AssistantReply) -> None:
        """Keep the finished turn, both its wordings redacted."""
        question, sent = (
            self._redactor.redact(text)[0] for text in (pending.question, pending.sent)
        )
        self._open.add(question, reply, self._clock(), sent=sent)
        self._save()

    def _push(self, method: str, payload: dict[str, Any]) -> None:
        if self._listener is not None:
            self._listener(method, payload)


def _read_collection(fn: Callable[[Any], Any]) -> Any:
    """Run ``fn(view)`` on Anki's collection thread and wait for it (from the answer's worker)."""
    from omnia.core.intelligence.assistant.collection import AnkiCollectionView
    from omnia.core.system import anki_compat

    return anki_compat.query_collection_and_wait(
        lambda col: fn(AnkiCollectionView(col))
    )

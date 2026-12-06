"""The Assistant's conversation for one Omnia window: it outlives its page, not its window.

``SettingsDialog`` holds one :class:`AssistantSession`. The pane's page is drawn anew when the
language is switched (every frame is let go and rebuilt), and its frame is kept while the window
is open; the session is what survives the redraw: the thread, the answer still streaming, the
"Use my collection" choice and the service with its index and its canary.

With "Use my collection" on, each question gets its own
:class:`~omnia.core.assistant.collection.CollectionContext`: the answer's worker reads the
collection through it, on Anki's collection thread (``anki_compat.query_collection_and_wait``),
never on the Qt main thread. The facts sent come back on the reply, so "What is sent" and the
``[C]`` source show what the last question was actually sent with. A page attaches itself to
hear the session's pushes and detaches when it goes; an event that arrives while no page is
attached updates the thread, and the next page draws it.

Main thread only, apart from the answer's worker (``AnswerWorker``) and the index's warm-up,
which post back to it.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core import i18n, services
from omnia.core.assistant import (
    AssistantModelChooser,
    AssistantReply,
    AssistantService,
    AssistantSettings,
    Begin,
    Chunk,
    Citation,
    Final,
    ReplyKind,
)
from omnia.core.assistant.collection import CollectionContext, CollectionIndex
from omnia.core.assistant.guard import QuestionRedactor
from omnia.core.assistant.knowledge import LiveFacts
from omnia.core.assistant.prompting import Conversation, SetupSnapshot
from omnia.core.assistant.retrieval import Tokenizer
from omnia.core.i18n import Text, t, tr
from omnia.core.logging import get_logger
from omnia.core.registry import get_registered, registered_features
from omnia.gui.assistant.answer_view import AnswerView
from omnia.gui.assistant.answer_worker import AnswerWorker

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
    streamed: str = ""
    citations: tuple[Citation, ...] = ()
    provider: str = ""


@dataclass
class _Turn:
    """One asked question and its reply, kept to redraw the thread in any language."""

    question: str
    reply: AssistantReply = field(
        default_factory=lambda: AssistantReply(ReplyKind.UNKNOWN)
    )


class AssistantSession:
    """One window's conversation with the Assistant (see the module docstring).

    Args:
        manager: The plugin manager (the config, the provider view, the grader order).
        post: Runs a callback on the main thread (``anki_compat.run_on_main``).
        worker: Runs answers off the main thread (built on ``post`` by default).
        service: The Assistant's service (built on first use by default).
        runtime: The omnia-infer runtime the chooser reads (the process-wide one by default).
        read_collection: Runs ``fn(view)`` against the collection, where it may be read
            (on Anki's collection thread by default; a test hands a stub view).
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
    ) -> None:
        if post is None:
            from omnia.core import anki_compat

            post = anki_compat.run_on_main
        self._manager = manager
        self._post = post
        self._worker = worker or AnswerWorker(post)
        self._service = service
        self._runtime = runtime
        self._read_collection = read_collection or _read_collection
        self._thread = Conversation()
        self._turns: list[_Turn] = []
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

    def _omnia_infer(self, repo: Any) -> Any:
        if self._runtime is not None:
            return self._runtime
        try:
            from omnia.core.runtime.omnia_infer import default_runtime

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
        from omnia.core.runtime.omnia_infer import in_background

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
            }
        return {
            "thread": [
                {"question": turn.question, "reply": self._view.reply(turn.reply)}
                for turn in self._turns
            ],
            "pending": pending,
            "share": self.settings.share_setup(),
            "cards": self.settings.include_cards(),
            "suggestions": self.suggestions(),
            "footer": next(
                (
                    self._view.footer(turn.reply)
                    for turn in reversed(self._turns)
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
    def ask(self, question: str) -> dict[str, Any]:
        """Start answering ``question`` (main thread; the answer streams to the page).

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
            service = self.service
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
        history = self._thread.history(2)
        previous = self._thread.last_question()
        language = i18n.language()

        def run(stop: Callable[[], bool]) -> Any:
            return service.answer_stream(
                text,
                history=history,
                setup=setup,
                live_facts=live,
                collection=collection,
                language=language,
                previous=previous,
                stop=stop,
            )

        request = self._worker.ask(run, self._on_event)
        self._pending = _Pending(request, text)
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
            self._turns.append(_Turn(self._redactor.redact(pending.question)[0], reply))
        self._push("final", {"request": request, "reply": self._view.reply(reply)})

    def clear(self) -> None:
        """Forget the thread (an answer still coming is stopped first)."""
        self._worker.stop()
        self._pending = None
        self._thread.clear()
        self._turns.clear()

    def close(self) -> None:
        """The window is going: stop any answer; nothing is kept."""
        self._worker.stop()
        self._pending = None
        self._listener = None

    def sent_preview(self) -> dict[str, str]:
        """What "Use my collection" sends ("What is sent").

        Returns:
            ``{text, collection, collection_note}``: the setup sent with every question, as
            it reads now; the collection facts, card templates and notes the last question was
            sent with, exactly; and
            what to say instead when there were none (in the current language).
        """
        repo = self._manager.config
        setup = SetupSnapshot(repo, get_registered()).text()
        live = self.service.facts.live_text(self._live_facts())
        last = next(
            (turn.reply for turn in reversed(self._turns) if turn.reply.provider), None
        )
        note = ""
        if last is None:
            note = t(
                "Nothing yet: the collection facts are chosen for each question (the decks "
                "and note types it names, the selected deck, the card under review).",
                "Chưa có: thông tin bộ sưu tập được chọn theo từng câu hỏi (deck và note "
                "type được nhắc tới, deck đang chọn, thẻ đang ôn).",
            )
        elif not last.collection and not last.collection_sources:
            note = t(
                "Nothing from your collection was sent with your last question.",
                "Câu hỏi gần nhất không gửi kèm gì từ bộ sưu tập của bạn.",
            )
        return {
            "text": f"{setup}\n{live}",
            "collection": (
                "\n\n".join(p for p in (last.collection, last.collection_sources) if p)
                if last is not None
                else ""
            ),
            "collection_note": note,
        }

    def browse(self, deck: str) -> bool:
        """Open Anki's Browse window on ``deck``, if an answer's collection facts named it.

        Only a deck one of this thread's answers describes: the page cannot make Omnia open
        anything else. Read-only: Browse shows the cards, it changes nothing.
        """
        named = {name for turn in self._turns for name in turn.reply.collection_decks}
        if deck not in named:
            logger.warning("assistant: refused to browse a deck no answer named")
            return False
        from omnia.core import anki_compat

        anki_compat.open_browser(f'deck:"{anki_compat.escape_search_term(deck)}"')
        return True

    def browse_note(self, note_id: str) -> bool:
        """Open Anki's Browse window on a note, if one of this thread's answers cites it.

        Only a note an answer cites: the page cannot make Omnia open anything else.
        Read-only: Browse shows the note, it changes nothing.
        """
        cited = {
            citation.ref.path
            for turn in self._turns
            for citation in turn.reply.citations
            if citation.ref.kind == "note"
        }
        if note_id not in cited or not note_id.isdigit():
            logger.warning("assistant: refused to browse a note no answer cited")
            return False
        from omnia.core import anki_compat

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
        elif isinstance(event, Chunk):
            pending.streamed += event.text
            self._push("chunk", {"request": request, "text": event.text})
        elif isinstance(event, Final):
            self._finish(pending, event.reply)

    def _finish(self, pending: _Pending, reply: AssistantReply) -> None:
        self._pending = None
        question = self._redactor.redact(pending.question)[0]
        answered = reply.kind not in (ReplyKind.CANCELLED,) and not reply.kind.refused
        self._thread.add(question, reply.markdown, in_scope=answered)
        self._turns.append(_Turn(question, reply))
        self._push(
            "final",
            {
                "request": pending.request,
                "reply": self._view.reply(reply),
                "footer": self._view.footer(reply),
            },
        )

    def _push(self, method: str, payload: dict[str, Any]) -> None:
        if self._listener is not None:
            self._listener(method, payload)


def _read_collection(fn: Callable[[Any], Any]) -> Any:
    """Run ``fn(view)`` on Anki's collection thread and wait for it (from the answer's worker)."""
    from omnia.core import anki_compat
    from omnia.core.assistant.collection import AnkiCollectionView

    return anki_compat.query_collection_and_wait(
        lambda col: fn(AnkiCollectionView(col))
    )

"""Answers given on the card on screen, as core events: :class:`AnswerEvents` (ADR-094).

Whoever draws a question with its own answers (Memory Stages' options, a card template's own
quiz) knows whether the learner got it right; whoever grades does not. This seam joins the two
without either knowing the other (ADR-019):

* **the owner publishes** what was answered (:meth:`AnswerEvents.publish`): how many items were
  right out of how many, and how long it took. A card template does it from the page with a
  ``pycmd`` message under the reserved namespace :data:`NAMESPACE`::

      pycmd("omnia:answer:quiz:<correct>:<total>:<elapsed_ms>[:<card_id>]")

  where ``card_id`` is ``window.omniaCard.card_id``. Taken only from the live reviewer, for the
  card it shows: Card Layout and the Previewer render the same template. ``0`` of ``0`` says the
  template asked nothing this time (a hint round): a grader then grades nothing;
* **a grader subscribes** (:meth:`AnswerEvents.subscribe`) and grades the event its own way. With
  no subscriber, nothing happens: the learner's press decides. What a subscriber answers (its
  grade, ``{"ease": 3}``) goes back to the template that reported, so it can say how the card
  was graded; core reads none of it.

An event belongs to one question: :meth:`AnswerEvents.latest` forgets it when a question is
shown or the review ends.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat

logger = get_logger()

#: The router namespace of the seam's own ``pycmd`` op (reserved: no plugin may take it).
NAMESPACE = "answer"
#: What a card template sends to report its own quiz.
QUIZ_MESSAGE = "omnia:answer:quiz"
#: The kinds of answer an event carries.
CHOICE = "choice"
QUIZ = "quiz"

#: ``(card, event) -> what it tells the reporter, or None``: a subscriber's reaction to an answer.
AnswerSubscriber = Callable[[Any, "AnswerEvent"], Optional[Mapping[str, Any]]]


@dataclass(frozen=True)
class AnswerEvent:
    """One answer given on a card, as its owner reported it.

    Attributes:
        card_id: The card answered; 0 in a parsed report that named none.
        kind: :data:`CHOICE` (an option picked) or :data:`QUIZ` (a template's own quiz).
        correct: Items answered right (``0 <= correct <= total``).
        total: Items asked (``0``: nothing was asked this showing).
        elapsed_ms: How long the learner took, in milliseconds (``>= 0``).
    """

    card_id: int
    kind: str
    correct: int
    total: int
    elapsed_ms: int = 0

    @classmethod
    def parse(cls, data: Mapping[str, Any], kind: str) -> Optional[AnswerEvent]:
        """Read a report from a bridge payload, or None when it is not a valid one.

        Accepts the compact message's positional ``args`` (``["3", "4", "5200", "1234"]``) and
        the JSON form's named keys (``{"correct": 3, "total": 4, "elapsed_ms": 5200,
        "card_id": 1234}``); ``elapsed_ms`` and ``card_id`` are optional (a missing card id
        reads 0). Anything else — a non-number, a negative, more right than asked — is
        refused: the report comes from template code a user wrote, and a wrong grade teaches
        FSRS something false.
        """
        args = data.get("args")
        if isinstance(args, Sequence) and not isinstance(args, str):
            values: list[Any] = list(args)[:4]
        else:
            values = [
                data.get("correct"),
                data.get("total"),
                data.get("elapsed_ms", 0),
                data.get("card_id"),
            ]
        if len(values) == 2:
            values.append(0)
        if len(values) == 3:
            values.append(None)
        try:
            correct, total, elapsed = (int(str(v).strip()) for v in values[:3])
            card_id = 0 if values[3] in (None, "") else int(str(values[3]).strip())
        except (TypeError, ValueError):
            return None
        if not 0 <= correct <= total or elapsed < 0:
            return None
        return cls(card_id, kind, correct, total, elapsed)

    @property
    def asked(self) -> bool:
        """Whether anything was asked; ``0`` of ``0`` grades nothing."""
        return self.total > 0

    @property
    def share(self) -> float:
        """The share answered right, 0..1 (0.0 when nothing was asked)."""
        return self.correct / self.total if self.total > 0 else 0.0


def reports_quiz(template_source: str) -> bool:
    """Whether a card template's source reports its own quiz (:data:`QUIZ_MESSAGE`)."""
    # ponytail: only the compact form (the documented one, and what the samples use) is
    # recognised -- a template building the JSON envelope is not seen as reporting until a
    # report arrives; match '"op": "quiz"' too if such templates turn up.
    return QUIZ_MESSAGE in template_source


class AnswerEvents:
    """The answers given on the card on screen, and who is told of them.

    Args:
        web: The web injector, whose router carries a template's ``quiz`` messages.
    """

    def __init__(self, web: WebInjector) -> None:
        self._web = web
        self._subscribers: dict[str, AnswerSubscriber] = {}
        self._latest: dict[int, AnswerEvent] = {}

    def install(self) -> None:
        """Route a template's reports; forget the answers as the reviewer moves on."""
        self._web.add_handler(NAMESPACE, "quiz", self._on_quiz)
        anki_compat.subscribe_hook("reviewer_did_show_question", self._forget)
        anki_compat.subscribe_hook("reviewer_will_end", self._forget)

    def uninstall(self) -> None:
        """Undo :meth:`install`."""
        self._web.remove(NAMESPACE)
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._forget)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._forget)
        self._latest.clear()

    # --- the owner's side -------------------------------------------------------------------
    def publish(
        self, card: Any, kind: str, correct: int, total: int, elapsed_ms: int
    ) -> AnswerEvent:
        """``card`` was answered: tell every subscriber, each isolated, and keep it.

        A subscriber that raises is logged and skipped: the others are still told.
        """
        event = AnswerEvent(
            int(card.id), kind, int(correct), int(total), max(0, int(elapsed_ms))
        )
        self._tell(card, event)
        return event

    def _tell(self, card: Any, event: AnswerEvent) -> dict[str, Any]:
        """Keep ``event`` and tell every subscriber; their answers, merged."""
        self._latest[event.card_id] = event
        said: dict[str, Any] = {}
        for plugin_id, fn in list(self._subscribers.items()):
            try:
                reply = fn(card, event)
            except Exception:
                logger.exception(
                    "answer events: %s could not take an answer", plugin_id
                )
                continue
            if isinstance(reply, Mapping):
                said.update(reply)
        return said

    def latest(self, card: Any) -> Optional[AnswerEvent]:
        """The last answer given on ``card``'s question on screen, if any."""
        return self._latest.get(int(getattr(card, "id", 0) or 0))

    # --- the grader's side ------------------------------------------------------------------
    def subscribe(self, plugin_id: str, fn: AnswerSubscriber) -> None:
        """Call ``fn(card, event)`` for every answer published (replaces ``plugin_id``'s)."""
        self._subscribers[plugin_id] = fn

    def unsubscribe(self, plugin_id: str) -> None:
        """Stop telling ``plugin_id`` (safe if it never subscribed)."""
        self._subscribers.pop(plugin_id, None)

    # --- routing ----------------------------------------------------------------------------
    def _on_quiz(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A card template reports its quiz (only the live reviewer's, for its own card)."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        # A refusal's "error" is for the calling script and the log; no Omnia window shows it.
        if reviewer is None or context is not reviewer or card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        event = AnswerEvent.parse(data, QUIZ)
        if event is None:
            return {"ok": False, "error": "invalid quiz report"}  # i18n: keep
        if event.card_id and event.card_id != int(card.id):
            return {"ok": False, "error": "report is for another card"}  # i18n: keep
        published = AnswerEvent(
            int(card.id), QUIZ, event.correct, event.total, event.elapsed_ms
        )
        return {**self._tell(card, published), "ok": True}

    def _forget(self, *_args: Any) -> None:
        self._latest.clear()

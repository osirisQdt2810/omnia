"""Spoken answers to the card on screen: :class:`VoiceInput`, the seam between a voice and a card.

Voice Answer hears an answer; it does not know what a card asks for. A card's question is drawn
by whoever owns it: Anki's ``{{type:}}`` box, Memory Stages' answer panel, a sample's template.
This seam joins the two without either knowing the other (ADR-019):

* **the owner declares** what answers the card, as it draws it: from Python
  (:meth:`VoiceInput.expect`) or from the page, with a ``pycmd`` message under the reserved
  namespace :data:`NAMESPACE` (op ``expect``, accepted only from the live reviewer);
* **the voice publishes** what was said (:meth:`VoiceInput.publish`): it is read against the
  card's expectation in Python (pure, :mod:`.expectation`) and posted into the card webview as a
  DOM event, :data:`EVENT`, whose ``detail`` carries the words and how they read;
* **the owner applies it** exactly as a tap or a key would, and grades it as it always does. A
  page that declared nothing, or does not listen, simply ignores the event; the publisher then
  answers the card its own way.

Expectations belong to one question: those of other cards are forgotten when a question is
shown, and every one when an answer is shown or the review ends.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.voice_input.expectation import Expectation, Resolution
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat

logger = get_logger()

#: The router namespace of the seam's own ``pycmd`` op (reserved: no plugin may take it).
NAMESPACE = "voice_input"
#: The DOM event a spoken answer arrives as, on ``document``.
EVENT = "omnia-voice"

_DISPATCH = """(function (detail) {
  try {
    document.dispatchEvent(new CustomEvent(__EVENT__, {detail: detail}));
  } catch (e) {
    /* a page without CustomEvent: nothing listens there */
  }
})(__DETAIL__);"""


class VoiceInput:
    """What each card on screen expects to be answered with, and spoken answers to it.

    Args:
        web: The web injector, whose router carries the page's ``expect`` messages.
    """

    def __init__(self, web: WebInjector) -> None:
        self._web = web
        self._expected: dict[int, Expectation] = {}

    def install(self) -> None:
        """Route the page's declarations; forget them as the reviewer moves on."""
        self._web.add_handler(NAMESPACE, "expect", self._on_expect)
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_did_show_answer", self._forget_all)
        anki_compat.subscribe_hook("reviewer_will_end", self._forget_all)

    def uninstall(self) -> None:
        """Undo :meth:`install`."""
        self._web.remove(NAMESPACE)
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_did_show_answer", self._forget_all)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._forget_all)
        self._expected.clear()

    # --- the owner's side -------------------------------------------------------------------
    def expect(self, card_id: int, expectation: Expectation) -> None:
        """``card_id``'s question is answered with ``expectation`` (declared as it is drawn)."""
        self._expected[int(card_id)] = expectation

    def forget(self, card_id: int) -> None:
        """``card_id``'s question expects nothing declared any more (safe when it never did)."""
        self._expected.pop(int(card_id), None)

    def expected(self, card_id: int) -> Optional[Expectation]:
        """What ``card_id``'s question was declared to expect, if anything."""
        return self._expected.get(int(card_id))

    # --- the voice's side -------------------------------------------------------------------
    def publish(
        self,
        card_id: int,
        text: str,
        *,
        language: str = "",
        latency_s: Optional[float] = None,
    ) -> Optional[Resolution]:
        """Hand what was said (``""``: nothing) to ``card_id``'s page.

        Args:
            latency_s: Seconds from the moment the voice was ready to listen to the first
                sound, when it measured them (the page may time a part with it).

        Returns:
            How it reads against the card's expectation, or None when the card declared
            none (the publisher then answers the card its own way). The page is told either
            way, so a template that reads the words itself still can.
        """
        expectation = self._expected.get(int(card_id))
        resolution = expectation.resolve(text, language) if expectation else None
        # One line per answer, so a "didn't catch it" report shows what was heard and why.
        logger.info(
            "voice_input: card %s heard %r (%s) -> %s",
            int(card_id),
            text,
            language or "any language",
            self.outcome(expectation, resolution),
        )
        detail: dict[str, Any] = {"card_id": int(card_id), "text": text, "final": True}
        if latency_s is not None:
            detail["latency_s"] = round(max(0.0, float(latency_s)), 3)
        if resolution is not None:
            detail.update(resolution.detail())
        anki_compat.reviewer_eval(self.dispatch_js(detail))
        return resolution

    @staticmethod
    def outcome(
        expectation: Optional[Expectation], resolution: Optional[Resolution]
    ) -> str:
        """How an answer read against ``expectation``, in a few words (for the log)."""
        if expectation is None or resolution is None:
            return "no answer declared for this card"
        kind = expectation.kind
        if expectation.options:
            kind = f"{kind} of {len(expectation.options)}"
        if not resolution.understood:
            return f"{kind}: not understood"
        if resolution.dont_know:
            return f"{kind}: I don't know"
        if resolution.index is not None:
            return f"{kind}: index {resolution.index}"
        if resolution.sequence:
            return f"{kind}: sequence {list(resolution.sequence)}"
        if resolution.value is not None:
            return f"{kind}: value {resolution.value:g}"
        return f"{kind}: understood"

    @staticmethod
    def dispatch_js(detail: dict[str, Any]) -> str:
        """The statement that posts :data:`EVENT` with ``detail`` on the card's ``document``."""
        return _DISPATCH.replace("__EVENT__", json.dumps(EVENT)).replace(
            "__DETAIL__", json.dumps(detail)
        )

    # --- routing ----------------------------------------------------------------------------
    def _on_expect(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A page declares what answers the card it shows (only the live reviewer's page)."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = anki_compat.current_card()
        if reviewer is None or context is not reviewer or card is None:
            return {"ok": False, "error": "not the reviewer's card"}  # i18n: keep
        wanted = data.get("card_id")
        if wanted not in (None, "") and str(wanted) != str(int(card.id)):
            return {"ok": False, "error": "not the card on screen"}  # i18n: keep
        try:
            expectation = Expectation.from_payload(data)
        except ValueError as exc:
            logger.warning("voice_input: a page declared an unusable answer: %s", exc)
            return {"ok": False, "error": str(exc)}
        self._expected[int(card.id)] = expectation
        return {"ok": True}

    def _on_question(self, card: Any) -> None:
        """A question is shown: forget every other card's (its own owner may have declared)."""
        keep = getattr(card, "id", None)
        self._expected = {cid: e for cid, e in self._expected.items() if cid == keep}

    def _forget_all(self, *_args: Any) -> None:
        self._expected.clear()

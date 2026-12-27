"""Answers a click on a word of a line: :class:`WordAnswers`.

``omnia:scene_player:look {card_id, text, line, around, ask}`` is answered at once with the learner's
own card (``{"mine": …}``), or with ``{"asking": true}`` while a text model is asked, whose answer
follows as ``omniaScene.take({type: "meaning", ask, vi?, en?, error?})``. The same words of the same
line are asked once a session. Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
)
from omnia.plugins.samples.sample.movie_listening.player.looking import (
    Meaning,
    MeaningRequest,
    MyCard,
)
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext

logger = get_logger("sample_library")

#: Where the learner's cards are searched, by name (ADR-019).
LOOKUP = "word_lookup.lookup"
#: Room for a model that thinks inside the same allowance; the answer is a few words.
MAX_TOKENS = 1500
#: Said on the card, which is in English, when no text model is set up.
NO_MODEL = "Choose a text model in Omnia to see what the word means here."


class WordAnswers:
    """Finds what a word means.

    Args:
        ctx: Where the text models come from.
        link: The scene on screen.
    """

    def __init__(self, ctx: PluginContext, link: SceneLink) -> None:
        self._ctx = ctx
        self._link = link
        self._known: dict[MeaningRequest, Meaning] = {}

    def look(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The ``look`` op (main thread; see the module docstring)."""
        card = self._link.card(data, context)
        if card is None:
            return {"ok": False}
        entry = self._link.entry(card)
        if not isinstance(entry, ScenePlayerNoteType) or not entry.tap:
            return {"ok": False}
        request = MeaningRequest.of(data, entry.meaning)
        if not request.text:
            return {"ok": False}
        mine = self._mine(request, entry)
        if mine is not None:
            return {"ok": True, "mine": mine.payload()}
        if request in self._known:
            return {"ok": True, **self._known[request].payload()}
        return self._ask(request, entry, int(card.id), str(data.get("ask") or ""))

    @staticmethod
    def _mine(request: MeaningRequest, entry: ScenePlayerNoteType) -> Optional[MyCard]:
        """The learner's own card for one word; a phrase is asked about in its line."""
        search: Any = services.lookup(LOOKUP) if entry.my_cards_first else None
        if search is None or " " in request.text:
            return None
        try:
            return MyCard.of(search(request.text), request.text, request.language)
        # Another feature's trouble: the word is asked about instead.
        except Exception:
            logger.exception("scene_player: could not search the cards")
            return None

    def _ask(
        self,
        request: MeaningRequest,
        entry: ScenePlayerNoteType,
        card_id: int,
        ask: str,
    ) -> dict[str, Any]:
        def answer(**said: Any) -> None:
            if self._link.shows(card_id):
                self._link.tell("meaning", ask=ask, **said)

        def found(meaning: Meaning) -> None:
            self._known[request] = meaning
            answer(**meaning.payload())

        def failed(exc: Exception) -> None:
            logger.warning("scene_player: no meaning: %s", exc)
            answer(error=message_of(exc) or type(exc).__name__)

        try:
            model = self._ctx.providers.llm(
                provider=entry.provider, model=entry.model, mode=entry.mode
            )
        # Broad at this boundary: a model that cannot be built (no key, a deleted endpoint) is
        # told on the card, which has the line's translation anyway.
        except Exception as exc:
            logger.info("scene_player: no model to ask: %s", exc)
            return {"ok": True, "error": NO_MODEL}

        def write() -> Meaning:
            return request.read(
                model.generate_text(
                    request.prompt(),
                    system=request.SYSTEM,
                    temperature=0,
                    max_tokens=MAX_TOKENS,
                )
            )

        anki_compat.run_in_background(
            write, on_success=found, on_failure=failed, uses_collection=False
        )
        return {"ok": True, "asking": True}

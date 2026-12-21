"""What the wordweb card's page is handed, and told as each blank is heard (pure).

The wordweb front (AnkiVocabulary's template) draws everything itself, with or without Omnia.
With the feature on, Omnia posts ``omnia-wordweb`` on ``document`` once the card is drawn; the
page then waits for the definition to finish playing and reports its blanks
(``omnia:wordweb_voice:start``). As each blank is heard, Omnia calls ``window.wwVoice.mark``
(the blank asked now, right or wrong with what was heard) and, at the end, ``status`` (the
blanks' scores and the grade). The names are a template contract: append-only, never renamed.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import json

from omnia.core.language.i18n import Text, tr

#: The DOM event the start arrives as, on ``document``.
EVENT = "omnia-wordweb"
#: What a blank is marked as.
ASK = "ask"
RIGHT = "right"
WRONG = "wrong"

#: Runs once Anki has drawn the card: Anki swaps ``#qa`` in a queued action, so anything handed
#: over right after the show hook would reach a page whose scripts have not run yet. The ``try``
#: keeps a throw from rejecting Anki's queue (every later card would stop drawing).
_AFTER_RENDER = (
    "(function (run) {"
    ' if (typeof _queueAction === "function") {'
    "  _queueAction(function () {"
    '   try { run(); } catch (e) { console.error("omnia wordweb_voice:", e); }'
    "  });"
    " } else { run(); }"
    "})(function () {"
)

#: What a wrong blank says under it.
HEARD = Text("heard “{text}”", "đã nghe “{text}”")
NOTHING_HEARD = Text("nothing heard", "không nghe thấy gì")


class WordwebPage:
    """Builds the statements that talk to the page."""

    @staticmethod
    def start_js(card_id: int) -> str:
        """Post :data:`EVENT` for ``card_id`` once the card is drawn."""
        detail = json.dumps({"card_id": int(card_id)})
        return (
            _AFTER_RENDER
            + "try { document.dispatchEvent(new CustomEvent("
            + json.dumps(EVENT)
            + f", {{detail: {detail}}})); }} catch (e) {{}}"
            + "});"
        )

    @staticmethod
    def mark_js(kind: str, state: str, heard: str = "") -> str:
        """Mark blank ``kind`` as :data:`ASK`, :data:`RIGHT` or :data:`WRONG` (with what was
        heard, in Omnia's language)."""
        note = ""
        if state == WRONG:
            note = tr(HEARD.format(text=heard)) if heard else tr(NOTHING_HEARD)
        args = ", ".join(json.dumps(value) for value in (kind, state, note))
        return f"if (window.wwVoice) {{ window.wwVoice.mark({args}); }}"

    @staticmethod
    def status_js(line: str) -> str:
        """Say the blanks' scores and the grade under the card."""
        return f"if (window.wwVoice) {{ window.wwVoice.status({json.dumps(line)}); }}"

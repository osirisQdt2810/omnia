"""What the card's page is handed: the parts and how each is asked, then how each scored.

The page (Interview Speaking's Ask card) draws everything itself, with or without Omnia; Omnia
hands it, once the card is drawn, ``window.omniaStep`` and an ``omnia-step`` event (both sides):
on the question, the parts and how each is asked, and the words it shows (in Omnia's language);
on the answer, what each part scored and what was said. The keys are a template contract, like
``window.omniaCard``: append-only, never renamed.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import json
from typing import Any

from omnia.core.language.i18n import Text, tr

#: The DOM event the payload arrives as, on ``document``.
EVENT = "omnia-step"
#: Enter on the question while parts are still to be answered: the page's next part.
ENTER_JS = "window.ivStep && window.ivStep.enter();"

#: Runs once Anki has drawn the card: Anki swaps ``#qa`` in a queued action, so anything handed
#: over right after the show hook would reach a page whose scripts have not run yet. The ``try``
#: keeps a throw from rejecting Anki's queue (every later card would stop drawing).
_AFTER_RENDER = (
    "(function (run) {"
    ' if (typeof _queueAction === "function") {'
    "  _queueAction(function () {"
    '   try { run(); } catch (e) { console.error("omnia step_through:", e); }'
    "  });"
    " } else { run(); }"
    "})(function () {"
)

#: The words the page shows with Omnia, resolved into Omnia's language when a card is drawn.
LABELS = {
    "part_of": Text("Part {n} of {total}", "Phần {n}/{total}"),
    "next": Text("Next part ›", "Phần sau ›"),
    "show_all": Text("Show all", "Xem hết"),
    "flip": Text("Show the whole answer", "Xem cả câu trả lời"),
    "say": Text("Say part {n} aloud.", "Nói phần {n} thành tiếng."),
    "say_voice": Text(
        "Say part {n}, then say “{word}”, or press →.",
        "Nói phần {n}, rồi nói “{word}”, hoặc nhấn →.",
    ),
    "type": Text("Type part {n}, then press Enter.", "Gõ phần {n}, rồi nhấn Enter."),
    "type_here": Text("Type it here", "Gõ vào đây"),
    "pick": Text("Which one opens part {n}?", "Câu nào mở đầu phần {n}?"),
    "cue": Text("Cue", "Gợi ý"),
    "heard": Text("Heard so far:", "Đã nghe:"),
    "scoring": Text("Scoring…", "Đang chấm…"),
    "done": Text(
        "Every part is in. Press Enter to see the whole answer.",
        "Đã xong mọi phần. Nhấn Enter để xem cả câu trả lời.",
    ),
    "you_said": Text("What you said", "Bạn đã nói gì"),
    "skipped": Text("(skipped)", "(bỏ qua)"),
    "not_scored": Text("(not scored)", "(không chấm)"),
    "checking": Text("They're checking…", "Họ đang kiểm tra…"),
    "said_phrase": Text("said", "đã nói"),
    "missed_phrase": Text("missed", "bỏ sót"),
}


class StepPage:
    """Builds the snippets that hand the page its payload."""

    @staticmethod
    def labels(**params: Any) -> dict[str, str]:
        """Every word, in Omnia's language (``{word}`` filled; ``{n}`` left for the page)."""
        words = {key: tr(label) for key, label in LABELS.items()}
        for key, value in params.items():
            words = {
                k: v.replace("{" + key + "}", str(value)) for k, v in words.items()
            }
        return words

    @staticmethod
    def deliver_js(payload: dict[str, Any]) -> str:
        """Set ``window.omniaStep`` and post :data:`EVENT`, once the card is drawn."""
        data = json.dumps(payload)
        return (
            _AFTER_RENDER
            + f"window.omniaStep = {data};"
            + "try { document.dispatchEvent(new CustomEvent("
            + json.dumps(EVENT)
            + ", {detail: window.omniaStep})); } catch (e) {}"
            + "});"
        )

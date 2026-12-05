"""The Omnia Assistant's pane (``omnia:assistant``): the page, its session, and their helpers.

The logic is ``core/assistant``; this is the glue (ADR-047):

* :mod:`.page` — :class:`AssistantPage`, the page in its pane and its ops;
* :mod:`.session` — :class:`AssistantSession`, the window's conversation (it survives a redraw);
* :mod:`.answer_worker` — :class:`AnswerWorker`, one answer on a thread of its own;
* :mod:`.answer_view` — :class:`AnswerView`, a reply drawn for the page;
* :mod:`.source_reader` — :class:`SourceReader`, a cited section opened in the reader;
* :mod:`.composer_mic` — :class:`ComposerMic`, one spoken question into the box (STT only);
* :mod:`.html` — :class:`AssistantHtml`, the page's document.

Seven modules: at the package limit.
"""

from __future__ import annotations

from omnia.gui.assistant.answer_view import AnswerView
from omnia.gui.assistant.answer_worker import AnswerWorker
from omnia.gui.assistant.composer_mic import ComposerMic
from omnia.gui.assistant.html import AssistantHtml
from omnia.gui.assistant.page import AssistantPage
from omnia.gui.assistant.session import AssistantSession
from omnia.gui.assistant.source_reader import SourceReader

__all__ = [
    "AnswerView",
    "AnswerWorker",
    "AssistantHtml",
    "AssistantPage",
    "AssistantSession",
    "ComposerMic",
    "SourceReader",
]

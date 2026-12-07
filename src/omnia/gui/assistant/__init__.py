"""The Omnia Assistant's pane (``omnia:assistant``): the page, its session, and their helpers.

The logic is ``core/intelligence/assistant``; this is the glue (ADR-047):

* :mod:`.page` — :class:`AssistantPage`, the page in its pane and its ops;
* :mod:`.session` — :class:`AssistantSession`, the window's conversation (it survives a redraw);
* :mod:`.answer_worker` — :class:`AnswerWorker`, one answer on a thread of its own;
* :mod:`.answer_view` — :class:`AnswerView`, a reply drawn for the page;
* :mod:`.source_reader` — :class:`SourceReader`, a cited section opened in the reader;
* :mod:`.composer_mic` — :class:`ComposerMic`, one spoken question into the box (STT only);
* :mod:`.html` — :class:`AssistantHtml`, the page's document.

Seven modules: at the package limit.

Modules:

- ``answer_view``: A reply as the pane draws it: escaped HTML with its citation chips, and every
  word to show.
- ``answer_worker``: One answer on a thread of its own, its events posted back to the main
  thread in batches.
- ``composer_mic``: The composer's microphone: one spoken question → the question box, to edit
  and send.
- ``html``: The Assistant's page: its document, assembled from ``web/`` (pure, tests headless).
- ``page``: The Assistant's pane: thin glue between its page and its session.
- ``session``: The Assistant's conversation for one Omnia window: it outlives its page, not its
  window.
- ``source_reader``: A cited section, opened in the pane's reader on its tab, and where its
  links and pane lead.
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

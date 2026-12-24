"""The Omnia Assistant's pane (``omnia:assistant``): the page, its session, and their helpers.

The logic is ``core/intelligence/assistant``; this is the glue (ADR-047):

* :mod:`.page` — :class:`AssistantPage`, the page in its pane and its ops;
* :mod:`.session` — :class:`AssistantSession`, the window's conversation (it survives a redraw);
* :mod:`.answer_worker` — :class:`AnswerWorker`, one answer on a thread of its own;
* :mod:`.answer_view` — :class:`AnswerView`, a reply drawn for the page;
* :mod:`.source_reader` — :class:`SourceReader`, a cited section opened in the reader;
* :mod:`.document` — :class:`AssistantDocument`, the page's document;
* :mod:`.history` — :class:`~.history.HistoryListing`, the History popover's rows;
* :mod:`.voice` — :class:`~.voice.ComposerMic`, one spoken question into the box (STT only),
  live where it can be (:class:`~.voice.LiveTranscription`, ADR-120).

Six modules; what joins goes in a subpackage, as ``history``, ``voice`` and ``quick_asks`` did
(:class:`~.quick_asks.QuickAskEditor`, the Quick asks view).

Modules:

- ``answer_view``: A reply as the pane draws it: escaped HTML with its citation chips, and every
  word to show.
- ``answer_worker``: One answer on a thread of its own, its events posted back to the main
  thread in batches.
- ``document``: The Assistant's page: its document, assembled from ``web/`` (pure, tests headless).
- ``page``: The Assistant's pane: thin glue between its page and its session.
- ``session``: The Assistant's conversation for one Omnia window: it outlives its page, not its
  window.
- ``source_reader``: A cited section, opened in the pane's reader on its tab, and where its
  links and pane lead.
"""

from __future__ import annotations

from omnia.gui.shell.assistant.answer_view import AnswerView
from omnia.gui.shell.assistant.answer_worker import AnswerWorker
from omnia.gui.shell.assistant.document import AssistantDocument
from omnia.gui.shell.assistant.page import AssistantPage
from omnia.gui.shell.assistant.session import AssistantSession
from omnia.gui.shell.assistant.source_reader import SourceReader
from omnia.gui.shell.assistant.voice import ComposerMic, LiveTranscription

__all__ = [
    "AnswerView",
    "AnswerWorker",
    "AssistantDocument",
    "AssistantPage",
    "AssistantSession",
    "ComposerMic",
    "LiveTranscription",
    "SourceReader",
]

"""GUI for Memory Stages (the ``word_mastery`` plugin): its settings page, and its explanations.

``page`` is the page drawn in Memory Stages' pane of the settings window (``dialog`` hosts it
as a window for a caller that still opens one); ``form`` decides what it shows and what Save
writes, and ``note_type_edit`` reads what the page reports of one opened note type; ``inspector`` reads the collection and runs a note type's setup check; ``preview`` shows how a
sample note's card is asked in every form, its front rendered as the reviewer would; ``fields`` says
how a threshold is shown; ``help`` holds every setting's explanation, in EN and VI (its terms are
on Memory Stages' terms page and in the shared glossary, under ``docs/guidance``).
"""

from __future__ import annotations

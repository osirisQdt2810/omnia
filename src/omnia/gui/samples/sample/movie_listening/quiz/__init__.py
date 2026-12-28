"""Scene Quiz's window: scenes added before get what they lack.

- ``completing``: :class:`CompletingWindow`, a small cinema: what is missing, the work, how it went.
- ``form``: :class:`CompletingForm`, what is missing and which of it is wanted.
- ``web/``: the page's steps, in the cinema (``../web/cinema.css``).
"""

from __future__ import annotations

from omnia.gui.samples.sample.movie_listening.quiz.completing import (
    CompletingWindow,
)

__all__ = ["CompletingWindow"]

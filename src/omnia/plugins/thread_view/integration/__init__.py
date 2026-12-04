"""Conversation View's Anki glue: the reviewer button and the ``load`` pycmd handler.

Everything here goes through the web injector seam; the rules it applies live in
:mod:`omnia.plugins.thread_view.domain`.
"""

from __future__ import annotations

from omnia.plugins.thread_view.integration.thread_reviewer import ThreadReviewer

__all__ = ["ThreadReviewer"]

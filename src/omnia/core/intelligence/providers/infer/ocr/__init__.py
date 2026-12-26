"""Reading the text in a picture or a PDF page through an omnia-infer endpoint (ADR-148).

- ``page_reader``: :class:`InferPageReader`, ``POST /v1/ocr`` (omnia-infer 1.6, a model of kind
  ``ocr``) with the refusals said in Omnia's words, :data:`NO_MODEL` among them.

Pure, apart from the HTTP client it builds: no ``aqt``/``anki``. Blocking: call it off the Qt
main thread.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.ocr.page_reader import (
    NO_MODEL,
    InferPageReader,
)

__all__ = ["NO_MODEL", "InferPageReader"]

"""``POST /v1/images/generations``, and text read off an image, ``POST /v1/ocr`` (1.6, D51).

Holds ``ImageRequest``, ``ImageData``, ``ImageList``; and ``OcrWord``, ``OcrLine``,
``OcrBlock``, ``OcrPage``.

``POST /v1/ocr`` (an Omnia extension; a model of kind ``ocr``) takes a multipart form: ``file``
(a PNG or JPEG image, or a PDF), ``model``, ``language`` (ISO 639-1, ``en`` by default; a
language the model does not read here is a 400), and for a PDF ``page`` (from 0) and ``dpi``
(72 to 600, 200 by default; an image is read at its own size). It answers one
:class:`OcrPage`: the page's ``blocks`` (paragraphs, in reading order) of ``lines`` (top to
bottom) of ``words`` (left to right), each with its ``bbox`` (``[x0, y0, x1, y1]`` in the page
image's pixels, origin top left) and ``confidence`` (0 to 1), and its plain ``text``: a line per
line, a blank line between paragraphs and between columns.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class ImageRequest:
    model: str
    prompt: str
    n: int = 1
    size: str = "1024x1024"
    response_format: str = "b64_json"


@dataclasses.dataclass(frozen=True)
class ImageData:
    b64_json: Optional[str] = None
    url: Optional[str] = None


@dataclasses.dataclass(frozen=True)
class ImageList:
    data: tuple[ImageData, ...] = ()
    created: int = 0


@dataclasses.dataclass(frozen=True)
class OcrWord:
    text: str
    bbox: tuple[int, ...] = ()
    confidence: float = 0.0


@dataclasses.dataclass(frozen=True)
class OcrLine:
    text: str
    bbox: tuple[int, ...] = ()
    confidence: float = 0.0
    words: tuple[OcrWord, ...] = ()


@dataclasses.dataclass(frozen=True)
class OcrBlock:
    """One paragraph: its lines top to bottom."""

    bbox: tuple[int, ...] = ()
    confidence: float = 0.0
    lines: tuple[OcrLine, ...] = ()


@dataclasses.dataclass(frozen=True)
class OcrPage:
    """One page read: its plain ``text`` and its ``blocks``."""

    text: str = ""
    blocks: tuple[OcrBlock, ...] = ()
    model: str = ""
    #: Which reader read it (``apple_vision``, ``rapidocr``): diagnostics only.
    reader: str = ""
    language: str = ""
    #: The page read (from 0), and the document's page count (1 for an image).
    page: int = 0
    pages: int = 1
    #: The resolution a PDF's page was rendered at; 0 for an image (read at its own size).
    dpi: int = 0
    width: int = 0
    height: int = 0
    object: str = "ocr.page"

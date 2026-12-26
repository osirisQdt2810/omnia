"""The pictures a note field shows, read from the collection's media folder (:class:`FieldPictures`)."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.engine.tools.base import ToolError

#: How a PNG and a JPEG file begin: the formats the server reads. The bytes decide, not the
#: extension, which a file saved from a web page often gets wrong.
_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
_REMOTE_RE = re.compile(r"^(?:https?:)?//", re.IGNORECASE)

_NO_PICTURE = Text(
    "there is no picture in {field}",
    "không có ảnh nào trong {field}",
)
_REMOTE = Text(
    "picture {number} in {field} is a link to the web, not a file in Anki: copy the picture "
    "itself and paste it into the field",
    "ảnh thứ {number} trong {field} là một liên kết trên mạng, không phải tệp trong Anki: hãy "
    "sao chép chính ảnh đó rồi dán vào field",
)
_NOT_A_MEDIA_FILE = Text(
    "picture {number} in {field} is not a file in Anki's media folder: paste the picture into "
    "the field again",
    "ảnh thứ {number} trong {field} không phải một tệp trong thư mục media của Anki: hãy dán "
    "lại ảnh vào field",
)
_MISSING = Text(
    "{name} is not in Anki's media folder, or cannot be opened",
    "{name} không có trong thư mục media của Anki, hoặc không mở được",
)
_UNSUPPORTED = Text(
    "{name} is not a PNG or JPEG picture: save it as one of those and add it again",
    "{name} không phải ảnh PNG hoặc JPEG: hãy lưu lại ở một trong hai định dạng đó rồi thêm lại",
)
_NO_MEDIA_FOLDER = Text(
    "Anki's media folder cannot be reached",
    "không truy cập được thư mục media của Anki",
)


class _ImageSources(HTMLParser):
    """Collects every ``<img>``'s ``src``, entities decoded, in the order they are shown."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "img":
            source = (dict(attrs).get("src") or "").strip()
            if source:
                self.found.append(source)


class FieldPictures:
    """Reads the pictures of a field's stored value.

    Only a file directly in the media folder is ever opened: a ``src`` naming a folder, another
    drive or a link that leads out of it is refused.

    Args:
        media_dir: The collection's media folder (``""``: none can be reached).
    """

    def __init__(self, media_dir: str) -> None:
        self._media_dir = media_dir

    def read(self, field: str, value: str) -> list[bytes]:
        """The bytes of every picture in ``value``, in order.

        Args:
            field: The field's name, for the messages.
            value: Its stored HTML.

        Raises:
            ToolError: There is no picture, or one of them is on the web, outside the media
                folder, missing, or neither PNG nor JPEG.
        """
        parser = _ImageSources()
        parser.feed(value)
        parser.close()
        if not parser.found:
            raise ToolError(_NO_PICTURE.format(field=field))
        if not self._media_dir:
            raise ToolError(_NO_MEDIA_FOLDER)
        return [
            self._picture(field, number, source)
            for number, source in enumerate(parser.found, start=1)
        ]

    def _picture(self, field: str, number: int, source: str) -> bytes:
        """The bytes of the ``number``-th picture of ``field``, checked to be PNG or JPEG."""
        if _REMOTE_RE.match(source):
            raise ToolError(_REMOTE.format(field=field, number=number))
        # Anki stores the name as it is; an imported or pasted note may hold it URL-encoded.
        names = [name for name in (source, unquote(source)) if self._is_plain(name)]
        if not names:
            raise ToolError(_NOT_A_MEDIA_FILE.format(field=field, number=number))
        for name in names:
            data = self._file(name)
            if data is not None:
                break
        else:
            raise ToolError(_MISSING.format(name=names[-1]))
        if not data.startswith(_SIGNATURES):
            raise ToolError(_UNSUPPORTED.format(name=name))
        return data

    @staticmethod
    def _is_plain(name: str) -> bool:
        """Whether ``name`` is a bare file name: no folder, drive, scheme or NUL in it."""
        return name not in (".", "..") and not any(char in name for char in "/\\:\0")

    def _file(self, name: str) -> bytes | None:
        """The file ``name`` of the media folder; None when it is not there or unreadable."""
        try:
            folder = Path(self._media_dir).resolve()
            path = (folder / name).resolve()
            # A link inside the folder may still point out of it.
            return path.read_bytes() if path.parent == folder else None
        except OSError:
            return None

"""``InferPageReader``: the text on a picture or a PDF page, read by an endpoint's model.

omnia-infer 1.6's ``POST /v1/ocr`` takes a PNG or JPEG picture, or a PDF and the page to read,
and answers the page's plain text in reading order and its layout (blocks of lines of words,
each with its box and confidence): the client's ``OcrPage``. Which languages it reads is the
server's machine's: English everywhere; Vietnamese only on a Mac, where macOS's own text
recognition reads the page instead of the model's files. A language it does not read is refused,
never read as another.

Pure, apart from the HTTP client it builds: no ``aqt``/``anki``. Blocking.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import OcrPage

#: No endpoint names a model of this kind.
NO_MODEL = Text(
    "No model that reads text in pictures is chosen: download and pick one on your "
    "omnia-infer's card in AI settings → 🔑 Keys → Text-in-pictures model.",
    "Chưa chọn model đọc chữ trong ảnh: hãy tải và chọn một model trên thẻ omnia-infer của bạn "
    "trong Cài đặt AI → 🔑 Key → Model đọc chữ trong ảnh.",
)
#: The server has no ``/v1/ocr`` (older than 1.6, or not an omnia-infer).
TOO_OLD = Text(
    "This server cannot read text in pictures: it needs omnia-infer 1.6 or newer.",
    "Server này không đọc được chữ trong ảnh: cần omnia-infer 1.6 trở lên.",
)
#: The server's reader does not read the language asked for.
LANGUAGE_NOT_READ = Text(
    "This server does not read this language in pictures. Every omnia-infer reads English; "
    "only one running on a Mac also reads Vietnamese.",
    "Server này không đọc được ngôn ngữ này trong ảnh. omnia-infer nào cũng đọc được tiếng Anh; "
    "chỉ omnia-infer chạy trên máy Mac mới đọc thêm được tiếng Việt.",
)
#: The server could not open the file, or it has no such page.
UNREADABLE = Text(
    "The server could not read this file: use a PNG or JPEG picture or a PDF, up to 50 million "
    "pixels a page.",
    "Server không đọc được tệp này: hãy dùng ảnh PNG, JPEG hoặc PDF, mỗi trang tối đa 50 triệu "
    "pixel.",
)


class InferPageReader:
    """Reads the text off pictures and PDF pages with one endpoint's model.

    Args:
        config: The endpoint's flattened config (``base_url``, ``api_key``, ``runtime``) with
            the ``model`` that reads and its ``mode``.
        factory: Builds the endpoint's clients (DIP; tests inject a fake one).
        http: An HTTP client for the default factory (ignored when ``factory`` is given).
    """

    def __init__(
        self,
        config: Mapping[str, Any],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory(http)

    @property
    def model(self) -> str:
        """The id of the model that reads (``""``: none chosen)."""
        return str(self._config.get("model", "") or "")

    def read(
        self, data: bytes, *, language: str = "en", page: int = 0, dpi: int = 0
    ) -> OcrPage:
        """The text and layout of ``data``, a PNG or JPEG picture or a PDF.

        Args:
            language: ISO 639-1, the language of the text.
            page: Which page of a PDF, from 0 (a picture has only page 0).
            dpi: The resolution a PDF page is read at, 72 to 600 (0: the server's own, 200).

        Raises:
            ProviderError: No model is chosen or it is not installed, the server is older than
                1.6, it does not read the language or the file, or the endpoint failed.
        """
        from omnia.core.intelligence.providers.infer.client import InferError

        if not self.model:
            raise ProviderError(NO_MODEL)
        client = self._factory.client(self._config)
        try:
            return client.ocr(self.model, data, language=language, page=page, dpi=dpi)
        except InferError as exc:
            raise self._refusal(exc) from exc

    def _refusal(self, exc: Any) -> ProviderError:
        """An ``InferError`` in Omnia's words, never the server's sentence (D6)."""
        from omnia.core.intelligence.providers.infer.client import ErrorCode
        from omnia.core.system.native_runtimes.omnia_infer.report import (
            not_installed_text,
            refusal_text,
        )

        if exc.code in (ErrorCode.MODEL_NOT_INSTALLED, ErrorCode.UNKNOWN_MODEL):
            return ProviderError(not_installed_text(self.model))
        if exc.status == 404:
            return ProviderError(TOO_OLD, status_code=404)
        if exc.status == 400:
            # One code covers every refused form; the server's sentence says which field.
            language = str(exc.message).startswith("language ")
            return ProviderError(
                LANGUAGE_NOT_READ if language else UNREADABLE, status_code=400
            )
        return ProviderError(refusal_text(exc.code), status_code=exc.status)

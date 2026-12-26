"""The registered ``picture_text`` tool (:class:`PictureTextTool`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Optional

from pydantic import BaseModel

from omnia.core.intelligence.providers.infer.ocr import NO_MODEL
from omnia.core.language.i18n import Text, tr
from omnia.core.language.notes.text import as_field_html
from omnia.plugins.intelligence.smart_notes.engine.generators import GenerationResult
from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    Empty,
    Produced,
    Tool,
    ToolError,
    ToolOutcome,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import register_tool
from omnia.plugins.intelligence.smart_notes.toolbox.cloze import field_value
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text.media import (
    FieldPictures,
)
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text.params import (
    DEFAULT_LANGUAGE,
    PictureTextParams,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
        ToolContext,
        ToolRequest,
    )


@register_tool("picture_text")
class PictureTextTool(Tool):
    """Fills a text field with the words on the pictures in another field of the note."""

    name: ClassVar[str] = "picture_text"
    label: ClassVar[str] = Text("Text in a picture", "Chữ trong ảnh")
    description: ClassVar[str] = Text(
        "Read the words on the picture in another field, with your omnia-infer's "
        "Text-in-pictures model. No prompt needed.",
        "Đọc chữ trên ảnh ở một field khác, bằng Model đọc chữ trong ảnh của omnia-infer. "
        "Không cần prompt.",
    )
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    # A model reads the picture, so a run must not repeat it just to check a filled field
    # (``chain_is_free``)…
    deterministic: ClassVar[bool] = False
    # …but it is the endpoint card's model, never the row's Provider/Model.
    uses_provider: ClassVar[bool] = False
    required_params: ClassVar[frozenset[str]] = frozenset({"picture_field"})
    params_model: ClassVar[Optional[type[BaseModel]]] = PictureTextParams

    @classmethod
    def reads_prompt(cls, params: Mapping[str, object]) -> bool:
        """Never: it reads the field its params name."""
        return False

    @classmethod
    def referenced_fields(cls, params: Mapping[str, object]) -> list[str]:
        """The field with the pictures, which this one then waits for."""
        name = str(params.get("picture_field", "") or "").strip()
        return [name] if name else []

    @classmethod
    def availability(cls, ctx: ToolContext) -> str | None:
        """That no model is chosen yet, when none is: advice in the picker, never a gate."""
        try:
            chosen = ctx.providers.page_reader().model
        except (
            Exception
        ):  # settings it cannot read: no advice, and the tool stays listed
            ctx.logger.debug("smart_notes: no page reader to ask", exc_info=True)
            return None
        return None if chosen else tr(NO_MODEL)

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        """Read the pictures one after another and join their texts, a blank line between two.

        Raises:
            ToolError: No field is chosen, or a picture cannot be used (:class:`FieldPictures`).
            ProviderError: The server could not read one (:class:`InferPageReader`'s words).
        """
        field = str(request.params.get("picture_field", "") or "").strip()
        if not field:
            raise ToolError(
                Text(
                    "choose the field with the picture in this tool's options",
                    "hãy chọn field chứa ảnh trong tùy chọn của công cụ này",
                )
            )
        language = str(request.params.get("language", "") or "") or DEFAULT_LANGUAGE
        # Every picture is opened before the first request: one bad file costs no reading.
        pictures = FieldPictures(ctx.media_dir()).read(
            field, field_value(request.fields, field)
        )
        reader = ctx.providers.page_reader()
        pages = (reader.read(data, language=language).text for data in pictures)
        texts = [page.replace("\r\n", "\n").strip() for page in pages]
        text = "\n\n".join(page for page in texts if page)
        if not text:
            return Empty(
                Text(
                    "no words were found on the picture in {field}",
                    "không tìm thấy chữ nào trên ảnh trong {field}",
                ).format(field=field)
            )
        return Produced(GenerationResult("text", text=as_field_html(text)))

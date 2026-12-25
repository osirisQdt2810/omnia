"""Try the Text-in-pictures model of an endpoint card in 🔑 Keys on a picture of the learner's.

The test area the other kinds have, for the kind that has no tab of its own: pick a picture or a
PDF, and what the model reads on it (a PDF's first page) is shown under the row. It runs the
model and mode the row shows, on the address and key the card holds now, saved or not. The file
is read once and kept nowhere.

The request runs off the Qt thread and its result comes back through ``window.__snPictureText``.
Only loaded inside Anki; the reader is injectable.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext
from omnia.gui.intelligence.settings.controllers.installs.card import EndpointCard

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferPageReader

#: The largest file sent: an omnia-infer refuses a body over 120 MB.
MAX_FILE_BYTES = 100 * 1024 * 1024
#: The languages an omnia-infer reads (Vietnamese on a Mac only).
_LANGUAGES = ("en", "vi")
_FILES = Text(
    "Pictures and PDF (*.png *.jpg *.jpeg *.pdf);;All files (*)",
    "Ảnh và PDF (*.png *.jpg *.jpeg *.pdf);;Mọi tệp (*)",
)


class PictureTestController:
    """The ``picture_text`` op of the AI settings page.

    Args:
        ctx: The shared AI settings context.
        reader: Builds the reader of a flattened endpoint config; injected by tests.
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        reader: Optional[Callable[[Mapping[str, Any]], InferPageReader]] = None,
    ) -> None:
        self._ctx = ctx
        self._card = EndpointCard(ctx)
        self._reader = reader or self._page_reader

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {"picture_text": self.on_picture_text}

    def on_picture_text(self, data: dict[str, Any]) -> dict[str, Any]:
        """Pick a file and read it with the row's model; ``{ok: False}`` when none was picked."""
        path = anki_compat.pick_file(
            title=t("Choose a picture or a PDF", "Chọn một ảnh hoặc tệp PDF"),
            file_filter=_FILES,
            parent=self._ctx.parent_widget(),
        )
        if not path:
            return {"ok": False}
        file = Path(path)
        try:
            with file.open("rb") as handle:
                picture = handle.read(MAX_FILE_BYTES + 1)
        except OSError as exc:
            return {
                "ok": False,
                "error": t(
                    "Could not read the file: {error}",
                    "Không đọc được tệp: {error}",
                    error=exc,
                ),
            }
        if len(picture) > MAX_FILE_BYTES:
            return {
                "ok": False,
                "error": t(
                    "That file is over 100 MB; pick a smaller one.",
                    "Tệp này lớn hơn 100 MB; hãy chọn tệp nhỏ hơn.",
                ),
            }
        provider = str(data.get("provider", ""))
        language = str(data.get("language", ""))
        reader = self._reader(self._config(provider, data))

        anki_compat.run_in_background(
            lambda: reader.read(
                picture, language=language if language in _LANGUAGES else "en"
            ).text,
            on_success=lambda text: self._push(
                provider, {"name": file.name, "text": text}
            ),
            on_failure=lambda exc: self._push(
                provider,
                {
                    "error": self._ctx.friendly(
                        exc,
                        t("Could not read the picture", "Không đọc được chữ trong ảnh"),
                    )
                },
            ),
            label=t(
                "Omnia: reading the text in the picture…",
                "Omnia: đang đọc chữ trong ảnh…",
            ),
            uses_collection=False,
        )
        return {"ok": True}

    def _config(self, provider: str, data: dict[str, Any]) -> dict[str, Any]:
        """The endpoint as the card holds it now, with the row's model and mode."""
        saved = self._ctx.repo.llm_settings().subsection(provider)
        return {
            **self._card.config_of(provider, data),
            "runtime": str(getattr(saved, "runtime", "") or ""),
            "model": str(data.get("model", "") or ""),
            "mode": str(data.get("mode", "") or ""),
        }

    @staticmethod
    def _page_reader(config: Mapping[str, Any]) -> InferPageReader:
        from omnia.core.intelligence.providers.infer import InferPageReader

        return InferPageReader(config)

    def _push(self, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.__snPictureText({json.dumps(provider)}, {json.dumps(payload)});"
        )

"""The Try-it form's media: the sample files a test reads, and the file a test produced."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    INPUT_KIND_EXTENSIONS,
    TEXT_INPUT,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.media_sample import (
    MediaSampleStage,
    image_data_uri,
    media_family,
    media_reference,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.engine.tools import ToolTestResult

logger = get_logger("smart_notes")

#: Ceiling on a produced picture the page may inline as a ``data:`` URI. Base64 costs a third
#: again in size and the marshal runs on the Qt main thread, so a full-resolution render has to
#: be reported rather than shown. Audio and video are never inlined at any size — they go to
#: Anki's own player (see :meth:`TrialMedia.on_play_output`).
MAX_INLINE_PREVIEW_BYTES: Final = 8 * 1024 * 1024


class TrialMedia:
    """The files of one dialog session's test runs: staged inputs, and the last output.

    Session-scoped, like the review gate: closing the dialog disposes it, so a browsed file
    never outlives the dialog that staged it, and Play can never replay a run the user has
    moved on from.
    """

    def __init__(self) -> None:
        self._stage = MediaSampleStage()
        # The bytes of the last MEDIA result, so the page's Play button has something to hand
        # Anki's player; cleared by a text result or an error.
        self.last_output: Optional[tuple[bytes, str]] = None

    def dispose(self) -> None:
        """Drop the last output and every staged file."""
        self.last_output = None
        self._stage.dispose()

    def directory(self) -> str:
        """Where a TEST run resolves media — the stage, and never the live collection.

        A test executes arbitrary code that may now open files for writing, so pointing it at
        the real media folder makes Run itself destructive: a tool that writes its output back
        over its input truncates the user's own file, and the review gate REQUIRES pressing
        Run. The blast radius of a mistake has to be a temp copy.

        Testing against a file that IS in the collection still works, and is one click: the
        picker opens in the media folder, and what it returns is a COPY in the stage. Nothing
        the tool does can reach the original.

        Returns "" until something is staged, which a tool reading media treats as "no
        collection" and declines on — the same contract as a headless build.
        """
        return self._stage.directory

    def on_pick_sample(self, data: dict[str, Any]) -> dict[str, Any]:
        """Let the user choose a FILE for ONE declared input, and return its reference.

        A tool that reads media needs a sample that resolves like a real note's does: the field
        holds a reference, and the file sits where ``ctx.media_dir()`` points. Typing
        ``[sound:x.mp3]`` by hand only works if x.mp3 is already in the collection, which is
        exactly the case a user testing a NEW conversion does not have.

        The picker is filtered to the kind that input declares and opens in the collection's
        media folder — where the interesting files already are — but accepts a file from
        anywhere. Whatever is chosen is staged OUTSIDE the collection (see
        :class:`~omnia.plugins.intelligence.smart_notes.toolbox.user.media_sample.MediaSampleStage` for why a
        test must not add to synced media), under this input's own slot, so another input's file
        stays staged.

        Any input can reach this, not only a declared media one: a tool whose ``input_kinds``
        the form could not read (absent, computed, or written before the declaration existed)
        renders a text row, and that row's own attach button lands here with ``kind="file"`` —
        unfiltered, because a draft that did not say what it reads cannot have a filter derived
        from it. That is what keeps such a tool testable without a standalone browse button
        sitting next to Run whatever the tool takes.

        Args:
            data: ``{"field": <the input's name>, "kind": <one of INPUT_KINDS>}``.

        Returns:
            ``{"reference": "<what to put in the input>", "name": "<staged file name>"}``, or
            ``{}`` when the user cancelled, or ``{"error": …}`` when the file cannot be staged.
        """
        field = str(data.get("field", "")).strip()
        kind = str(data.get("kind", TEXT_INPUT)) or TEXT_INPUT
        if not field:
            return {
                "error": t(
                    "That input has no name, so a file has nowhere to go.",
                    "Ô nhập này không có tên, nên tệp không có chỗ để vào.",
                )
            }
        start = ""
        try:
            start = anki_compat.media_dir()
        except Exception:  # pragma: no cover - no collection is not an error here
            logger.debug("smart_notes: no media folder to start the picker in")
        path = anki_compat.pick_file(
            title=self._picker_title(kind, field),
            file_filter=self._qt_filter(kind),
            start_dir=start,
        )
        if not path:
            return {}
        try:
            name = self._stage.stage(Path(path), slot=field)
        # Broad at the UI boundary: an unreadable file, a full disk and a permissions problem
        # all mean the same thing to the user, and none may take the tab down.
        except Exception as exc:
            logger.exception("smart_notes: could not stage the sample file %r", path)
            return {
                "error": t(
                    "Could not use that file ({error}).",
                    "Không dùng được tệp đó ({error}).",
                    error=exc,
                )
            }
        # From the FILE's extension, not from the declared kind: a "file" input holding a .png
        # still needs the <img> form, because that is what a real note would hold.
        return {"reference": media_reference(name), "name": name}

    @staticmethod
    def _picker_title(kind: str, field: str) -> str:
        """The picker's window title, naming the family only when there IS one.

        ``"file"`` (and anything unrecognised) has no filter, so calling it "a file file" would
        promise a filtering the dialog is not doing.
        """
        if INPUT_KIND_EXTENSIONS.get(kind):
            return t(
                "Choose the {kind} file for {field}",
                "Chọn tệp {kind} cho {field}",
                kind=kind,
                field=field,
            )
        return t("Choose a file for {field}", "Chọn một tệp cho {field}", field=field)

    @staticmethod
    def _qt_filter(kind: str) -> str:
        """The Qt filter string for an input of ``kind``.

        Always ends in an All-files entry, including for a filtered kind: a filter that hides
        the file the user meant is worse than no filter at all (the same reasoning that leaves
        ``"file"`` with no extension list in the first place).
        """
        extensions = INPUT_KIND_EXTENSIONS.get(kind, ())
        if not extensions:
            return t("All files (*)", "Mọi tệp (*)")
        patterns = " ".join(f"*.{extension}" for extension in extensions)
        return t(
            "{kind} files ({patterns});;All files (*)",
            "Tệp {kind} ({patterns});;Mọi tệp (*)",
            kind=kind.title(),
            patterns=patterns,
        )

    def on_play_output(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Play the last produced media file through Anki's own player.

        A *video* going through a function called ``play_audio`` is deliberate, not a mistake:
        ``aqt.sound.av_player`` is Anki's audio AND video player (it drives the bundled mpv),
        and it is the only thing on the machine that decodes H.264 — the dialog's webview does
        not, via ``data:``, ``blob:`` or ``http:`` alike. So the bytes go to the same player a
        card's ``[sound:clip.mp4]`` uses, and nothing is marshalled into the page.
        """
        if self.last_output is None:
            return {
                "error": t(
                    "There is nothing to play — run the tool first.",
                    "Chưa có gì để phát — hãy chạy công cụ trước.",
                )
            }
        data, ext = self.last_output
        try:
            anki_compat.play_audio(data, ext)
        # Broad at the UI boundary: a missing player, an unwritable temp dir and an unsupported
        # container all mean "it did not play" to the user, and none may take the tab down.
        except Exception as exc:
            logger.exception("smart_notes: could not play the tool's output")
            return {
                "error": t(
                    "Could not play it ({error}).",
                    "Không phát được ({error}).",
                    error=exc,
                )
            }
        return {"ok": True}

    def payload(self, slug: str, result: ToolTestResult) -> Optional[dict[str, Any]]:
        """Describe a produced FILE for the page, and remember its bytes for Play.

        Branches on the produced EXTENSION rather than on the generation kind, which is what
        lets a tool declaring ``kind="tts"`` with an ``mp4`` extension render as a video without
        touching ``GENERATION_KINDS``, the pipeline or the field-type dropdown.

        Only a picture crosses into the page, and only under
        :data:`MAX_INLINE_PREVIEW_BYTES`. Audio and video never do: this webview cannot decode
        H.264 or AAC at all, so the honest render is a name and a button that hands the file to
        Anki's player.

        Args:
            slug: The tool being tested — the name shown is ``<slug>.<ext>``, since a produced
                file has no name of its own until it is written into a note.
            result: The outcome of the run.

        Returns:
            The ``media`` block, or None for a result that is not a produced file (which also
            clears the remembered bytes, so Play cannot replay a run the user has left behind).
        """
        if not result.data:
            self.last_output = None
            return None
        data = result.data
        ext = (result.ext or "").lower()
        self.last_output = (data, ext)
        family = media_family(ext)
        payload: dict[str, Any] = {
            "kind": family,
            "name": f"{slug}.{ext or 'bin'}",
            "ext": ext,
            "size": len(data),
            "playable": family != "image",
            "note": "",
        }
        if family == "image":
            if len(data) <= MAX_INLINE_PREVIEW_BYTES:
                payload["image"] = image_data_uri(data, ext)
            else:
                # Never a blank box: the name, the size and the reason are always present, so
                # "it produced nothing" is never the impression a large picture leaves.
                payload["note"] = t(
                    "{size} bytes — too large to preview here. It is a real file; a "
                    "field generated with this tool will hold it.",
                    "{size} byte — quá lớn để xem trước ở đây. Đây là một tệp thật; field "
                    "được tạo bằng công cụ này sẽ chứa nó.",
                    size=len(data),
                )
        return payload

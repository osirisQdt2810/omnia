"""On-demand piper voice models — resolve locally, else fetch once into ``user_files``.

A piper voice is a PAIR of files that must live in the same directory: ``<voice>.onnx`` (the
weights, tens of MB) and ``<voice>.onnx.json`` (the inference config piper loads by guessing
``<model>.json``). Shipping the weights inside the ``.ankiaddon`` made the package ~57 MB, of
which the weights were ~99% — downloaded by every user on install AND again on every update,
for a Vietnamese voice most of them will never play. So the package now carries only the small
config + README, and the weights are fetched the first time someone actually synthesizes.

:class:`PiperVoiceStore` owns that decision. Resolution order is the ``user_files`` copy (the
one directory Anki preserves across add-on updates), then the copy bundled/checked out beside
the add-on (developers have it through Git LFS), then a one-time download. The download itself
is a :class:`~omnia.core.network.pinned_download.PinnedDownloader`: temp file, bounded by the
byte count the catalog pins, size + SHA-256 verified, ``fsync``ed, then ``os.replace``d — so a
killed, truncated, over-long or corrupted transfer can never be mistaken for a complete model.
That is the same property the install marker gives a half-finished venv in
:mod:`omnia.core.runtime.native_runtime`, reached the way a single file can reach it:
atomically.

Every failure — a dead network, a chunked body that stops mid-stream, a full disk, a wrong
digest, the user clicking Cancel — leaves nothing behind and surfaces as ONE
:class:`~omnia.core.providers.errors.ProviderError` naming the voice. A user staring at a
generation that failed must never be handed a stdlib traceback instead.

Pure and headless-importable — no ``aqt``/``anki`` at module top (``addon_user_files_dir`` is
lazy-imported inside :func:`default_voice_store`), and every byte of network I/O goes through
the injectable :class:`~omnia.core.network.pinned_download.ByteStreamer` seam, so the whole
ladder unit-tests with no network.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from omnia.core import anki_compat
from omnia.core.i18n import Text
from omnia.core.logging import get_logger
from omnia.core.network.pinned_download import (
    ByteStreamer,
    DownloadCancelledError,
    DownloadFailedError,
    DownloadFeedback,
    PinnedDownloader,
    RemoteAsset,
)
from omnia.core.providers.errors import ProviderError

_logger = get_logger("piper_voices")

# Upstream voice repository. ``python -m piper.download_voices`` builds exactly this URL shape,
# so a voice id decomposes into the path: ``vi_VN-vais1000-medium`` → ``vi/vi_VN/vais1000/medium``.
_VOICES_BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


@dataclass(frozen=True)
class PiperVoiceModel:
    """A downloadable piper voice: its weights plus the config that must sit beside them."""

    voice: str
    weights: RemoteAsset
    config: RemoteAsset

    @property
    def assets(self) -> tuple[RemoteAsset, ...]:
        """Every file that must land on disk for the voice to be usable."""
        return (self.weights, self.config)

    @property
    def size_label(self) -> str:
        """Human-readable total download size, e.g. ``"63.2 MB"`` (for the progress line)."""
        return f"{(self.weights.size + self.config.size) / 1_000_000:.1f} MB"


def _catalog_entry(
    voice: str,
    *,
    weights_sha256: str,
    weights_size: int,
    config_sha256: str,
    config_size: int,
) -> PiperVoiceModel:
    """Build a catalog entry, deriving both URLs from the voice id.

    Args:
        voice: The piper voice id, ``<lang_code>-<name>-<quality>``.
        weights_sha256: Expected SHA-256 of the ``.onnx``.
        weights_size: Expected byte count of the ``.onnx``.
        config_sha256: Expected SHA-256 of the ``.onnx.json``.
        config_size: Expected byte count of the ``.onnx.json``.

    Returns:
        The assembled :class:`PiperVoiceModel`.
    """
    lang_code, name, quality = voice.split("-")
    family = lang_code.split("_")[0]
    base = f"{_VOICES_BASE_URL}/{family}/{lang_code}/{name}/{quality}/{voice}"
    return PiperVoiceModel(
        voice=voice,
        weights=RemoteAsset(
            filename=f"{voice}.onnx",
            url=f"{base}.onnx?download=true",
            size=weights_size,
            sha256=weights_sha256,
        ),
        config=RemoteAsset(
            filename=f"{voice}.onnx.json",
            url=f"{base}.onnx.json?download=true",
            size=config_size,
            sha256=config_sha256,
        ),
    )


# Voices the add-on can fetch on demand. The weights digest is the repo's OWN Git-LFS oid for
# the file that used to ship, which is byte-identical to what HuggingFace reports as the file's
# ``x-linked-etag`` — so the pin is verifiable from this checkout rather than a value taken on
# trust from the network the download itself uses.
DOWNLOADABLE_VOICES: dict[str, PiperVoiceModel] = {
    model.voice: model
    for model in (
        _catalog_entry(
            "vi_VN-vais1000-medium",
            weights_sha256="ec7c89e2c85f4d1edc24b6120c18aaf1bda614f06b511567eb9c7c0de15e2dab",
            weights_size=63201294,
            config_sha256="fafb9da1354ed4b77c31af228ed41fb41cd825c14cffa105454b25e6ae751ee0",
            config_size=4860,
        ),
    )
}


class AnkiProgressFeedback(DownloadFeedback):
    """Wires a first-use download to the progress dialog synthesis is already running under.

    The interactive paths (the editor button, the Studio preview, the account voice test) run
    synthesis off the Qt main thread inside a ``QueryOp`` **with** an indeterminate progress
    dialog: its label is the one channel a large download has to say how far it has got, and
    its Cancel button the one way out of a multi-minute fetch on a slow link. The review-time
    pre-generation path deliberately runs without a dialog (it must not interrupt a review), so
    there both directions are no-ops — as they are outside Anki, in tests and headless imports.
    Neither is a failure worth aborting a working download for, so both are swallowed here.

    Shared by every voice that fetches data on first use (piper's voices, kokoro's weights).
    """

    def report(self, message: str) -> None:
        # Boundary: a cosmetic label must never break an otherwise working download.
        try:
            anki_compat.progress_label(message)
        except Exception:
            _logger.debug("tts: could not update the progress dialog", exc_info=True)

    def cancelled(self) -> bool:
        try:
            return anki_compat.progress_was_cancelled()
        except Exception:  # no dialog / no Anki: nobody can have clicked Cancel
            _logger.debug("tts: could not read the cancel flag", exc_info=True)
            return False


class PiperVoiceStore:
    """Resolve a piper voice to a usable ``.onnx``, fetching it once into ``user_files``.

    Two directories are searched, in this order, before anything is downloaded:

    1. ``user_dir`` — where a previous download landed. Anki preserves ``user_files`` across
       add-on updates, so a voice is fetched once per machine, not once per release.
    2. ``bundled_dir`` — the ``models/piper`` folder beside the add-on. A developer checkout
       still has the real weights via Git LFS, and a user can drop their own voice there.

    Only then does :meth:`resolve` download, and only for a voice the catalog knows. Every
    collaborator that touches the world (the transport, both directories, the catalog) is
    injected, so the whole ladder is exercisable offline in ``tmp_path``.
    """

    def __init__(
        self,
        user_dir: Path,
        bundled_dir: Path,
        *,
        streamer: Optional[ByteStreamer] = None,
        catalog: Optional[Mapping[str, PiperVoiceModel]] = None,
    ) -> None:
        """Initialise the store.

        Args:
            user_dir: Where downloaded voices are written (under ``user_files``).
            bundled_dir: The voices directory shipped/checked out beside the add-on.
            streamer: Transport seam for the :class:`PinnedDownloader`; defaults to a real
                :class:`~omnia.core.network.pinned_download.UrllibByteStreamer`.
            catalog: Voice metadata; defaults to :data:`DOWNLOADABLE_VOICES`.
        """
        self._user_dir = user_dir
        self._bundled_dir = bundled_dir
        self._downloader = PinnedDownloader(streamer)
        self._catalog: Mapping[str, PiperVoiceModel] = (
            catalog if catalog is not None else DOWNLOADABLE_VOICES
        )
        # One lock per voice, so two note fields synthesizing at once (separate worker threads)
        # can't both start the same 60 MB download. The guard protects the lazy lock creation.
        self._locks: dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()

    # -- resolution -----------------------------------------------------------------------
    def resolve(self, voice: str, feedback: Optional[DownloadFeedback] = None) -> Path:
        """Return the on-disk ``.onnx`` for the voice id ``voice``, downloading it if needed.

        Args:
            voice: A voice id such as ``"vi_VN-vais1000-medium"`` (no path, no suffix).
            feedback: The dialog to report download progress into and to poll for Cancel;
                omitted (or inert) when nobody is watching.

        Returns:
            Path to a complete ``.onnx`` whose ``.onnx.json`` sits next to it.

        Raises:
            ProviderError: If the voice is neither present locally nor downloadable, or the
                download fails / is cancelled / arrives corrupted.
        """
        model = self._catalog.get(voice)
        for directory in (self._user_dir, self._bundled_dir):
            if self._holds_voice(directory, voice, model):
                return directory / f"{voice}.onnx"
        if model is None:
            raise ProviderError(
                Text(
                    "piper voice {quoted} is not installed and is not one of the voices Omnia "
                    "can download ({voices}). Pick a listed voice, or put {voice}.onnx "
                    "(+ {voice}.onnx.json) in {folder}.",
                    "giọng piper {quoted} chưa được cài và không nằm trong các giọng Omnia "
                    "tải được ({voices}). Hãy chọn một giọng trong danh sách, hoặc đặt "
                    "{voice}.onnx (+ {voice}.onnx.json) vào {folder}.",
                ).format(
                    quoted=repr(voice),
                    voices=", ".join(sorted(self._catalog)) or "—",
                    voice=voice,
                    folder=self._user_dir,
                )
            )
        return self._download(
            model, feedback if feedback is not None else DownloadFeedback()
        )

    def knows(self, voice: str) -> bool:
        """Whether ``voice`` is a catalog id this store can download.

        Exists so callers can tell a VOICE ID from a FILE NAME without importing the catalog
        and without hard-coding it — a store built with a different catalog (tests do) must
        answer for its own.
        """
        return voice in self._catalog

    def local_path(self, filename: str | Path) -> Path:
        """Return the first EXISTING copy of ``filename`` (user dir, then bundled dir).

        Falls back to the BUNDLED path when neither exists — nothing is downloaded here. This
        serves a voice the user named as a file rather than as a catalog id, and the fallback
        keeps the eventual "not found at <path>" error pointing at the directory they are meant
        to drop the file into.
        """
        for directory in (self._user_dir, self._bundled_dir):
            candidate = directory / filename
            if candidate.is_file():
                return candidate
        return self._bundled_dir / filename

    def _holds_voice(
        self, directory: Path, voice: str, model: Optional[PiperVoiceModel]
    ) -> bool:
        """Whether ``directory`` holds a USABLE copy of ``voice``.

        For a catalog voice the weights must be exactly the expected byte count. That single
        check is what stops a truncated download — or a Git-LFS *pointer* in a checkout where
        ``git lfs pull`` never ran (a ~130-byte text file that is still very much a file) — from
        being handed to piper as a model. It is a ``stat``, not a re-hash: the SHA-256 is
        verified once, when the bytes arrive, and re-hashing 60 MB on every single synthesis
        would cost far more than it could catch.

        Only the WEIGHTS are size-checked. The sibling ``.onnx.json`` is a text blob that git may
        rewrite the line endings of on a Windows checkout, so requiring an exact size there would
        reject a perfectly good developer copy; its presence is what piper actually needs. An
        off-catalog voice the user supplied has no expected size at all, so existence is all we
        can ask of it.
        """
        weights = directory / f"{voice}.onnx"
        if not weights.is_file():
            return False
        if model is None:
            return True
        if not (directory / model.config.filename).is_file():
            return False
        return weights.stat().st_size == model.weights.size

    # -- download -------------------------------------------------------------------------
    def _download(self, model: PiperVoiceModel, feedback: DownloadFeedback) -> Path:
        """Fetch every asset of ``model`` into the user dir and return the weights path."""
        with self._lock_for(model.voice):
            # Re-check under the lock: while we waited, the thread that held it may have
            # finished the very download we were about to start.
            if self._holds_voice(self._user_dir, model.voice, model):
                return self._user_dir / model.weights.filename
            _logger.info(
                "downloading piper voice %s (%s) into %s",
                model.voice,
                model.size_label,
                self._user_dir,
            )
            feedback.report(
                Text(
                    "Downloading the piper voice {voice} ({size}) — this happens once.",
                    "Đang tải giọng piper {voice} ({size}) — chỉ tải một lần.",
                ).format(voice=model.voice, size=model.size_label)
            )
            for asset in model.assets:
                self._fetch(asset, model.voice, feedback)
            _logger.info("piper voice %s is ready", model.voice)
            feedback.report(
                Text(
                    "Piper voice {voice} ready.", "Giọng Piper {voice} đã sẵn sàng."
                ).format(voice=model.voice)
            )
            return self._user_dir / model.weights.filename

    def _fetch(
        self, asset: RemoteAsset, voice: str, feedback: DownloadFeedback
    ) -> None:
        """Download one asset through the pinned downloader, naming the voice on failure.

        Raises:
            ProviderError: On ANY failure — transport, truncation, over-long body, local write,
                size/digest mismatch, or the user cancelling — always naming the voice.
        """
        try:
            self._downloader.fetch(asset, self._user_dir, feedback)
        except DownloadCancelledError:
            raise ProviderError(
                Text(
                    "Downloading the piper voice {voice} was cancelled — nothing partial "
                    "was kept.",
                    "Đã hủy tải giọng piper {voice} — không giữ lại phần nào tải dở.",
                ).format(voice=repr(voice))
            ) from None
        except DownloadFailedError as exc:
            raise ProviderError(self._failure(voice, asset, exc.reason)) from exc

    def _failure(self, voice: str, asset: RemoteAsset, reason: str) -> Text:
        """Compose the one message a failed voice download is allowed to show the user.

        It names the voice (there may be several, and a bare URL says nothing about which one
        failed), states the reason, promises nothing partial was kept, and gives the manual way
        out — which is the only actionable advice for a user behind a blocking proxy.
        """
        return Text(
            "Could not download the piper voice {voice}: {reason}. Nothing partial was "
            "kept — check your internet connection and try again. To install it by hand, "
            "download {url} and put it in {folder}.",
            "Không tải được giọng piper {voice}: {reason}. Không giữ lại phần nào tải dở — "
            "hãy kiểm tra kết nối mạng rồi thử lại. Để tự cài, hãy tải {url} và đặt vào "
            "{folder}.",
        ).format(
            voice=repr(voice),
            reason=reason,
            url=asset.url.split("?")[0],
            folder=self._user_dir,
        )

    def _lock_for(self, voice: str) -> threading.Lock:
        """Return the (lazily created) download lock for ``voice`` — one lock per voice."""
        with self._locks_guard:
            lock = self._locks.get(voice)
            if lock is None:
                lock = threading.Lock()
                self._locks[voice] = lock
            return lock


def bundled_models_dir() -> Path:
    """Locate the ``models/piper`` dir shipped / checked out beside the add-on.

    ``models`` is NOT inside the source package — it sits at the repo/add-on root. Both
    layouts are found from :func:`omnia.addon_dir`, so this module can move without the lookup
    changing:

    * Deployed: ``models`` is a SIBLING of the package items in the add-on folder.
    * Dev/headless (``src/omnia`` package, repo-root ``models``): two levels above it.

    Prefer whichever ``models/piper`` actually exists; fall back to the deploy location so a
    fresh install still names a sensible directory in its messages.
    """
    from omnia import addon_dir

    candidates = (
        addon_dir() / "models" / "piper",  # deployed add-on root sibling
        addon_dir().parents[1] / "models" / "piper",  # dev repo root
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve(strict=False)
    return candidates[0].resolve(strict=False)


# Lazily-built process-wide store. Not constructed at import (it would resolve Anki paths);
# callers go through ``default_voice_store``.
_default_store: Optional[PiperVoiceStore] = None
_default_store_guard = threading.Lock()


def default_voice_store() -> PiperVoiceStore:
    """Return the process-wide store: fetched voices in ``<user_files>/models/piper``.

    ``user_files`` is the one directory Anki preserves across add-on updates, so a voice
    downloaded today survives every future release. ``addon_user_files_dir`` is imported here
    (not at module top) so this module stays ``aqt``-free and headless-importable — the same
    shape as :func:`omnia.core.runtime.native_runtime.default_manager`.

    Built under a lock because ``mw.taskman`` runs several workers: an editor generation and a
    Studio preview that first-touch this at the same moment must end up with ONE store, or each
    gets its own per-voice lock dict and the same 60 MB is fetched twice.
    """
    global _default_store
    with _default_store_guard:
        if _default_store is None:
            from omnia import addon_user_files_dir

            _default_store = PiperVoiceStore(
                user_dir=addon_user_files_dir() / "models" / "piper",
                bundled_dir=bundled_models_dir(),
            )
        return _default_store

"""The add-on side of the ``speech`` runtime: its spec, the server's address, and its embedder.

faster-whisper runs on CTranslate2 and the sentence-vector model on onnxruntime — compiled,
per-platform wheels that can be neither vendored (ADR-004) nor installed into Anki's frozen
interpreter — so both live in ONE add-on-managed venv (the embedding engine needs nothing
faster-whisper does not already install) and are served by
:mod:`omnia.core.runtime.speech.server.speech_server`, started on first use and reused.

The models are data the runtime fetches and verifies itself, inside its venv (ADR-029); the pin
table lives in the server script, and this module only READS it (model names and sizes, for the
settings and for "this downloads ~N MB"). The cheap check runs first (ADR-015):
:meth:`SpeechSidecar.base_url` raises the "enable it in Advanced" error before anything is
started or fetched.

Pure and headless: no ``aqt``/``anki`` import; the manager and HTTP client are injectable.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from omnia.core.i18n import Text, t
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.providers.errors import ProviderError, readable
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
    default_manager,
    register_native_runtime,
)
from omnia.core.runtime.speech.server import speech_server as _server

#: The server script, alone in its folder (see the server's docstring).
SERVER_SCRIPT = Path(_server.__file__)

#: How long one local request may take. The FIRST transcription with a model downloads it
#: (75 MB for tiny, 3 GB for large-v3) inside the request, so the ordinary 60 s budget would
#: abort exactly the call that most needs to finish.
LOCAL_TIMEOUT_SECONDS = 1800

#: A server left idle this long exits, freeing the model's memory; the next request restarts it.
IDLE_EXIT_SECONDS = 900

SPEC: NativeRuntimeSpec = register_native_runtime(
    NativeRuntimeSpec(
        name="speech",
        section="stt",
        label=Text(
            "Speech recognition (faster-whisper, local)",
            "Nhận dạng giọng nói (faster-whisper, chạy trên máy)",
        ),
        pip_packages=(
            # Upper bounds: the server is written against these APIs (WhisperModel's
            # arguments; hf_hub_download's revision=/cache_dir=, and its atomic writes, which
            # ADR-029 relies on). PyAV (``av``) is deliberately NOT capped: PyAV 19 dropped the
            # ``av.open(metadata_errors=)`` keyword faster-whisper passes, and the server's
            # ``patch_av_open`` adapts to that at run time. A cap could not repair a runtime
            # that is already installed (this list is read only on a first install), and it
            # would hold fresh installs to a PyAV that may ship no wheel for a newer Python.
            "faster-whisper>=1.1,<2",
            "huggingface_hub<3",
        ),
        # CTranslate2 and onnxruntime publish no wheels for 3.9 any more.
        min_python=(3, 10),
        mode="server",
        size_hint=Text("~250 MB + the model you pick", "~250 MB + model bạn chọn"),
        server_argv=(
            "{python}",
            "-I",
            str(SERVER_SCRIPT),
            "--host",
            "{host}",
            "--port",
            "{port}",
            "--exit-with-stdin",
            "--idle-exit",
            str(IDLE_EXIT_SECONDS),
        ),
    )
)


def local_model_names() -> tuple[str, ...]:
    """The local Whisper sizes offered, smallest first (the server's pin table)."""
    return tuple(_server.WHISPER_MODELS)


def local_model_size_mb(name: str) -> int:
    """What the first use of local model ``name`` downloads, in whole MB (0 if unknown)."""
    pinned = _server.WHISPER_MODELS.get(name)
    return round(pinned.total_bytes / 1_000_000) if pinned else 0


def local_http_client() -> HttpClient:
    """An HTTP client for the loopback server: a long timeout and NO retry.

    No retry because a timed-out transcription is still running in the server; sending it
    again queues a second copy behind the first. Unthrottled because the provider limiter
    bounds calls to remote quotas, and this one has none.
    """
    return UrllibHttpClient(
        timeout=LOCAL_TIMEOUT_SECONDS, retry=RetryPolicy(max_attempts=1)
    )


class SpeechSidecar:
    """Starts (or reuses) the local speech server and knows what it has downloaded.

    Shared by the Whisper provider and the embedder, so "is the runtime installed, where is the
    server, is this model on disk yet" has one answer.
    """

    def __init__(
        self,
        manager: Optional[NativeRuntimeManager] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        """Initialise the sidecar.

        Args:
            manager: Runtime manager; the process-wide one by default (resolved lazily, so
                importing this module never touches Anki's paths).
            http: Client for the loopback calls; :func:`local_http_client` by default.
        """
        self._manager = manager
        self.http: HttpClient = http or local_http_client()

    @property
    def manager(self) -> NativeRuntimeManager:
        """The runtime manager this sidecar drives."""
        return self._manager or default_manager()

    def is_cached(self, name: str) -> bool:
        """Whether model ``name`` was downloaded and verified, so the next use is offline.

        Reads the server's marker under ``<venv>/models`` (ADR-029). Never raises: a manager
        that cannot reach its directory means "not cached", which only changes a message.
        """
        try:
            root = self.manager.venv_dir(SPEC) / "models" / _server.VERIFIED_DIR
            return (root / name).is_file()
        except OSError:
            return False

    def base_url(self) -> str:
        """The running server's API root (``http://host:port/v1``), starting it if needed.

        Checks the runtime is installed FIRST — one ``is_dir`` — so a learner who never enabled
        it gets the actionable message before anything is spawned or fetched (ADR-015).

        Raises:
            ProviderError: If the runtime is not installed or the server will not start.
        """
        self.manager.require_installed(SPEC)
        host, port = self.manager.ensure_running(SPEC)
        return f"http://{host}:{port}/v1"


class LocalEmbedder:
    """Sentence vectors from the speech sidecar (all-MiniLM-L6-v2, unit length).

    Satisfies :class:`omnia.core.providers.embedding.Embedder`; built by
    :meth:`omnia.core.providers.ProviderHub.embedder`.
    """

    def __init__(self, sidecar: Optional[SpeechSidecar] = None) -> None:
        self._sidecar = sidecar or SpeechSidecar()

    def pending_download(self) -> str:
        """What the next call will download first (``""`` once the model is on disk)."""
        if self._sidecar.is_cached(_server.EMBEDDING_NAME):
            return ""
        size = round(_server.EMBEDDING_MODEL.total_bytes / 1_000_000)
        return t(
            "the similarity model (~{size} MB)",
            "model so độ tương đồng (~{size} MB)",
            size=size,
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in order.

        Raises:
            ProviderError: If the runtime is unavailable or the server's answer is unusable.
        """
        if not texts:
            return []
        url = f"{self._sidecar.base_url()}/embeddings"
        try:
            response = self._sidecar.http.post_json(url, {"input": list(texts)})
        except ProviderError as exc:
            raise readable(exc) from exc
        rows = response.get("data")
        if not isinstance(rows, list) or len(rows) != len(texts):
            raise ProviderError(
                Text(
                    "The local similarity model returned no vectors.",
                    "Model so độ tương đồng trên máy không trả về vector nào.",
                )
            )
        try:
            ordered = sorted(rows, key=lambda row: int(row["index"]))
            return [[float(x) for x in row["embedding"]] for row in ordered]
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError(
                Text(
                    "The local similarity model returned unreadable vectors.",
                    "Model so độ tương đồng trên máy trả về vector không đọc được.",
                )
            ) from exc

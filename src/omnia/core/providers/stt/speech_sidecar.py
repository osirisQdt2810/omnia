"""The ``speech`` native runtime: local Whisper transcription + sentence embeddings (ADR-005).

faster-whisper runs on CTranslate2 and the embedding model on onnxruntime — compiled,
per-platform wheels that can be neither vendored (ADR-004) nor installed into Anki's frozen
interpreter. Both therefore live in ONE add-on-managed venv and are served by
:mod:`omnia.core.providers.stt.speech_server`, a localhost process the
:class:`~omnia.core.runtime.native_runtime.NativeRuntimeManager` starts on first use and
reuses. One venv for both because the embedding engine needs nothing faster-whisper does not
already install (``onnxruntime``, ``tokenizers``, ``huggingface_hub``, ``numpy``).

Models are DATA, fetched on first use into ``user_files/models/speech`` (ADR-015):

* every model is **pinned** here — a Hugging Face repo at an immutable commit, plus the size and
  SHA-256 of its weight file — and the server refuses (and deletes) a download that does not
  match;
* the **cheap check runs first**: :meth:`SpeechSidecar.base_url` raises the "enable it in
  Advanced" error before anything is started or fetched;
* the fetch itself is done by ``huggingface_hub`` inside the sidecar, which writes each file to
  a temporary name and renames it into place, so a cancelled download leaves no half model that
  would pass for a whole one (the digest check would catch it anyway).

Pure and headless: no ``aqt``/``anki`` import at module top; the manager, the models directory
and the HTTP client are all injectable.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
    default_manager,
    register_native_runtime,
)

#: The server script the venv's python runs (ours, not a console script of a package).
_SERVER_SCRIPT = Path(__file__).with_name("speech_server.py")

#: Must match ``speech_server.VERIFIED_MARKER``; restated because the server file is not
#: imported for its work, and a test pins the two together.
VERIFIED_MARKER = ".omnia-verified"

#: How long one local request may take. The FIRST transcription with a model downloads it
#: (75 MB for tiny, 3 GB for large-v3) inside the request, so the ordinary 60 s budget would
#: abort exactly the call that most needs to finish.
LOCAL_TIMEOUT_SECONDS = 1800

SPEC: NativeRuntimeSpec = register_native_runtime(
    NativeRuntimeSpec(
        name="speech",
        section="stt",
        label="Speech recognition (faster-whisper, local)",
        # Upper bound: a major release may rename the API the server calls.
        pip_packages=("faster-whisper>=1.1,<2",),
        # CTranslate2 and onnxruntime publish no wheels for 3.9 any more.
        min_python=(3, 10),
        mode="server",
        size_hint="~250 MB + the model you pick",
        server_argv=(
            "{python}",
            str(_SERVER_SCRIPT),
            "--host",
            "{host}",
            "--port",
            "{port}",
        ),
    )
)


@dataclass(frozen=True)
class PinnedModel:
    """A model repo pinned to one immutable revision, with the digest of its weight file.

    Attributes:
        repo: Hugging Face repo id.
        revision: The commit the download is pinned to — never a branch, which can move.
        weights: The weight file's path inside the repo; its digest is what is verified.
        sha256: SHA-256 of ``weights`` at ``revision``.
        size_bytes: Size of ``weights``, for "this downloads ~N MB" messages.
    """

    repo: str
    revision: str
    weights: str
    sha256: str
    size_bytes: int

    @property
    def size_mb(self) -> int:
        """The weight file's size in whole megabytes (for messages)."""
        return max(1, round(self.size_bytes / 1_000_000))

    def snapshot(self, cache_dir: Path) -> Path:
        """Where the server keeps this model under ``cache_dir`` (``huggingface_hub`` layout)."""
        return (
            cache_dir
            / f"models--{self.repo.replace('/', '--')}"
            / "snapshots"
            / self.revision
        )

    def is_cached(self, cache_dir: Path) -> bool:
        """Whether a verified copy is already on disk, so the next request will not download."""
        return (self.snapshot(cache_dir) / VERIFIED_MARKER).is_file()

    def request_fields(self, cache_dir: Path) -> dict[str, str]:
        """The pin as the server reads it, plus where to keep the model."""
        return {
            "repo": self.repo,
            "revision": self.revision,
            "weights": self.weights,
            "sha256": self.sha256,
            "cache_dir": str(cache_dir),
        }


def _whisper(name: str, revision: str, sha256: str, size: int) -> PinnedModel:
    return PinnedModel(
        f"Systran/faster-whisper-{name}", revision, "model.bin", sha256, size
    )


#: The Whisper sizes offered, CTranslate2 conversions by Systran (what faster-whisper itself
#: downloads). ``.en`` models are English-only and more accurate for English at the same size.
#: Pinned 2026-12-03 from the Hugging Face API; a new size is one more line here.
WHISPER_MODELS: dict[str, PinnedModel] = {
    "tiny": _whisper(
        "tiny",
        "d90ca5fe260221311c53c58e660288d3deb8d356",
        "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
        75538270,
    ),
    "tiny.en": _whisper(
        "tiny.en",
        "0d3d19a32d3338f10357c0889762bd8d64bbdeba",
        "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a",
        75537502,
    ),
    "base": _whisper(
        "base",
        "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
        145217532,
    ),
    "base.en": _whisper(
        "base.en",
        "3d3d5dee26484f91867d81cb899cfcf72b96be6c",
        "2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef",
        145216508,
    ),
    "small": _whisper(
        "small",
        "536b0662742c02347bc0e980a01041f333bce120",
        "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
        483546902,
    ),
    "small.en": _whisper(
        "small.en",
        "d1d751a5f8271d482d14ca55d9e2deeebbae577f",
        "62b2a45b05ee59acb4a5341b33ee35e041395d378d418a18acfe4c9e768ee37a",
        483545366,
    ),
    "medium": _whisper(
        "medium",
        "08e178d48790749d25932bbc082711ddcfdfbc4f",
        "9b45e1009dcc4ab601eff815b61d80e60ce3fd8c74c1a14f4a282258286b51ae",
        1527906378,
    ),
    "medium.en": _whisper(
        "medium.en",
        "a29b04bd15381511a9af671baec01072039215e3",
        "11b220779aea4c6f3ce9d2549c8a95ea869ed84066864b999531ef53e594fe5b",
        1527904330,
    ),
    "large-v3": _whisper(
        "large-v3",
        "edaa852ec7e145841d8ffdb056a99866b5f0a478",
        "69f74147e3334731bc3a76048724833325d2ec74642fb52620eda87352e3d4f1",
        3087284237,
    ),
}

#: all-MiniLM-L6-v2's own ONNX export: 384-dimensional sentence vectors, ~90 MB, fast on CPU.
EMBEDDING_MODEL = PinnedModel(
    "sentence-transformers/all-MiniLM-L6-v2",
    "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    "onnx/model.onnx",
    "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    90405214,
)


def local_http_client() -> HttpClient:
    """An HTTP client for the loopback sidecar: a long timeout and NO retry.

    No retry because a timed-out transcription is still running in the server; sending it
    again queues a second copy behind the first. Unthrottled because the provider limiter
    bounds calls to remote quotas, and this one has none.
    """
    return UrllibHttpClient(
        timeout=LOCAL_TIMEOUT_SECONDS, retry=RetryPolicy(max_attempts=1)
    )


class SpeechSidecar:
    """Starts (or reuses) the local speech server and knows where its models live.

    Shared by the Whisper provider and the embedder, so "is the runtime installed, where is
    the server, where do the models go" has one answer.
    """

    def __init__(
        self,
        manager: Optional[NativeRuntimeManager] = None,
        models_dir: Optional[Path] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        """Initialise the sidecar.

        Args:
            manager: Runtime manager; the process-wide one by default (resolved lazily, so
                importing this module never touches Anki's paths).
            models_dir: Root of the model cache; ``user_files/models/speech`` by default.
            http: Client for the loopback calls; :func:`local_http_client` by default.
        """
        self._manager = manager
        self._models_dir = models_dir
        self.http: HttpClient = http or local_http_client()

    @property
    def manager(self) -> NativeRuntimeManager:
        """The runtime manager this sidecar drives."""
        return self._manager or default_manager()

    @property
    def models_dir(self) -> Path:
        """Where downloaded speech models are kept (survives add-on updates)."""
        if self._models_dir is None:
            from omnia import addon_user_files_dir

            self._models_dir = addon_user_files_dir() / "models" / "speech"
        return self._models_dir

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
    """Sentence embeddings from the speech sidecar (all-MiniLM-L6-v2, unit-length vectors)."""

    def __init__(self, sidecar: Optional[SpeechSidecar] = None) -> None:
        self._sidecar = sidecar or SpeechSidecar()

    def pending_download(self) -> str:
        """What the next call will download first (``""`` once the model is on disk)."""
        if EMBEDDING_MODEL.is_cached(self._cache_dir()):
            return ""
        return f"the similarity model (~{EMBEDDING_MODEL.size_mb} MB)"

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in order.

        Raises:
            ProviderError: If the runtime is unavailable or the server's answer is unusable.
        """
        if not texts:
            return []
        response = self._sidecar.http.post_json(
            f"{self._sidecar.base_url()}/embeddings",
            {"input": list(texts), **EMBEDDING_MODEL.request_fields(self._cache_dir())},
        )
        rows = response.get("data")
        if not isinstance(rows, list) or len(rows) != len(texts):
            raise ProviderError("The local similarity model returned no vectors.")
        try:
            ordered = sorted(rows, key=lambda row: int(row["index"]))
            return [[float(x) for x in row["embedding"]] for row in ordered]
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError(
                "The local similarity model returned unreadable vectors."
            ) from exc

    def _cache_dir(self) -> Path:
        return self._sidecar.models_dir / "embeddings"

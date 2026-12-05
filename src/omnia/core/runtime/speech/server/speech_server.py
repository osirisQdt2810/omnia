"""Local speech server, executed INSIDE the add-on-managed ``speech`` venv (ADR-005, ADR-029).

Shipped with the add-on but **never imported by Anki's interpreter for its work**: the engines it
drives (``faster_whisper`` on CTranslate2; ``onnxruntime`` + ``tokenizers`` for sentence vectors)
are compiled and live only in the venv the
:class:`~omnia.core.runtime.native_runtime.NativeRuntimeManager` created. Module top is
stdlib-only — every engine import is inside the function that needs it — so the add-on may read
the pin table below and the test suite can drive the HTTP surface with fake engines. The manager
starts it as::

    python -I speech_server.py --host 127.0.0.1 --port <free port> --exit-with-stdin \\
        --idle-exit 900

``-I`` keeps this folder and any inherited ``PYTHONPATH`` off ``sys.path``; on top of that the
folder holds nothing but this script, so no add-on module can shadow ``faster_whisper``,
``onnxruntime``, ``tokenizers``, ``numpy`` or ``huggingface_hub`` (a test pins both).
``--exit-with-stdin`` exits when the manager's never-written stdin pipe closes — Anki has gone,
even by a crash — and ``--idle-exit`` exits after that many idle seconds, so a resident Whisper
model (up to gigabytes) is not held for a learner who stopped speaking. The manager starts it
again on the next request.

Two OpenAI-shaped endpoints, so the add-on reuses its ordinary HTTP providers::

    POST /v1/audio/transcriptions   multipart: file, model (a name below), language,
                                    device, compute_type, response_format,
                                    timestamp_granularities[]
    POST /v1/embeddings             JSON: {"input": [...]} (all-MiniLM-L6-v2)
    GET  /health

**Models are data fetched on first use (ADR-029).** Every file is pinned here to one repository
revision AND to its exact byte count and SHA-256. A request names a model, never a repository, a
revision or a path: anything not in the table is refused rather than fetched unpinned. A file that
does not match its pin is deleted — the cache blob too, or ``huggingface_hub`` would re-link the
same bad bytes on the next attempt — and the request fails with a message naming it. Files land
in ``<venv>/models``, so unticking the runtime frees them with it. Once every file of a model has
been verified, a marker under ``<venv>/models/verified/`` records it: later starts check sizes
only (re-hashing 3 GB on every start would cost seconds), and the add-on reads the marker to know
whether the next request will download.

A transcription answers ``{text, language, confidence, model}``. Asked the OpenAI way for words
(``response_format=verbose_json`` with ``timestamp_granularities[]=word``), it also carries
``words`` (``word``, ``start``, ``end``, and Whisper's ``probability``), ``segments`` and
``duration``: keys only ever added, so an older add-on reads the reply it always did.

Single-threaded on purpose: one request at a time keeps one model's memory in use at a time, and
the learner records one answer at a time anyway.
"""

from __future__ import annotations

import argparse
import email.message
import email.parser
import email.policy
import hashlib
import io
import json
import math
import os
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, BinaryIO, Optional, cast

#: ``<models root>/verified/<model name>`` exists once every file of that model matched its pin.
VERIFIED_DIR = "verified"
#: The name the embedding model is verified under (Whisper models use their size name).
EMBEDDING_NAME = "embedding"
#: The largest request body read: ten minutes of 48 kHz 16-bit stereo WAV, with headroom. A
#: runaway body is refused before it is read into memory.
MAX_BODY_BYTES = 120 * 1024 * 1024
#: How many texts one embeddings request may carry, and how long each may be.
MAX_EMBED_TEXTS = 256
MAX_EMBED_CHARS = 4000
DEVICES = ("cpu", "cuda", "auto")
COMPUTE_TYPES = (
    "int8",
    "int8_float16",
    "int8_float32",
    "float16",
    "float32",
    "default",
)


@dataclass(frozen=True)
class Pinned:
    """A model repository at one immutable revision, with ``path -> (bytes, sha256)``."""

    repo: str
    revision: str
    files: dict[str, tuple[int, str]]

    @property
    def total_bytes(self) -> int:
        """Bytes the model downloads on first use."""
        return sum(size for size, _digest in self.files.values())


# Pinned 2026-12-03 from the Hugging Face API (LFS files: the API's sha256; small files:
# hashed after download at the same revision). The CTranslate2 conversions by Systran are what
# faster-whisper itself downloads; ``.en`` models are English-only and better at English.
WHISPER_MODELS: dict[str, Pinned] = {
    "tiny": Pinned(
        "Systran/faster-whisper-tiny",
        "d90ca5fe260221311c53c58e660288d3deb8d356",
        {
            "config.json": (
                2249,
                "a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8",
            ),
            "model.bin": (
                75538270,
                "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
            ),
            "tokenizer.json": (
                2203239,
                "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
            ),
            "vocabulary.txt": (
                459861,
                "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
            ),
        },
    ),
    "tiny.en": Pinned(
        "Systran/faster-whisper-tiny.en",
        "0d3d19a32d3338f10357c0889762bd8d64bbdeba",
        {
            "config.json": (
                2317,
                "14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5",
            ),
            "model.bin": (
                75537502,
                "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a",
            ),
            "tokenizer.json": (
                2128466,
                "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
            ),
            "vocabulary.txt": (
                422309,
                "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
            ),
        },
    ),
    "base": Pinned(
        "Systran/faster-whisper-base",
        "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        {
            "config.json": (
                2309,
                "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a",
            ),
            "model.bin": (
                145217532,
                "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
            ),
            "tokenizer.json": (
                2203239,
                "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
            ),
            "vocabulary.txt": (
                459861,
                "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
            ),
        },
    ),
    "base.en": Pinned(
        "Systran/faster-whisper-base.en",
        "3d3d5dee26484f91867d81cb899cfcf72b96be6c",
        {
            "config.json": (
                2227,
                "f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb",
            ),
            "model.bin": (
                145216508,
                "2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef",
            ),
            "tokenizer.json": (
                2128466,
                "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
            ),
            "vocabulary.txt": (
                422309,
                "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
            ),
        },
    ),
    "small": Pinned(
        "Systran/faster-whisper-small",
        "536b0662742c02347bc0e980a01041f333bce120",
        {
            "config.json": (
                2370,
                "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
            ),
            "model.bin": (
                483546902,
                "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
            ),
            "tokenizer.json": (
                2203239,
                "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
            ),
            "vocabulary.txt": (
                459861,
                "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
            ),
        },
    ),
    "small.en": Pinned(
        "Systran/faster-whisper-small.en",
        "d1d751a5f8271d482d14ca55d9e2deeebbae577f",
        {
            "config.json": (
                2657,
                "666a9605530ac1f61fa8177f3702b4dacec9966749e42610839fcc32661d5fae",
            ),
            "model.bin": (
                483545366,
                "62b2a45b05ee59acb4a5341b33ee35e041395d378d418a18acfe4c9e768ee37a",
            ),
            "tokenizer.json": (
                2128466,
                "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
            ),
            "vocabulary.txt": (
                422309,
                "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
            ),
        },
    ),
    "medium": Pinned(
        "Systran/faster-whisper-medium",
        "08e178d48790749d25932bbc082711ddcfdfbc4f",
        {
            "config.json": (
                2257,
                "3622a2ddc41ec0e0fd4e68c13c6830f03b90c38d89aaad184de02c8c642cf807",
            ),
            "model.bin": (
                1527906378,
                "9b45e1009dcc4ab601eff815b61d80e60ce3fd8c74c1a14f4a282258286b51ae",
            ),
            "tokenizer.json": (
                2203239,
                "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
            ),
            "vocabulary.txt": (
                459861,
                "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
            ),
        },
    ),
    "medium.en": Pinned(
        "Systran/faster-whisper-medium.en",
        "a29b04bd15381511a9af671baec01072039215e3",
        {
            "config.json": (
                2643,
                "4a1848ebabe7938d9797c15a2e8e4ce1d36e6fd4a43d096ae5955257c67c7962",
            ),
            "model.bin": (
                1527904330,
                "11b220779aea4c6f3ce9d2549c8a95ea869ed84066864b999531ef53e594fe5b",
            ),
            "tokenizer.json": (
                2128466,
                "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
            ),
            "vocabulary.txt": (
                422309,
                "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
            ),
        },
    ),
    "large-v3": Pinned(
        "Systran/faster-whisper-large-v3",
        "edaa852ec7e145841d8ffdb056a99866b5f0a478",
        {
            "config.json": (
                2394,
                "a9306624f5ec14270a014b647e5c316b6e03a662c369758d1b90697a7b0655b9",
            ),
            "model.bin": (
                3087284237,
                "69f74147e3334731bc3a76048724833325d2ec74642fb52620eda87352e3d4f1",
            ),
            "preprocessor_config.json": (
                340,
                "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711",
            ),
            "tokenizer.json": (
                2480617,
                "6d8cbd7cd0d8d5815e478dac67b85a26bbe77c1f5e0c6d76d1ce2abc0e5f21ca",
            ),
            "vocabulary.json": (
                1068114,
                "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1",
            ),
        },
    ),
}

#: all-MiniLM-L6-v2's own ONNX export: 384-dimensional sentence vectors, ~90 MB, fast on CPU.
EMBEDDING_MODEL: Pinned = Pinned(
    "sentence-transformers/all-MiniLM-L6-v2",
    "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    {
        "tokenizer.json": (
            466247,
            "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
        ),
        "onnx/model.onnx": (
            90405214,
            "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
        ),
    },
)


class AssetError(Exception):
    """A pinned file could not be fetched or did not match its pin (the message names it)."""


class RequestError(ValueError):
    """A request this server refuses; the message is returned to the caller (HTTP 400)."""


# --- pure helpers -----------------------------------------------------------------------
def parse_multipart(
    content_type: str, body: bytes
) -> tuple[dict[str, str], dict[str, bytes]]:
    """Split a ``multipart/form-data`` body into its text fields and its file parts.

    Uses the stdlib MIME parser (``cgi`` is gone from 3.13) by prefixing the header the body
    was sent with, which is exactly the message the parser expects.

    Raises:
        RequestError: When the body is not multipart.
    """
    if not content_type.lower().startswith("multipart/form-data"):
        raise RequestError("expected multipart/form-data")
    # With a modern policy the parser builds an EmailMessage (``iter_parts``), whatever the
    # stubs say it returns.
    message = cast(
        "email.message.EmailMessage",
        email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
            f"Content-Type: {content_type}\r\n\r\n".encode("latin-1") + body
        ),
    )
    if not message.is_multipart():
        raise RequestError("malformed multipart body")
    fields: dict[str, str] = {}
    files: dict[str, bytes] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        raw = part.get_payload(decode=True)
        # A leaf part decodes to bytes; anything else (a nested multipart) is not a field.
        payload = raw if isinstance(raw, bytes) else b""
        if part.get_filename() is not None:
            files[str(name)] = payload
        else:
            fields[str(name)] = payload.decode("utf-8", "replace")
    return fields, files


def file_sha256(path: Path) -> str:
    """The SHA-256 of the file at ``path``, read in chunks (weights are gigabytes)."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot_dir(root: Path, pinned: Pinned) -> Path:
    """Where ``huggingface_hub`` keeps ``pinned`` under the cache ``root``."""
    return (
        root
        / f"models--{pinned.repo.replace('/', '--')}"
        / "snapshots"
        / pinned.revision
    )


def mean_confidence(logprobs: list[float]) -> Optional[float]:
    """Average per-segment probability (``exp(avg_logprob)``), or None with no segments."""
    if not logprobs:
        return None
    probabilities = [min(1.0, max(0.0, math.exp(value))) for value in logprobs]
    return round(sum(probabilities) / len(probabilities), 3)


def word_row(word: Any) -> dict[str, Any]:
    """One faster-whisper ``Word`` as a reply row (its text without the leading space)."""
    return {
        "word": str(word.word).strip(),
        "start": round(float(word.start), 2),
        "end": round(float(word.end), 2),
        "probability": round(min(1.0, max(0.0, float(word.probability))), 3),
    }


def segment_row(segment: Any) -> dict[str, Any]:
    """One faster-whisper ``Segment`` as a reply row, with its own mean probability."""
    return {
        "start": round(float(segment.start), 2),
        "end": round(float(segment.end), 2),
        "text": segment.text.strip(),
        "confidence": mean_confidence([float(segment.avg_logprob)]),
        "no_speech_prob": round(float(getattr(segment, "no_speech_prob", 0.0)), 3),
    }


def body_length(header: Optional[str]) -> int:
    """The declared body length, refusing what cannot be read safely.

    Raises:
        RequestError: Absent, unparsable, negative, or over :data:`MAX_BODY_BYTES`.
    """
    try:
        length = int(header or "")
    except ValueError as exc:
        raise RequestError("a Content-Length header is required") from exc
    if not 0 <= length <= MAX_BODY_BYTES:
        raise RequestError(f"the request body must be 0-{MAX_BODY_BYTES} bytes")
    return length


#: The attribute :func:`patch_av_open` sets on its wrapper, so a second call can recognise it.
_AV_OPEN_COMPAT = "_omnia_metadata_errors_compat"


def patch_av_open(av: Any) -> None:
    """Let ``av.open`` take the ``metadata_errors`` keyword PyAV 19 dropped.

    faster-whisper's ``decode_audio`` (1.1 and 1.2) opens every recording with
    ``av.open(..., metadata_errors="ignore")``. PyAV 19 removed that keyword, so every
    transcription failed with ``TypeError: open() got an unexpected keyword argument
    'metadata_errors'``. A pin cannot reach a runtime already installed (the manager never
    re-runs pip on one), so the server adapts instead: when PyAV refuses that keyword, the
    call is retried without it. A PyAV that accepts it gets the call unchanged, and any other
    ``TypeError`` propagates.

    Idempotent: the wrapper marks itself, so a second call leaves ``av.open`` as it is.
    """
    original = av.open
    if getattr(original, _AV_OPEN_COMPAT, False):
        return

    def open_compat(*args: Any, **kwargs: Any) -> Any:
        try:
            return original(*args, **kwargs)
        except TypeError as exc:
            if "metadata_errors" not in kwargs or "metadata_errors" not in str(exc):
                raise
            kwargs.pop("metadata_errors")
            return original(*args, **kwargs)

    setattr(open_compat, _AV_OPEN_COMPAT, True)
    av.open = open_compat


# --- model store -------------------------------------------------------------------------
def _hf_download(repo: str, filename: str, revision: str, cache_dir: str) -> str:
    from huggingface_hub import hf_hub_download

    return str(hf_hub_download(repo, filename, revision=revision, cache_dir=cache_dir))


class ModelStore:
    """Fetches every file of a pinned model once, verifies it, and returns its directory.

    ``download(repo, filename, revision, cache_dir) -> path`` is ``hf_hub_download`` in
    production: it resumes, honours proxies and ``HF_ENDPOINT``, and writes atomically
    (``.incomplete`` then rename). This class adds ADR-029 on top: the pinned size and SHA-256.
    """

    def __init__(
        self,
        root: Path,
        download: Callable[[str, str, str, str], str] = _hf_download,
        digest: Callable[[Path], str] = file_sha256,
    ) -> None:
        self.root = root
        self._download = download
        self._digest = digest

    def marker(self, name: str) -> Path:
        """The file whose presence says ``name`` was verified."""
        return self.root / VERIFIED_DIR / name

    def ensure(self, name: str, pinned: Pinned) -> Path:
        """Return the verified snapshot directory of ``pinned``, fetching it on first use.

        Raises:
            AssetError: A file could not be downloaded, or did not match its pin (it is then
                deleted, cache blob included, so the next attempt fetches it afresh).
        """
        snapshot = snapshot_dir(self.root, pinned)
        if self.marker(name).is_file() and self._sizes_match(snapshot, pinned):
            return snapshot
        # A marker whose files are gone (disk cleaned by hand) would tell the add-on "cached"
        # and hide a multi-GB download behind "Transcribing…": drop it before fetching again.
        self.marker(name).unlink(missing_ok=True)
        for filename, (size, sha256) in pinned.files.items():
            self._fetch(name, pinned, filename, size, sha256)
        marker = self.marker(name)
        marker.parent.mkdir(parents=True, exist_ok=True)
        temp = marker.with_suffix(".tmp")
        temp.write_text(pinned.revision, encoding="utf-8")
        os.replace(temp, marker)
        return snapshot

    def _fetch(
        self, name: str, pinned: Pinned, filename: str, size: int, sha256: str
    ) -> None:
        try:
            path = Path(
                self._download(pinned.repo, filename, pinned.revision, str(self.root))
            )
        # Boundary: the add-on only ever sees this message.
        except Exception as exc:
            raise AssetError(
                f"could not download {filename} of the {name} model ({exc}); check the "
                "internet connection and try again"
            ) from exc
        if path.stat().st_size != size or self._digest(path) != sha256:
            # The snapshot entry is a symlink into blobs/ (a copy on Windows). Removing only
            # the link would let the next download re-link the same bad blob.
            path.resolve().unlink(missing_ok=True)
            path.unlink(missing_ok=True)
            raise AssetError(
                f"{filename} of the {name} model did not match its pinned size and "
                "checksum and was removed; try again"
            )

    @staticmethod
    def _sizes_match(snapshot: Path, pinned: Pinned) -> bool:
        try:
            return all(
                (snapshot / filename).stat().st_size == size
                for filename, (size, _sha) in pinned.files.items()
            )
        except OSError:
            return False


# --- engines -----------------------------------------------------------------------------
class Transcriber:
    """Loads one Whisper model at a time (by name/device/precision) and transcribes."""

    def __init__(self, store: ModelStore) -> None:
        self._store = store
        self._models: dict[tuple[str, str, str], Any] = {}

    def transcribe(self, fields: dict[str, str], audio: bytes) -> dict[str, Any]:
        if not audio:
            raise RequestError("no audio file in the request")
        name = fields.get("model", "")
        pinned = WHISPER_MODELS.get(name)
        if pinned is None:
            raise RequestError(
                f"unknown model {name!r}; one of {', '.join(WHISPER_MODELS)}"
            )
        device = fields.get("device") or "cpu"
        compute_type = fields.get("compute_type") or "int8"
        if device not in DEVICES or compute_type not in COMPUTE_TYPES:
            raise RequestError(f"unsupported device/precision {device}/{compute_type}")
        root = self._store.ensure(name, pinned)
        model = self._model(root, device, compute_type)
        detailed = fields.get(
            "response_format"
        ) == "verbose_json" and "word" in fields.get("timestamp_granularities[]", "")
        options: dict[str, Any] = {"beam_size": 5, "vad_filter": True}
        if detailed:
            # Aligned after decoding (cross-attention), so the words are the ones a plain
            # request would decode; only the timing and probabilities are added.
            options["word_timestamps"] = True
        segments, info = model.transcribe(
            io.BytesIO(audio), language=fields.get("language") or None, **options
        )
        parts: list[str] = []
        logprobs: list[float] = []
        spans: list[dict[str, Any]] = []
        words: list[dict[str, Any]] = []
        for segment in segments:
            parts.append(segment.text.strip())
            logprobs.append(float(segment.avg_logprob))
            if detailed:
                spans.append(segment_row(segment))
                words.extend(word_row(word) for word in segment.words or ())
        reply: dict[str, Any] = {
            "text": " ".join(part for part in parts if part),
            "language": getattr(info, "language", "") or "",
            "confidence": mean_confidence(logprobs),
            "model": name,
        }
        if detailed:
            duration = getattr(info, "duration", None)
            reply.update(
                words=words,
                segments=spans,
                duration=round(float(duration), 2) if duration is not None else None,
            )
        return reply

    def _model(self, root: Path, device: str, compute_type: str) -> Any:
        key = (str(root), device, compute_type)
        if key not in self._models:
            import av
            from faster_whisper import WhisperModel

            # Before any audio is decoded: faster-whisper looks ``av.open`` up per call.
            patch_av_open(av)

            # One model resident at a time: a learner switching size should not double the
            # memory this process holds.
            self._models.clear()
            self._models[key] = WhisperModel(
                str(root), device=device, compute_type=compute_type
            )
        return self._models[key]


class Embedder:
    """Sentence vectors from the pinned ONNX model: tokenise, run, mean-pool, L2-normalise."""

    def __init__(self, store: ModelStore) -> None:
        self._store = store
        self._loaded: Optional[tuple[Any, Any]] = None

    def embed(self, request: dict[str, Any]) -> dict[str, Any]:
        texts = request.get("input")
        if isinstance(texts, str):
            texts = [texts]
        if not isinstance(texts, list) or not all(isinstance(t, str) for t in texts):
            raise RequestError("input must be a string or a list of strings")
        if len(texts) > MAX_EMBED_TEXTS:
            raise RequestError(f"at most {MAX_EMBED_TEXTS} texts per request")
        if not texts:
            return {"data": []}
        tokenizer, session = self._load()
        vectors = self._run(tokenizer, session, [t[:MAX_EMBED_CHARS] for t in texts])
        return {
            "data": [
                {"index": index, "embedding": vector}
                for index, vector in enumerate(vectors)
            ]
        }

    def _load(self) -> tuple[Any, Any]:
        if self._loaded is None:
            import onnxruntime
            from tokenizers import Tokenizer

            root = self._store.ensure(EMBEDDING_NAME, EMBEDDING_MODEL)
            tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
            tokenizer.enable_truncation(max_length=256)
            tokenizer.enable_padding()
            session = onnxruntime.InferenceSession(
                str(root / "onnx" / "model.onnx"), providers=["CPUExecutionProvider"]
            )
            self._loaded = (tokenizer, session)
        return self._loaded

    @staticmethod
    def _run(tokenizer: Any, session: Any, texts: list[str]) -> list[list[float]]:
        import numpy as np

        encoded = tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in encoded], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feeds = {"input_ids": ids, "attention_mask": mask}
        wanted = {node.name for node in session.get_inputs()}
        if "token_type_ids" in wanted:
            feeds["token_type_ids"] = np.zeros_like(ids)
        hidden = session.run(None, {k: v for k, v in feeds.items() if k in wanted})[0]
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.clip(
            weights.sum(axis=1), 1e-9, None
        )
        norms = np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12, None)
        return [[float(x) for x in row] for row in (pooled / norms)]


# --- HTTP --------------------------------------------------------------------------------
class Activity:
    """When the server last finished a request, and whether one is running (for idle exit)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._busy = 0
        self._last = clock()

    def __enter__(self) -> Activity:
        with self._lock:
            self._busy += 1
        return self

    def __exit__(self, *_exc: object) -> None:
        with self._lock:
            self._busy -= 1
            self._last = self._clock()

    def idle_seconds(self) -> float:
        """Seconds since the last request ended, or 0 while one is running."""
        with self._lock:
            return 0.0 if self._busy else self._clock() - self._last


class SpeechApp:
    """Routes a request to an engine and shapes the reply; no sockets, so tests call it."""

    def __init__(self, transcriber: Any, embedder: Any) -> None:
        self._transcriber = transcriber
        self._embedder = embedder

    def handle(
        self, method: str, path: str, content_type: str, body: bytes
    ) -> tuple[int, dict[str, Any]]:
        """Return ``(status, json_body)`` for one request; never raises."""
        try:
            if method == "GET" and path == "/health":
                return 200, {"ok": True}
            if method == "POST" and path == "/v1/audio/transcriptions":
                fields, files = parse_multipart(content_type, body)
                return 200, self._transcriber.transcribe(fields, files.get("file", b""))
            if method == "POST" and path == "/v1/embeddings":
                request = json.loads(body or b"{}")
                if not isinstance(request, dict):
                    raise RequestError("the request body must be a JSON object")
                return 200, self._embedder.embed(request)
            return 404, _error(f"no route for {method} {path}")
        except (RequestError, ValueError) as exc:
            return 400, _error(str(exc))
        except AssetError as exc:
            return 502, _error(str(exc))
        # Boundary: the parent only sees this reply, so every failure must become one.
        except Exception as exc:
            return 500, _error(f"{type(exc).__name__}: {exc}")


def _error(message: str) -> dict[str, Any]:
    return {"error": {"message": message}}


def make_handler(app: SpeechApp, activity: Activity) -> type[BaseHTTPRequestHandler]:
    """The request handler class bound to ``app``, guarding what reaches it."""

    class Handler(BaseHTTPRequestHandler):
        # The server is single-threaded: a client that stalls mid-body must not wedge it (and
        # pin the idle timer at zero) forever.
        timeout = 60

        def _reply(self, method: str) -> None:
            with activity:
                status, payload = self._route(method)
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _route(self, method: str) -> tuple[int, dict[str, Any]]:
            if self.headers.get("Origin") is not None:
                # A browser sends Origin on every cross-site POST (and on a DNS-rebound one);
                # the add-on's own client never does. Without this any web page could make
                # this process download and run models.
                return 403, _error("browser requests are not accepted")
            body = b""
            if method == "POST":
                try:
                    length = body_length(self.headers.get("Content-Length"))
                except RequestError as exc:
                    return 411, _error(str(exc))
                body = self.rfile.read(length)
            return app.handle(
                method,
                self.path.split("?", 1)[0],
                self.headers.get("Content-Type", ""),
                body,
            )

        def do_GET(self) -> None:
            self._reply("GET")

        def do_POST(self) -> None:
            self._reply("POST")

        def log_message(self, *_args: Any) -> None:
            # Silent: the parent discards our output, and a request log is the learner's
            # speech metadata.
            return

    return Handler


def exit_with_stdin(
    stream: BinaryIO, exit_now: Callable[[int], None] = os._exit
) -> threading.Thread:
    """Exit when ``stream`` reaches EOF: the manager's never-written stdin pipe has closed.

    The same watchdog as the kokoro server. ``os._exit``: ``sys.exit`` would only end this
    thread, and a clean shutdown would wait on a transcription nobody is left to receive.
    """

    def watch() -> None:
        while stream.read(65536):
            pass
        exit_now(0)

    thread = threading.Thread(target=watch, name="speech-parent-watch", daemon=True)
    thread.start()
    return thread


def exit_when_idle(
    activity: Activity,
    seconds: float,
    exit_now: Callable[[int], None] = os._exit,
    interval: float = 30.0,
    sleep: Callable[[float], None] = time.sleep,
) -> threading.Thread:
    """Exit once no request has run for ``seconds``, freeing the resident model's memory."""

    def watch() -> None:
        while activity.idle_seconds() < seconds:
            sleep(interval)
        exit_now(0)

    thread = threading.Thread(target=watch, name="speech-idle-watch", daemon=True)
    thread.start()
    return thread


def main(argv: list[str]) -> int:
    """Serve until stdin closes, the idle timeout passes, or the process is killed."""
    parser = argparse.ArgumentParser(description="Omnia local speech server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--exit-with-stdin", action="store_true")
    parser.add_argument("--idle-exit", type=float, default=0.0)
    args = parser.parse_args(argv)
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    if args.exit_with_stdin:
        exit_with_stdin(sys.stdin.buffer)
    activity = Activity()
    if args.idle_exit > 0:
        exit_when_idle(activity, args.idle_exit)
    store = ModelStore(Path(sys.prefix) / "models")
    app = SpeechApp(Transcriber(store), Embedder(store))
    server = HTTPServer((args.host, args.port), make_handler(app, activity))
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

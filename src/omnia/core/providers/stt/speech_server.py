"""Local speech server executed INSIDE the add-on-managed ``speech`` venv (ADR-005).

Shipped with the add-on but **never imported by Anki's interpreter** for its work: the model
code it drives (``faster_whisper`` on CTranslate2, ``onnxruntime``, ``tokenizers``) is compiled
and lives only in the venv the :class:`~omnia.core.runtime.native_runtime.NativeRuntimeManager`
created. Every such import is lazy, inside the function that needs it, so the pure parts of this
file (multipart parsing, routing, digest checks) unit-test headless.

It speaks two OpenAI-shaped endpoints, so the Anki side reuses its ordinary HTTP providers::

    POST /v1/audio/transcriptions   multipart: file + model/language + the pin fields below
    POST /v1/embeddings             JSON: {"input": [...], + the pin fields below}

The server knows no model names. Each request carries the model's PIN — Hugging Face repo,
immutable revision, the weight file and its SHA-256 — and the cache directory under the
add-on's ``user_files``. The pin table lives on the Anki side (``speech_sidecar.py``), so there
is one source of truth and the server cannot be asked for a model nobody pinned. A model is
fetched once, its weight file checked against the digest, and only then marked verified; a
mismatch deletes the download and fails the request (ADR-015's inert-data rule).

Single-threaded on purpose: one request at a time keeps one model's memory in use at a time,
and the learner records one answer at a time anyway.
"""

from __future__ import annotations

import argparse
import email.message
import email.parser
import email.policy
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Optional, cast

#: Written into a snapshot once its weight file matched the pinned digest. Its presence is what
#: the Anki side reads to know the next request will not download (``PinnedModel.is_cached``).
VERIFIED_MARKER = ".omnia-verified"

#: The largest request body accepted: ten minutes of 48 kHz 16-bit stereo WAV, with headroom.
#: A runaway recording should fail fast here rather than exhaust memory in the decoder.
MAX_BODY_BYTES = 200 * 1024 * 1024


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


def require(values: dict[str, Any], *keys: str) -> list[str]:
    """Return ``values[key]`` for each key as text, refusing a request that lacks one."""
    missing = [key for key in keys if not str(values.get(key) or "").strip()]
    if missing:
        raise RequestError(f"missing field(s): {', '.join(missing)}")
    return [str(values[key]).strip() for key in keys]


def file_sha256(path: Path) -> str:
    """The SHA-256 of the file at ``path``, read in chunks (weights are gigabytes)."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot_dir(cache_dir: Path, repo: str, revision: str) -> Path:
    """Where ``huggingface_hub`` keeps ``repo@revision`` under ``cache_dir``."""
    return cache_dir / f"models--{repo.replace('/', '--')}" / "snapshots" / revision


def mean_confidence(logprobs: list[float]) -> Optional[float]:
    """Average per-segment probability (``exp(avg_logprob)``), or None with no segments."""
    if not logprobs:
        return None
    probabilities = [min(1.0, max(0.0, math.exp(value))) for value in logprobs]
    return round(sum(probabilities) / len(probabilities), 3)


# --- model store -------------------------------------------------------------------------
class ModelStore:
    """Fetches a pinned model once, verifies it, and returns its local directory."""

    def __init__(
        self,
        download: Optional[Callable[..., str]] = None,
        digest: Callable[[Path], str] = file_sha256,
    ) -> None:
        self._download = download
        self._digest = digest

    def ensure(self, pin: dict[str, str], allow: list[str]) -> Path:
        """Return the verified snapshot for ``pin``, downloading it on first use.

        Raises:
            RequestError: When the pin is incomplete or the download fails its digest.
        """
        repo, revision, weights, sha256, cache = require(
            pin, "repo", "revision", "weights", "sha256", "cache_dir"
        )
        root = snapshot_dir(Path(cache), repo, revision)
        if (root / VERIFIED_MARKER).is_file():
            return root
        download = self._download or _hf_download
        download(
            repo_id=repo,
            revision=revision,
            cache_dir=cache,
            allow_patterns=[*allow, weights],
        )
        weight_path = root / weights
        if not weight_path.is_file() or self._digest(weight_path) != sha256:
            # The bytes are not the ones pinned: never load them, and never leave them where
            # the next request would find them.
            shutil.rmtree(root, ignore_errors=True)
            raise RequestError(
                f"{repo}: the downloaded {weights} does not match its pinned digest; it was "
                "deleted. Check the network (a proxy rewriting downloads?) and try again."
            )
        (root / VERIFIED_MARKER).write_text(sha256, encoding="utf-8")
        return root


def _hf_download(**kwargs: Any) -> str:
    from huggingface_hub import snapshot_download

    return str(snapshot_download(**kwargs))


# --- engines -----------------------------------------------------------------------------
#: The files a CTranslate2 Whisper model needs besides its weights (what faster-whisper's own
#: downloader asks for).
WHISPER_FILES = [
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "vocabulary.*",
]
EMBEDDING_FILES = ["tokenizer.json"]


class Transcriber:
    """Loads Whisper models on demand (one cached per path/device/precision) and transcribes."""

    def __init__(self, store: ModelStore) -> None:
        self._store = store
        self._models: dict[tuple[str, str, str], Any] = {}

    def transcribe(self, fields: dict[str, str], audio: bytes) -> dict[str, Any]:
        if not audio:
            raise RequestError("no audio file in the request")
        root = self._store.ensure(fields, WHISPER_FILES)
        device = fields.get("device") or "cpu"
        compute_type = fields.get("compute_type") or "int8"
        model = self._model(str(root), device, compute_type)
        import io

        segments, info = model.transcribe(
            io.BytesIO(audio),
            language=fields.get("language") or None,
            beam_size=5,
            vad_filter=True,
        )
        parts: list[str] = []
        logprobs: list[float] = []
        for segment in segments:
            parts.append(segment.text.strip())
            logprobs.append(float(segment.avg_logprob))
        return {
            "text": " ".join(part for part in parts if part),
            "language": getattr(info, "language", "") or "",
            "confidence": mean_confidence(logprobs),
        }

    def _model(self, path: str, device: str, compute_type: str) -> Any:
        key = (path, device, compute_type)
        if key not in self._models:
            from faster_whisper import WhisperModel

            # One model resident at a time: a learner switching size should not double the
            # memory this process holds.
            self._models.clear()
            self._models[key] = WhisperModel(
                path, device=device, compute_type=compute_type
            )
        return self._models[key]


class Embedder:
    """Sentence embeddings from an ONNX model: tokenise, run, mean-pool, L2-normalise."""

    def __init__(self, store: ModelStore) -> None:
        self._store = store
        self._loaded: dict[str, tuple[Any, Any]] = {}

    def embed(self, request: dict[str, Any]) -> dict[str, Any]:
        texts = request.get("input")
        if isinstance(texts, str):
            texts = [texts]
        if not isinstance(texts, list) or not all(isinstance(t, str) for t in texts):
            raise RequestError("input must be a string or a list of strings")
        if not texts:
            return {"data": []}
        root = self._store.ensure(
            {key: str(value) for key, value in request.items() if key != "input"},
            EMBEDDING_FILES,
        )
        tokenizer, session = self._load(root, str(request.get("weights")))
        vectors = self._run(tokenizer, session, texts)
        return {
            "data": [
                {"index": index, "embedding": vector}
                for index, vector in enumerate(vectors)
            ]
        }

    def _load(self, root: Path, weights: str) -> tuple[Any, Any]:
        key = str(root / weights)
        if key not in self._loaded:
            import onnxruntime
            from tokenizers import Tokenizer

            tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
            tokenizer.enable_truncation(max_length=256)
            tokenizer.enable_padding()
            session = onnxruntime.InferenceSession(
                key, providers=["CPUExecutionProvider"]
            )
            self._loaded[key] = (tokenizer, session)
        return self._loaded[key]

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
class SpeechApp:
    """Routes a request to an engine and shapes the reply; no sockets, so tests call it."""

    def __init__(self, transcriber: Transcriber, embedder: Embedder) -> None:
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
                return 200, self._embedder.embed(json.loads(body or b"{}"))
            return 404, _error(f"no route for {method} {path}")
        except (RequestError, ValueError) as exc:
            return 400, _error(str(exc))
        # Boundary: the parent only sees this reply, so every failure must become one.
        except Exception as exc:
            return 500, _error(f"{type(exc).__name__}: {exc}")


def _error(message: str) -> dict[str, Any]:
    return {"error": {"message": message}}


def _handler(app: SpeechApp) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, method: str) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            if self.headers.get("Origin") is not None:
                # A browser sends Origin on every cross-site POST (and on a DNS-rebound one);
                # Omnia's own client never does. Without this, any web page could make this
                # process fetch a model of its choosing.
                status, payload = 403, _error("browser requests are not accepted")
            elif length > MAX_BODY_BYTES:
                status, payload = 413, _error("request too large")
            else:
                body = self.rfile.read(length) if length else b""
                status, payload = app.handle(
                    method,
                    self.path.split("?", 1)[0],
                    self.headers.get("Content-Type", ""),
                    body,
                )
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._reply("GET")

        def do_POST(self) -> None:
            self._reply("POST")

        def log_message(self, *_args: Any) -> None:
            # Silent: the parent discards our output, and a request log is the learner's
            # speech metadata.
            return

    return Handler


def _exit_with_parent(interval: float = 2.0) -> None:
    """Stop when the process that started us is gone (POSIX: we get re-parented).

    Anki's ``atexit`` terminates the server on a normal quit; a crash skips that, and a
    resident Whisper model is hundreds of megabytes nobody can see. Windows does not re-parent,
    so there this is a no-op and only the normal quit path applies.
    """
    if os.name == "nt":
        return
    parent = os.getppid()

    def watch() -> None:
        while os.getppid() == parent:
            time.sleep(interval)
        os._exit(0)

    threading.Thread(target=watch, daemon=True).start()


def main(argv: list[str]) -> int:
    """Serve until terminated. Returns the exit code."""
    parser = argparse.ArgumentParser(description="Omnia local speech server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args(argv)
    store = ModelStore()
    app = SpeechApp(Transcriber(store), Embedder(store))
    _exit_with_parent()
    server = HTTPServer((args.host, args.port), _handler(app))
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

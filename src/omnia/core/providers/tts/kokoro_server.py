"""Kokoro-82M speech server, executed INSIDE the add-on-managed ``kokoro`` venv (ADR-005).

Shipped with the add-on but **never imported by Anki's interpreter** for real work: it imports
``torch`` and ``kokoro`` (lazily, inside the functions that need them), which are native,
per-platform and gigabytes large, so they live in their own venv that
:class:`~omnia.core.runtime.native_runtime.NativeRuntimeManager` created. The manager starts
this file as a long-lived localhost server, because loading the model costs seconds and a batch
of notes should pay that once, not once per note::

    python -I kokoro_server.py --host 127.0.0.1 --port <free port> --codec <sidecar_cli.py> \
        --exit-with-stdin

``-I`` (isolated) matters: without it Python puts this file's folder first on ``sys.path``, and
that folder holds the add-on's PROVIDER module ``kokoro.py``, which would shadow the kokoro
package; it also ignores any ``PYTHONPATH`` inherited from whoever started Anki.
``--exit-with-stdin`` makes the server exit when its stdin reaches end-of-file. The manager keeps
the write end open and never writes, so EOF means Anki has gone — even by a crash that skipped
its cleanup — and the server does not linger holding a gigabyte of model in memory.

It speaks the OpenAI ``/v1/audio/speech`` shape (``model``/``input``/``voice``/
``response_format``/``speed``) plus two fields only the add-on's own client sends:
``lang_code`` (``"a"`` American, ``"b"`` British — Kokoro's G2P is per accent) and ``device``
(``auto``/``cpu``/``cuda``/``mps``). ``GET /health`` reports whether the weights are ready.

**The weights are inert data fetched on first use (ADR-015).** They are not packaged (~330 MB)
and not part of the install toggle. Every file is pinned to one repository revision AND to its
exact byte count and SHA-256; a file that does not match is deleted and reported, never loaded.
They land in the Hugging Face cache inside this venv (``<venv>/models``), so they survive every
add-on update, and unticking the runtime in Advanced frees them with the venv. The fetch starts
in the background the moment the server does; the client polls ``/health`` and shows progress.

The MP3 encode is not reimplemented here: ``--codec`` names the add-on's own
:mod:`omnia.core.audio.sidecar_cli`, whose ``encode`` this server loads by path (``av`` is
installed in this venv for exactly that), so every MP3 the add-on writes comes from one encoder.

Module top is stdlib-only, so the test suite can import this file and drive the HTTP surface
with a fake synthesizer.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import threading
import wave
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, BinaryIO, Optional

REPO_ID = "hexgrad/Kokoro-82M"
#: The one revision every file is fetched at. A moving ``main`` could change bytes under a
#: pinned digest and turn every first-use download into a verification failure.
REVISION = "f3ff3571791e39611d31c381e3a41a3af07b4987"
SAMPLE_RATE = 24000  # what Kokoro-82M produces; libmp3lame accepts it as-is
#: The pace range the add-on offers (``omnia.core.providers.tts.speed``); a request outside it
#: is clamped rather than refused, as the add-on's own providers do.
MIN_SPEED, MAX_SPEED = 0.5, 2.0
#: The largest request body read. A field's text is a few KB; this only stops a runaway body
#: from being read into memory.
MAX_BODY_BYTES = 1_000_000

#: ``filename -> (bytes, sha256)`` for the model itself. Fetched in the background at startup.
MODEL_FILES: dict[str, tuple[int, str]] = {
    "config.json": (
        2351,
        "5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f",
    ),
    "kokoro-v1_0.pth": (
        327212226,
        "496dba118d1a58f5f3db2efc88dbdc216e0483fc89fe6e47ee1f2c53f18ad1e4",
    ),
}

#: ``voice -> (bytes, sha256)`` for every English voice at :data:`REVISION` (~0.5 MB each,
#: fetched the first time a voice speaks). Only English: the venv installs ``misaki[en]``, the
#: one G2P the add-on offers; a voice not listed here is refused rather than fetched unpinned.
VOICE_FILES: dict[str, tuple[int, str]] = {
    "af_alloy": (
        523425,
        "6d877149dd8b348fbad12e5845b7e43d975390e9f3b68a811d1d86168bef5aa3",
    ),
    "af_aoede": (
        523425,
        "c03bd1a4c3716c2d8eaa3d50022f62d5c31cfbd6e15933a00b17fefe13841cc4",
    ),
    "af_bella": (
        523425,
        "8cb64e02fcc8de0327a8e13817e49c76c945ecf0052ceac97d3081480e8e48d6",
    ),
    "af_heart": (
        523425,
        "0ab5709b8ffab19bfd849cd11d98f75b60af7733253ad0d67b12382a102cb4ff",
    ),
    "af_jessica": (
        523435,
        "cdfdccb8cc975aa34ee6b89642963b0064237675de0e41a30ae64cc958dd4e87",
    ),
    "af_kore": (
        523420,
        "8bfbc512321c3db49dff984ac675fa5ac7eaed5a96cc31104d3a9080e179d69d",
    ),
    "af_nicole": (
        523430,
        "c5561808bcf5250fe8c5f5de32caf2d94f27e57e95befdb098c5c85991d4c5da",
    ),
    "af_nova": (
        523420,
        "e0233676ddc21908c37a1f102f6b88a59e4e5c1bd764983616eb9eda629dbcd2",
    ),
    "af_river": (
        523425,
        "e149459bd9c084416b74756b9bd3418256a8b839088abb07d463730c369dab8f",
    ),
    "af_sarah": (
        523425,
        "49bd364ea3be9eb3e9685e8f9a15448c4883112a7c0ff7ab139fa4088b08cef9",
    ),
    "af_sky": (
        523351,
        "c799548aed06e0cb0d655a85a01b48e7f10484d71663f9a3045a5b9362e8512c",
    ),
    "am_adam": (
        523420,
        "ced7e284aba12472891be1da3ab34db84cc05cc02b5889535796dbf2d8b0cb34",
    ),
    "am_echo": (
        523420,
        "8bcfdc852bc985fb45c396c561e571ffb9183930071f962f1b50df5c97b161e8",
    ),
    "am_eric": (
        523420,
        "ada66f0eefff34ec921b1d7474d7ac8bec00cd863c170f1c534916e9b8212aae",
    ),
    "am_fenrir": (
        523430,
        "98e507eca1db08230ae3b6232d59c10aec9630022d19accac4f5d12fcec3c37a",
    ),
    "am_liam": (
        523420,
        "c82550757ddb31308b97f30040dda8c2d609a9e2de6135848d0a948368138518",
    ),
    "am_michael": (
        523435,
        "9a443b79a4b22489a5b0ab7c651a0bcd1a30bef675c28333f06971abbd47bd37",
    ),
    "am_onyx": (
        523420,
        "e8452be16cd0f6da7b4579eaf7b1e4506e92524882053d86d72b96b9a7fed584",
    ),
    "am_puck": (
        523420,
        "dd1d8973f4ce4b7d8ae407c77a435f485dabc052081b80ea75c4f30b84f36223",
    ),
    "am_santa": (
        523425,
        "7f2f7582fa2b1f160e90aafe6d0b442a685e773608b6667e545d743b073e97a7",
    ),
    "bf_alice": (
        523425,
        "d292651b6af6c0d81705c2580dcb4463fccc0ff7b8d618a471dbb4e45655b3f3",
    ),
    "bf_emma": (
        523420,
        "d0a423deabf4a52b4f49318c51742c54e21bb89bbbe9a12141e7758ddb5da701",
    ),
    "bf_isabella": (
        523440,
        "cdd4c37003805104d1d08fb1e05855c8fb2c68de24ca6e71f264a30aaa59eefd",
    ),
    "bf_lily": (
        523420,
        "6e09c2e481e2d53004d7e5ae7d3a325369e130a6f45c35a6002de75084be9285",
    ),
    "bm_daniel": (
        523430,
        "fc3fce4e9c12ed4dbc8fa9680cfe51ee190a96444ce7c3ad647549a30823fc5d",
    ),
    "bm_fable": (
        523425,
        "d44935f3135257a9064df99f007fc1342ff1aa767552b4a4fa4c3b2e6e59079c",
    ),
    "bm_george": (
        523430,
        "f1bc812213dc59774769e5c80004b13eeb79bd78130b11b2d7f934542dab811b",
    ),
    "bm_lewis": (
        523425,
        "b5204750dcba01029d2ac9cec17aec3b20a6d64073c579d694a23cb40effbd0e",
    ),
}


class AssetError(Exception):
    """A pinned file could not be fetched or did not match its pin (the message names it)."""


class RequestError(Exception):
    """A request the server understood but refuses (unknown voice, nothing to speak)."""


def resolve_device(requested: str, *, cuda: bool, mps: bool) -> str:
    """Pick the torch device: ``auto`` is CUDA when there is one, else the CPU.

    ``auto`` deliberately skips Apple's MPS. Measured on an M-series Mac (torch 2.15, warm
    model), MPS took 4.6-6.4 s for 10-15 s of speech against 1.5-2.8 s on the CPU: Kokoro
    falls back to the CPU for several ops, and the round trips cost more than the GPU saves.
    MPS stays available as an explicit choice for a machine where that is not true.

    An explicit device the machine lacks degrades to the CPU instead of failing. The setting
    is stored in config that follows the user between computers, so ``cuda`` chosen on the
    desktop with a GPU must still speak on the laptop without one.

    Args:
        requested: ``auto``/``cpu``/``cuda``/``mps``; anything else is read as ``auto``.
        cuda: Whether ``torch.cuda.is_available()``.
        mps: Whether ``torch.backends.mps.is_available()``.
    """
    available = {"cpu": True, "cuda": cuda, "mps": mps}
    if requested in available:
        return requested if available[requested] else "cpu"
    return "cuda" if cuda else "cpu"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class AssetStore:
    """Fetches pinned files of :data:`REPO_ID` into a Hugging Face cache and verifies them.

    ``hf_hub_download`` does the transfer (resume, proxies, a mirror via ``HF_ENDPOINT``) and
    writes atomically (``.incomplete`` then rename); this class adds what ADR-015 asks of
    first-use data on top: one pinned revision, the exact size and the SHA-256.
    """

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir

    def fetch(self, filename: str, pin: tuple[int, str]) -> Path:
        """Return the local path of ``filename``, downloading it once if needed.

        Raises:
            AssetError: If the download failed or the bytes do not match ``pin``. A mismatched
                file is deleted (the cache blob too), so the next attempt fetches it afresh.
        """
        from huggingface_hub import hf_hub_download

        size, digest = pin
        try:
            path = Path(
                hf_hub_download(
                    REPO_ID,
                    filename,
                    revision=REVISION,
                    cache_dir=str(self.cache_dir),
                )
            )
        except Exception as exc:  # boundary: the client only ever sees this message
            raise AssetError(
                f"could not download {filename} from huggingface.co ({exc}); check the "
                "internet connection and try again"
            ) from exc
        if path.stat().st_size != size or _sha256(path) != digest:
            # The snapshot entry is a symlink into blobs/ (a copy on Windows); removing only the
            # link would let the next download re-link the same bad blob.
            path.resolve().unlink(missing_ok=True)
            path.unlink(missing_ok=True)
            raise AssetError(
                f"{filename} did not match its pinned size and checksum and was removed; "
                "try again"
            )
        return path

    def bytes_on_disk(self) -> int:
        """Bytes under the cache so far, partial downloads included (for progress)."""
        total = 0
        for root, _dirs, files in os.walk(self.cache_dir):
            for name in files:
                path = Path(root) / name
                try:
                    if not path.is_symlink():
                        total += path.stat().st_size
                except FileNotFoundError:  # renamed/removed by the download mid-walk
                    continue
        return total


class Preparer:
    """Fetches the model files in the background and reports how far it has got.

    One attempt at a time. A failed attempt is reported once through :meth:`status`, which
    also starts the next attempt — so a fetch that died with the network is retried by the
    next synthesis rather than leaving the server useless until Anki restarts.
    """

    def __init__(self, store: AssetStore) -> None:
        self._store = store
        self._lock = threading.Lock()
        self._state = "idle"
        self._message = ""
        self._paths: dict[str, Path] = {}
        self._ready = threading.Event()

    def start(self) -> None:
        """Begin fetching in a daemon thread (no-op while an attempt is running or done)."""
        with self._lock:
            if self._state in ("fetching", "ready"):
                return
            self._state, self._message = "fetching", ""
        threading.Thread(target=self._run, name="kokoro-fetch", daemon=True).start()

    def _run(self) -> None:
        try:
            paths = {
                name: self._store.fetch(name, pin) for name, pin in MODEL_FILES.items()
            }
        except AssetError as exc:
            self._fail(str(exc))
            return
        except (
            Exception
        ) as exc:  # thread boundary: anything else must still end the wait
            # An ImportError (broken install) or a PermissionError (cache dir) would otherwise
            # kill this thread silently and leave "fetching" for the client's whole deadline.
            self._fail(f"{type(exc).__name__}: {exc}")
            return
        with self._lock:
            self._paths, self._state = paths, "ready"
        self._ready.set()

    def _fail(self, message: str) -> None:
        with self._lock:
            self._state, self._message = "failed", message

    def status(self) -> dict[str, Any]:
        """``{state, message, done_bytes, total_bytes}``; restarts a failed attempt."""
        with self._lock:
            snapshot: dict[str, Any] = {"state": self._state, "message": self._message}
        snapshot["done_bytes"] = self._store.bytes_on_disk()
        snapshot["total_bytes"] = sum(size for size, _ in MODEL_FILES.values())
        if snapshot["state"] == "failed":
            self.start()
        return snapshot

    def paths(self) -> Optional[dict[str, Path]]:
        """The verified model files, or None while they are not ready."""
        return dict(self._paths) if self._ready.is_set() else None


class Synthesizer:
    """Turns a request into MP3 bytes: Kokoro for the samples, the shared codec for the MP3.

    Holds one model per device and one G2P pipeline per accent, built on first use. Inference
    is serialised: the add-on generates notes on several threads, and one 82M-parameter model
    answering them in turn is faster on a CPU than several contending for it.
    """

    def __init__(
        self, store: AssetStore, preparer: Preparer, codec: Callable[[Path, Path], None]
    ) -> None:
        self._store = store
        self._preparer = preparer
        self._encode = codec
        self._lock = threading.Lock()
        self._models: dict[str, Any] = {}  # device -> KModel (torch types: venv-only)
        self._pipelines: dict[str, Any] = {}  # lang_code -> KPipeline without a model

    def speak(
        self, text: str, voice: str, lang_code: str, speed: float, device: str
    ) -> bytes:
        """Return MP3 bytes for ``text``.

        Raises:
            RequestError: For an unknown voice or text with nothing speakable in it.
            AssetError: If the voice file could not be fetched or verified.
        """
        if voice not in VOICE_FILES:
            raise RequestError(f"unknown Kokoro voice {voice!r}")
        paths = self._preparer.paths()
        if paths is None:
            raise RequestError("the Kokoro model is not downloaded yet")
        voice_path = self._store.fetch(f"voices/{voice}.pt", VOICE_FILES[voice])
        with self._lock:
            samples = self._infer(
                text, str(voice_path), lang_code, speed, device, paths
            )
        if not samples:
            raise RequestError("nothing to speak in this text")
        return self._to_mp3(samples)

    def _infer(
        self,
        text: str,
        voice_path: str,
        lang_code: str,
        speed: float,
        device: str,
        paths: dict[str, Path],
    ) -> bytes:
        import numpy as np
        import torch

        from kokoro import KModel, KPipeline

        resolved = resolve_device(
            device,
            cuda=torch.cuda.is_available(),
            mps=torch.backends.mps.is_available(),
        )
        model = self._models.get(resolved)
        if model is None:
            model = KModel(
                repo_id=REPO_ID,
                config=str(paths["config.json"]),
                model=str(paths["kokoro-v1_0.pth"]),
            )
            model = self._models[resolved] = model.to(resolved).eval()
        pipeline = self._pipelines.get(lang_code)
        if pipeline is None:
            pipeline = KPipeline(lang_code=lang_code, repo_id=REPO_ID, model=False)
            self._pipelines[lang_code] = pipeline
        # Kokoro chunks on its own (newlines, then ~510 phonemes); the chunks are joined here.
        chunks = [
            result.audio.detach().cpu().numpy()
            for result in pipeline(text, voice=voice_path, speed=speed, model=model)
            if result.audio is not None
        ]
        if not chunks:
            return b""
        audio = np.clip(np.concatenate(chunks), -1.0, 1.0)
        return bytes((audio * 32767.0).astype("<i2").tobytes())

    def _to_mp3(self, pcm: bytes) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp) / "speech.wav", Path(tmp) / "speech.mp3"
            with wave.open(str(source), "wb") as writer:
                writer.setnchannels(1)
                writer.setsampwidth(2)
                writer.setframerate(SAMPLE_RATE)
                writer.writeframes(pcm)
            self._encode(source, target)
            return target.read_bytes()


def _speech_request(body: dict[str, Any]) -> tuple[str, str, str, float, str]:
    """Validate a ``/v1/audio/speech`` body into ``(text, voice, lang_code, speed, device)``.

    Raises:
        RequestError: If a field is missing or of the wrong kind.
    """
    text = body.get("input")
    voice = body.get("voice")
    if not isinstance(text, str) or not text.strip():
        raise RequestError("'input' must be non-empty text")
    if not isinstance(voice, str) or not voice:
        raise RequestError("'voice' is required")
    if body.get("response_format", "mp3") != "mp3":
        raise RequestError("only response_format 'mp3' is supported")
    try:
        speed = min(MAX_SPEED, max(MIN_SPEED, float(body.get("speed", 1.0))))
    except (TypeError, ValueError) as exc:
        raise RequestError("'speed' must be a number") from exc
    lang_code = str(body.get("lang_code") or voice[:1])
    if lang_code not in ("a", "b"):
        raise RequestError(f"'lang_code' must be 'a' or 'b', got {lang_code!r}")
    return text, voice, lang_code, speed, str(body.get("device") or "auto")


def make_handler(preparer: Preparer, synthesizer: Any) -> type[BaseHTTPRequestHandler]:
    """Build the request handler class bound to this server's collaborators.

    ``synthesizer`` is anything with :meth:`Synthesizer.speak`'s signature (``Any`` because the
    tests hand in a fake that never imports torch).
    """

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            """Silenced: the manager discards this process's output anyway."""

        def _send(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _error(self, code: int, message: str) -> None:
            payload = json.dumps({"error": {"message": message}}).encode("utf-8")
            self._send(code, payload, "application/json")

        def do_GET(self) -> None:
            if self.path.rstrip("/") != "/health":
                self._error(404, f"no such endpoint {self.path}")
                return
            payload = json.dumps(preparer.status()).encode("utf-8")
            self._send(200, payload, "application/json")

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/v1/audio/speech":
                self._error(404, f"no such endpoint {self.path}")
                return
            content_type = self.headers.get("Content-Type") or ""
            if content_type.split(";")[0].strip().lower() != "application/json":
                self._error(415, "the request body must be application/json")
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY_BYTES:
                self._error(413, f"the request body must be 0-{MAX_BODY_BYTES} bytes")
                return
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise RequestError("the request body must be a JSON object")
                audio = synthesizer.speak(*_speech_request(body))
            except (RequestError, json.JSONDecodeError) as exc:
                self._error(400, str(exc))
                return
            except AssetError as exc:
                self._error(502, str(exc))
                return
            except Exception as exc:  # boundary: report, keep serving the next request
                self._error(500, f"{type(exc).__name__}: {exc}")
                return
            self._send(200, audio, "audio/mpeg")

    return Handler


def _load_encoder(codec_script: Path) -> Callable[[Path, Path], None]:
    """Load ``sidecar_cli.encode`` from the add-on's file (it is not importable as a package)."""
    spec = importlib.util.spec_from_file_location("omnia_sidecar_cli", codec_script)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load the audio codec at {codec_script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    encode: Callable[[Path, Path], None] = module.encode
    return encode


def exit_with_stdin(
    stream: BinaryIO, exit_now: Callable[[int], None] = os._exit
) -> threading.Thread:
    """Watch ``stream`` in a daemon thread and exit the process when it reaches EOF.

    ``os._exit``, not ``sys.exit``: the latter only ends the watcher thread, and a clean
    shutdown would wait on inference that nobody is left to receive.
    """

    def watch() -> None:
        while stream.read(65536):
            pass
        exit_now(0)

    thread = threading.Thread(target=watch, name="kokoro-parent-watch", daemon=True)
    thread.start()
    return thread


def configure_environment() -> None:
    """Set what Kokoro's dependencies read from the environment, before they are imported.

    MPS (an explicit device choice) lacks a few of Kokoro's ops and needs torch's CPU fallback.

    misaki's espeak fallback (out-of-dictionary words) hands espeak-ng its bundled data dir,
    but the espeakng-loader build ignores that argument and honours ``ESPEAK_DATA_PATH`` only
    up to 160 characters, which a venv under Anki's user_files can exceed. Either way
    espeak-ng then looks where it was BUILT and exits the whole process. A path relative to
    the package's own directory is always short, so the server runs from that directory;
    nothing else here uses a relative path.
    """
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    import espeakng_loader

    data_dir = Path(espeakng_loader.get_data_path())
    os.chdir(data_dir.parent)
    os.environ["ESPEAK_DATA_PATH"] = data_dir.name


def main(argv: list[str]) -> int:
    """Serve until killed (or, with ``--exit-with-stdin``, until stdin closes)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--codec", type=Path, required=True)
    parser.add_argument("--exit-with-stdin", action="store_true")
    args = parser.parse_args(argv)
    if args.exit_with_stdin:
        exit_with_stdin(sys.stdin.buffer)
    codec = args.codec.resolve()  # before configure_environment changes directory

    configure_environment()
    store = AssetStore(Path(sys.prefix) / "models")
    preparer = Preparer(store)
    preparer.start()
    synthesizer = Synthesizer(store, preparer, _load_encoder(codec))
    server = ThreadingHTTPServer(
        (args.host, args.port), make_handler(preparer, synthesizer)
    )
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

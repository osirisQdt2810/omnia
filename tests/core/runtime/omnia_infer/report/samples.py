"""Typed omnia-infer 0.6 answers for the report tests: one Apple Silicon Mac (§1.5), read back
through the vendored client's own codec, so a shape the client would not decode cannot pass.

The library holds a model in every state the model list draws: prepared for one mode and
missing the other (Qwen3 4B), not prepared in two modes (Qwen3 1.7B), blocked in both (Gemma,
SDXL), a CPU-only one (Whisper), one with a runtime update (Kokoro), one whose Prepare failed
(Piper), one preparing (MiniLM), and one with no build here at all (hidden).
"""

from __future__ import annotations

from typing import Any

from omnia_infer_client.codec import Codec
from omnia_infer_client.schemas.admin.jobs import Job
from omnia_infer_client.schemas.admin.library import LibraryListing
from omnia_infer_client.schemas.admin.machine import MachineReport
from omnia_infer_client.schemas.admin.selection import Selection


def mode(
    availability: str = "available",
    env: str = "not_prepared",
    env_mib: int = 0,
    weights: str = "absent",
    weights_mib: int = 0,
    **extra: Any,
) -> dict[str, Any]:
    """One ``ModelModeState`` as the server sends it."""
    return {
        "availability": availability,
        "env": env,
        "env_mib": env_mib,
        "weights": weights,
        "weights_mib": weights_mib,
        **extra,
    }


def model(
    model_id: str, kind: str, name: str, size: int, modes: dict, **extra: Any
) -> dict[str, Any]:
    """One ``LibraryModel`` as the server sends it."""
    return {
        "id": model_id,
        "kind": kind,
        "name": name,
        "licence": extra.pop("licence", "Apache-2.0"),
        "size_mib": size,
        "modes": modes,
        **extra,
    }


MACHINE: dict[str, Any] = {
    "os": "macos",
    "arch": "arm64",
    "python": "3.13.1",
    "cpu": {"cores": 10, "model": "Apple M4"},
    "ram_mib": 16000,
    "gpus": [
        {"backend": "metal", "index": 0, "name": "Apple M4", "memory_total_mib": 16000}
    ],
    "mode_support": {"cpu": {"supported": True}, "gpu": {"supported": True}},
}

MODELS: list[dict[str, Any]] = [
    model(
        "qwen3-4b",
        "text",
        "Qwen3 4B Instruct",
        2500,
        {
            "cpu": mode(env_mib=30, weights="present", weights_mib=2500),
            "gpu": mode(
                env="prepared", env_mib=45, weights="present", weights_mib=2500
            ),
        },
    ),
    model(
        "qwen3-1.7b",
        "text",
        "Qwen3 1.7B Instruct",
        1100,
        {
            "cpu": mode(env_mib=150, weights_mib=1100),
            "gpu": mode(env_mib=870, weights_mib=1100),
        },
    ),
    model(
        "gemma-4-26b",
        "text",
        "Gemma 4 26B A4B",
        16000,
        {
            "cpu": mode("blocked", reason_code="not_viable", reason="too slow"),
            "gpu": mode(
                "blocked",
                reason_code="insufficient_memory",
                reason="needs 19000 MiB",
                needs_mib=19000,
            ),
        },
    ),
    model(
        "whisper-small.en",
        "stt",
        "Whisper small.en",
        480,
        {
            "cpu": mode(env_mib=150, weights_mib=480),
            "gpu": mode("no_build", reason_code="no_build"),
        },
        language="English",
        licence="MIT",
    ),
    model(
        "kokoro-82m",
        "tts",
        "Kokoro 82M",
        360,
        {
            "cpu": mode(
                env="update_available", env_mib=200, weights="present", weights_mib=360
            ),
            "gpu": mode("blocked", reason_code="not_viable", reason="slower than CPU"),
        },
    ),
    model(
        "piper-vi",
        "tts",
        "Piper · Vietnamese",
        63,
        {"cpu": mode(env_mib=210, weights_mib=63)},
        language="Vietnamese",
        licence="MIT",
    ),
    model(
        "sdxl-turbo",
        "image",
        "SDXL Turbo",
        7000,
        {
            "cpu": mode("blocked", reason_code="not_viable", reason="too slow"),
            "gpu": mode(
                "blocked",
                reason_code="insufficient_memory",
                reason="needs 9000 MiB",
                needs_mib=9000,
            ),
        },
    ),
    model(
        "all-minilm-l6-v2",
        "embeddings",
        "Sentence vectors (MiniLM)",
        90,
        {"cpu": mode(env_mib=40, weights_mib=90)},
    ),
    model(
        "vision-only-cuda",
        "image",
        "Not built here",
        5000,
        {"gpu": mode("no_build", reason_code="no_build")},
    ),
]

JOBS: list[dict[str, Any]] = [
    {
        "id": "j-old",
        "kind": "prepare",
        "target": "qwen3-4b",
        "state": "done",
        "percent": 100.0,
    },
    {
        "id": "j-mini",
        "kind": "prepare",
        "target": "all-minilm-l6-v2",
        "state": "running",
        "percent": 42.0,
    },
    {
        "id": "j-piper",
        "kind": "prepare",
        "target": "piper-vi",
        "state": "failed",
        "percent": 10.0,
        "message": "needs 210 MB, 80 MB free",
        "error_code": "disk_full",
    },
]

SELECTION: dict[str, Any] = {"text": {"model": "qwen3-4b", "mode": "gpu"}}


def machine(**changes: Any) -> MachineReport:
    return Codec.decode(MachineReport, {**MACHINE, **changes})


def listing(models: list[dict[str, Any]] | None = None) -> LibraryListing:
    return Codec.decode(
        LibraryListing,
        {
            "models": MODELS if models is None else models,
            "disk": {"weights_mib": 3100, "envs_mib": 1400, "free_mib": 112000},
        },
    )


def jobs(raw: list[dict[str, Any]] | None = None) -> tuple[Job, ...]:
    return tuple(Codec.decode(Job, item) for item in (JOBS if raw is None else raw))


def selection(raw: dict[str, Any] | None = None) -> Selection:
    return Codec.decode(Selection, SELECTION if raw is None else raw)

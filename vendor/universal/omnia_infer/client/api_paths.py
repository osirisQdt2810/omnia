"""``ApiPaths``: every omnia-infer HTTP path, in one place."""

from __future__ import annotations


class ApiPaths:
    """Every path a client may call — constants for the fixed ones, methods for the rest."""

    HEALTH = "/health"
    OPENAPI = "/openapi.json"

    # --- /v1 (OpenAI-compatible) ---------------------------------------------------------------
    CHAT_COMPLETIONS = "/v1/chat/completions"
    COMPLETIONS = "/v1/completions"
    EMBEDDINGS = "/v1/embeddings"
    AUDIO_TRANSCRIPTIONS = "/v1/audio/transcriptions"
    AUDIO_SPEECH = "/v1/audio/speech"
    AUDIO_VOICES = "/v1/audio/voices"
    AUDIO_SCORE = "/v1/audio/score"
    AUDIO_NEIGHBOURS = "/v1/audio/neighbours"
    #: A WebSocket (1.5): live transcription.
    AUDIO_STREAM = "/v1/audio/stream"
    #: A WebSocket (1.7): whether each moment of a live recording is speech.
    AUDIO_ACTIVITY = "/v1/audio/activity"
    IMAGES_GENERATIONS = "/v1/images/generations"
    #: Text read off a page image (1.6): a multipart form, like a transcription.
    OCR = "/v1/ocr"
    MODELS = "/v1/models"

    @staticmethod
    def model(model_id: str) -> str:
        return f"/v1/models/{model_id}"

    # --- /admin ---------------------------------------------------------------------------------
    ADMIN_MACHINE = "/admin/machine"
    ADMIN_MODELS = "/admin/models"
    ADMIN_ENGINES = "/admin/engines"
    ADMIN_JOBS = "/admin/jobs"
    ADMIN_SETTINGS = "/admin/settings"
    ADMIN_STATUS = "/admin/status"
    ADMIN_WARM = "/admin/warm"
    ADMIN_STOP = "/admin/stop"

    @staticmethod
    def admin_model(model_id: str) -> str:
        return f"/admin/models/{model_id}"

    @staticmethod
    def admin_model_prepare(model_id: str) -> str:
        return f"/admin/models/{model_id}/prepare"

    @staticmethod
    def admin_model_fetch(model_id: str) -> str:
        return f"/admin/models/{model_id}/fetch"

    @staticmethod
    def admin_job(job_id: str) -> str:
        return f"/admin/jobs/{job_id}"


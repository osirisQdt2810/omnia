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
    IMAGES_GENERATIONS = "/v1/images/generations"
    MODELS = "/v1/models"

    @staticmethod
    def model(model_id: str) -> str:
        return f"/v1/models/{model_id}"

    # --- /admin ---------------------------------------------------------------------------------
    ADMIN_MACHINE = "/admin/machine"
    ADMIN_MODELS = "/admin/models"
    ADMIN_ENGINES = "/admin/engines"
    ADMIN_SELECTION = "/admin/selection"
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
    def admin_job(job_id: str) -> str:
        return f"/admin/jobs/{job_id}"

    # --- 0.5 aliases (``legacy/``, removed in 0.7) ----------------------------------------------
    LEGACY_STATUS = "/status"
    LEGACY_CAPABILITIES = "/capabilities"
    LEGACY_SETUP = "/setup"
    LEGACY_SETUP_JOB = "/setup/job"
    LEGACY_SETTINGS = "/settings"
    LEGACY_WARM = "/warm"
    LEGACY_STOP = "/stop"

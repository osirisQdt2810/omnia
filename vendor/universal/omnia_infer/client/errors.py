"""The stable error codes, and the one error body every omnia-infer route can answer with.

``{"error": {"message", "type": <code>, "code": <code>, "param": null, ...extra}}``. ``type``
keeps 0.5's key (Omnia reads it); ``code`` is added because OpenAI's own clients read that one.

Holds ``ErrorCode``, ``ErrorDetail``, ``ErrorBody``, ``InferError``.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional


class ErrorCode:
    """Every ``type``/``code`` a route may answer with."""

    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    LOCKED = "locked"
    BAD_REQUEST = "bad_request"
    NOT_FOUND = "not_found"
    TOO_LARGE = "too_large"
    NOT_CONFIGURED = "not_configured"
    #: A model id nothing pinned has ever heard of — never offered, never prepared, just not
    #: a real model (a typo, or an id from a newer/older catalog).
    UNKNOWN_MODEL = "unknown_model"
    #: Still loading (or waiting for room to load) past ``[queue] load_wait_seconds``; it keeps
    #: loading: try again after ``Retry-After`` seconds.
    MODEL_NOT_READY = "model_not_ready"
    MODEL_NOT_PREPARED = "model_not_prepared"
    MODEL_NOT_OFFERED = "model_not_offered"
    MODE_UNSUPPORTED = "mode_unsupported"
    ENGINE_UNUSABLE = "engine_unusable"
    BUSY = "busy"
    DISK_FULL = "disk_full"
    FETCH_FAILED = "fetch_failed"
    GPU_UNAVAILABLE = "gpu_unavailable"
    #: The model's device is taken right now (another model holds it, or is still finishing its
    #: requests before handing it over): try again after ``Retry-After`` seconds.
    ENGINE_BUSY = "engine_busy"
    QUEUE_FULL = "queue_full"
    #: The token's tenant is over one of its limits (``[tenants]``; ``limit`` says which): try
    #: again after ``Retry-After`` seconds (0.16).
    RATE_LIMITED = "rate_limited"
    ENGINE_ERROR = "engine_error"
    EXCEED_CONTEXT_SIZE_ERROR = "exceed_context_size_error"
    #: A model this server knows, but whose weights are not installed in the mode asked for
    #: (``X-Omnia-Mode``), or in any mode it supports here when none was asked for.
    MODEL_NOT_INSTALLED = "model_not_installed"
    #: A live transcription asked for a language its model cannot stream (1.5): the client
    #: transcribes that language another way (a whole recording).
    LANGUAGE_UNSUPPORTED = "language_unsupported"
    #: The server failed on the request (a bug, not the request's fault): its log has the
    #: details under the response's ``X-Request-Id`` (0.10.1).
    INTERNAL_ERROR = "internal_error"


#: The HTTP status each code answers with.
STATUS_OF: Mapping[str, int] = {
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.LOCKED: 429,
    ErrorCode.BAD_REQUEST: 400,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.TOO_LARGE: 413,
    ErrorCode.NOT_CONFIGURED: 501,
    ErrorCode.UNKNOWN_MODEL: 400,
    ErrorCode.MODEL_NOT_READY: 503,
    ErrorCode.MODEL_NOT_PREPARED: 409,
    ErrorCode.MODEL_NOT_OFFERED: 400,
    ErrorCode.MODE_UNSUPPORTED: 400,
    ErrorCode.ENGINE_UNUSABLE: 400,
    ErrorCode.BUSY: 409,
    ErrorCode.DISK_FULL: 507,
    ErrorCode.FETCH_FAILED: 502,
    ErrorCode.GPU_UNAVAILABLE: 503,
    ErrorCode.ENGINE_BUSY: 503,
    ErrorCode.QUEUE_FULL: 503,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.ENGINE_ERROR: 502,
    ErrorCode.EXCEED_CONTEXT_SIZE_ERROR: 400,
    ErrorCode.MODEL_NOT_INSTALLED: 404,
    ErrorCode.LANGUAGE_UNSUPPORTED: 400,
    ErrorCode.INTERNAL_ERROR: 500,
}

#: Codes that carry a ``Retry-After`` header alongside their body.
RETRY_AFTER_CODES = frozenset({ErrorCode.MODEL_NOT_READY, ErrorCode.GPU_UNAVAILABLE,
                               ErrorCode.ENGINE_BUSY, ErrorCode.QUEUE_FULL,
                               ErrorCode.RATE_LIMITED})


class ErrorDetail:
    """One error's ``message``, stable ``code`` (``type`` mirrors it) and any extra fields.

    Not a plain dataclass: ``extra``'s keys vary by code (``model``, ``mode``, ``missing``,
    ``filter``, ``reason_code``...) and sit at the TOP level of the wire shape, siblings of
    ``message``/``type``/``code``/``param`` — so this class owns its own (de)serialisation
    rather than the generic :class:`~omnia_infer.client.codec.Codec`.
    """

    _KNOWN = frozenset({"message", "type", "code", "param"})

    def __init__(self, message: str, code: str, *, param: Optional[str] = None,
                 **extra: Any) -> None:
        self.message = message
        self.code = code
        self.param = param
        self.extra: Mapping[str, Any] = extra

    def to_dict(self) -> dict:
        return {"message": self.message, "type": self.code, "code": self.code,
               "param": self.param, **self.extra}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ErrorDetail":
        code = data.get("code") or data.get("type") or ErrorCode.ENGINE_ERROR
        extra = {k: v for k, v in data.items() if k not in cls._KNOWN}
        return cls(str(data.get("message", "")), str(code), param=data.get("param"), **extra)


class ErrorBody:
    """The whole ``{"error": {...}}`` response body."""

    def __init__(self, error: ErrorDetail) -> None:
        self.error = error

    def to_dict(self) -> dict:
        return {"error": self.error.to_dict()}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ErrorBody":
        return cls(ErrorDetail.from_dict(data.get("error", {})))


class InferError(Exception):
    """Raised by the client when the server answers an error body."""

    def __init__(self, status: int, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra

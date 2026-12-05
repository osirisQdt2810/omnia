"""A setup job on an omnia-infer server, as the Keys card polls it (``GET /setup``), and the
words for every refusal or failure the setup API can answer with.

Choosing a model or a mode on the card sends ``PUT /setup``; the server answers at once and
runs ONE job that downloads what is missing, applies the new config and loads the models. The
card asks ``GET /setup`` about once a second and draws :meth:`SetupJobStatus.payload`: the step,
the file, the percent, and Cancel while it downloads (``DELETE /setup/job``).

Every error has a stable code (a refusal's ``{"error": {"type"}}``, a job's ``error_code``) and
omnia-infer's English sentence. :func:`setup_error_text` gives the code's words in both languages,
the server's sentence kept where it carries the detail (``need 2.1 GB, have 0.9 GB``); an unknown
code keeps the English as it is.

Pure: no ``aqt``/``anki``, no I/O. Tolerant like :class:`ServerCapabilities`: an unexpected
answer reads as an idle job, never an exception.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.i18n import Text, tr

#: No error: the empty pair.
_EMPTY = Text("", "")  # i18n: keep (empty)

#: The states a job is in while it works; the card polls while it shows one.
RUNNING_STATES = frozenset({"fetching", "applying", "loading"})

#: What each step is called under the card's progress bar.
STEP_LABELS: dict[str, Text] = {
    "engine": Text("Downloading the llama.cpp engine", "Đang tải engine llama.cpp"),
    "gpu_libs": Text("Downloading the CUDA libraries", "Đang tải thư viện CUDA"),
    "model": Text("Downloading the model", "Đang tải model"),
    "apply": Text("Applying the new setup", "Đang áp dụng thiết lập mới"),
    "load": Text("Loading the model", "Đang nạp model"),
}

#: The words for each code the setup API answers with. ``{message}`` is omnia-infer's English
#: sentence, kept where it says something the code cannot (sizes, a model id, a reason).
_ERRORS: dict[str, Text] = {
    "disk_full": Text(
        "Not enough free disk space on the server: {message}",
        "Server không đủ dung lượng trống: {message}",
    ),
    "unknown_model": Text(
        "The server does not know this model: {message}",
        "Server không biết model này: {message}",
    ),
    "wrong_kind": Text(
        "That model is of another kind: {message}",
        "Model đó thuộc loại khác: {message}",
    ),
    "busy": Text(
        "The server is already changing its setup; wait until it is done.",
        "Server đang đổi thiết lập; hãy đợi xong rồi thử lại.",
    ),
    "forbidden": Text(
        "This key cannot change the server; paste an admin key.",
        "Key này không đổi được server; hãy dán một admin key.",
    ),
    "not_admin": Text(
        "This key cannot change the server; paste an admin key.",
        "Key này không đổi được server; hãy dán một admin key.",
    ),
    "not_managed": Text(
        "This server runs a hand-written config; its models are read-only here.",
        "Server này chạy theo tệp cấu hình viết tay; model của nó chỉ xem được ở đây.",
    ),
    "unsupported_mode": Text(
        "This mode cannot run on the server: {message}",
        "Server không chạy được chế độ này: {message}",
    ),
    "engine_missing": Text(
        "Speech recognition is not installed on this server.",
        "Server này chưa cài phần nhận dạng giọng nói.",
    ),
    "engine_unusable": Text(
        "This mode is not supported on the server: {message}",
        "Server không hỗ trợ chế độ này: {message}",
    ),
    "glibc_too_old": Text(
        "This mode is not supported on the server (its C library is too old): {message}",
        "Server không hỗ trợ chế độ này (thư viện C của nó quá cũ): {message}",
    ),
    "unavailable": Text(
        "Nothing is available for this computer: {message}",
        "Không có bản nào cho máy tính này: {message}",
    ),
    "bad_request": Text(
        "The server did not accept the request: {message}",
        "Server không nhận yêu cầu: {message}",
    ),
    "fetch_failed": Text(
        "A download failed; nothing was changed: {message}",
        "Tải về bị lỗi; chưa có gì thay đổi: {message}",
    ),
    "apply_failed": Text(
        "The new setup could not be applied; the old one stays: {message}",
        "Không áp dụng được thiết lập mới; thiết lập cũ được giữ nguyên: {message}",
    ),
    "drain_timeout": Text(
        "The server was still busy with requests; try again in a moment.",
        "Server vẫn đang bận xử lý yêu cầu; hãy thử lại sau giây lát.",
    ),
    "load_failed": Text(
        "The model did not start: {message}",
        "Model không khởi động được: {message}",
    ),
    "cancelled": Text(
        "Cancelled; nothing was changed.",
        "Đã hủy; chưa có gì thay đổi.",
    ),
    "no_job": Text(
        "There is no download to cancel.",
        "Không có lượt tải nào để hủy.",
    ),
    "too_late": Text(
        "The downloads are done and the new setup is being applied; it can no longer be "
        "cancelled.",
        "Đã tải xong và đang áp dụng thiết lập mới; không hủy được nữa.",
    ),
    "failed": Text(
        "The setup failed: {message}",
        "Thiết lập bị lỗi: {message}",
    ),
}


def setup_error_text(code: str, message: str) -> Text:
    """The words for setup error ``code``; omnia-infer's ``message`` as is for an unknown one."""
    known = _ERRORS.get(code)
    if known is None:
        return Text(message, message)  # i18n: keep (omnia-infer's own sentence)
    return known.format(message=message)


@dataclass(frozen=True)
class SetupJobStatus:
    """One reading of ``GET /setup``: what the server serves, and its last (or running) job."""

    state: str = "idle"
    step: str = ""
    name: str = ""
    percent: int = -1
    done: int = 0
    total: int = 0
    error: Text = _EMPTY
    error_code: str = ""
    job_id: str = ""
    #: What the server serves now: ``{"mode", "text", "stt": [...]}``.
    selection: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def parse(cls, raw: Mapping[str, Any]) -> SetupJobStatus:
        """Read ``{"selection", "job"}``; anything not shaped as expected reads as absent."""
        job = _dict(raw.get("job"))
        selection = _dict(raw.get("selection"))
        code = str(job.get("error_code") or "")
        message = str(job.get("error") or "")
        stt = selection.get("stt")
        return cls(
            state=str(job.get("state") or "idle"),
            step=str(job.get("step") or ""),
            name=str(job.get("name") or ""),
            percent=_int(job.get("percent"), -1),
            done=_int(job.get("done"), 0),
            total=_int(job.get("total"), 0),
            error=setup_error_text(code, message) if (code or message) else _EMPTY,
            error_code=code,
            job_id=str(job.get("id") or ""),
            selection={
                "mode": _text(selection.get("mode")),
                "text": _text(selection.get("text")),
                "stt": (
                    [str(s) for s in stt if isinstance(s, str)]
                    if isinstance(stt, list)
                    else []
                ),
            },
        )

    @property
    def running(self) -> bool:
        """Whether the job is still working (the card keeps polling)."""
        return self.state in RUNNING_STATES

    def payload(self) -> dict[str, Any]:
        """The job as the card draws it, its words in Omnia's current language."""
        label = STEP_LABELS.get(self.step)
        return {
            "state": self.state,
            "running": self.running,
            "step": self.step,
            "step_label": tr(label) if label is not None else self.step,
            "name": self.name,
            # Only a download has a percent worth showing; applying and loading do not count.
            "percent": self.percent if self.state == "fetching" else -1,
            "done_mb": self.done // 1_000_000,
            "total_mb": self.total // 1_000_000,
            "cancellable": self.state == "fetching",
            "error": tr(self.error),
            "error_code": self.error_code,
            "selection": dict(self.selection),
        }


def _text(value: Any) -> str:
    """``value`` when it is a string (a model id, a mode), else ``""``."""
    return value if isinstance(value, str) else ""


def _dict(value: Any) -> dict[str, Any]:
    """``value`` when it is a dict, else an empty one."""
    return value if isinstance(value, dict) else {}


def _int(value: Any, default: int) -> int:
    """``value`` as a whole number, or ``default`` when it is not one."""
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

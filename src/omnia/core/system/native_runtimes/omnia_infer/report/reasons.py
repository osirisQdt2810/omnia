"""The words for every code an omnia-infer server answers with, in both languages (pure).

Two families of stable codes come back from omnia-infer 0.8:

* a **reason** (``reason_code``): why a mode cannot run on the machine (``/admin/machine``) or
  why a model is greyed in a mode (``/admin/models``): :func:`reason_text`;
* a **refusal or failure** (``ErrorCode``): why a request was refused, a job failed, or a
  ``/v1`` call (speech, vectors) was answered with an error: :func:`refusal_text`;
* a model's **install** state: "Installed · 1.5 GB", "Downloading" or "Download · 1.5 GB",
  the ONE mark the card and every picker show (:func:`weights_text`, sizes by
  :func:`size_text`); for one whose runtime the card's key prepares first (omnia-infer 1.1,
  ADR-100) the Download says ONE size, runtime and weights together (:func:`download_text`),
  and its tooltip the two parts (:func:`breakdown_text`);
* a text model's **speed** on the server: "about 31 tokens/s here", or "measured …" once the
  server calibrated it (:func:`speed_text`, omnia-infer 1.1).

Omnia shows its own sentence for each code, never the server's: the server's English may name
the engine behind a model, which the learner never sees (D6), and it is English only. A code this build does not know
(a newer server) reads as a plain "not available" or "failed", never as a guess.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text

#: The words for each reason code (``{needs}``: the MB a model needs, where the code has it).
_REASONS: dict[str, Text] = {
    "no_gpu": Text("No GPU was found.", "Không tìm thấy GPU."),
    "driver_missing": Text(
        "The GPU's driver is missing. Install the driver from the GPU's maker.",
        "Chưa cài driver cho GPU. Hãy cài driver của hãng sản xuất GPU.",
    ),
    "driver_too_old": Text(
        "The GPU's driver is too old. Update it from the GPU's maker.",
        "Driver của GPU đã cũ. Hãy cập nhật driver của hãng sản xuất GPU.",
    ),
    "cuda_driver_too_old": Text(
        "The GPU's driver is too old. Update it from the GPU's maker.",
        "Driver của GPU đã cũ. Hãy cập nhật driver của hãng sản xuất GPU.",
    ),
    "unsupported_os": Text(
        "Not supported on this system.", "Hệ điều hành này chưa được hỗ trợ."
    ),
    "unsupported_host": Text(
        "Not supported on this computer.", "Máy tính này chưa được hỗ trợ."
    ),
    "unsupported_hardware": Text(
        "This computer's GPU is not supported: use the CPU.",
        "GPU của máy này chưa được hỗ trợ: hãy dùng CPU.",
    ),
    "vulkan_missing": Text(
        "No Vulkan driver. Install the Vulkan loader and your GPU's Vulkan driver.",
        "Thiếu driver Vulkan. Hãy cài Vulkan loader và driver Vulkan của GPU.",
    ),
    "no_build": Text(
        "Nothing of this runs on this computer.",
        "Không có bản nào chạy được trên máy tính này.",
    ),
    "glibc_too_old": Text(
        "This system's C library (glibc) is too old for it.",
        "Thư viện C (glibc) của hệ thống này quá cũ cho nó.",
    ),
    "engine_unusable": Text(
        "The server's runtime for it cannot run on this computer.",
        "Runtime của server cho nó không chạy được trên máy tính này.",
    ),
    "not_viable": Text("Too slow on this computer.", "Quá chậm trên máy tính này."),
    "insufficient_memory": Text(
        "Needs {needs} MB of memory, more than this computer can give it.",
        "Cần {needs} MB bộ nhớ, nhiều hơn máy tính này có thể dành cho nó.",
    ),
    "probe_failed": Text("The GPU could not be read.", "Không đọc được GPU."),
}
_NOT_AVAILABLE = Text(
    "Not available on this computer.", "Không dùng được trên máy tính này."
)

#: The words for each refusal or job failure: Omnia's own, never the server's sentence (D6).
_REFUSALS: dict[str, Text] = {
    "unauthorized": Text(
        "The server did not accept this key.", "Server không nhận key này."
    ),
    "forbidden": Text(
        "This key can use installed models only: paste a key that can download and remove "
        "models into API key.",
        "Key này chỉ dùng được các model đã cài: hãy dán vào API key một key được phép tải về "
        "và gỡ model.",
    ),
    "locked": Text(
        "Too many wrong keys: the server waits a moment before it listens again.",
        "Sai key quá nhiều lần: server sẽ đợi một lúc rồi mới nhận lại.",
    ),
    "bad_request": Text(
        "The server did not accept the request.", "Server không nhận yêu cầu."
    ),
    "not_found": Text(
        "The server has no such model or job.", "Server không có model hay việc này."
    ),
    "unknown_model": Text(
        "The server does not know this model.", "Server không biết model này."
    ),
    "model_not_ready": Text(
        "The model is still loading (the first use of a model takes a while); try again in "
        "a moment.",
        "Model vẫn đang nạp (lần đầu dùng một model sẽ mất một lúc); hãy thử lại sau giây lát.",
    ),
    "model_not_offered": Text(
        "This server does not offer this model.", "Server này không cung cấp model này."
    ),
    "mode_unsupported": Text(
        "This model cannot run in that mode on the server.",
        "Model này không chạy được ở chế độ đó trên server.",
    ),
    "engine_unusable": Text(
        "The server's runtime for this model cannot run there.",
        "Runtime của server cho model này không chạy được ở đó.",
    ),
    "busy": Text(
        "The server is already busy with another change; wait until it is done.",
        "Server đang bận với một thay đổi khác; hãy đợi xong rồi thử lại.",
    ),
    "disk_full": Text(
        "Not enough free disk space for it. Free some space, then try again.",
        "Không đủ dung lượng trống cho nó. Hãy giải phóng bớt dung lượng rồi thử lại.",
    ),
    "fetch_failed": Text(
        "A download failed; nothing was changed. Try again.",
        "Tải về bị lỗi; chưa có gì thay đổi. Hãy thử lại.",
    ),
    "gpu_unavailable": Text(
        "Every GPU of the server is busy; try again later.",
        "Mọi GPU của server đều đang bận; hãy thử lại sau.",
    ),
    "queue_full": Text(
        "The server has too many requests waiting; try again later.",
        "Server đang có quá nhiều yêu cầu chờ; hãy thử lại sau.",
    ),
    "rate_limited": Text(
        "This key has used up its share of the server for now; try again in a moment.",
        "Key này đã dùng hết phần của nó trên server lúc này; hãy thử lại sau giây lát.",
    ),
    "model_not_installed": Text(
        "This endpoint has not installed this model: install it in AI settings → 🔑 Keys.",
        "Endpoint này chưa cài model này: hãy cài nó trong Cài đặt AI → 🔑 Key.",
    ),
    "language_unsupported": Text(
        "This model does not transcribe this language live; the question is transcribed when "
        "it is finished.",
        "Model này không chép lời trực tiếp ngôn ngữ này; câu hỏi được chép lời khi nói xong.",
    ),
    "cancelled": Text(
        "Cancelled; nothing was changed.", "Đã hủy; chưa có gì thay đổi."
    ),
    "engine_busy": Text(
        "The model's device is busy right now; try again in a moment.",
        "Thiết bị của model đang bận; hãy thử lại sau giây lát.",
    ),
    "not_configured": Text(
        "This server has no model of this kind installed yet: install one on its card in AI "
        "settings → 🔑 Keys.",
        "Server này chưa cài model loại này: hãy cài một model trên thẻ của nó ở Cài đặt "
        "AI → 🔑 Key.",
    ),
    "model_not_prepared": Text(
        "This model's runtime is not on the server yet: download it again from its card in "
        "AI settings → 🔑 Keys.",
        "Runtime của model này chưa có trên server: hãy tải lại nó từ thẻ của nó ở Cài đặt "
        "AI → 🔑 Key.",
    ),
    "too_large": Text(
        "This is too large for the server: send less at once.",
        "Nội dung quá lớn với server: hãy gửi ít hơn mỗi lần.",
    ),
    "exceed_context_size_error": Text(
        "The text is too long for this model: send less at once, or pick a model that "
        "takes more.",
        "Văn bản quá dài với model này: hãy gửi ít hơn mỗi lần, hoặc chọn model nhận được "
        "nhiều hơn.",
    ),
    "engine_error": Text(
        "The model stopped with an error on the server. Try again; if it fails again, Show "
        "log on Local models (this computer) or the server's own log says why.",
        "Model gặp lỗi trên server. Hãy thử lại; nếu vẫn lỗi, Xem log ở Model trên máy (máy "
        "tính này) hoặc log của server cho biết lý do.",
    ),
    "internal_error": Text(
        "The server failed on this request (not something you did). Try again; if it fails "
        "again, Show log on Local models (this computer) or the server's own log says why.",
        "Server gặp lỗi khi xử lý yêu cầu này (không phải do bạn). Hãy thử lại; nếu vẫn lỗi, "
        "Xem log ở Model trên máy (máy tính này) hoặc log của server cho biết lý do.",
    ),
}
_FAILED = Text(
    "It failed on the server. Show log on Local models (this computer) or the server's "
    "own log says why.",
    "Server làm không được. Xem log ở Model trên máy (máy tính này) hoặc log của server để "
    "biết lý do.",
)


def reason_text(code: str, *, needs_mib: int = 0) -> Text:
    """Why a mode or a model cannot run here, for ``code`` (an unknown one: "not available")."""
    known = _REASONS.get(code)
    if known is None:
        return _NOT_AVAILABLE
    return known.format(needs=needs_mib) if "{needs}" in known else known


def refusal_text(code: str) -> Text:
    """Why a request was refused or a job failed, for ``code`` (an unknown one: "failed")."""
    return _REFUSALS.get(code, _FAILED)


_NOT_INSTALLED_MODEL = Text(
    "This endpoint has not installed {model}: install it in AI settings → 🔑 Keys.",
    "Endpoint này chưa cài {model}: hãy cài nó trong Cài đặt AI → 🔑 Key.",
)


def not_installed_text(model: str) -> Text:
    """``404 model_not_installed`` (or ``unknown_model``) for a call naming ``model``: it was
    removed, or never installed there."""
    return _NOT_INSTALLED_MODEL.format(model=model)


_INSTALLED = Text("Installed · {size}", "Đã cài · {size}")
_BREAKDOWN = Text(
    "Runtime {engine}{runtime} + weights {size}",
    "Runtime {engine}{runtime} + trọng số {size}",
)
_RUNTIME_THERE = Text(
    "Runtime {engine}already installed · weights {size}",
    "Runtime {engine}đã cài · trọng số {size}",
)
_SPEED = Text("about {n} tokens/s here", "khoảng {n} token/giây trên máy này")
_SPEED_MEASURED = Text(
    "measured {n} tokens/s here", "đã đo {n} token/giây trên máy này"
)
_DOWNLOADING = Text("Downloading", "Đang tải")
_DOWNLOAD = Text("Download · {size}", "Tải về · {size}")


def size_text(mib: int) -> str:
    """``480 MB`` / ``2.5 GB``: a size as a page shows it (the units read the same in VI)."""
    if mib >= 1000:
        return f"{mib / 1000:.1f} GB"  # i18n: keep (a size and its unit)
    return f"{max(mib, 0)} MB"  # i18n: keep (a size and its unit)


def weights_text(state: str, mib: int) -> Text:
    """ "Installed · 1.5 GB" (its weights are there), "Downloading", or "Download · 1.5 GB"
    (what installing it fetches) for a model's ``weights`` state. The ⬇ a page draws before
    "Download" is its own element, never part of these words."""
    if state == "present":
        return _INSTALLED.format(size=size_text(mib))
    if state == "downloading":
        return _DOWNLOADING
    return _DOWNLOAD.format(size=size_text(mib))


def download_text(runtime_mib: int, weights_mib: int) -> Text:
    """ "Download · 1.6 GB": what a Download fetches, its runtime (``0``: prepared already)
    and its weights as ONE size. One Download prepares the runtime when it is missing, then
    fetches the weights."""
    return _DOWNLOAD.format(size=size_text(runtime_mib + weights_mib))


def breakdown_text(runtime_mib: int, weights_mib: int, engine: str = "") -> Text:
    """ "Runtime faster_whisper 120 MB + weights 2.5 GB": a Download's size in its parts (its
    ⓘ), or "Runtime faster_whisper already installed · weights 2.5 GB" when only the weights
    are fetched. ``engine``: the runtime's name, when the server said it (an admin key's
    listing, ``diagnostics``)."""
    named = f"{engine} " if engine else ""
    if runtime_mib <= 0:
        return _RUNTIME_THERE.format(engine=named, size=size_text(weights_mib))
    return _BREAKDOWN.format(
        engine=named, runtime=size_text(runtime_mib), size=size_text(weights_mib)
    )


def speed_text(tokens_per_second: float, measured: bool) -> Text:
    """ "about 31 tokens/s here", or "measured 31 tokens/s here" once the server measured its
    engine on that machine; a rate under 10 keeps one decimal ("about 4.5 tokens/s here").
    Never an engine's name (D6)."""
    rate = tokens_per_second
    n = f"{rate:.0f}" if rate >= 10 else f"{rate:.1f}"  # i18n: keep (a number)
    return (_SPEED_MEASURED if measured else _SPEED).format(n=n)

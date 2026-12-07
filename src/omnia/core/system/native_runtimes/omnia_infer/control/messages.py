"""What the omnia-infer runtime tells the learner: its refusals and failures, EN and VI.

Kept apart from :mod:`.runtime`, which decides when each is said; a request's error (the hub's
waker) and the row's failure line both show them through ``tr()``.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text

#: What a request to a runtime the learner stopped is told (ADR-049).
STOPPED_MESSAGE = Text(
    "omnia-infer is stopped — press Restart in AI settings → Native runtimes.",
    "omnia-infer đang dừng — hãy bấm Khởi động lại trong Cài đặt AI → Runtime cục bộ.",
)
#: What a request to the endpoint of a runtime that is not (or no longer) installed is told.
NOT_INSTALLED_MESSAGE = Text(
    "omnia-infer is not installed — install it in AI settings → Native runtimes.",
    "omnia-infer chưa được cài — hãy cài trong Cài đặt AI → Runtime cục bộ.",
)
UNSAVED = Text(
    "Done, but the setting could not be saved ({error}): it may come back when Anki opens.",
    "Đã xong, nhưng không lưu được thiết lập ({error}): nó có thể quay lại khi Anki mở.",
)
OLD_STILL_RUNNING = Text(
    "omnia-llm is still running on this computer (another Anki, or one left after a crash): "
    "close it, then press Install again.",
    "omnia-llm vẫn đang chạy trên máy tính này (một Anki khác, hoặc còn sót sau khi bị sập): "
    "hãy đóng nó, rồi bấm Cài lại.",
)
MOVE_UNFINISHED = Text(
    "Not uninstalled: an unfinished move from omnia-llm keeps your downloaded models in "
    "omnia-infer's folder, and they could not be put back (a file is still in use). Close what "
    "uses them and try again, or press Install to finish the move.",
    "Chưa gỡ cài đặt: việc chuyển từ omnia-llm còn dang dở nên các model bạn đã tải vẫn nằm "
    "trong thư mục của omnia-infer, và chưa trả về được (một tệp vẫn đang được dùng). Hãy đóng "
    "chương trình đang dùng chúng rồi thử lại, hoặc bấm Cài đặt để chuyển nốt.",
)
NOT_ANSWERING = Text(
    "omnia-infer started but does not answer with its key. Show log says why.",
    "omnia-infer đã khởi động nhưng không trả lời với key của nó. Xem log để biết lý do.",
)

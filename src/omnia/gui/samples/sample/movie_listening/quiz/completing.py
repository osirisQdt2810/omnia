"""Complete older scenes (:class:`CompletingWindow`): what is missing, what it takes, and Start."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t
from omnia.gui.samples.sample.movie_listening.cinema import cinema
from omnia.gui.samples.sample.movie_listening.quiz.form import (
    IPA,
    QUESTIONS,
    CompletingForm,
)
from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.kit.maker import MakerLook, MakerWindow, WorkPlan, WorkStep
from omnia.plugins.samples.sample.movie_listening.quiz.completing.job import (
    ASKING,
    SAYING,
)

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
        Completed,
        CompletingService,
        OlderScene,
    )

logger = get_logger("scene_quiz")

_ASKING_AT = Text(
    "Writing the questions of scene {at} of {total}",
    "Đang viết câu hỏi cho cảnh {at}/{total}",
)


def completing_look() -> MakerLook:
    """The window's look: the cinema, small."""
    return cinema(
        read_asset(__file__, "web", "older.css"),
        read_asset(__file__, "web", "older.js"),
    )


class CompletingWindow(MakerWindow):
    """Says what older scenes lack, writes it, and says how it went.

    Args:
        service: Finds, writes and saves.
        parent: The window it opens over.
    """

    def __init__(self, service: CompletingService, parent: Any) -> None:
        super().__init__(
            parent,
            title=t("Complete older scenes", "Bổ sung cảnh cũ"),
            look=completing_look(),
            handlers={
                "tick": self._on_tick,
                "start": lambda _data: self._start(),
                "stop": lambda _data: self._ask_to_stop(),
                "close": lambda _data: self.later(self.reject),
            },
            size=(640, 500),
            minimum=(420, 400),
        )
        self._service = service
        self._form: Optional[CompletingForm] = None
        self._work: dict[str, Any] = {}
        self.show_state({"step": "look"})
        service.look(self._found, self._failed)

    def _found(self, scenes: Sequence[OlderScene], no_model: str) -> None:
        """The scenes are read: say what they lack."""
        self._form = CompletingForm(scenes, no_model)
        self._show()

    def _show(self) -> None:
        if self._form is not None:
            self.show_state({"step": "ask", **self._form.payload()})

    def _on_tick(self, data: dict[str, Any]) -> None:
        if self._form is not None:
            self._form.tick(str(data.get("name")), bool(data.get("on")))
            self._show()

    # --- the work ------------------------------------------------------------------------------
    def _start(self) -> None:
        form = self._form
        if form is None or self.work.busy:
            return
        ipa, questions = form.wants(IPA), form.wants(QUESTIONS)
        if not (ipa or questions):
            return
        steps = []
        if ipa:
            steps.append(WorkStep(Text("IPA", "IPA"), (SAYING,)))
        if questions:
            steps.append(WorkStep(Text("Questions", "Câu hỏi"), (ASKING,), 6))
        plan = WorkPlan(steps, {ASKING: _ASKING_AT})
        self._show_work(plan.start(t("Starting…", "Đang bắt đầu…")))
        self.work.begin(
            lambda heard: self._service.start(
                form.scenes,
                ipa=ipa,
                questions=questions,
                on_progress=heard.meanwhile(
                    lambda stage, done, total: self._show_work(
                        plan.at(stage, done, total)
                    )
                ),
                on_done=heard.last(self._done),
                on_failed=heard.last(self._failed),
            )
        )

    def _show_work(self, work: dict[str, Any], stopping: str = "") -> None:
        """Show the work under way. Once it was asked to stop, nothing else is said."""
        if self._work.get("stopping") and not stopping:
            return
        self._work = {
            "step": "work",
            "work": work,
            "stopping": stopping,
            "meanwhile": t(
                "What is written is saved, also when you stop.",
                "Những gì đã viết đều được lưu, kể cả khi bạn dừng.",
            ),
        }
        self.show_state(self._work)

    def _ask_to_stop(self) -> None:
        """Stop after the request under way; what is ready by then is saved and told."""
        if self.work.busy:
            self.work.ask_to_stop()
            said = t("Stopping after this request…", "Đang dừng sau lượt gọi này…")
            self._show_work({**self._work["work"], "said": said, "moving": True}, said)

    def _done(self, done: Completed) -> None:
        self._end(CompletingForm.told(done))

    def _failed(self, exc: Exception) -> None:
        logger.error("scene_quiz: could not complete the scenes", exc_info=exc)
        self._end(
            [
                t(
                    "They could not be saved: {error}",
                    "Không lưu được: {error}",
                    error=exc,
                )
            ]
        )

    def _end(self, said: list[str]) -> None:
        """Say how it went; what is left stands ready for the next time."""
        self.show_state({"step": "done", "said": said})

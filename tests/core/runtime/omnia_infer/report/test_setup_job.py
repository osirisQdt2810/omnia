"""Reading omnia-infer's setup job (``GET /setup``) and the words for every setup error."""

from __future__ import annotations

import pytest

from omnia.core import i18n
from omnia.core.i18n import tr
from omnia.core.runtime.omnia_infer.report import SetupJobStatus, setup_error_text
from omnia.core.runtime.omnia_infer.report.setup_job import _ERRORS


def _answer(**job) -> dict:
    return {
        "selection": {"mode": "cpu", "text": "", "stt": []},
        "job": {
            "id": "abc",
            "state": "idle",
            "request": {},
            "step": "",
            "name": "",
            "done": 0,
            "total": 0,
            "percent": -1,
            "error": "",
            "error_code": "",
            **job,
        },
    }


@pytest.fixture
def vietnamese():
    previous = i18n.language()
    i18n.set_language("vi")
    yield
    i18n.set_language(previous)


class TestStates:
    @pytest.mark.parametrize(
        ("state", "running"),
        [
            ("idle", False),
            ("fetching", True),
            ("applying", True),
            ("loading", True),
            ("done", False),
            ("failed", False),
            ("cancelled", False),
            ("something_new", False),
        ],
    )
    def test_running_is_the_working_states(self, state, running):
        assert SetupJobStatus.parse(_answer(state=state)).running is running

    def test_a_download_in_progress(self):
        status = SetupJobStatus.parse(
            _answer(
                state="fetching",
                step="model",
                name="ggml-model.bin",
                done=150_000_000,
                total=300_000_000,
                percent=42,
            )
        )

        payload = status.payload()
        assert payload["step_label"] == "Downloading the model"
        assert (payload["percent"], payload["done_mb"], payload["total_mb"]) == (
            42,
            150,
            300,
        )
        assert payload["cancellable"] is True
        assert payload["running"] is True

    def test_applying_and_loading_show_no_percent(self):
        status = SetupJobStatus.parse(_answer(state="loading", step="load", percent=3))

        assert status.payload()["percent"] == -1

    def test_only_a_download_can_be_cancelled(self):
        status = SetupJobStatus.parse(_answer(state="loading", step="load"))

        assert status.payload()["cancellable"] is False

    def test_the_selection_rides_along(self):
        answer = _answer(state="done")
        answer["selection"] = {"mode": "gpu", "text": "q", "stt": ["whisper-small.en"]}

        selection = SetupJobStatus.parse(answer).selection

        assert (selection.mode, selection.first("text").model) == ("gpu", "q")
        assert [s.model for s in selection.served("stt")] == ["whisper-small.en"]
        assert selection.mode_of("stt", "whisper-small.en") == "gpu"

    @pytest.mark.parametrize("answer", [{}, {"job": 3}, {"job": {"percent": "x"}}])
    def test_a_malformed_answer_reads_as_idle(self, answer):
        status = SetupJobStatus.parse(answer)

        assert (status.state, status.percent, status.running) == ("idle", -1, False)


class TestErrors:
    def test_a_failed_job_says_why_with_the_servers_detail(self):
        status = SetupJobStatus.parse(
            _answer(
                state="failed",
                error="not enough disk space: need 2.1 GB, have 0.9 GB",
                error_code="disk_full",
            )
        )

        assert status.error_code == "disk_full"
        assert "need 2.1 GB, have 0.9 GB" in str(status.error)
        assert str(status.error).startswith("Not enough free disk space")

    def test_every_code_has_vietnamese_and_keeps_the_detail(self, vietnamese):
        for code in _ERRORS:
            text = setup_error_text(code, "DETAIL")
            assert tr(text) != str(text), code
            if "{message}" in _ERRORS[code]:
                assert "DETAIL" in tr(text), code

    def test_an_unknown_code_keeps_the_servers_english(self, vietnamese):
        assert tr(setup_error_text("new_code", "A new reason")) == "A new reason"

    @pytest.mark.parametrize(
        "code",
        ["disk_full", "unknown_model", "busy", "not_managed", "forbidden", "cancelled"],
    )
    def test_the_contracts_codes_are_known(self, code):
        assert code in _ERRORS

    def test_a_non_admin_key_is_told_to_paste_an_admin_key(self):
        assert "admin key" in str(setup_error_text("forbidden", "x"))

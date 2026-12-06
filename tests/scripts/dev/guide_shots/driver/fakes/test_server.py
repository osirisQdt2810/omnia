"""Tests for ``CannedServer``: an omnia-infer server's answers, and nothing else gets out.

The model-row pictures read the report and the job through Omnia's own parsers, so the
canned answers must be ones those parsers read; and a request to anywhere else must fail, or a
picture could show (or depend on) a real server.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

import pytest

from omnia.core.runtime.omnia_infer import ServerCapabilities, SetupJobStatus
from scripts.dev.guide_shots.driver.fakes import CannedServer


class TestTheCannedServer:
    def test_its_report_offers_both_modes_and_marks_what_is_downloaded(self):
        report = ServerCapabilities.parse(CannedServer().answer("GET", "/capabilities"))

        assert report.modes["cpu"].supported and report.modes["gpu"].supported
        text = report.models["text"]["cpu"]
        assert [m.present for m in text] == [True, False]
        assert report.control is not None and report.control.can_setup

    def test_it_runs_text_on_the_gpu_and_speech_on_the_cpu(self):
        # The per-model modes the guides show (ADR-067).
        report = ServerCapabilities.parse(CannedServer().answer("GET", "/capabilities"))

        assert report.per_model and report.gpu_in_use
        assert report.served_mode("text", "qwen2.5-1.5b-instruct") == "gpu"
        assert report.served_mode("stt", "whisper-small") == "cpu"

    @pytest.mark.parametrize(
        ("job", "running"), [("idle", False), ("fetching", True), ("done", False)]
    )
    def test_its_setup_job_is_the_shots(self, job, running):
        server = CannedServer()
        server._job = job

        status = SetupJobStatus.parse(server.answer("GET", "/v1/setup"))

        assert status.running is running

    def test_a_model_picked_on_the_card_starts_a_download_a_cancel_ends(self):
        server = CannedServer()

        started = SetupJobStatus.parse(server.answer("PUT", "/setup"))
        followed = SetupJobStatus.parse(server.answer("GET", "/setup"))
        server.answer("DELETE", "/setup/job")

        assert started.running and followed.running
        assert not SetupJobStatus.parse(server.answer("GET", "/setup")).running

    def test_an_endpoints_models_are_listed_the_openai_way(self):
        listed = CannedServer().answer("GET", "/v1/models")

        assert {item["id"] for item in listed["data"]} >= {"whisper-small"}

    def test_a_request_anywhere_else_fails_as_if_offline(self):
        request = urllib.request.Request("https://api.example.com/v1/chat/completions")

        with pytest.raises(urllib.error.URLError):
            CannedServer().respond(request)

    def test_an_answer_is_json_bytes(self):
        request = urllib.request.Request("http://server.example:8000/capabilities")

        assert json.loads(CannedServer().respond(request))["version"]

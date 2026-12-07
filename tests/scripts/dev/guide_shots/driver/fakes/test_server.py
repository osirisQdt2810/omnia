"""Tests for ``CannedServer``: an omnia-infer 0.6 server's answers, and nothing else gets out.

The model-row pictures read the server through Omnia's own readers, so the canned answers must
be ones the vendored client decodes; and a request to anywhere else must fail, or a picture
could show (or depend on) a real server.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

import pytest
from omnia_infer_client.codec import Codec
from omnia_infer_client.schemas.admin.jobs import Job
from omnia_infer_client.schemas.admin.library import LibraryListing
from omnia_infer_client.schemas.admin.machine import MachineReport
from omnia_infer_client.schemas.admin.selection import Selection

from omnia.core.runtime.omnia_infer import JobStatus, ServerCapabilities
from scripts.dev.guide_shots.driver.fakes import CannedServer


def _caps(server: CannedServer) -> ServerCapabilities:
    return ServerCapabilities.read(
        Codec.decode(MachineReport, server.answer("GET", "/admin/machine")),
        Codec.decode(LibraryListing, server.answer("GET", "/admin/models")),
        Codec.decode(Selection, server.answer("GET", "/admin/selection")),
        can_setup=True,
    )


class TestTheCannedServer:
    def test_it_offers_both_modes_and_marks_what_is_downloaded(self):
        caps = _caps(CannedServer())

        assert caps.mode("cpu").supported and caps.mode("gpu").supported
        assert [m.ready for m in caps.offered("cpu", "text")] == [True, False]

    def test_it_runs_text_on_the_gpu_and_speech_on_the_cpu(self):
        # The per-model modes the guides show (ADR-067).
        caps = _caps(CannedServer())

        assert caps.selection.gpu_in_use
        assert caps.served_mode("text", "qwen2.5-1.5b-instruct") == "gpu"
        assert caps.served_mode("stt", "whisper-small") == "cpu"

    @pytest.mark.parametrize(("job", "running"), [("fetching", True), ("done", False)])
    def test_its_pick_job_is_the_shots(self, job, running):
        server = CannedServer()
        server._job = job

        (found,) = server.answer("GET", "/admin/jobs")

        assert JobStatus.read(Codec.decode(Job, found)).running is running

    def test_an_idle_server_has_no_job(self):
        assert CannedServer().answer("GET", "/admin/jobs") == []

    def test_a_saved_pick_starts_a_download_a_cancel_ends(self):
        server = CannedServer()

        started = Codec.decode(Job, server.answer("PUT", "/admin/selection"))
        server.answer("DELETE", "/admin/jobs/job-1")

        assert JobStatus.read(started).running
        assert server.answer("GET", "/admin/jobs") == []

    def test_an_endpoints_models_are_listed_the_openai_way(self):
        listed = CannedServer().answer("GET", "/v1/models")

        assert {item["id"] for item in listed["data"]} >= {"whisper-small"}

    def test_a_request_anywhere_else_fails_as_if_offline(self):
        request = urllib.request.Request("https://api.example.com/v1/chat/completions")

        with pytest.raises(urllib.error.URLError):
            CannedServer().respond(request)

    def test_an_answer_is_json_bytes(self):
        request = urllib.request.Request("http://server.example:8000/health")

        assert json.loads(CannedServer().respond(request)) == {"ok": True}

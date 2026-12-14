"""Tests for ``CannedServer``: an omnia-infer 0.8 server's answers, and nothing else gets out.

The model-row pictures read the server through Omnia's own readers, so the canned answers must
be ones the vendored client decodes; and a request to anywhere else must fail, or a picture
could show (or depend on) a real server.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

import pytest

from omnia.core.intelligence.providers.infer.contract import (
    Codec,
    Job,
    LibraryListing,
    MachineReport,
)
from omnia.core.system.native_runtimes.omnia_infer import JobStatus, ServerCapabilities
from scripts.dev.guide_shots.driver.fakes import CannedServer


def _caps(server: CannedServer) -> ServerCapabilities:
    return ServerCapabilities.read(
        Codec.decode(MachineReport, server.answer("GET", "/admin/machine")),
        Codec.decode(LibraryListing, server.answer("GET", "/admin/models")),
    )


class TestTheCannedServer:
    def test_it_offers_both_modes_and_marks_what_is_installed(self):
        caps = _caps(CannedServer())

        assert caps.can_setup
        assert caps.mode("cpu").supported and caps.mode("gpu").supported
        # Installed, Download, and (omnia-infer 1.1, ADR-100) Prepare + Download.
        assert [(m.installed, m.preparable) for m in caps.offered("cpu", "text")] == [
            (True, False),
            (False, False),
            (False, True),
        ]

    def test_its_text_model_is_loaded_on_the_gpu(self):
        # The per-model modes the guides show (ADR-067).
        caps = _caps(CannedServer())

        assert caps.gpu_loaded == ("qwen2.5-1.5b-instruct",)

    @pytest.mark.parametrize(("job", "running"), [("fetching", True), ("done", False)])
    def test_its_install_job_is_the_shots(self, job, running):
        server = CannedServer()
        server._job = job

        (found,) = server.answer("GET", "/admin/jobs")

        assert JobStatus.read(Codec.decode(Job, found)).running is running

    def test_an_idle_server_has_no_job(self):
        assert CannedServer().answer("GET", "/admin/jobs") == []

    def test_a_download_starts_a_job_a_cancel_ends_it(self):
        server = CannedServer()

        started = Codec.decode(
            Job, server.answer("POST", "/admin/models/llama-3.2-3b-instruct/fetch")
        )
        server.answer("DELETE", "/admin/jobs/job-1")

        assert JobStatus.read(started).running
        assert server.answer("GET", "/admin/jobs") == []

    def test_a_removal_is_done_at_once_and_says_what_it_freed(self):
        removed = Codec.decode(
            Job, CannedServer().answer("DELETE", "/admin/models/whisper-small")
        )

        assert removed.state == "done" and removed.freed_mib == 460

    def test_an_endpoints_models_are_listed_the_openai_way(self):
        listed = CannedServer().answer("GET", "/v1/models")

        assert {item["id"] for item in listed["data"]} >= {"whisper-small"}

    def test_a_model_whose_runtime_is_not_prepared_is_only_preparable(self):
        # The card offers it as Prepare + Download (a managing key, ADR-100); no picker does.
        server = CannedServer()
        listed = server.answer("GET", "/v1/models")

        gemma = _caps(server).entry("gemma-2-2b-it", "cpu", "text")
        assert gemma is not None and gemma.preparable and not gemma.installed
        assert "gemma-2-2b-it" not in {item["id"] for item in listed["data"]}

    def test_a_preparing_job_shows_its_runtime_preparing(self):
        server = CannedServer()
        server._job = "preparing"

        (found,) = server.answer("GET", "/admin/jobs")
        listing = Codec.decode(LibraryListing, server.answer("GET", "/admin/models"))
        llama = next(m for m in listing.models if m.id == "llama-3.2-3b-instruct")

        assert Codec.decode(Job, found).kind == "prepare"
        assert JobStatus.read(Codec.decode(Job, found)).running
        assert {state.env for state in llama.modes.values()} == {"preparing"}

    def test_a_runtime_being_prepared_is_not_offered_by_its_endpoint(self):
        server = CannedServer()
        server._job = "preparing"

        listed = server.answer("GET", "/v1/models")

        assert "llama-3.2-3b-instruct" not in {item["id"] for item in listed["data"]}

    def test_a_request_anywhere_else_fails_as_if_offline(self):
        request = urllib.request.Request("https://api.example.com/v1/chat/completions")

        with pytest.raises(urllib.error.URLError):
            CannedServer().respond(request)

    def test_an_answer_is_json_bytes(self):
        request = urllib.request.Request("http://server.example:8000/health")

        assert json.loads(CannedServer().respond(request)) == {
            "status": "ok",
            "version": "0.8.0",
        }

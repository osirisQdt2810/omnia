"""``ServerHealth``: what a server's ``/health`` says it is, and whether Omnia speaks to it."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.infer.admin.server_health import ServerHealth


class TestRead:
    @pytest.mark.parametrize("version", ["0.8.0", "0.8.1.dev3", "0.10.0", "1.0"])
    def test_an_omnia_infer_08_or_newer_is_supported(self, version):
        health = ServerHealth.read({"status": "ok", "version": version})

        assert health.is_infer and health.supported
        assert health.version == version

    @pytest.mark.parametrize(
        "body",
        [
            {"ok": True, "version": "0.6.4"},
            {"ok": True},
            # 0.7 serves what a selection chose: Omnia 0.8's installed models are not its API.
            {"status": "ok", "version": "0.7.6"},
        ],
    )
    def test_an_older_omnia_infer_is_one_but_not_supported(self, body):
        health = ServerHealth.read(body)

        assert health.is_infer and not health.supported

    @pytest.mark.parametrize(
        "body",
        [
            None,
            "",
            [],
            {},
            {"ok": False},
            {"status": "error"},
            {"detail": "x"},
            # A stock OpenAI-compatible server's own generic health (llama.cpp answers
            # exactly this at its open GET /health): status == "ok" alone, with no
            # parseable version, must never read as an omnia-infer (§1 of the review).
            {"status": "ok"},
            {"status": "ok", "version": "dev"},
        ],
    )
    def test_anything_else_is_not_an_omnia_infer(self, body):
        health = ServerHealth.read(body)

        assert not health.is_infer and not health.supported

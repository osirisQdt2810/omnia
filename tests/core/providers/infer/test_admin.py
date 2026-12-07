"""``InferAdmin``: typed ``/admin`` calls, the local-only ``prepare`` guard (D7), and the
0.5-server ``PUT /setup`` fallback for ``pick`` (one release, §2.8)."""

from __future__ import annotations

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.providers.infer.admin import InferAdmin
from omnia.core.providers.infer.client_factory import InferClientFactory
from tests.conftest import FakeHttpClient

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "runtime": "omnia_infer",
}


def _admin(transport, repo=None, http=None):
    return InferAdmin(repo, http, InferClientFactory(transport=transport))


class TestReadOnly:
    def test_machine_decodes_the_typed_report(self, fake_transport):
        answer = {
            "os": "macos",
            "arch": "arm64",
            "python": "3.13.0",
            "cpu": {"cores": 10},
            "ram_mib": 16384,
        }
        transport = fake_transport([(200, answer)])
        report = _admin(transport).machine(_CONFIG)
        assert (report.os, report.cpu.cores) == ("macos", 10)

    def test_models_forwards_every_filter(self, fake_transport):
        listing = {
            "models": [],
            "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
        }
        transport = fake_transport([(200, listing)])
        _admin(transport).models(_CONFIG, kind="stt", mode="gpu", prepared=True)
        _method, url, _body = transport.calls[0]
        assert "kind=stt" in url and "mode=gpu" in url and "prepared=true" in url


class TestPrepareIsLocalOnly:
    """D7: Omnia never prepares an environment on a remote server."""

    def test_refuses_an_endpoint_servedendpoints_does_not_recognise(
        self, fake_transport, config_repo
    ):
        config_repo.add_custom_provider("llm", "elsewhere")
        config_repo.set_provider_fields(
            "llm", "custom:elsewhere", [("base_url", "text", "http://remote:1/v1")]
        )
        transport = fake_transport([])
        with pytest.raises(ProviderError):
            _admin(transport, repo=config_repo).prepare(
                {"base_url": "http://remote:1/v1"}, "qwen3-1.7b", ("gpu",)
            )
        assert transport.calls == []

    def test_a_snapshot_admin_with_no_repo_always_refuses(self, fake_transport):
        transport = fake_transport([])
        with pytest.raises(ProviderError):
            _admin(transport).prepare(_CONFIG, "qwen3-1.7b", ("cpu",))
        assert transport.calls == []

    def test_allows_this_computers_own_runtime(self, fake_transport, config_repo):
        job = {
            "id": "j1",
            "kind": "prepare",
            "target": "qwen3-1.7b",
            "state": "running",
        }
        transport = fake_transport([(202, job)])
        # ``runtime: omnia_infer`` alone is enough for ServedEndpoints to recognise it (an
        # older build's registered endpoint), with no custom provider needed.
        result = _admin(transport, repo=config_repo).prepare(
            _CONFIG, "qwen3-1.7b", ("cpu",)
        )
        assert result.id == "j1"


class TestPick:
    def test_the_typed_path_is_tried_first(self, fake_transport):
        from omnia_infer_client.schemas.admin.selection import (
            ModelChoice,
            SelectionUpdate,
        )

        job = {"id": "j1", "kind": "selection", "target": "", "state": "running"}
        transport = fake_transport([(202, job)])
        update = SelectionUpdate(text=ModelChoice(model="qwen3-4b", mode="gpu"))

        result = _admin(transport).pick(_CONFIG, update)

        assert result.id == "j1"

    def test_falls_back_to_put_setup_on_an_older_server(self, fake_transport):
        from omnia_infer_client.schemas.admin.selection import (
            ModelChoice,
            SelectionUpdate,
        )

        not_found = {"error": {"message": "no such route", "type": "not_found"}}
        transport = fake_transport([(404, not_found)])
        http = FakeHttpClient(json={"job": {"state": "fetching"}})
        update = SelectionUpdate(
            text=ModelChoice(model="qwen3-4b", mode="gpu"),
            stt=(ModelChoice(model="whisper-small.en", mode="cpu"),),
        )

        result = _admin(transport, http=http).pick(_CONFIG, update)

        assert result is None
        method, url, payload, _headers = http.calls[0]
        assert method == "put_json" and url == "http://127.0.0.1:8771/setup"
        assert payload["text"] == {"model": "qwen3-4b", "mode": "gpu"}
        assert payload["stt"] == [{"model": "whisper-small.en", "mode": "cpu"}]
        assert payload["load"] is True

    def test_any_other_failure_is_not_swallowed(self, fake_transport):
        from omnia_infer_client.schemas.admin.selection import SelectionUpdate

        refused = {"error": {"message": "nope", "type": "forbidden"}}
        transport = fake_transport([(403, refused)])
        with pytest.raises(ProviderError, match="nope"):
            _admin(transport).pick(_CONFIG, SelectionUpdate())


class TestOtherWrites:
    def test_remove_model(self, fake_transport):
        job = {"id": "j2", "kind": "remove", "target": "kokoro-82m", "state": "running"}
        transport = fake_transport([(202, job)])
        result = _admin(transport).remove_model(_CONFIG, "kokoro-82m", mode="cpu")
        assert result.id == "j2"

    def test_cancel_job(self, fake_transport):
        job = {"id": "j2", "kind": "remove", "target": "", "state": "cancelled"}
        transport = fake_transport([(200, job)])
        assert _admin(transport).cancel_job(_CONFIG, "j2").state == "cancelled"

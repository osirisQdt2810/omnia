"""``InferAdmin``: typed ``/admin`` calls of omnia-infer 0.8, the local-only ``prepare`` guard
(D7), the card's catalog and the key's scope (``can_manage``), installing and removing a
model's weights, and an older server said plainly."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.admin import (
    InferAdmin,
    InferRefusedError,
    NotInferServerError,
    ServerTooOldError,
)
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from tests.core.intelligence.providers.infer.fake_server import (
    NOT_A_ROUTE,
    FakeInferServer,
    job,
    refusal,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples

_LOCAL = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "runtime": "omnia_infer",
}
_REMOTE = {"base_url": "http://server.example:8000/v1", "api_key": "tok"}

_LISTING = {
    "models": samples.MODELS[:2],
    "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
    "can_manage": True,
}


def _admin(server, repo=None):
    return InferAdmin(repo, factory=InferClientFactory(transport=server, wake=False))


class TestReadOnly:
    def test_machine_decodes_the_typed_report(self):
        server = FakeInferServer({"GET /admin/machine": (200, samples.MACHINE)})

        report = _admin(server).machine(_LOCAL)

        assert (report.os, report.cpu.cores) == ("macos", 10)

    def test_models_forwards_every_filter(self):
        server = FakeInferServer({"GET /admin/models": (200, _LISTING)})

        _admin(server).models(_LOCAL, kind="stt", mode="gpu", prepared=True)

        _method, path, _body = server.calls[-1]
        assert "kind=stt" in path and "mode=gpu" in path and "prepared=true" in path


class TestCatalog:
    """The card's catalog: the supported models, and whether this key may install them."""

    def _server(self, models_answer):
        return FakeInferServer(
            {
                "GET /admin/machine": (200, samples.MACHINE),
                "GET /admin/models": models_answer,
            }
        )

    def test_an_admin_key_may_install(self):
        server = self._server((200, _LISTING))

        caps = _admin(server).catalog(_REMOTE)

        assert caps.can_setup is True
        paths = [c[1] for c in server.calls if c[1].startswith("/admin/models")]
        # One listing, the whole of it: ?prepared=true would drop a runtime with an update
        # out, and the key's scope is the listing's own can_manage (no probe).
        assert len(paths) == 1 and "prepared" not in paths[0]
        assert "diagnostics" not in paths[0]
        assert server.asked("GET", "/admin/selection") == 0

    def test_a_use_only_key_may_only_use(self):
        server = self._server((200, {**_LISTING, "can_manage": False}))

        caps = _admin(server).catalog(_REMOTE)

        assert caps.can_setup is False

    def test_no_engine_name_reaches_the_catalog(self):
        diagnostic = {
            "models": [
                samples.model(
                    "q",
                    "text",
                    "Q",
                    1000,
                    {
                        "cpu": samples.mode(
                            env="prepared", backend={"engine": "llamacpp"}
                        )
                    },
                )
            ],
            "disk": _LISTING["disk"],
        }
        server = self._server((200, diagnostic))

        payload = _admin(server).catalog(_REMOTE).payload()

        assert "llamacpp" not in repr(payload)

    def test_the_keys_card_asks_for_the_engines_to_name_a_downloads_runtime(self):
        server = self._server((200, _LISTING))

        _admin(server).catalog(_REMOTE, engines=True)

        paths = [c[1] for c in server.calls if c[1].startswith("/admin/models")]
        assert paths == ["/admin/models?diagnostics=true"]

    def test_a_use_only_key_refused_the_engines_is_read_plainly(self):
        server = FakeInferServer(
            {
                "GET /admin/machine": (200, samples.MACHINE),
                "GET /admin/models": [
                    (403, refusal("forbidden", "diagnostics needs an admin token")),
                    (200, {**_LISTING, "can_manage": False}),
                ],
            }
        )

        caps = _admin(server).catalog(_REMOTE, engines=True)

        assert caps.can_setup is False
        paths = [c[1] for c in server.calls if c[1].startswith("/admin/models")]
        assert paths == ["/admin/models?diagnostics=true", "/admin/models"]


class TestAnOlderServer:
    """Omnia speaks 0.8 or newer: the version is read from ``/health`` before any ``/admin``."""

    _TOO_OLD = (
        "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer."
    )

    @pytest.mark.parametrize(
        "health",
        [
            {"ok": True, "version": "0.6.4"},
            {"ok": True},
            {"status": "ok", "version": "0.7.6"},
        ],
    )
    def test_it_is_said_plainly_and_its_admin_is_never_asked(self, health):
        server = FakeInferServer({"GET /health": (200, health)})

        with pytest.raises(ServerTooOldError) as raised:
            _admin(server).machine(_REMOTE)

        assert str(raised.value) == self._TOO_OLD
        assert raised.value.args[0].vi == (
            "omnia-infer trên server này đã cũ: Omnia cần omnia-infer 0.8 trở lên."
        )
        assert [c[1] for c in server.calls] == ["/health"]

    @pytest.mark.parametrize("health", [b"", {"status": "ok"}])
    def test_a_server_that_is_not_an_omnia_infer_is_not_one(self, health):
        # A stock OpenAI-compatible server's own generic health (llama.cpp answers exactly
        # {"status": "ok"}, no version) must never read as an outdated omnia-infer.
        server = FakeInferServer({"GET /health": (200, health)})

        with pytest.raises(NotInferServerError):
            _admin(server).machine(_REMOTE)

    def test_a_server_without_health_is_not_one(self):
        server = FakeInferServer({"GET /health": NOT_A_ROUTE})

        with pytest.raises(NotInferServerError):
            _admin(server).machine(_REMOTE)

    def test_an_unreachable_server_is_unreachable_not_another_server(self):
        class _Down(FakeInferServer):
            def request(self, method, url, *, headers, body, timeout):
                raise ProviderError("Network error: refused")

        with pytest.raises(ProviderError) as raised:
            _admin(_Down()).machine(_REMOTE)

        assert not isinstance(raised.value, (NotInferServerError, ServerTooOldError))

    def test_a_5xx_health_is_unreachable_not_another_server(self):
        server = FakeInferServer({"GET /health": (503, {"detail": "starting"})})

        with pytest.raises(ProviderError) as raised:
            _admin(server).machine(_REMOTE)

        assert not isinstance(raised.value, (NotInferServerError, ServerTooOldError))
        assert raised.value.status_code is None
        assert "HTTP 503" in str(raised.value)

    def test_health_is_read_once_per_endpoint(self):
        server = FakeInferServer({"GET /admin/machine": (200, samples.MACHINE)})
        admin = _admin(server)

        admin.machine(_REMOTE)
        admin.machine(_REMOTE)

        assert server.asked("GET", "/health") == 1
        assert server.asked("GET", "/admin/machine") == 2

    def test_a_not_found_is_a_refusal_not_an_old_server(self):
        server = FakeInferServer(
            {"GET /admin/jobs/nope": (404, refusal("not_found", "no job 'nope'"))}
        )

        with pytest.raises(InferRefusedError) as raised:
            _admin(server).job(_REMOTE, "nope")

        assert raised.value.code == "not_found"


class TestPrepareIsLocalOnly:
    """D7, amended by ADR-100: Omnia prepares a remote server only once the learner confirmed
    it on the card."""

    def test_a_confirmed_remote_prepare_is_sent(self):
        server = FakeInferServer(
            {"POST /admin/models/qwen3-1.7b/prepare": (202, job("p1", kind="prepare"))}
        )

        started = _admin(server).prepare(
            _REMOTE, "qwen3-1.7b", ("gpu",), remote_confirmed=True
        )

        assert started.id == "p1"
        assert server.sent("POST", "/admin/models/qwen3-1.7b/prepare") == [
            {"modes": ["gpu"]}
        ]

    def test_the_server_still_decides_who_may_prepare(self):
        server = FakeInferServer(
            {"POST /admin/models/qwen3-1.7b/prepare": (403, refusal("forbidden"))}
        )

        with pytest.raises(InferRefusedError) as raised:
            _admin(server).prepare(
                _REMOTE, "qwen3-1.7b", ("gpu",), remote_confirmed=True
            )

        assert raised.value.code == "forbidden"

    def test_refuses_an_endpoint_servedendpoints_does_not_recognise(self, config_repo):
        config_repo.add_custom_provider("llm", "elsewhere")
        config_repo.set_provider_fields(
            "llm", "custom:elsewhere", [("base_url", "text", "http://remote:1/v1")]
        )
        server = FakeInferServer()

        with pytest.raises(ProviderError):
            _admin(server, repo=config_repo).prepare(
                {"base_url": "http://remote:1/v1"}, "qwen3-1.7b", ("gpu",)
            )

        assert server.calls == []

    def test_a_snapshot_admin_refuses_an_address_no_runtime_serves(self):
        server = FakeInferServer()

        with pytest.raises(ProviderError):
            _admin(server).prepare(_REMOTE, "qwen3-1.7b", ("cpu",))

        assert server.calls == []

    def test_with_no_repo_the_runtimes_waker_knows_its_address(self):
        from omnia.core.system.native_runtimes.wakers import (
            register_runtime_waker,
            unregister_runtime_waker,
        )

        class _Local:
            def wake(self) -> None: ...

            def serves(self, base_url: str) -> bool:
                return base_url == "http://127.0.0.1:8771/v1"

        server = FakeInferServer(
            {"POST /admin/models/q/prepare": (202, job(kind="prepare"))}
        )
        register_runtime_waker("omnia_infer", _Local())
        try:
            local = _admin(server).prepare(
                {"base_url": "http://127.0.0.1:8771/v1", "api_key": "k"}, "q", ("cpu",)
            )
        finally:
            unregister_runtime_waker("omnia_infer")

        assert local.id == "j1"

    def test_allows_this_computers_own_runtime(self, config_repo):
        server = FakeInferServer(
            {
                "POST /admin/models/qwen3-1.7b/prepare": (
                    202,
                    job(kind="prepare", target="qwen3-1.7b"),
                )
            }
        )

        result = _admin(server, repo=config_repo).prepare(
            _LOCAL, "qwen3-1.7b", ("cpu",)
        )

        assert result.id == "j1"
        assert server.sent("POST", "/admin/models/qwen3-1.7b/prepare") == [
            {"modes": ["cpu"]}
        ]


class TestInstall:
    def test_one_post_fetch_for_the_mode(self):
        server = FakeInferServer(
            {"POST /admin/models/qwen3-4b/fetch": (202, job(target="qwen3-4b"))}
        )

        result = _admin(server).install(_LOCAL, "qwen3-4b", "gpu")

        assert result.id == "j1" and result.kind == "fetch"
        assert server.sent("POST", "/admin/models/qwen3-4b/fetch") == [{"mode": "gpu"}]

    def test_not_prepared_here_says_to_download_again(self, config_repo):
        server = FakeInferServer(
            {
                "POST /admin/models/qwen3-4b/fetch": (
                    409,
                    refusal("model_not_prepared", "x", model="qwen3-4b", mode="gpu"),
                )
            }
        )

        with pytest.raises(InferRefusedError) as raised:
            _admin(server, repo=config_repo).install(_LOCAL, "qwen3-4b", "gpu")

        assert raised.value.code == "model_not_prepared"
        assert str(raised.value) == (
            "qwen3-4b's runtime is not on this computer yet: press its Download again in "
            "AI settings → 🔑 Keys (it prepares the runtime first)."
        )

    def test_not_prepared_there_points_to_the_operator(self, config_repo):
        server = FakeInferServer(
            {
                "POST /admin/models/qwen3-4b/fetch": (
                    409,
                    refusal("model_not_prepared", "x", model="qwen3-4b"),
                )
            }
        )

        with pytest.raises(InferRefusedError) as raised:
            _admin(server, repo=config_repo).install(_REMOTE, "qwen3-4b", "gpu")

        assert "its operator prepares models on the server" in str(raised.value)

    def test_any_other_refusal_is_said_in_omnias_words(self):
        server = FakeInferServer(
            {"POST /admin/models/q/fetch": (403, refusal("forbidden", "nope"))}
        )

        with pytest.raises(InferRefusedError, match="installed models only"):
            _admin(server).install(_LOCAL, "q", "cpu")


class TestRemoveWeights:
    def test_one_delete_of_its_weights_for_every_mode(self):
        server = FakeInferServer(
            {
                "DELETE /admin/models/qwen3-4b": (
                    202,
                    job(kind="remove", target="qwen3-4b", state="done", freed_mib=2500),
                )
            }
        )

        result = _admin(server).remove_weights(_LOCAL, "qwen3-4b")

        assert result.kind == "remove" and result.freed_mib == 2500
        ((_method, path, _body),) = [c for c in server.calls if c[0] == "DELETE"]
        assert "part=weights" in path and "mode=" not in path


class TestSettingsAndStop:
    _SETTINGS = {
        "idle": {"minutes": 30, "by_device": {"gpu": 10}},
        "queue": {"depth": 4, "timeout_seconds": 60},
    }

    def test_the_gpus_idle_timeout_keeps_every_other_setting(self):
        server = FakeInferServer(
            {
                "GET /admin/settings": (200, self._SETTINGS),
                "PUT /admin/settings": (200, self._SETTINGS),
            }
        )

        _admin(server).set_idle_timeout(_REMOTE, 45, "gpu")

        (body,) = server.sent("PUT", "/admin/settings")
        assert body["idle"] == {"minutes": 30, "by_device": {"gpu": 45.0}}
        assert body["queue"] == {"depth": 4, "timeout_seconds": 60}

    def test_every_device(self):
        server = FakeInferServer(
            {
                "GET /admin/settings": (200, self._SETTINGS),
                "PUT /admin/settings": (200, self._SETTINGS),
            }
        )

        _admin(server).set_idle_timeout(_REMOTE, 5)

        (body,) = server.sent("PUT", "/admin/settings")
        assert body["idle"]["minutes"] == 5.0

    def test_stop_names_the_gpu(self):
        server = FakeInferServer({"POST /admin/stop": (200, {"stopped": True})})

        _admin(server).stop(_REMOTE, "gpu")

        assert server.sent("POST", "/admin/stop") == [{"device": "gpu"}]


class TestOtherWrites:
    def test_remove_model(self):
        server = FakeInferServer(
            {"DELETE /admin/models/kokoro-82m": (202, job("j2", "remove"))}
        )

        result = _admin(server).remove_model(_LOCAL, "kokoro-82m", mode="cpu")

        assert result.id == "j2"
        assert "part=all" in server.calls[-1][1] and "mode=cpu" in server.calls[-1][1]

    def test_cancel_job(self):
        server = FakeInferServer(
            {"DELETE /admin/jobs/j2": (200, job("j2", "remove", "cancelled"))}
        )

        assert _admin(server).cancel_job(_LOCAL, "j2").state == "cancelled"

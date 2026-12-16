"""The [Remove] on an installed model's row (``ModelRemovalController``): what removing it from
the row's mode frees and keeps, who uses the model when it leaves every mode, then its removal
and every place falling back (a fake omnia-infer behind the client's ``Transport``; a real
repository over the bundled templates)."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.intelligence.providers.presets import AI_PRESETS_SECTION, AIChoice
from tests.core.intelligence.providers.infer.fake_server import (
    FakeInferServer,
    job,
    refusal,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

_MODEL = "whisper-small.en"


def _listing(gpu: bool = False) -> dict:
    """The server's ``?diagnostics=true`` listing: the model installed on the CPU (and on the
    GPU too when ``gpu``, the same engine and files, as on a CUDA box)."""
    installed = {
        "env": "prepared",
        "env_mib": 120,
        "weights": "present",
        "weights_mib": 480,
        "backend": {"engine": "faster_whisper"},
    }
    modes = {"cpu": samples.mode(**installed)}
    if gpu:
        modes["gpu"] = samples.mode(**installed)
    return {
        "models": [
            samples.model(
                _MODEL, "stt", "Whisper small.en", 480, modes, installed_mib=480
            )
        ],
        "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
        "can_manage": True,
    }


@pytest.fixture
def removal(config_repo, monkeypatch):
    from omnia.core.intelligence.providers.infer import InferAdmin, InferClientFactory
    from omnia.core.system import anki_compat
    from omnia.gui.intelligence.settings.controllers.installs import (
        ModelRemovalController,
    )

    def run_now(fn, on_success=None, on_failure=None, label="", uses_collection=True):
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_now)
    provider = config_repo.add_custom_provider("llm", "gpu")
    config_repo.set_provider_fields(
        "llm",
        provider,
        [
            ("base_url", "text", "https://gpu.example/v1"),
            ("api_key", "secret", "use"),
            ("stt_model", "text", _MODEL),
            ("stt_mode", "text", "cpu"),
        ],
    )
    server = FakeInferServer(
        {
            "GET /admin/models": (200, _listing()),
            "DELETE /admin/models/whisper-small.en": (
                202,
                job("r1", "remove", target=_MODEL, state="running"),
            ),
            "GET /admin/jobs/r1": (
                200,
                job("r1", "remove", target=_MODEL, state="done", freed_mib=480),
            ),
        }
    )
    evals: list[str] = []
    ctx = types.SimpleNamespace(
        repo=config_repo,
        eval_js=evals.append,
        friendly=lambda exc, prefix: f"{prefix}: {exc}",
    )
    slept: list[float] = []

    def admin():
        factory = InferClientFactory(transport=server, wake=False)
        return InferAdmin(config_repo, factory=factory)

    controller = ModelRemovalController(
        ctx,  # type: ignore[arg-type]
        components=lambda: [],
        admin=admin,  # type: ignore[arg-type]
        sleep=slept.append,
    )
    return types.SimpleNamespace(
        controller=controller,
        ctx=ctx,
        admin=admin,
        repo=config_repo,
        provider=provider,
        server=server,
        evals=evals,
        slept=slept,
    )


def _pushed(evals: list[str], hook: str = "__snEndpointRemoved") -> dict:
    found = [e for e in evals if e.startswith(f"window.{hook}(")]
    assert found, f"nothing was pushed to {hook}"
    args = found[-1][len(f"window.{hook}(") : -2]
    provider, payload = json.loads(f"[{args}]")
    return {"provider": provider, **payload}


def _preview(removal, controller=None, mode: str = "cpu") -> dict:
    (controller or removal.controller).on_endpoint_remove_preview(
        {"provider": removal.provider, "model": _MODEL, "mode": mode}
    )
    return _pushed(removal.evals, "__snEndpointRemovePreview")


def _remove(removal, controller=None, mode: str = "cpu") -> None:
    (controller or removal.controller).on_endpoint_remove(
        {"provider": removal.provider, "model": _MODEL, "mode": mode}
    )


class TestThePreview:
    def test_it_says_what_goes_and_every_place_and_what_each_becomes(self, removal):
        removal.repo.set_ai_choice(
            "assistant", "stt", AIChoice(removal.provider, _MODEL)
        )

        preview = _preview(removal)

        assert preview == {
            "provider": removal.provider,
            "model": _MODEL,
            "mode": "cpu",
            "possible": True,
            "question": "Frees 600 MB: the model 480 MB + its runtime 120 MB (no other "
            "installed model uses it).",
            "places": [
                {"label": "🔑 Keys · gpu · Speech recognition", "after": "(not set)"},
                {
                    "label": "Omnia Assistant · Speech recognition",
                    "after": "Omnia’s default",
                },
            ],
            "more": 0,
        }
        # It asks the server only what is installed, with each mode's engine.
        assert [
            c[:2] for c in removal.server.calls if c[0] != "GET" or "health" not in c[1]
        ] == [("GET", "/admin/models?diagnostics=true")]

    def test_a_model_staying_in_another_mode_lists_no_place(self, removal):
        removal.server.routes["GET /admin/models"] = (200, _listing(gpu=True))

        preview = _preview(removal, mode="gpu")

        assert preview["places"] == [] and preview["possible"] is True
        assert preview["question"] == (
            "Its files stay: the CPU still uses them. Nothing is freed on disk."
        )

    def test_a_mode_it_is_not_installed_in_says_so(self, removal):
        preview = _preview(removal, mode="gpu")

        assert "not installed in this mode" in preview["error"]

    def test_it_names_at_most_eight_and_counts_the_rest(self, removal):
        from omnia.gui.intelligence.settings.controllers.installs import removal as mod

        many = [
            types.SimpleNamespace(
                label=f"place {n}", after="(not set)", choice=AIChoice()
            )
            for n in range(11)
        ]
        removal.controller._usages = lambda: types.SimpleNamespace(
            places=lambda provider, model: many
        )

        preview = _preview(removal)

        assert len(preview["places"]) == mod.SHOWN == 8
        assert preview["more"] == 3


class TestTheRemoval:
    def test_its_last_mode_takes_files_and_runtime_and_every_place_falls_back(
        self, removal
    ):
        removal.repo.set_active_stt(removal.provider, model=_MODEL, mode="cpu")
        removal.repo.set_ai_choice(
            "assistant", "stt", AIChoice(removal.provider, _MODEL)
        )

        _remove(removal)

        ((_method, path, _body),) = [
            c for c in removal.server.calls if c[0] == "DELETE"
        ]
        assert "part=all" in path and "mode=" not in path
        assert removal.slept  # it waited for the server's job
        assert _pushed(removal.evals) == {
            "provider": removal.provider,
            "model": _MODEL,
            "freed": "480 MB",
            "fell_back": 3,
        }
        card = removal.repo.llm_settings().subsection(removal.provider)
        assert (card.stt_model, card.stt_mode) == ("", "")
        assert removal.repo.stt_settings().endpoint_model == ""
        assert removal.repo.raw_section(AI_PRESETS_SECTION)["assistant"]["stt"] == {
            "provider": "",
            "model": "",
        }

    def test_one_mode_of_two_drops_only_that_modes_runtime_and_keeps_the_places(
        self, removal
    ):
        removal.server.routes["GET /admin/models"] = (200, _listing(gpu=True))

        _remove(removal, mode="gpu")

        ((_method, path, _body),) = [
            c for c in removal.server.calls if c[0] == "DELETE"
        ]
        assert "part=env" in path and "mode=gpu" in path
        assert _pushed(removal.evals)["fell_back"] == 0
        card = removal.repo.llm_settings().subsection(removal.provider)
        assert card.stt_model == _MODEL

    def test_a_mode_that_cannot_go_alone_is_never_sent(self, removal):
        listing = _listing(gpu=True)
        listing["models"].append(
            samples.model(
                "whisper-base.en",
                "stt",
                "Whisper base.en",
                145,
                {
                    "gpu": samples.mode(
                        env="prepared",
                        weights="present",
                        backend={"engine": "faster_whisper"},
                    )
                },
            )
        )
        removal.server.routes["GET /admin/models"] = (200, listing)

        _remove(removal, mode="gpu")

        assert not [c for c in removal.server.calls if c[0] == "DELETE"]
        assert "cannot be removed on its own" in _pushed(removal.evals)["error"]

    def test_it_is_asked_with_the_cards_api_key(self, removal):
        server = removal.server

        _remove(removal)

        headers = [
            h
            for h, c in zip(server.headers, server.calls, strict=True)
            if c[0] == "DELETE"
        ]
        assert headers[0]["Authorization"] == "Bearer use"

    def test_a_refusal_changes_no_setting(self, removal):
        removal.server.routes["DELETE /admin/models/whisper-small.en"] = (
            403,
            refusal("forbidden", "admin only"),
        )

        _remove(removal)

        assert (
            "This key can use installed models only" in _pushed(removal.evals)["error"]
        )
        card = removal.repo.llm_settings().subsection(removal.provider)
        assert card.stt_model == _MODEL

    def test_a_removal_that_failed_on_the_server_changes_no_setting(self, removal):
        removal.server.routes["GET /admin/jobs/r1"] = (
            200,
            job("r1", "remove", state="failed", error_code="engine_error"),
        )

        _remove(removal)

        assert _pushed(removal.evals)["error"].startswith("The model stopped")
        card = removal.repo.llm_settings().subsection(removal.provider)
        assert card.stt_model == _MODEL

    def test_a_request_with_no_model_is_refused_unsent(self, removal):
        removal.controller.on_endpoint_remove({"provider": removal.provider})

        assert removal.server.calls == []
        assert _pushed(removal.evals)["error"] == (
            "The server did not accept the request."
        )


class TestTheComponentsAsked:
    @pytest.fixture
    def registered(self, monkeypatch):
        """One registered component that counts how often it is built."""
        from omnia.core import registry

        built: list[object] = []

        class _Counted:
            id = "counted"
            name = "Counted"

            def __init__(self) -> None:
                built.append(self)

            def model_places(self, repo):
                return []

            def without_model(self, repo, place):  # pragma: no cover - has no places
                pass

        monkeypatch.setattr(registry, "get_registered", lambda: {"counted": _Counted})
        return built

    def test_without_the_manager_each_component_is_built_once(
        self, removal, registered
    ):
        from omnia.gui.intelligence.settings.controllers.installs import (
            ModelRemovalController,
        )

        controller = ModelRemovalController(
            removal.ctx, admin=removal.admin, sleep=removal.slept.append
        )
        _preview(removal, controller)
        _preview(removal, controller)
        _remove(removal, controller)

        assert len(registered) == 1
        assert _pushed(removal.evals)["fell_back"] == 1  # the card's own row

    def test_the_managers_components_are_used_and_none_is_built(
        self, removal, registered
    ):
        from omnia.gui.intelligence.settings.controllers.installs import (
            ModelRemovalController,
        )

        asked_for: list[int] = []
        controller = ModelRemovalController(
            removal.ctx,
            components=lambda: asked_for.append(1) or [],
            admin=removal.admin,
            sleep=removal.slept.append,
        )

        _preview(removal, controller)

        assert asked_for == [1]
        assert registered == []

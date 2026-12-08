"""What an endpoint serves for a kind, asked of the endpoint (a fake HTTP client, no network)."""

from __future__ import annotations

import json
from urllib.parse import urlsplit

import pytest

from omnia.core.components.config.models import LLMSettings
from omnia.core.intelligence.providers.endpoints.model_listing import (
    EndpointModelLister,
)
from omnia.core.intelligence.providers.errors import ProviderError
from tests.core.system.native_runtimes.omnia_infer.report import samples


class _Http:
    """Answers each path (``/admin/models``, ``/v1/models``…) from a table; counts what was
    asked. A path it has no answer for is a 404, as a server without that route answers.
    """

    def __init__(self, answers: dict[str, object]) -> None:
        self.answers = answers
        self.asked: list[tuple[str, dict]] = []

    def _answer(self, url, headers):
        self.asked.append((url, headers or {}))
        path = urlsplit(url).path
        for suffix, answer in self.answers.items():
            if path.endswith(suffix):
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise ProviderError(
            f"HTTP 404 from {url}", status_code=404, body=b'{"detail": "Not Found"}'
        )

    def get_json(self, url, *, params=None, headers=None):
        return self._answer(url, headers)

    def get_bytes(self, url, *, params=None, headers=None):
        return json.dumps(self._answer(url, headers)).encode("utf-8")

    def count(self, path: str) -> int:
        return sum(1 for url, _ in self.asked if urlsplit(url).path.endswith(path))


def _llm(**endpoint) -> LLMSettings:
    return LLMSettings.parse_obj(
        {
            "custom": {
                "gpu": {
                    "base_url": "https://gpu.example/v1",
                    "api_key": "use",
                    **endpoint,
                }
            }
        }
    )


def _lister(http: _Http, **endpoint) -> EndpointModelLister:
    return EndpointModelLister(_llm(**endpoint), http=lambda: http)  # type: ignore[arg-type,return-value]


def _prepared(model_id: str, kind: str, size: int = 0, **modes: dict) -> dict:
    """A model the server prepared in ``modes`` (``cpu=samples.mode(...)``…)."""
    return samples.model(model_id, kind, model_id, size, modes)


def _catalog(models, selection=None, machine=None) -> dict[str, object]:
    """omnia-infer 0.7's answers: the machine, its prepared models, what it serves."""
    return {
        "/health": samples.HEALTH,
        "/admin/machine": machine or samples.MACHINE,
        "/admin/models": {
            "models": models,
            "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
        },
        "/admin/selection": selection if selection is not None else {},
    }


_READY = {"env": "prepared", "weights": "present"}
_MISSING = {"env": "prepared", "weights": "absent"}

#: Text on the GPU, two speech models: one served on the GPU, one Ready on the CPU.
_CAPABILITIES = _catalog(
    [
        _prepared(
            "qwen3",
            "text",
            cpu=samples.mode(**_MISSING),
            gpu=samples.mode(**_MISSING),
        ),
        _prepared(
            "whisper-small.en",
            "stt",
            cpu=samples.mode(**_READY, recommended=True),
        ),
        _prepared(
            "whisper-large-v3-turbo",
            "stt",
            gpu=samples.mode(**_READY, recommended=True),
        ),
    ],
    {
        "text": {"model": "qwen3", "mode": "gpu"},
        "stt": [{"model": "whisper-large-v3-turbo", "mode": "gpu"}],
    },
)


@pytest.fixture(autouse=True)
def _fresh_cache():
    EndpointModelLister.forget()
    yield
    EndpointModelLister.forget()


class TestOmniaInfer:
    def test_its_prepared_models_for_the_kind_served_first_marked_ready(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "stt")

        assert found.models == (
            ("whisper-small.en", "whisper-small.en · CPU · Ready · recommended"),
            (
                "whisper-large-v3-turbo",
                "whisper-large-v3-turbo · GPU · served · Ready · recommended",
            ),
        )
        assert not str(found.error)

    def test_a_model_too_slow_for_the_cpu_says_so(self):
        answers = _catalog(
            [
                _prepared(
                    "gemma", "text", 900, cpu=samples.mode(**_MISSING, viable=False)
                )
            ]
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        assert found.models == (
            ("gemma", "gemma · CPU · Downloads 900 MB · not recommended on CPU (slow)"),
        )

    def test_a_missing_model_says_what_its_pick_downloads(self):
        answers = _catalog(
            [
                _prepared(
                    "qwen3",
                    "text",
                    2500,
                    cpu=samples.mode(**_MISSING, weights_mib=2500),
                )
            ]
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        assert found.models == (("qwen3", "qwen3 · CPU · Downloads 2.5 GB"),)

    def test_a_model_not_prepared_is_not_offered(self):
        answers = _catalog(
            [_prepared("qwen3", "text", cpu=samples.mode(env="not_prepared"))]
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        # Not prepared anywhere: the server lists no text model to pick; the listing has none.
        assert found.models == ()

    def test_nothing_of_the_kind_prepared_or_served_says_so(self):
        answers = {
            **_catalog(
                [_prepared("w", "stt", cpu=samples.mode("blocked", env="prepared"))]
            ),
            # A hand-configured model the server serves would still be listed here.
            "/v1/models": {"data": []},
        }

        found = _lister(_Http(answers)).fetch("custom:gpu", "stt")

        assert found.models == ()
        assert "lists no speech-recognition model" in str(found.error)

    def test_a_use_only_key_with_nothing_served_gets_no_hint_to_pick(self):
        refused = ProviderError(
            "HTTP 403 from x",
            status_code=403,
            body=b'{"error": {"message": "admin only", "code": "forbidden"}}',
        )

        class _UseOnly(_Http):
            def _answer(self, url, headers):
                if "diagnostics=true" in url:
                    raise refused
                return super()._answer(url, headers)

        answers = _catalog(
            [_prepared("w", "stt", cpu=samples.mode(**_READY))], selection={}
        )

        found = _lister(_UseOnly(answers)).fetch("custom:gpu", "stt")

        assert found.models == () and not str(found.hint)

    def test_a_use_only_key_lists_only_what_is_served(self):
        http = _Http(_CAPABILITIES)
        refused = ProviderError(
            "HTTP 403 from x",
            status_code=403,
            body=b'{"error": {"message": "admin only", "code": "forbidden"}}',
        )

        class _UseOnly(_Http):
            def _answer(self, url, headers):
                if "diagnostics=true" in url:
                    self.asked.append((url, headers or {}))
                    raise refused
                return super()._answer(url, headers)

        http = _UseOnly(_CAPABILITIES)

        found = _lister(http).fetch("custom:gpu", "stt")

        assert [value for value, _ in found.models] == ["whisper-large-v3-turbo"]
        assert found.payload()["can_setup"] is False

    def test_it_asks_with_the_admin_key_when_there_is_one(self):
        http = _Http(_CAPABILITIES)

        _lister(http, admin_token="adm").fetch("custom:gpu", "text")

        admin = [headers for url, headers in http.asked if "/admin/" in url]
        assert admin[0]["Authorization"] == "Bearer adm"

    def test_the_listing_is_asked_with_the_key_it_is_used_with(self):
        http = _Http({"/v1/models": {"data": [{"id": "sdxl", "kind": "image"}]}})

        _lister(http, admin_token="adm").fetch("custom:gpu", "image")

        assert http.asked[-1][1] == {"Authorization": "Bearer use"}

    def test_a_refused_admin_key_still_lists_with_the_endpoints_key(self):
        class _Picky(_Http):
            def _answer(self, url, headers):
                if (headers or {}).get("Authorization") == "Bearer stale":
                    self.asked.append((url, headers))
                    raise ProviderError(f"HTTP 401 from {url}: {{}}", status_code=401)
                return super()._answer(url, headers)

        http = _Picky(_CAPABILITIES)

        found = _lister(http, admin_token="stale").fetch("custom:gpu", "text")

        assert found.models and not str(found.error)
        assert http.asked[-1][1]["Authorization"] == "Bearer use"

    def test_an_omnia_infer_older_than_0_7_is_said(self):
        http = _Http({**_CAPABILITIES, "/health": {"ok": True, "version": "0.6.4"}})

        found = _lister(http).fetch("custom:gpu", "text")

        assert found.models == ()
        assert str(found.error) == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.7 or newer."
        )
        assert http.count("/admin/machine") == 0  # nothing of its /admin is asked
        assert http.count("/v1/models") == 0  # no fallback listing


class TestNoEngineNames:
    """D6: a picker never names the engine behind a model, even when the admin probe's
    diagnostics listing carries one."""

    def test_no_picker_string_names_an_engine(self):
        backend = {"engine": "llamacpp", "variant": "cuda"}
        answers = _catalog(
            [
                _prepared(
                    "qwen3",
                    "text",
                    cpu=samples.mode(**_READY, backend=backend),
                    gpu=samples.mode(**_MISSING, backend={"engine": "vllm"}),
                )
            ]
        )

        payload = _lister(_Http(answers)).fetch("custom:gpu", "text").payload()

        text = json.dumps(payload).lower()
        assert not [name for name in ("llamacpp", "vllm", "cuda") if name in text]


class TestAnOpenAiListing:
    def test_a_voice_the_server_labels_goes_to_the_voice_picker(self):
        listing = {"data": [{"id": "my-speaker", "kind": "tts"}, {"id": "q"}]}
        http = _Http({"/v1/models": listing})

        assert _lister(http).fetch("custom:gpu", "tts").models == (
            ("my-speaker", "my-speaker"),
        )
        assert _lister(http).fetch("custom:gpu", "text").models == (("q", "q"),)

    def test_a_server_that_names_kinds_is_filtered_by_them(self):
        listing = {
            "data": [
                {"id": "qwen", "kind": "text"},
                {"id": "sdxl-turbo", "kind": "image"},
                {"id": "w", "kind": "stt"},
            ]
        }

        found = _lister(_Http({"/v1/models": listing})).fetch("custom:gpu", "image")

        assert found.models == (("sdxl-turbo", "sdxl-turbo"),)

    def test_a_server_that_names_no_kind_is_guessed_from_the_ids(self):
        listing = {
            "data": [
                {"id": "llama3.1:8b"},
                {"id": "Systran/faster-whisper-small"},
                {"id": "kokoro"},
            ]
        }
        http = _Http({"/v1/models": listing})

        assert _lister(http).fetch("custom:gpu", "stt").models == (
            ("Systran/faster-whisper-small", "Systran/faster-whisper-small"),
        )
        assert _lister(http).fetch("custom:gpu", "text").models == (
            ("llama3.1:8b", "llama3.1:8b"),
        )
        assert _lister(http).fetch("custom:gpu", "tts").models == (
            ("kokoro", "kokoro"),
        )

    def test_a_server_naming_some_kinds_still_has_the_others_guessed(self):
        # It labels its image model but calls its Whisper "audio", which reads as text.
        listing = {
            "data": [
                {"id": "sdxl-turbo", "kind": "image"},
                {"id": "whisper-large-v3", "kind": "audio"},
                {"id": "qwen", "kind": "text"},
            ]
        }
        http = _Http({"/v1/models": listing})

        assert _lister(http).fetch("custom:gpu", "stt").models == (
            ("whisper-large-v3", "whisper-large-v3"),
        )
        assert _lister(http).fetch("custom:gpu", "text").models == (("qwen", "qwen"),)

    def test_a_model_the_server_labels_text_is_never_guessed_away(self):
        listing = {"data": [{"id": "hermes-3-voice", "kind": "text"}]}

        found = _lister(_Http({"/v1/models": listing})).fetch("custom:gpu", "text")

        assert found.models == (("hermes-3-voice", "hermes-3-voice"),)

    def test_a_kind_omnia_infer_does_not_offer_comes_from_its_listing(self):
        listing = {"data": [{"id": "sdxl-turbo", "kind": "image"}]}
        http = _Http({**_CAPABILITIES, "/v1/models": listing})

        found = _lister(http).fetch("custom:gpu", "image")

        assert found.models == (("sdxl-turbo", "sdxl-turbo"),)


class TestFailures:
    def test_an_unreachable_endpoint_says_why(self):
        http = _Http({"/health": ProviderError("Network error: refused")})

        found = _lister(http).fetch("custom:gpu", "stt")

        assert found.models == ()
        assert "Network error: refused" in str(found.error)

    def test_a_server_refusing_the_probe_is_still_listed(self):
        http = _Http(
            {
                "/admin/machine": ProviderError("HTTP 405 from x: {}", status_code=405),
                "/v1/models": {"data": [{"id": "qwen"}]},
            }
        )

        found = _lister(http).fetch("custom:gpu", "text")

        assert found.models == (("qwen", "qwen"),)

    def test_a_stock_servers_generic_health_is_still_listed(self):
        # llama.cpp's own GET /health answers exactly {"status": "ok"}, no version: that must
        # never read as an outdated omnia-infer (ServerTooOldError, listed from nowhere) —
        # NotInferServerError instead, falling through to the plain OpenAI listing.
        http = _Http(
            {
                "/health": {"status": "ok"},
                "/v1/models": {"data": [{"id": "llama-3"}]},
            }
        )

        found = _lister(http).fetch("custom:gpu", "text")

        assert found.models == (("llama-3", "llama-3"),)
        assert not found.error

    def test_an_unreachable_server_is_asked_once(self):
        http = _Http({"/health": ProviderError("Network error: timed out")})

        _lister(http).fetch("custom:gpu", "text")

        assert len(http.asked) == 1

    def test_an_endpoint_with_no_address_says_where_to_set_it(self):
        found = _lister(_Http({}), base_url="").fetch("custom:gpu", "stt")

        assert "Base URL" in str(found.error)

    def test_the_payload_is_the_pickers_shape(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "text")

        payload = found.payload()
        assert payload["models"][0]["value"] == "qwen3"
        assert payload["error"] == "" and payload["hint"] == ""
        json.dumps(payload)

    def test_a_catalogs_facts_and_mode_come_apart_for_the_menu(self):
        # The cascading menu draws where a model runs as a badge and a warning in its own
        # colour; the one-line label keeps them for a select.
        answers = _catalog(
            [
                _prepared(
                    "qwen3", "text", cpu=samples.mode(**_READY, recommended=True)
                ),
                _prepared(
                    "gemma",
                    "text",
                    cpu=samples.mode(**_MISSING, weights_mib=900, viable=False),
                ),
            ],
            {"text": {"model": "qwen3", "mode": "cpu"}},
        )

        payload = _lister(_Http(answers)).fetch("custom:gpu", "text").payload()

        assert payload["models"] == [
            {
                "value": "qwen3",
                "label": "qwen3 · CPU · served · Ready · recommended",
                "name": "qwen3",
                "runs_on": "CPU",
                "note": "served · Ready · recommended",
                "warn": "",
                "mode": "cpu",
                "served": True,
            },
            {
                "value": "gemma",
                "label": "gemma · CPU · Downloads 900 MB · not recommended on CPU (slow)",
                "name": "gemma",
                "runs_on": "CPU",
                "note": "Downloads 900 MB",
                "warn": "not recommended on CPU (slow)",
                "mode": "cpu",
                "served": False,
            },
        ]
        assert payload["can_setup"] is True
        assert [(m["id"], m["supported"]) for m in payload["modes"]] == [
            ("cpu", True),
            ("gpu", True),
        ]

    def test_a_plain_listing_says_no_mode_and_no_facts(self):
        listing = {"data": [{"id": "qwen"}]}

        payload = (
            _lister(_Http({"/v1/models": listing}))
            .fetch("custom:gpu", "text")
            .payload()
        )

        assert payload["mode"] == ""
        assert payload["models"] == [{"value": "qwen", "label": "qwen", "name": "qwen"}]
        assert "modes" not in payload  # a plain listing has no modes


#: Text on the GPU, speech on the CPU, the GPU unsupported on this machine.
_PER_MODEL = _catalog(
    [
        _prepared(
            "qwen3", "text", cpu=samples.mode(**_READY), gpu=samples.mode(**_READY)
        ),
        _prepared("gemma", "text", cpu=samples.mode(**_MISSING, recommended=True)),
        _prepared("whisper-small.en", "stt", cpu=samples.mode(**_READY)),
    ],
    {
        "text": {"model": "qwen3", "mode": "gpu"},
        "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
    },
    {
        **samples.MACHINE,
        "mode_support": {
            "cpu": {"supported": True},
            "gpu": {"supported": False, "reason_code": "no_gpu", "reason": "no GPU"},
        },
    },
)


class TestEachModeItsOwnList:
    """An omnia-infer answers every mode's models, each saying its mode (ADR-067)."""

    def test_every_mode_is_listed_cpu_first_served_then_recommended(self):
        payload = _lister(_Http(_PER_MODEL)).fetch("custom:gpu", "text").payload()

        assert [(m["mode"], m["value"], m["served"]) for m in payload["models"]] == [
            ("cpu", "gemma", False),  # recommended first: nothing is served on the CPU
            ("cpu", "qwen3", False),
            ("gpu", "qwen3", True),
        ]
        assert payload["models"][1]["note"] == "Ready"
        assert payload["models"][0]["note"] == "Downloads 0 MB · recommended"

    def test_a_mode_it_cannot_run_comes_with_its_reason(self):
        payload = _lister(_Http(_PER_MODEL)).fetch("custom:gpu", "stt").payload()

        assert payload["modes"] == [
            {"id": "cpu", "label": "CPU", "supported": True, "reason": ""},
            {
                "id": "gpu",
                "label": "GPU",
                "supported": False,
                "reason": "No GPU was found.",
            },
        ]
        assert payload["can_setup"] is True


class TestTheCache:
    def test_a_second_ask_is_answered_from_memory_until_a_refresh(self):
        http = _Http(_CAPABILITIES)
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "stt")
        assert http.count("/admin/machine") == 1

        lister.fetch("custom:gpu", "stt", refresh=True)
        assert http.count("/admin/machine") == 2

    def test_each_kind_is_kept_apart(self):
        http = _Http(_CAPABILITIES)
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "text")

        assert http.count("/admin/machine") == 2


class TestWhatIsKept:
    def test_an_answer_asked_before_a_forget_is_not_kept(self):
        class _Slow(_Http):
            def _answer(self, url, headers):
                EndpointModelLister.forget()  # a job ended while this was on its way
                return super()._answer(url, headers)

        http = _Slow(_CAPABILITIES)
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "stt")

        assert http.count("/admin/machine") == 2

    def test_a_failure_is_asked_again_next_time(self):
        http = _Http({"/health": ProviderError("refused")})
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        http.answers = _CAPABILITIES
        found = lister.fetch("custom:gpu", "stt")

        assert found.models and http.count("/health") == 2

    def test_a_corrected_key_asks_anew(self):
        http = _Http(_CAPABILITIES)

        _lister(http, api_key="wrong").fetch("custom:gpu", "stt")
        _lister(http, api_key="right").fetch("custom:gpu", "stt")

        assert http.count("/admin/machine") == 2


class TestThisComputersRuntime:
    def test_a_failure_says_opening_the_list_again_starts_it(self):
        from omnia.core.system.native_runtimes import wakers

        class _Waker:
            def wake(self) -> None: ...

        wakers.register_runtime_waker("omnia_infer", _Waker())
        try:
            http = _Http({"/admin/machine": ProviderError("connection refused")})
            found = _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert "open the list again to start it" in str(found.hint)

    def test_an_endpoint_at_its_address_is_it_too(self):
        # ADR-068: the learner's endpoint carries no `runtime` mark; its address says.
        from omnia.core.system.native_runtimes import wakers

        woken: list[str] = []

        class _Serving:
            def wake(self) -> None:
                woken.append("wake")

            def serves(self, base_url: str) -> bool:
                return base_url == "http://127.0.0.1:8771/v1"

        wakers.register_runtime_waker("omnia_infer", _Serving())
        try:
            http = _Http(_CAPABILITIES)
            found = _lister(http, base_url="http://127.0.0.1:8771/v1").fetch(
                "custom:gpu", "stt", refresh=True
            )
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert woken == ["wake"] and found.models

    def test_with_no_waker_a_failure_promises_no_start(self):
        http = _Http({"/admin/machine": ProviderError("connection refused")})

        found = _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")

        assert "start it" not in str(found.hint)

    def test_a_fresh_ask_wakes_it_first(self):
        from omnia.core.system.native_runtimes import wakers

        woken: list[int] = []

        class _Waker:
            def wake(self) -> None:
                woken.append(1)

        wakers.register_runtime_waker("omnia_infer", _Waker())
        try:
            http = _Http(_CAPABILITIES)
            found = _lister(http, runtime="omnia_infer").fetch(
                "custom:gpu", "stt", refresh=True
            )
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert woken == [1] and found.models

    def test_drawing_a_picker_never_wakes_it(self):
        from omnia.core.system.native_runtimes import wakers

        class _Refuse:
            def wake(self) -> None:
                raise AssertionError("nothing may start it")

        wakers.register_runtime_waker("omnia_infer", _Refuse())
        try:
            http = _Http(_CAPABILITIES)
            _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

    def test_a_stopped_runtime_says_press_restart(self):
        from omnia.core.system.native_runtimes import wakers

        class _Stopped:
            def wake(self) -> None:
                raise ProviderError("omnia-infer is stopped — press Restart")

        wakers.register_runtime_waker("omnia_infer", _Stopped())
        try:
            found = _lister(_Http({}), runtime="omnia_infer").fetch(
                "custom:gpu", "stt", refresh=True
            )
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert "press Restart" in str(found.error)

"""What an endpoint serves for a kind, asked of the endpoint (a fake HTTP client, no network)."""

from __future__ import annotations

import json

import pytest

from omnia.core.config.models import LLMSettings
from omnia.core.providers.endpoints.model_listing import EndpointModelLister
from omnia.core.providers.errors import ProviderError


class _Http:
    """Answers ``/capabilities`` and ``/models`` from a table; counts what was asked."""

    def __init__(self, answers: dict[str, object]) -> None:
        self.answers = answers
        self.asked: list[tuple[str, dict]] = []

    def get_json(self, url, *, params=None, headers=None):
        self.asked.append((url, headers or {}))
        for suffix, answer in self.answers.items():
            if url.endswith(suffix):
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise ProviderError(f"HTTP 404 from {url}: {{}}", status_code=404)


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


def _entry(model_id: str, **extra) -> dict:
    return {
        "id": model_id,
        "runs_on": "cpu",
        "recommended": False,
        "present": False,
        **extra,
    }


_CAPABILITIES = {
    "current_mode": "gpu",
    "selection": {"mode": "gpu", "text": "qwen3", "stt": ["whisper-large-v3-turbo"]},
    "models": {
        "text": {"cpu": [_entry("qwen3")], "gpu": [_entry("qwen3", runs_on="gpu")]},
        "stt": {
            "cpu": [],
            "gpu": [
                _entry("whisper-small.en", present=True, recommended=True),
                _entry("whisper-large-v3-turbo", runs_on="gpu", recommended=True),
            ],
        },
    },
    "control": {"can_setup": True},
}


@pytest.fixture(autouse=True)
def _fresh_cache():
    EndpointModelLister.forget()
    yield
    EndpointModelLister.forget()


class TestOmniaInfer:
    def test_its_catalog_for_the_kind_in_the_mode_it_serves_served_first(self):
        found = _lister(_Http({"/capabilities": _CAPABILITIES})).fetch(
            "custom:gpu", "stt"
        )

        assert found.models == (
            (
                "whisper-large-v3-turbo",
                "whisper-large-v3-turbo · GPU · served · recommended",
            ),
            ("whisper-small.en", "whisper-small.en · CPU · downloaded · recommended"),
        )
        assert not str(found.error)

    def test_a_model_too_slow_for_the_cpu_says_so(self):
        report = {
            **_CAPABILITIES,
            "selection": {"mode": "cpu", "text": "", "stt": []},
            "models": {"text": {"cpu": [_entry("gemma", viable=False)], "gpu": []}},
        }

        found = _lister(_Http({"/capabilities": report})).fetch("custom:gpu", "text")

        assert found.models == (
            (
                "gemma",
                "gemma · CPU · not downloaded yet · not recommended on CPU (slow)",
            ),
        )

    def test_a_missing_models_own_size_is_said(self):
        # "Ready" / "downloads N MB" (§5.5): the server's own size stands in for the plain
        # "not downloaded yet" once it is known.
        report = {
            **_CAPABILITIES,
            "selection": {"mode": "cpu", "text": "", "stt": []},
            "models": {"text": {"cpu": [_entry("qwen3", size_mb=2500)], "gpu": []}},
        }

        found = _lister(_Http({"/capabilities": report})).fetch("custom:gpu", "text")

        assert found.models == (("qwen3", "qwen3 · CPU · downloads 2500 MB"),)

    def test_nothing_of_the_kind_says_so_and_where_to_pick_one(self):
        report = {**_CAPABILITIES, "models": {"stt": {"cpu": [], "gpu": []}}}

        found = _lister(_Http({"/capabilities": report})).fetch("custom:gpu", "stt")

        assert found.models == ()
        assert "lists no speech-recognition model" in str(found.error)
        assert "on the model's row" in str(found.hint)

    def test_without_an_admin_key_there_is_no_hint_to_pick_one(self):
        report = {
            **_CAPABILITIES,
            "selection": {"mode": "cpu", "text": "", "stt": []},
            "control": {"can_setup": False, "reason_code": "not_admin"},
        }

        found = _lister(_Http({"/capabilities": report})).fetch("custom:gpu", "stt")

        assert not str(found.hint)

    def test_it_asks_with_the_admin_key_when_there_is_one(self):
        http = _Http({"/capabilities": _CAPABILITIES})

        _lister(http, admin_token="adm").fetch("custom:gpu", "text")

        assert http.asked[0][1] == {"Authorization": "Bearer adm"}

    def test_the_listing_is_asked_with_the_key_it_is_used_with(self):
        http = _Http({"/models": {"data": [{"id": "sdxl", "kind": "image"}]}})

        _lister(http, admin_token="adm").fetch("custom:gpu", "image")

        assert [headers for _, headers in http.asked] == [
            {"Authorization": "Bearer adm"},
            {"Authorization": "Bearer use"},
        ]

    def test_a_refused_admin_key_still_lists_with_the_endpoints_key(self):
        class _Picky(_Http):
            def get_json(self, url, *, params=None, headers=None):
                if headers == {"Authorization": "Bearer stale"}:
                    self.asked.append((url, headers))
                    raise ProviderError(f"HTTP 401 from {url}: {{}}", status_code=401)
                return super().get_json(url, params=params, headers=headers)

        http = _Picky({"/capabilities": _CAPABILITIES})

        found = _lister(http, admin_token="stale").fetch("custom:gpu", "text")

        assert found.models and not str(found.error)
        assert http.asked[-1][1] == {"Authorization": "Bearer use"}

    def test_a_running_runtime_with_nothing_picked_says_where_to_pick(self):
        report = {**_CAPABILITIES, "models": {"stt": {"cpu": [], "gpu": []}}}

        found = _lister(_Http({"/capabilities": report}), runtime="omnia_infer").fetch(
            "custom:gpu", "stt"
        )

        assert "on the model's row" in str(found.hint)


class TestAnOpenAiListing:
    def test_a_voice_the_server_labels_goes_to_the_voice_picker(self):
        listing = {"data": [{"id": "my-speaker", "kind": "tts"}, {"id": "q"}]}
        http = _Http({"/models": listing})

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

        found = _lister(_Http({"/models": listing})).fetch("custom:gpu", "image")

        assert found.models == (("sdxl-turbo", "sdxl-turbo"),)

    def test_a_server_that_names_no_kind_is_guessed_from_the_ids(self):
        listing = {
            "data": [
                {"id": "llama3.1:8b"},
                {"id": "Systran/faster-whisper-small"},
                {"id": "kokoro"},
            ]
        }
        http = _Http({"/models": listing})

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
        http = _Http({"/models": listing})

        assert _lister(http).fetch("custom:gpu", "stt").models == (
            ("whisper-large-v3", "whisper-large-v3"),
        )
        assert _lister(http).fetch("custom:gpu", "text").models == (("qwen", "qwen"),)

    def test_a_model_the_server_labels_text_is_never_guessed_away(self):
        listing = {"data": [{"id": "hermes-3-voice", "kind": "text"}]}

        found = _lister(_Http({"/models": listing})).fetch("custom:gpu", "text")

        assert found.models == (("hermes-3-voice", "hermes-3-voice"),)

    def test_a_kind_omnia_infer_does_not_pin_comes_from_its_listing(self):
        listing = {"data": [{"id": "sdxl-turbo", "kind": "image"}]}
        http = _Http({"/capabilities": _CAPABILITIES, "/models": listing})

        found = _lister(http).fetch("custom:gpu", "image")

        assert found.models == (("sdxl-turbo", "sdxl-turbo"),)


class TestFailures:
    def test_an_unreachable_endpoint_says_why(self):
        http = _Http({"/capabilities": ProviderError("Network error: refused")})

        found = _lister(http).fetch("custom:gpu", "stt")

        assert found.models == ()
        assert "Network error: refused" in str(found.error)

    def test_a_server_refusing_the_probe_is_still_listed(self):
        http = _Http(
            {
                "/capabilities": ProviderError("HTTP 405 from x: {}", status_code=405),
                "/models": {"data": [{"id": "qwen"}]},
            }
        )

        found = _lister(http).fetch("custom:gpu", "text")

        assert found.models == (("qwen", "qwen"),)

    def test_an_unreachable_server_is_asked_once(self):
        http = _Http({"/capabilities": ProviderError("Network error: timed out")})

        _lister(http).fetch("custom:gpu", "text")

        assert len(http.asked) == 1

    def test_an_endpoint_with_no_address_says_where_to_set_it(self):
        found = _lister(_Http({}), base_url="").fetch("custom:gpu", "stt")

        assert "Base URL" in str(found.error)

    def test_the_payload_is_the_pickers_shape(self):
        found = _lister(_Http({"/capabilities": _CAPABILITIES})).fetch(
            "custom:gpu", "text"
        )

        payload = found.payload()
        assert payload["models"][0]["value"] == "qwen3"
        assert payload["error"] == "" and payload["hint"] == ""
        json.dumps(payload)

    def test_a_catalogs_facts_and_mode_come_apart_for_the_menu(self):
        # The cascading menu draws where a model runs as a badge and a warning in its own
        # colour; the one-line label keeps them for a select.
        report = {
            **_CAPABILITIES,
            "selection": {"mode": "cpu", "text": "qwen3", "stt": []},
            "models": {
                "text": {
                    "cpu": [
                        _entry("qwen3", recommended=True),
                        _entry("gemma", viable=False),
                    ],
                    "gpu": [],
                }
            },
        }

        payload = (
            _lister(_Http({"/capabilities": report}))
            .fetch("custom:gpu", "text")
            .payload()
        )

        assert payload["mode"] == "cpu"
        assert payload["models"] == [
            {
                "value": "qwen3",
                "label": "qwen3 · CPU · served · recommended",
                "name": "qwen3",
                "runs_on": "CPU",
                "note": "served · recommended",
                "warn": "",
                "mode": "cpu",
                "served": True,
            },
            {
                "value": "gemma",
                "label": "gemma · CPU · not downloaded yet · not recommended on CPU (slow)",
                "name": "gemma",
                "runs_on": "CPU",
                "note": "not downloaded yet",
                "warn": "not recommended on CPU (slow)",
                "mode": "cpu",
                "served": False,
            },
        ]
        assert payload["can_setup"] is True
        assert [(m["id"], m["supported"]) for m in payload["modes"]] == [
            ("cpu", False),  # this report says nothing of its modes
            ("gpu", False),
        ]

    def test_a_plain_listing_says_no_mode_and_no_facts(self):
        listing = {"data": [{"id": "qwen"}]}

        payload = (
            _lister(_Http({"/models": listing})).fetch("custom:gpu", "text").payload()
        )

        assert payload["mode"] == ""
        assert payload["models"] == [{"value": "qwen", "label": "qwen", "name": "qwen"}]
        assert "modes" not in payload  # a plain listing has no modes


#: omnia-infer 0.5: text on the GPU, speech on the CPU, the GPU unsupported for speech here.
_PER_MODEL = {
    "version": "0.5.0",
    "modes": {
        "cpu": {"supported": True},
        "gpu": {"supported": False, "reason_code": "no_gpu", "reason": "no GPU"},
    },
    "selection": {
        "choices": {
            "text": {"model": "qwen3", "mode": "gpu"},
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
        }
    },
    "models": {
        "text": {
            "cpu": [_entry("qwen3", present=True), _entry("gemma", recommended=True)],
            "gpu": [_entry("qwen3", runs_on="gpu", present=True)],
        },
        "stt": {"cpu": [_entry("whisper-small.en", present=True)], "gpu": []},
    },
    "control": {"can_setup": False},
}


class TestEachModeItsOwnList:
    """An omnia-infer answers every mode's models, each saying its mode (ADR-067)."""

    def test_every_mode_is_listed_cpu_first_served_then_recommended(self):
        payload = (
            _lister(_Http({"/capabilities": _PER_MODEL}))
            .fetch("custom:gpu", "text")
            .payload()
        )

        assert [(m["mode"], m["value"], m["served"]) for m in payload["models"]] == [
            ("cpu", "gemma", False),  # recommended first: nothing is served on the CPU
            ("cpu", "qwen3", False),
            ("gpu", "qwen3", True),
        ]
        assert payload["models"][1]["note"] == "downloaded"
        assert payload["models"][0]["note"] == "not downloaded yet · recommended"

    def test_a_mode_it_cannot_run_comes_with_its_reason(self):
        payload = (
            _lister(_Http({"/capabilities": _PER_MODEL}))
            .fetch("custom:gpu", "stt")
            .payload()
        )

        assert payload["modes"] == [
            {"id": "cpu", "label": "CPU", "supported": True, "reason": ""},
            {
                "id": "gpu",
                "label": "GPU",
                "supported": False,
                "reason": "No GPU was found.",
            },
        ]
        assert payload["can_setup"] is False


class TestTheCache:
    def test_a_second_ask_is_answered_from_memory_until_a_refresh(self):
        http = _Http({"/capabilities": _CAPABILITIES})
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "stt")
        assert len(http.asked) == 1

        lister.fetch("custom:gpu", "stt", refresh=True)
        assert len(http.asked) == 2

    def test_each_kind_is_kept_apart(self):
        http = _Http({"/capabilities": _CAPABILITIES})
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "text")

        assert len(http.asked) == 2


class TestWhatIsKept:
    def test_an_answer_asked_before_a_forget_is_not_kept(self):
        class _Slow(_Http):
            def get_json(self, url, *, params=None, headers=None):
                EndpointModelLister.forget()  # a job ended while this was on its way
                return super().get_json(url, params=params, headers=headers)

        http = _Slow({"/capabilities": _CAPABILITIES})
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        lister.fetch("custom:gpu", "stt")

        assert len(http.asked) == 2

    def test_a_failure_is_asked_again_next_time(self):
        http = _Http({"/capabilities": ProviderError("refused")})
        lister = _lister(http)

        lister.fetch("custom:gpu", "stt")
        http.answers = {"/capabilities": _CAPABILITIES}
        found = lister.fetch("custom:gpu", "stt")

        assert found.models and len(http.asked) == 2

    def test_a_corrected_key_asks_anew(self):
        http = _Http({"/capabilities": _CAPABILITIES})

        _lister(http, api_key="wrong").fetch("custom:gpu", "stt")
        _lister(http, api_key="right").fetch("custom:gpu", "stt")

        assert len(http.asked) == 2


class TestThisComputersRuntime:
    def test_a_failure_says_retry_starts_it(self):
        from omnia.core.runtime import wakers

        class _Waker:
            def wake(self) -> None: ...

        wakers.register_runtime_waker("omnia_infer", _Waker())
        try:
            http = _Http({"/capabilities": ProviderError("connection refused")})
            found = _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert "press Retry to start it" in str(found.hint)

    def test_an_endpoint_at_its_address_is_it_too(self):
        # ADR-068: the learner's endpoint carries no `runtime` mark; its address says.
        from omnia.core.runtime import wakers

        woken: list[str] = []

        class _Serving:
            def wake(self) -> None:
                woken.append("wake")

            def serves(self, base_url: str) -> bool:
                return base_url == "http://127.0.0.1:8771/v1"

        wakers.register_runtime_waker("omnia_infer", _Serving())
        try:
            http = _Http({"/capabilities": _CAPABILITIES})
            found = _lister(http, base_url="http://127.0.0.1:8771/v1").fetch(
                "custom:gpu", "stt", refresh=True
            )
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert woken == ["wake"] and found.models

    def test_with_no_waker_a_failure_promises_no_start(self):
        http = _Http({"/capabilities": ProviderError("connection refused")})

        found = _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")

        assert "Retry" not in str(found.hint)

    def test_retry_wakes_it_first(self):
        from omnia.core.runtime import wakers

        woken: list[int] = []

        class _Waker:
            def wake(self) -> None:
                woken.append(1)

        wakers.register_runtime_waker("omnia_infer", _Waker())
        try:
            http = _Http({"/capabilities": _CAPABILITIES})
            found = _lister(http, runtime="omnia_infer").fetch(
                "custom:gpu", "stt", refresh=True
            )
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert woken == [1] and found.models

    def test_drawing_a_picker_never_wakes_it(self):
        from omnia.core.runtime import wakers

        class _Refuse:
            def wake(self) -> None:
                raise AssertionError("nothing may start it")

        wakers.register_runtime_waker("omnia_infer", _Refuse())
        try:
            http = _Http({"/capabilities": _CAPABILITIES})
            _lister(http, runtime="omnia_infer").fetch("custom:gpu", "stt")
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

    def test_a_stopped_runtime_says_press_restart(self):
        from omnia.core.runtime import wakers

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

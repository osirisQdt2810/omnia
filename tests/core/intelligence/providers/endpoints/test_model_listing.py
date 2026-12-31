"""What an endpoint has for a kind, asked of the endpoint (a fake HTTP client, no network)."""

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
    """A model the server supports in ``modes`` (``cpu=samples.mode(...)``…)."""
    return samples.model(model_id, kind, model_id, size, modes)


def _catalog(models, machine=None, *, can_manage=True) -> dict[str, object]:
    """omnia-infer 0.8's answers: the machine, and its supported models."""
    return {
        "/health": samples.HEALTH,
        "/admin/machine": machine or samples.MACHINE,
        "/admin/models": {
            "models": models,
            "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
            "can_manage": can_manage,
        },
    }


_INSTALLED = {"env": "prepared", "weights": "present"}
_MISSING = {"env": "prepared", "weights": "absent"}

#: Text not installed anywhere; two speech models installed, the GPU one loaded now.
_MODELS = [
    _prepared(
        "qwen3",
        "text",
        cpu=samples.mode(**_MISSING),
        gpu=samples.mode(**_MISSING),
    ),
    _prepared(
        "whisper-small.en",
        "stt",
        480,
        cpu=samples.mode(**_INSTALLED, weights_mib=480, recommended=True),
    ),
    _prepared(
        "whisper-large-v3-turbo",
        "stt",
        1600,
        gpu=samples.mode(**_INSTALLED, weights_mib=1600, loaded=True),
    ),
]
_CAPABILITIES = _catalog(_MODELS)


@pytest.fixture(autouse=True)
def _fresh_cache():
    EndpointModelLister.forget()
    yield
    EndpointModelLister.forget()


class TestOmniaInfer:
    def test_its_installed_models_for_the_kind_with_their_size(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "stt")

        assert found.models == (
            ("whisper-small.en", "whisper-small.en · CPU · 480 MB · recommended"),
            (
                "whisper-large-v3-turbo",
                "whisper-large-v3-turbo · GPU · 1.6 GB · Loaded now",
            ),
        )
        assert not str(found.error)

    def test_a_loaded_model_says_so_in_its_facts(self):
        payload = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "stt").payload()

        loaded = {m["value"]: m["loaded"] for m in payload["models"]}
        assert loaded == {"whisper-small.en": False, "whisper-large-v3-turbo": True}
        assert "served" not in json.dumps(payload)

    def test_a_model_too_slow_for_the_cpu_says_so(self):
        answers = _catalog(
            [
                _prepared(
                    "gemma",
                    "text",
                    900,
                    cpu=samples.mode(**_INSTALLED, weights_mib=900, viable=False),
                )
            ]
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        assert found.models == (
            ("gemma", "gemma · CPU · 900 MB · not recommended on CPU (slow)"),
        )

    def test_a_model_not_installed_is_never_listed(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "text")

        assert found.models == ()
        assert "lists no text model" in str(found.error)

    def test_a_managing_key_is_told_where_to_install_one(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "text")

        assert str(found.hint) == "Install one in AI settings → 🔑 Keys → its card."
        assert found.payload()["can_setup"] is True

    def test_a_use_only_key_is_told_to_ask_the_admin(self):
        answers = _catalog(
            [_prepared("qwen3", "text", cpu=samples.mode(**_MISSING))],
            can_manage=False,
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        assert found.models == ()
        assert str(found.hint) == "Ask this server's admin to install one."
        assert found.payload()["can_setup"] is False

    def test_a_model_not_prepared_is_not_offered(self):
        answers = _catalog(
            [_prepared("qwen3", "text", cpu=samples.mode(env="not_prepared"))]
        )

        found = _lister(_Http(answers)).fetch("custom:gpu", "text")

        assert found.models == ()

    def test_it_lists_the_library_once_never_a_diagnostics_probe(self):
        http = _Http(_CAPABILITIES)

        _lister(http).fetch("custom:gpu", "stt")

        models = [url for url, _ in http.asked if "/admin/models" in url]
        assert len(models) == 1 and "diagnostics" not in models[0]
        assert http.count("/admin/selection") == 0

    def test_the_catalog_is_asked_with_the_endpoints_one_key(self):
        http = _Http(_CAPABILITIES)

        _lister(http).fetch("custom:gpu", "text")

        admin = [headers for url, headers in http.asked if "/admin/" in url]
        assert {h["Authorization"] for h in admin} == {"Bearer use"}

    def test_a_legacy_admin_key_alone_is_read_as_the_key(self):
        http = _Http(_CAPABILITIES)

        _lister(http, api_key="", admin_token="adm").fetch("custom:gpu", "text")

        admin = [headers for url, headers in http.asked if "/admin/" in url]
        assert {h["Authorization"] for h in admin} == {"Bearer adm"}

    def test_the_listing_is_asked_with_the_key_it_is_used_with(self):
        http = _Http({"/v1/models": {"data": [{"id": "sdxl", "kind": "image"}]}})

        _lister(http, admin_token="adm").fetch("custom:gpu", "image")

        assert http.asked[-1][1] == {"Authorization": "Bearer use"}

    @pytest.mark.parametrize(
        "health",
        [{"ok": True, "version": "0.6.4"}, {"status": "ok", "version": "0.7.6"}],
    )
    def test_an_omnia_infer_older_than_0_8_is_said(self, health):
        http = _Http({**_CAPABILITIES, "/health": health})

        found = _lister(http).fetch("custom:gpu", "text")

        assert found.models == ()
        assert str(found.error) == (
            "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer."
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
                    cpu=samples.mode(**_INSTALLED, backend=backend),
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

    def test_a_sounds_model_labelled_speech_is_never_a_speech_model(self):
        listing = {
            "data": [
                {"id": "wav2vec2-phonemes-large", "kind": "stt"},
                {"id": "whisper-small.en", "kind": "stt"},
            ]
        }

        found = _lister(_Http({"/v1/models": listing})).fetch("custom:gpu", "stt")

        assert found.models == (("whisper-small.en", "whisper-small.en"),)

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
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "stt")

        payload = found.payload()
        assert payload["models"][0]["value"] == "whisper-small.en"
        assert payload["error"] == "" and payload["hint"] == ""
        json.dumps(payload)

    def test_a_catalogs_facts_and_mode_come_apart_for_the_menu(self):
        # The cascading menu draws where a model runs as a badge and a warning in its own
        # colour; the one-line label keeps them for a select.
        answers = _catalog(
            [
                _prepared(
                    "qwen3",
                    "text",
                    2500,
                    cpu=samples.mode(
                        **_INSTALLED, weights_mib=2500, recommended=True, loaded=True
                    ),
                ),
                _prepared(
                    "gemma",
                    "text",
                    900,
                    cpu=samples.mode(**_INSTALLED, weights_mib=900, viable=False),
                ),
            ],
        )

        payload = _lister(_Http(answers)).fetch("custom:gpu", "text").payload()

        assert payload["models"] == [
            {
                "value": "qwen3",
                "label": "qwen3 · CPU · 2.5 GB · Loaded now · recommended",
                "name": "qwen3",
                "runs_on": "CPU",
                "note": "2.5 GB · Loaded now · recommended",
                "warn": "",
                "mode": "cpu",
                "loaded": True,
            },
            {
                "value": "gemma",
                "label": "gemma · CPU · 900 MB · not recommended on CPU (slow)",
                "name": "gemma",
                "runs_on": "CPU",
                "note": "900 MB",
                "warn": "not recommended on CPU (slow)",
                "mode": "cpu",
                "loaded": False,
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


#: Text installed for both modes (loaded on the GPU), another text model only supported, and
#: speech on the CPU; the GPU unsupported for anything new on this machine.
_PER_MODEL = _catalog(
    [
        _prepared(
            "qwen3",
            "text",
            1000,
            cpu=samples.mode(**_INSTALLED, weights_mib=1000),
            gpu=samples.mode(**_INSTALLED, weights_mib=1000, loaded=True),
        ),
        _prepared(
            "gemma",
            "text",
            cpu=samples.mode(**_INSTALLED, weights_mib=500, recommended=True),
        ),
        _prepared("llama", "text", cpu=samples.mode(**_MISSING)),
        _prepared("whisper-small.en", "stt", cpu=samples.mode(**_INSTALLED)),
    ],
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

    def test_every_mode_is_listed_cpu_first_loaded_then_recommended(self):
        payload = _lister(_Http(_PER_MODEL)).fetch("custom:gpu", "text").payload()

        assert [(m["mode"], m["value"], m["loaded"]) for m in payload["models"]] == [
            ("cpu", "gemma", False),  # recommended first: nothing is loaded on the CPU
            ("cpu", "qwen3", False),
            ("gpu", "qwen3", True),
        ]
        assert payload["models"][1]["note"] == "1.0 GB"
        assert payload["models"][0]["note"] == "500 MB · recommended"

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


class TestTranslationModels:
    """The ``translate`` kind lists the text models, those made for translation first."""

    def test_a_plain_listing_puts_a_known_family_first(self):
        listing = {
            "data": [{"id": "qwen3"}, {"id": "whisper-1"}, {"id": "hy-mt1.5-7b"}]
        }

        found = _lister(_Http({"/v1/models": listing})).fetch("custom:gpu", "translate")

        assert [value for value, _ in found.models] == ["hy-mt1.5-7b", "qwen3"]

    def test_a_server_that_says_which_translate_is_believed(self):
        listing = {
            "data": [
                {"id": "qwen", "kind": "text"},
                {"id": "small-words", "kind": "translate"},
            ]
        }
        http = _Http({"/v1/models": listing})

        found = _lister(http).fetch("custom:gpu", "translate")

        assert [value for value, _ in found.models] == ["small-words", "qwen"]
        assert [v for v, _ in _lister(http).fetch("custom:gpu", "text").models] == [
            "qwen"
        ]

    def test_an_omnia_infers_catalog_puts_them_first_and_says_so(self):
        said = _prepared("small-words", "text", cpu=samples.mode(**_INSTALLED))
        said["capabilities"] = ["translate"]
        models = [
            _prepared(
                "qwen3", "text", cpu=samples.mode(**_INSTALLED, recommended=True)
            ),
            said,
            _prepared("translategemma-4b", "text", cpu=samples.mode(**_INSTALLED)),
        ]

        found = _lister(_Http(_catalog(models))).fetch("custom:gpu", "translate")

        assert [value for value, _ in found.models] == [
            "small-words",
            "translategemma-4b",
            "qwen3",
        ]
        assert "made for translation" in found.models[0][1]
        assert "made for translation" not in found.models[2][1]


class TestSoundsModels:
    """A sounds model (``capabilities`` names ``phonemes``, omnia-infer 1.2) is listed under the
    ``phonemes`` kind only; ``stt`` keeps the word models (ADR-101)."""

    @staticmethod
    def _answers():
        sounds = _prepared(
            "wav2vec2-phonemes-large",
            "stt",
            320,
            cpu=samples.mode(**_INSTALLED, weights_mib=320),
        )
        sounds["capabilities"] = ["phonemes"]
        words = _prepared(
            "parakeet-tdt-0.6b-v2",
            "stt",
            650,
            cpu=samples.mode(**_INSTALLED, weights_mib=650),
        )
        words["capabilities"] = ["word_timestamps"]
        return _catalog([words, sounds])

    def test_the_phonemes_kind_lists_only_sounds_models(self):
        found = _lister(_Http(self._answers())).fetch("custom:gpu", "phonemes")
        assert [value for value, _ in found.models] == ["wav2vec2-phonemes-large"]

    def test_the_stt_kind_never_lists_a_sounds_model(self):
        found = _lister(_Http(self._answers())).fetch("custom:gpu", "stt")
        assert [value for value, _ in found.models] == ["parakeet-tdt-0.6b-v2"]

    def test_an_older_server_s_models_are_word_models(self):
        found = _lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "phonemes")
        assert found.models == () and "sounds" in str(found.error)
        assert len(_lister(_Http(_CAPABILITIES)).fetch("custom:gpu", "stt").models) == 2

    def test_a_server_with_no_catalog_lists_no_sounds_model(self):
        listing = {"/v1/models": {"data": [{"id": "whisper-1", "object": "model"}]}}
        found = _lister(_Http(listing)).fetch("custom:gpu", "phonemes")
        assert found.models == () and str(found.error)

    def test_the_score_kind_lists_only_models_that_score(self):
        answers = self._answers()
        scorer = _prepared(
            "whisper-base", "stt", 150, cpu=samples.mode(**_INSTALLED, weights_mib=150)
        )
        scorer["capabilities"] = ["prompt", "word_timestamps", "score"]
        answers["/admin/models"]["models"].append(scorer)

        found = _lister(_Http(answers)).fetch("custom:gpu", "score")

        assert [value for value, _ in found.models] == ["whisper-base"]
        stt = _lister(_Http(answers)).fetch("custom:gpu", "stt", refresh=True)
        assert "whisper-base" in [value for value, _ in stt.models]

    def test_a_sounds_model_that_scores_is_a_phonemes_model_not_a_score_one(self):
        answers = self._answers()
        for model in answers["/admin/models"]["models"]:
            if model["id"] == "wav2vec2-phonemes-large":
                model["capabilities"] = ["phonemes", "score"]

        assert _lister(_Http(answers)).fetch("custom:gpu", "score").models == ()
        found = _lister(_Http(answers)).fetch("custom:gpu", "phonemes", refresh=True)
        assert [value for value, _ in found.models] == ["wav2vec2-phonemes-large"]

    def test_a_live_speech_model_is_marked_live_in_the_assistant(self):
        answers = self._answers()
        for model in answers["/admin/models"]["models"]:
            if model["id"] == "parakeet-tdt-0.6b-v2":
                model["capabilities"] = ["word_timestamps", "stream"]

        found = _lister(_Http(answers)).fetch("custom:gpu", "stt")

        (label,) = [label for _, label in found.models]
        assert "live in the Assistant" in label
        assert "live in the Assistant" in found.payload()["models"][0]["note"]

    def test_a_server_with_no_scoring_model_says_so(self):
        found = _lister(_Http(self._answers())).fetch("custom:gpu", "score")
        assert found.models == () and "scoring" in str(found.error)

    @pytest.mark.parametrize(
        "model_id", ["moonshine-base", "distil-whisper-small.en", "canary-180m"]
    )
    def test_the_new_speech_families_are_guessed_as_speech(self, model_id):
        assert EndpointModelLister.guess("stt", [model_id]) == [model_id]


class TestCatalogScores:
    """Whether a model scores, read from the catalog a model picker already asked for (the
    Acoustic check's default Scoring model): never a request of its own."""

    @staticmethod
    def _answers():
        answers = TestSoundsModels._answers()
        scorer = _prepared(
            "whisper-base", "stt", 150, cpu=samples.mode(**_INSTALLED, weights_mib=150)
        )
        scorer["capabilities"] = ["prompt", "word_timestamps", "score"]
        answers["/admin/models"]["models"].append(scorer)
        return answers

    def test_a_model_the_read_catalog_lists_as_scoring_scores(self):
        http = _Http(self._answers())
        lister = _lister(http)
        lister.fetch("custom:gpu", "stt")
        asked = len(http.asked)

        assert lister.catalog_scores("custom:gpu", "whisper-base")
        assert len(http.asked) == asked  # answered from memory

    def test_a_model_without_score_and_a_sounds_model_do_not(self):
        answers = self._answers()
        for model in answers["/admin/models"]["models"]:
            if model["id"] == "wav2vec2-phonemes-large":
                model["capabilities"] = ["phonemes", "score"]
        lister = _lister(_Http(answers))
        lister.fetch("custom:gpu", "stt")

        assert not lister.catalog_scores("custom:gpu", "parakeet-tdt-0.6b-v2")
        assert not lister.catalog_scores("custom:gpu", "wav2vec2-phonemes-large")

    def test_a_catalog_no_picker_read_is_not_asked_for(self):
        http = _Http(self._answers())

        assert not _lister(http).catalog_scores("custom:gpu", "whisper-base")
        assert http.asked == []

    def test_a_server_that_is_no_omnia_infer_has_no_catalog_to_say_so(self):
        # whisper.cpp, speaches or vLLM: a Whisper model in its listing, but no catalog.
        listing = {
            "/v1/models": {"data": [{"id": "whisper-large-v3", "object": "model"}]}
        }
        lister = _lister(_Http(listing))

        assert lister.fetch("custom:gpu", "stt").models
        assert not lister.catalog_scores("custom:gpu", "whisper-large-v3")

    def test_a_forget_drops_the_catalog_too(self):
        lister = _lister(_Http(self._answers()))
        lister.fetch("custom:gpu", "stt")

        EndpointModelLister.forget()

        assert not lister.catalog_scores("custom:gpu", "whisper-base")

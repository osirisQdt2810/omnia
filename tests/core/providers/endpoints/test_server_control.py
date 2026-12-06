"""Tests for the endpoint's remote control (``core/providers/endpoints/server_control.py``).

A server of the user's own (omnia-infer) keeps a model on the GPU until it has sat idle for a
while. These endpoints let the Keys card free the GPU at once and change how long "a while" is.
They are an extension: a stock OpenAI-compatible server answers 404, which is a fact to show
quietly, not an error.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.providers.endpoints.server_control import (
    RemoteControlUnsupportedError,
    ServerControl,
    ServerRefusedError,
    ServerSettings,
)
from omnia.core.providers.errors import ProviderError

_SETTINGS = {"idle_timeout_minutes": 30, "default_idle_timeout_minutes": 30}


class _Http:
    """Records each request; answers with ``answer``, or raises it when it is an error."""

    def __init__(self, answer=None):
        self.answer = _SETTINGS if answer is None else answer
        self.calls: list[tuple[str, str, object, dict]] = []

    def _reply(self, method, url, payload, headers):
        self.calls.append((method, url, payload, headers or {}))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def get_json(self, url, *, params=None, headers=None):
        return self._reply("GET", url, None, headers)

    def put_json(self, url, payload, *, headers=None):
        return self._reply("PUT", url, payload, headers)

    def post_json(self, url, payload, *, headers=None):
        return self._reply("POST", url, payload, headers)

    def delete_json(self, url, *, headers=None):
        return self._reply("DELETE", url, None, headers)


def _refused(code: int, url: str, body: str) -> ProviderError:
    """The error ``UrllibHttpClient`` raises for an HTTP error answer."""
    return ProviderError(f"HTTP {code} from {url}: {body}", status_code=code)


class TestTheServerRoot:
    @pytest.mark.parametrize(
        ("base_url", "root"),
        [
            ("https://host/v1", "https://host"),
            ("https://host/v1/", "https://host"),
            ("https://host", "https://host"),
            ("https://host/", "https://host"),
            ("https://host/custom", "https://host/custom"),
            ("https://host/api/v1", "https://host/api"),
        ],
    )
    def test_the_api_path_is_dropped_and_nothing_else(self, base_url, root):
        assert ServerControl.root_url(base_url) == root

    def test_a_path_that_only_ends_like_v1_is_kept(self):
        assert ServerControl.root_url("https://host/apiv1") == "https://host/apiv1"


class TestTheRequests:
    def test_settings_are_read_from_the_root_with_the_key(self):
        http = _Http()

        got = ServerControl("https://h/v1", "tok", http).settings()

        assert got == ServerSettings(30, 30)
        assert http.calls == [
            ("GET", "https://h/settings", None, {"Authorization": "Bearer tok"})
        ]

    def test_the_idle_timeout_is_put_as_a_whole_number(self):
        http = _Http({"idle_timeout_minutes": 5, "default_idle_timeout_minutes": 30})

        got = ServerControl("https://h/v1/", "tok", http).set_idle_timeout(5)

        assert got == ServerSettings(5, 30)
        method, url, payload, headers = http.calls[0]
        assert (method, url, payload) == (
            "PUT",
            "https://h/settings",
            {"idle_timeout_minutes": 5},
        )
        assert headers["Authorization"] == "Bearer tok"

    def test_stop_is_posted_to_the_root(self):
        http = _Http({"stopped": True})

        ServerControl("https://h/v1", "tok", http).stop()

        assert http.calls == [
            ("POST", "https://h/stop", {}, {"Authorization": "Bearer tok"})
        ]

    def test_a_fractional_timeout_from_the_server_is_kept(self):
        """The server's own config may say 7.5; rounding it here would misreport it."""
        http = _Http({"idle_timeout_minutes": 7.5, "default_idle_timeout_minutes": 30})

        assert (
            ServerControl("https://h", "k", http).settings().idle_timeout_minutes == 7.5
        )

    def test_an_answer_that_is_not_settings_says_so(self):
        http = _Http({"detail": "hello"})

        with pytest.raises(ProviderError, match="settings"):
            ServerControl("https://h", "k", http).settings()


class TestWhenTheServerSaysNo:
    @pytest.mark.parametrize("call", ["settings", "stop", "set_idle_timeout"])
    def test_a_404_means_the_server_has_no_remote_control(self, call):
        http = _Http(_refused(404, "https://h/x", '{"detail": "Not Found"}'))
        control = ServerControl("https://h/v1", "k", http)

        with pytest.raises(RemoteControlUnsupportedError):
            if call == "set_idle_timeout":
                control.set_idle_timeout(5)
            else:
                getattr(control, call)()

    def test_a_range_error_carries_the_servers_own_message(self):
        message = "idle_timeout_minutes must be a whole number from 1 to 1440"
        body = json.dumps({"error": {"message": message, "type": "bad_request"}})
        http = _Http(_refused(400, "https://h/settings", body))

        with pytest.raises(ProviderError) as caught:
            ServerControl("https://h/v1", "k", http).set_idle_timeout(5000)

        assert str(caught.value) == message
        assert caught.value.status_code == 400
        assert not isinstance(caught.value, RemoteControlUnsupportedError)

    def test_an_error_without_a_json_message_is_passed_on_whole(self):
        error = _refused(401, "https://h/settings", "invalid or missing API key")
        http = _Http(error)

        with pytest.raises(ProviderError) as caught:
            ServerControl("https://h", "bad", http).settings()

        assert caught.value is error


class TestCapabilities:
    def test_the_report_is_read_from_the_root_with_the_key(self):
        report = {"version": "0.3.0", "modes": {}}
        http = _Http(report)

        assert ServerControl("https://h/v1", "tok", http).capabilities() == report
        assert http.calls == [
            ("GET", "https://h/capabilities", None, {"Authorization": "Bearer tok"})
        ]

    def test_an_older_server_answers_none(self):
        http = _Http(_refused(404, "https://h/capabilities", "not found"))

        assert ServerControl("https://h/v1", "tok", http).capabilities() is None

    def test_a_wrong_key_is_an_error(self):
        http = _Http(_refused(401, "https://h/capabilities", "{}"))

        with pytest.raises(ProviderError) as caught:
            ServerControl("https://h/v1", "tok", http).capabilities()

        assert caught.value.status_code == 401


_JOB = {"selection": {"mode": "cpu", "text": "", "stt": []}, "job": {"state": "idle"}}
_AUTH = {"Authorization": "Bearer tok"}


class TestTheSetupApi:
    """omnia-infer 0.4's ``/setup``: at the server root, never under ``/v1``."""

    def test_the_status_is_read_from_the_root(self):
        http = _Http(_JOB)

        got = ServerControl("https://h/v1", "tok", http).setup_status()

        assert got == _JOB
        assert http.calls == [("GET", "https://h/setup", None, _AUTH)]

    def test_a_request_sends_only_what_changes(self):
        http = _Http(_JOB)

        ServerControl("https://h/v1", "tok", http).request_setup(
            text="qwen3-1.7b-q4_k_m"
        )

        assert http.calls == [
            (
                "PUT",
                "https://h/setup",
                {"load": True, "text": "qwen3-1.7b-q4_k_m"},
                _AUTH,
            )
        ]

    def test_a_request_can_change_the_mode_and_the_speech_models(self):
        http = _Http(_JOB)

        ServerControl("https://h/v1", "tok", http).request_setup(
            mode="gpu", stt=["whisper-small.en"]
        )

        assert http.calls[0][2] == {
            "load": True,
            "mode": "gpu",
            "stt": ["whisper-small.en"],
        }

    def test_a_cancel_deletes_the_job(self):
        http = _Http(_JOB)

        ServerControl("https://h/v1", "tok", http).cancel_setup()

        assert http.calls == [("DELETE", "https://h/setup/job", None, _AUTH)]

    @pytest.mark.parametrize("call", ["setup_status", "request_setup", "cancel_setup"])
    def test_an_older_server_answers_none(self, call):
        url = "https://h/setup"
        http = _Http(_refused(404, url, '{"detail": "Not Found"}'))

        assert getattr(ServerControl("https://h/v1", "tok", http), call)() is None

    def test_a_non_admin_key_is_refused_with_the_code_and_the_servers_words(self):
        url = "https://h/setup"
        body = json.dumps(
            {"error": {"message": "this token may use the server", "type": "forbidden"}}
        )
        http = _Http(_refused(403, url, body))

        with pytest.raises(ServerRefusedError) as caught:
            ServerControl("https://h/v1", "tok", http).request_setup(mode="gpu")

        assert caught.value.code == "forbidden"
        assert caught.value.status_code == 403
        assert str(caught.value) == "this token may use the server"

    def test_disk_full_carries_its_sizes(self):
        url = "https://h/setup"
        body = json.dumps(
            {
                "error": {
                    "message": "not enough disk space: need 2.1 GB, have 0.9 GB",
                    "type": "disk_full",
                }
            }
        )
        http = _Http(_refused(507, url, body))

        with pytest.raises(ServerRefusedError) as caught:
            ServerControl("https://h/v1", "tok", http).request_setup(text="big")

        assert caught.value.code == "disk_full"
        assert "need 2.1 GB" in str(caught.value)


class TestPerModelModes:
    """omnia-infer 0.5: each kind's model in its own mode, and a stop for the GPU only."""

    def test_a_selection_puts_each_kinds_model_with_its_mode(self):
        http = _Http({"job": {"id": "j", "state": "fetching"}})
        selection = {
            "text": {"model": "q", "mode": "gpu"},
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
        }

        answer = ServerControl("http://h/v1", "adm", http).select_models(selection)

        assert answer == {"job": {"id": "j", "state": "fetching"}}
        assert http.calls == [
            (
                "PUT",
                "http://h/setup",
                {**selection, "load": True},
                {"Authorization": "Bearer adm"},
            )
        ]

    def test_an_older_server_answers_none(self):
        http = _Http(_refused(404, "http://h/setup", "{}"))

        assert ServerControl("http://h", "k", http).select_models({"text": {}}) is None

    def test_an_unsupported_mode_is_refused_with_its_code(self):
        url = "http://h/setup"
        body = json.dumps(
            {"error": {"message": "text: no GPU", "type": "unsupported_mode"}}
        )
        http = _Http(_refused(400, url, body))

        with pytest.raises(ServerRefusedError) as raised:
            ServerControl("http://h", "k", http).select_models(
                {"text": {"model": "q", "mode": "gpu"}}
            )

        assert raised.value.code == "unsupported_mode"
        assert str(raised.value) == "text: no GPU"

    def test_stop_for_the_gpu_says_so_and_a_plain_stop_says_nothing(self):
        http = _Http({"stopped": True})
        control = ServerControl("http://h/v1", "k", http)

        control.stop("gpu")
        control.stop()

        assert [call[2] for call in http.calls] == [{"device": "gpu"}, {}]

    @pytest.mark.parametrize(
        ("one", "other", "same"),
        [
            ("http://127.0.0.1:8771/v1", "http://localhost:8771/v1/", True),
            ("http://LOCALHOST:8771", "http://127.0.0.1:8771/v1", True),
            ("http://127.0.0.1:8771/v1", "http://127.0.0.1:8772/v1", False),
            ("", "", False),
        ],
    )
    def test_two_addresses_reach_the_same_server(self, one, other, same):
        assert ServerControl.same_server(one, other) is same


class TestTheGpusOwnTimeout:
    """0.5 keeps an idle timeout per device: the GPU row reads and sets the GPU's."""

    def test_the_gpus_timeout_is_read_where_the_server_keeps_one(self):
        answer = {**_SETTINGS, "device_idle_timeout_minutes": {"cpu": 30, "gpu": 10}}

        settings = ServerControl("http://h", "k", _Http(answer)).settings()

        assert settings.idle_timeout_minutes == 10

    def test_setting_it_for_the_gpu_says_so(self):
        http = _Http()

        ServerControl("http://h", "k", http).set_idle_timeout(10, "gpu")
        ServerControl("http://h", "k", http).set_idle_timeout(5)

        assert [call[2] for call in http.calls] == [
            {"idle_timeout_minutes": 10, "device": "gpu"},
            {"idle_timeout_minutes": 5},
        ]

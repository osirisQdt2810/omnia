"""``InferClientFactory``: the server-root address and the waker hand-off."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.system.native_runtimes.wakers import (
    register_runtime_waker,
    unregister_runtime_waker,
)


class _Waker:
    def __init__(self) -> None:
        self.woken = 0

    def wake(self) -> None:
        self.woken += 1


class TestAddress:
    def test_strips_the_v1_suffix(self):
        root, key = InferClientFactory._address(
            {"base_url": "http://127.0.0.1:8771/v1", "api_key": "k"}
        )
        assert (root, key) == ("http://127.0.0.1:8771", "k")

    def test_keeps_a_root_with_no_v1(self):
        root, _key = InferClientFactory._address({"base_url": "http://my-server:9000"})
        assert root == "http://my-server:9000"

    def test_strips_trailing_slashes_first(self):
        root, _key = InferClientFactory._address({"base_url": "http://x:1/v1/"})
        assert root == "http://x:1"

    def test_an_empty_base_url_raises(self):
        with pytest.raises(ProviderError):
            InferClientFactory._address({"base_url": ""})


class TestWake:
    def test_wakes_the_named_runtime(self):
        waker = _Waker()
        register_runtime_waker("omnia_infer", waker)
        try:
            InferClientFactory().wake({"runtime": "omnia_infer", "base_url": ""})
            assert waker.woken == 1
        finally:
            unregister_runtime_waker("omnia_infer")

    def test_a_plain_endpoint_wakes_nothing(self):
        # No waker registered for anything: must not raise.
        InferClientFactory().wake({"base_url": "http://elsewhere:9/v1"})

    def test_client_and_admin_wake_before_every_call(self):
        waker = _Waker()
        register_runtime_waker("omnia_infer", waker)
        try:
            factory = InferClientFactory()
            config = {
                "runtime": "omnia_infer",
                "base_url": "http://x:1/v1",
                "api_key": "k",
            }
            factory.client(config)
            factory.admin(config)
            factory.client(config)
            assert waker.woken == 3
        finally:
            unregister_runtime_waker("omnia_infer")


def test_a_socket_of_its_own_names_only_a_mode_the_server_knows():
    config = {"base_url": "http://box.example/v1", "api_key": "k"}

    def headers(mode):
        return InferClientFactory().address({**config, "mode": mode})[1]

    assert headers("cpu") == {"Authorization": "Bearer k", "X-Omnia-Mode": "cpu"}
    assert headers("quantum") == headers("") == {"Authorization": "Bearer k"}

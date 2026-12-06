"""Which endpoints this computer's omnia-infer serves: found by their address (ADR-068)."""

from __future__ import annotations

import pytest

from omnia.core.config.repository import ConfigRepository
from omnia.core.config.storage.loader import TomlConfigLoader
from omnia.core.runtime.omnia_infer import ServedEndpoints

_PORT = 8771


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    repo = ConfigRepository(TomlConfigLoader(tmp_path))
    repo.update_section("omnia_infer", {"port": _PORT, "desired": "running"})
    return repo


def _endpoint(repo, label: str, base_url: str, key: str = "", **extra: str) -> str:
    provider = repo.add_custom_provider("llm", label)
    fields = [("base_url", "text", base_url)]
    if key:
        fields.append(("api_key", "secret", key))
    fields += [(name, "text", value) for name, value in extra.items()]
    repo.set_provider_fields("llm", provider, fields)
    return provider


class TestTheAddress:
    @pytest.mark.parametrize(
        ("base_url", "served"),
        [
            ("http://127.0.0.1:8771/v1", True),
            ("http://localhost:8771/v1/", True),
            ("http://LOCALHOST:8771", True),
            ("http://[::1]:8771/v1", True),
            ("http://127.0.0.1:8772/v1", False),
            ("http://192.168.1.5:8771/v1", False),
            ("http://127.0.0.1/v1", False),
            ("http://127.0.0.1:notaport/v1", False),
            ("", False),
        ],
    )
    def test_a_loopback_host_on_its_port_is_it(self, base_url, served):
        assert ServedEndpoints.points_at(base_url, _PORT) is served

    def test_the_address_it_shows(self, repo):
        assert ServedEndpoints(repo).address() == "http://127.0.0.1:8771/v1"

    @pytest.mark.parametrize("desired", ["", "garbage"])
    def test_not_installed_it_shows_no_address_and_its_port_decides(
        self, repo, desired
    ):
        # The runtime forgets the port on Uninstall; while one is remembered it is its.
        repo.update_section("omnia_infer", {"desired": desired})

        served = ServedEndpoints(repo)
        assert served.address() == ""
        assert served.serves("http://127.0.0.1:8771/v1")

    def test_a_machine_it_never_ran_on_serves_nothing(self, tmp_path):
        served = ServedEndpoints(ConfigRepository(TomlConfigLoader(tmp_path)))

        assert served.address() == ""
        assert not served.serves("http://127.0.0.1:8771/v1")

    def test_stopped_by_the_learner_it_still_serves_its_address(self, repo):
        # A request then gets "press Restart" from its waker, not a refused connection.
        repo.update_section("omnia_infer", {"desired": "stopped"})

        assert ServedEndpoints(repo).serves("http://127.0.0.1:8771/v1")


class TestTheEndpoints:
    def test_the_learners_endpoint_at_its_address_is_served(self, repo):
        mine = _endpoint(repo, "local box", "http://localhost:8771/v1")
        _endpoint(repo, "gpu", "http://10.0.0.2:8771/v1")

        served = ServedEndpoints(repo)
        assert served.providers() == [mine]
        assert served.is_served(mine)
        assert not served.is_served("custom:gpu")
        assert not served.is_served("openai")
        assert not served.is_served("custom:missing")

    def test_an_endpoint_an_older_build_registered_is_served_wherever_it_points(
        self, repo
    ):
        old = _endpoint(
            repo, "omnia-infer (local)", "http://x/v1", runtime="omnia_infer"
        )

        served = ServedEndpoints(repo)
        assert served.is_served(old)
        assert served.registered() == [old]


class TestFollowing:
    """The runtime moved port or changed key: what reached it before reaches it again."""

    def test_a_new_key_reaches_the_endpoints_that_held_the_old_one(self, repo):
        mine = _endpoint(repo, "mine", "http://127.0.0.1:8771/v1", "old")
        other_key = _endpoint(repo, "typed", "http://127.0.0.1:8771/v1", "typed")
        elsewhere = _endpoint(repo, "remote", "http://10.0.0.2:8771/v1", "theirs")

        updated = ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=_PORT, key_before="old", key_now="new"
        )

        llm = repo.llm_settings()
        assert updated == [mine]
        assert llm.subsection(mine).api_key == "new"
        assert llm.subsection(other_key).api_key == "typed"
        assert llm.subsection(elsewhere).api_key == "theirs"

    def test_a_new_port_moves_the_endpoints_that_pointed_at_the_old_one(self, repo):
        mine = _endpoint(repo, "mine", "http://localhost:8771/v1", "k")
        other = _endpoint(repo, "other", "http://127.0.0.1:9000/v1", "k")

        ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=8772, key_before="k", key_now="k"
        )

        llm = repo.llm_settings()
        assert llm.subsection(mine).base_url == "http://127.0.0.1:8772/v1"
        assert llm.subsection(mine).api_key == "k"
        assert llm.subsection(other).base_url == "http://127.0.0.1:9000/v1"

    def test_an_address_alone_proves_nothing(self, repo):
        # Review of #265: another program held the old port, and the learner's endpoint
        # for it (its own key) must stay as they made it.
        lm = _endpoint(repo, "LM", "http://127.0.0.1:8771/v1", "lm-studio")

        updated = ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=8772, key_before="ours", key_now="ours"
        )

        assert updated == []
        assert repo.llm_settings().subsection(lm).base_url == "http://127.0.0.1:8771/v1"

    def test_with_no_key_before_nothing_is_touched(self, repo):
        mine = _endpoint(repo, "mine", "http://127.0.0.1:8771/v1", "old")

        updated = ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=_PORT, key_before="", key_now="new"
        )

        assert updated == []
        assert repo.llm_settings().subsection(mine).api_key == "old"

    def test_a_registered_endpoint_pointed_elsewhere_still_gets_a_new_key(self, repo):
        old = _endpoint(
            repo, "kept", "http://10.0.0.9/v1", "old", runtime="omnia_infer"
        )

        ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=_PORT, key_before="old", key_now="new"
        )

        llm = repo.llm_settings()
        assert llm.subsection(old).api_key == "new"
        assert llm.subsection(old).base_url == "http://10.0.0.9/v1"

    def test_nothing_changed_writes_nothing(self, repo, tmp_path):
        _endpoint(repo, "mine", "http://127.0.0.1:8771/v1", "k")
        stamp = (tmp_path / "providers.toml").stat().st_mtime_ns

        updated = ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=_PORT, key_before="k", key_now="k"
        )

        assert updated == []
        assert (tmp_path / "providers.toml").stat().st_mtime_ns == stamp

    def test_a_first_install_has_nothing_to_follow(self, repo):
        _endpoint(repo, "remote", "http://10.0.0.2:8771/v1", "k")

        assert (
            ServedEndpoints(repo).follow(
                port_before=0, port_now=_PORT, key_before="", key_now="new"
            )
            == []
        )

    def test_no_endpoint_is_ever_added(self, repo):
        ServedEndpoints(repo).follow(
            port_before=_PORT, port_now=8772, key_before="a", key_now="b"
        )

        assert repo.llm_settings().custom == {}

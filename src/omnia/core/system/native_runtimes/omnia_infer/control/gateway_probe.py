"""Whether the gateway on a port is omnia-infer, and takes our key (:class:`GatewayProbe`)."""

from __future__ import annotations

from collections.abc import Callable

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.admin.server_health import ServerHealth
from omnia.core.system.native_runtimes.omnia_infer.spec import SPEC
from omnia.core.system.network.transport import HttpClient

OURS, UNAUTHORIZED, OTHER = "ours", "unauthorized", "other"


class GatewayProbe:
    """Asks a loopback port's gateway two questions: are you omnia-infer, and is this our key?

    Args:
        http: The client the checks go through (loopback: short, no retry).
        adopt: Hands ``token`` to omnia-infer again (the installer's ``replace_token``).
    """

    def __init__(self, http: HttpClient, adopt: Callable[[str], None]) -> None:
        self._http = http
        self._adopt = adopt

    def answers(self, port: int, token: str) -> bool:
        """Whether the gateway on ``port`` is omnia-infer and takes ``token``.

        A 401 means it does not hold our key (a home re-created, a key revoked by hand): the
        key is adopted again and asked once more. Two failed attempts at most, far below
        omnia-infer's lockout of ten.
        """
        verdict = self.health(port, token)
        if verdict == UNAUTHORIZED:
            self._adopt(token)
            verdict = self.health(port, token)
        return verdict == OURS

    def health(self, port: int, token: str) -> str:
        """:data:`OURS`, :data:`UNAUTHORIZED` (omnia-infer, another key) or :data:`OTHER`."""
        root = f"http://{SPEC.host}:{port}"
        try:
            health = self._http.get_json(f"{root}/health")
        except ProviderError:
            return OTHER
        if not ServerHealth.read(health).supported:
            # Not ours, or an omnia-infer older than this Omnia speaks to: never "running".
            return OTHER
        try:
            self._http.get_json(
                f"{root}/v1/models", headers={"Authorization": f"Bearer {token}"}
            )
        except ProviderError as exc:
            return UNAUTHORIZED if exc.status_code == 401 else OTHER
        return OURS

"""The gateway's loopback port: free or taken, answering or not, and picking one."""

from __future__ import annotations

import socket

from omnia.core.system.native_runtimes.omnia_infer.install.ports import LoopbackPorts


class TestPorts:
    def test_a_listening_port_is_taken_and_answers(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            port = server.getsockname()[1]
            ports = LoopbackPorts()

            assert not ports.is_free(port)
            assert ports.listening(port)
            assert ports.pick(port) != port

    def test_an_out_of_range_port_is_neither_free_nor_answering(self):
        ports = LoopbackPorts()

        assert not ports.is_free(0) and not ports.listening(70000)

    def test_a_free_preferred_port_is_kept(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]

        assert LoopbackPorts().pick(port) == port

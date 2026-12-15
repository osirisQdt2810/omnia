"""Long background ops stopped together when the profile closes."""

from __future__ import annotations

from omnia.core.system.concurrency.shutdown import ShutdownRegistry


class TestTheRegistry:
    def test_a_close_calls_every_registered_stop_once(self):
        registry = ShutdownRegistry()
        calls: list[str] = []
        registry.register(lambda: calls.append("a"))
        stop_b = lambda: calls.append("b")  # noqa: E731
        registry.register(stop_b)
        registry.register(stop_b)  # idempotent

        registry.cancel_all()
        registry.cancel_all()

        assert sorted(calls) == ["a", "b"]
        assert registry.closing

    def test_a_finished_op_is_not_stopped(self):
        registry = ShutdownRegistry()
        calls: list[str] = []
        stop = lambda: calls.append("x")  # noqa: E731
        registry.register(stop)
        registry.unregister(stop)

        registry.cancel_all()

        assert calls == []

    def test_a_scope_hands_out_a_signal_for_as_long_as_it_runs(self):
        registry = ShutdownRegistry()
        with registry.scope() as stop:
            assert not stop.cancelled
            registry.cancel_all()
            assert stop.cancelled
        with registry.scope() as later:
            # Started during the close: refused at once.
            assert later.cancelled

    def test_work_registered_while_closing_is_stopped_at_once_until_reopened(self):
        registry = ShutdownRegistry()
        registry.cancel_all()
        calls: list[str] = []

        registry.register(lambda: calls.append("late"))
        registry.reopen()
        registry.register(lambda: calls.append("next profile"))

        assert calls == ["late"]
        assert not registry.closing
        registry.cancel_all()  # the next profile's close stops what it started
        assert calls == ["late", "next profile"]

    def test_one_broken_stop_does_not_keep_the_others_running(self):
        registry = ShutdownRegistry()
        calls: list[str] = []

        def broken() -> None:
            raise RuntimeError("boom")

        registry.register(broken)
        registry.register(lambda: calls.append("ok"))

        registry.cancel_all()

        assert calls == ["ok"]


class TestTheTeardown:
    def test_the_profile_close_stops_every_op_first(self, monkeypatch):
        import omnia
        from omnia.core.system.concurrency import shutdown

        registry = ShutdownRegistry()
        monkeypatch.setattr(shutdown, "SHUTDOWN", registry)
        monkeypatch.setattr(omnia, "_manager", None)
        monkeypatch.setattr(omnia, "_menu_action", None)
        order: list[str] = []
        registry.register(lambda: order.append("stop"))
        from omnia.core.intelligence.providers.hub import usage

        monkeypatch.setattr(
            usage, "flush_default_recorder", lambda: order.append("flush usage")
        )

        omnia._teardown()

        assert order == ["stop", "flush usage"]
        assert registry.closing

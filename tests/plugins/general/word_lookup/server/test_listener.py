"""Tests for the loopback lookup service (real sockets, injected lookup — no Anki needed)."""

from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request

import pytest

from omnia.plugins.general.word_lookup.server import LookupService


def _free_port() -> int:
    """Return a port that is free right now (bind to 0 and read what the OS gave us)."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _get(port: int, path: str) -> tuple[int, dict]:
    """GET ``path`` and return ``(status, parsed_json)``, treating HTTP errors as responses."""
    url = f"http://127.0.0.1:{port}{path}"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


def _post(port: int, path: str, body: dict, *, timeout: float = 5) -> tuple[int, dict]:
    """POST ``body`` as JSON and return ``(status, parsed_json)``.

    ``timeout`` is the CLIENT's patience. It has to outlast the server's own wait for the Qt
    main thread, or a test about that wait times out here instead of reading the answer.
    """
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode() or "{}")


def _lookup(word, _client):
    """A lookup that answers without a collection."""
    return {"word": word, "found": False, "cards": []}


@pytest.fixture
def service_factory():
    """Start services and guarantee they are stopped, so no test leaks a bound port."""
    started: list[LookupService] = []

    def make(lookup, **kwargs) -> tuple[LookupService, int]:
        port = kwargs.pop("port", None) or _free_port()
        service = LookupService(lookup, port=port, **kwargs)
        assert service.start() is True
        started.append(service)
        return service, port

    yield make
    for service in started:
        service.stop()


class TestLookupEndpoint:
    def test_returns_the_lookup_payload(self, service_factory):
        _service, port = service_factory(
            lambda word, client: {"word": word, "cards": [{"title": word}]}
        )
        status, body = _get(port, "/lookup?word=plunge")
        assert status == 200
        assert body == {"word": "plunge", "cards": [{"title": "plunge"}]}

    def test_url_encoded_and_unicode_words_survive(self, service_factory):
        _service, port = service_factory(lambda word, client: {"echo": word})
        status, body = _get(port, "/lookup?word=lao%20xu%E1%BB%91ng")
        assert status == 200 and body == {"echo": "lao xuống"}

    def test_the_client_reaches_the_lookup(self, service_factory):
        """Which clipper asked decides which profile it is served."""
        _service, port = service_factory(lambda word, client: {"client": client})
        status, body = _get(port, "/lookup?word=x&client=web_clipper")
        assert (status, body) == (200, {"client": "web_clipper"})

    def test_a_request_without_a_client_still_answers(self, service_factory):
        """An older clipper build sends none; it must keep working exactly as before."""
        _service, port = service_factory(lambda word, client: {"client": client})
        status, body = _get(port, "/lookup?word=x")
        assert (status, body) == (200, {"client": ""})

    def test_missing_word_is_a_400(self, service_factory):
        _service, port = service_factory(lambda word, client: {"never": "called"})
        status, body = _get(port, "/lookup")
        assert status == 400 and "word" in body["error"]

    def test_blank_word_is_a_400(self, service_factory):
        _service, port = service_factory(lambda word, client: {"never": "called"})
        status, _body = _get(port, "/lookup?word=%20%20")
        assert status == 400

    def test_unknown_path_is_a_404(self, service_factory):
        _service, port = service_factory(lambda word, client: {})
        status, _body = _get(port, "/something-else")
        assert status == 404

    def test_lookup_failure_is_a_500_without_leaking_details(self, service_factory):
        def boom(_word, _client):
            raise RuntimeError("secret internal detail")

        _service, port = service_factory(boom)
        status, body = _get(port, "/lookup?word=x")
        assert status == 500
        assert "secret internal detail" not in json.dumps(body)


class TestAClientThatHangsUp:
    """A disconnect mid-response must not reach stderr — Anki turns stderr into its ERROR
    DIALOG, so a clipper the user simply closes would interrupt their review."""

    def test_disconnect_mid_response_is_not_reported_to_stderr(
        self, service_factory, capfd
    ):
        ready = threading.Event()

        def slow_lookup(word: str, _client: str) -> dict:
            ready.set()
            # Long enough that the client below is gone before the write starts.
            threading.Event().wait(0.6)
            return {"word": word, "cards": [{"title": "x" * 5000}]}

        _service, port = service_factory(slow_lookup)

        sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        sock.sendall(
            b"GET /lookup?word=gone HTTP/1.1\r\nHost: 127.0.0.1\r\n"
            b"Connection: close\r\n\r\n"
        )
        assert ready.wait(5), "the handler never reached the lookup"
        sock.close()  # hang up while the server is still building the answer

        # The server thread needs a moment to finish and (previously) blow up.
        threading.Event().wait(1.5)
        assert "Traceback" not in capfd.readouterr().err

    def test_the_service_still_serves_the_next_request(self, service_factory):
        _service, port = service_factory(lambda word, client: {"word": word})

        sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        sock.sendall(b"GET /lookup?word=first HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        sock.close()

        status, body = _get(port, "/lookup?word=second")
        assert (status, body) == (200, {"word": "second"})


class TestMainThreadMarshalling:
    """Collection reads must happen on Qt's main thread, not the HTTP worker thread."""

    def test_lookup_runs_through_run_on_main(self, service_factory):
        ran_on: list[str] = []

        def run_on_main(work):
            # Stand in for Anki's taskman: run the work on a *different*, designated thread.
            thread = threading.Thread(target=work, name="fake-main")
            thread.start()
            thread.join()

        def lookup(word, _client):
            ran_on.append(threading.current_thread().name)
            return {"word": word}

        _service, port = service_factory(lookup, run_on_main=run_on_main)
        status, _body = _get(port, "/lookup?word=x")
        assert status == 200
        assert ran_on == ["fake-main"]  # not the HTTP worker thread

    def test_a_wedged_main_thread_becomes_503_not_a_hang(
        self, service_factory, monkeypatch
    ):
        monkeypatch.setattr(
            "omnia.plugins.general.word_lookup.server.listener._MAIN_THREAD_TIMEOUT_SECONDS",
            0.2,
        )
        _service, port = service_factory(
            lambda word, client: {"unreachable": True},
            run_on_main=lambda work: None,  # never runs the work: Anki busy/frozen
        )
        status, body = _get(port, "/lookup?word=x")
        assert status == 503 and "time" in body["error"].lower()

    def test_exception_on_the_main_thread_propagates_as_500(self, service_factory):
        def run_on_main(work):
            work()

        def boom(_word, _client):
            raise ValueError("bad note")

        _service, port = service_factory(boom, run_on_main=run_on_main)
        status, _body = _get(port, "/lookup?word=x")
        assert status == 500


class TestLifecycle:
    def test_start_is_idempotent_and_stop_releases_the_port(self):
        port = _free_port()
        service = LookupService(lambda word, client: {}, port=port)
        assert service.start() is True
        assert service.start() is True  # already running
        assert service.running is True
        service.stop()
        assert service.running is False
        # The port is free again: a second service can bind it.
        again = LookupService(lambda word, client: {}, port=port)
        assert again.start() is True
        again.stop()

    def test_stop_without_start_is_safe(self):
        LookupService(lambda word, client: {}).stop()

    def test_bind_failure_reports_false_instead_of_raising(self):
        port = _free_port()
        first = LookupService(lambda word, client: {}, port=port)
        assert first.start() is True
        try:
            second = LookupService(lambda word, client: {}, port=port)
            assert second.start() is False  # port taken -> reported, not raised
            assert second.running is False
        finally:
            first.stop()

    def test_refuses_to_bind_a_non_loopback_host(self):
        # A lookup endpoint exposed off-machine would leak the user's collection.
        service = LookupService(
            lambda word, client: {}, host="0.0.0.0", port=_free_port()
        )
        assert service.start() is False
        assert service.running is False


class TestSavingIsNotMarshalledWholesale:
    """The service hands the save to its callable on the WORKER thread, and waits.

    It used to wrap the whole thing in ``call_on_main``, which looked safer and was not: the
    first thing a save does is resolve the correction, and on a cache miss that is a synchronous
    LLM call. On the Qt main thread that froze Anki — and then ``call_on_main`` gave up after
    five seconds and answered "nothing was saved" while the main thread went on to add the note,
    so a second press added a duplicate. The hop now lives where the writes start, and the
    service hands over the marshaller instead.
    """

    def test_the_save_runs_without_a_main_thread_of_its_own(self, service_factory):
        handed: list = []
        saved: list = []
        _service, port = service_factory(
            _lookup,
            save=lambda text, mode, client: saved.append(text) or {"summary": "ok"},
            run_on_main=lambda work: handed.append(work) or work(),
        )

        status, _body = _post(port, "/check/save", {"text": "I have went."})

        assert status == 200
        assert saved == ["I have went."]
        assert handed == [], "the whole save was marshalled again"

    def test_a_saver_that_takes_its_time_is_not_cut_off_at_five_seconds(
        self, service_factory
    ):
        # The old shape answered 503 after `_MAIN_THREAD_TIMEOUT_SECONDS` while the work carried
        # on — a false negative over a note that did get written. Nothing here is on a clock.
        import time

        def slow(text, _mode, _client):
            time.sleep(0.4)
            return {"summary": "Saved to Omnia::Phrase Check."}

        _service, port = service_factory(
            _lookup, save=slow, run_on_main=lambda work: work()
        )

        status, body = _post(port, "/check/save", {"text": "x"}, timeout=20)

        assert status == 200
        assert body["summary"] == "Saved to Omnia::Phrase Check."


class TestGivingUpOnTheMainThreadDoesNotSilentlyWrite:
    """Abandoning the wait cannot cancel the queued work — so the work has to be told.

    `call_on_main` posts a closure to Qt's event loop and stops waiting after five seconds. The
    closure is still on that queue and runs whenever the main thread frees up. That was harmless
    while every caller was a READ; once one of them writes to the collection, the 503 saying
    "nothing was saved" is asserted about a note that then exists — and the retry the message
    invites is a duplicate.
    """

    def test_work_that_wants_it_is_handed_the_abandoned_event(self, service_factory):
        seen: list = []
        service, _port = service_factory(_lookup, run_on_main=lambda work: work())

        service.call_on_main(lambda abandoned: seen.append(abandoned))

        assert seen and hasattr(seen[0], "is_set")

    def test_it_is_not_set_while_the_caller_is_still_waiting(self, service_factory):
        service, _port = service_factory(_lookup, run_on_main=lambda work: work())

        assert service.call_on_main(lambda abandoned: abandoned.is_set()) is False

    def test_it_is_set_once_the_caller_has_given_up(self, service_factory, monkeypatch):
        monkeypatch.setattr(
            "omnia.plugins.general.word_lookup.server.listener._MAIN_THREAD_TIMEOUT_SECONDS",
            0.2,
        )
        started = threading.Event()
        state: dict = {}

        def late(work):
            def run():
                started.set()
                threading.Event().wait(0.6)  # outlast the caller's patience
                work()

            threading.Thread(target=run, daemon=True).start()

        service, _port = service_factory(_lookup, run_on_main=late)

        def writer(abandoned):
            state["abandoned_when_it_ran"] = abandoned.is_set()

        with pytest.raises(TimeoutError):
            service.call_on_main(writer)
        assert started.wait(5)
        threading.Event().wait(1.0)  # let the queued work finish

        assert (
            state["abandoned_when_it_ran"] is True
        ), "the write had no way to know nobody was listening, so it wrote anyway"

    def test_a_plain_zero_argument_read_is_untouched(self, service_factory):
        # Every existing caller is one of these; passing them an argument they do not take
        # would turn a working read into a TypeError.
        service, _port = service_factory(_lookup, run_on_main=lambda work: work())

        assert service.call_on_main(lambda: "read") == "read"

    def test_a_callable_whose_signature_cannot_be_read_is_treated_as_a_read(
        self, service_factory
    ):
        # A builtin has no inspectable signature; guessing "it wants the event" would break it.
        service, _port = service_factory(_lookup, run_on_main=lambda work: work())

        assert service.call_on_main(dict) == {}

"""What one of the user's endpoints serves for a kind of AI work, asked of the endpoint itself.

The shared model picker never makes the learner type a model name: choosing **Remote → an
endpoint** lists the models that endpoint has for the picker's kind (``text``, ``image``,
``stt``, ``tts``). :class:`EndpointModelLister` asks, in this order:

1. **omnia-infer's prepared models** (``/admin/models?prepared=true`` with ``/admin/machine`` and
   ``/admin/selection``): every model of the kind the server offers AND has prepared, in EACH
   mode (ADR-067: a model runs in the mode chosen for it), each labelled with where it runs
   (``· CPU`` / ``· GPU``), whether it is served there, and "Ready" (its weights are there) or
   "downloads N MB" (what its pick fetches); served first, then recommended. The modes come too,
   an unsupported one with its reason. A key that may only use the server lists only what is
   served: nothing else could be picked with it. An omnia-infer older than 0.6 is said plainly.
2. Otherwise **the OpenAI listing** (``GET {base}/models``): the entries of the kind. A server
   that says no ``kind`` (vLLM, Ollama, LM Studio) lists everything as text, so the kind is
   then guessed from the id (``whisper`` is speech recognition, ``sdxl`` an image model, …).

An endpoint that cannot be reached, or lists nothing of the kind, gives a reason instead (and,
for an omnia-infer whose key may change it, where to pick one). Answers are kept per endpoint
and kind until a refresh asks again, so drawing a picker twice does not ask twice.

Pure, apart from the HTTP client it builds or is handed: no ``aqt``/``anki``. Blocking — call
it off the Qt main thread.
"""

from __future__ import annotations

import hashlib
import re
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.providers.errors import ProviderError

if TYPE_CHECKING:
    from omnia.core.runtime.omnia_infer.report import ServerCapabilities
    from omnia.core.runtime.wakers import RuntimeWaker

_logger = get_logger("providers")

#: The empty pair: no reason, no hint.
_NONE = Text("", "")  # i18n: keep (empty)

#: How each kind is named inside a sentence.
_KIND_WORDS = {
    "text": Text("text", "văn bản"),
    "image": Text("image", "hình ảnh"),
    "stt": Text("speech-recognition", "nhận dạng giọng nói"),
    "tts": Text("voice", "giọng đọc"),
    "embeddings": Text("sentence-vector", "vector câu"),
}

#: A model id that names its kind, for a server whose listing says no kind at all.
_GUESSES = {
    "stt": re.compile(
        r"whisper|transcri|speech[-_]?to[-_]?text|\bstt\b|\basr\b|parakeet"
    ),
    "tts": re.compile(r"\btts\b|text[-_]?to[-_]?speech|kokoro|piper|xtts"),
    "image": re.compile(
        r"dall-?e|sdxl|stable[-_]?diffusion|\bflux\b|imagen|\bsd[-_]?(xl|3|1\.5)|txt2img"
    ),
    "embeddings": re.compile(r"embed|minilm|\bbge\b|\be5[-_]|\bgte[-_]"),
}

_NO_ADDRESS = Text(
    "This endpoint has no Base URL: set it in AI settings → 🔑 Keys.",
    "Endpoint này chưa có Base URL: hãy đặt trong Cài đặt AI → 🔑 Key.",
)
_UNREACHABLE = Text(
    "Could not list the endpoint's models: {reason}",
    "Không lấy được danh sách model của endpoint: {reason}",
)
_EMPTY = Text(
    "This endpoint lists no {kind} model.",
    "Endpoint này không có model {kind} nào.",
)
_PICK_IN_KEYS = Text(
    "Pick one for it in AI settings → 🔑 Keys → its card, on the model's row.",
    "Hãy chọn một model cho nó trong Cài đặt AI → 🔑 Key → thẻ của nó, ở dòng của model.",
)
_START_IT = Text(
    "If it runs on this computer, press Retry to start it.",
    "Nếu nó chạy trên máy tính này, hãy bấm Thử lại để khởi động nó.",
)
_SERVED = Text("served", "đang phục vụ")
#: Its weights are on the server: a pick only loads it (§5.5).
_READY = Text("Ready", "Sẵn sàng")
#: Weights missing: what its pick downloads, the server's own size (§5.5).
_DOWNLOADS_SIZE = Text("downloads {size} MB", "tải {size} MB")
_DOWNLOADING = Text("downloading", "đang tải")
_RECOMMENDED = Text("recommended", "khuyên dùng")
_SLOW_ON_CPU = Text(
    "not recommended on CPU (slow)", "không khuyên dùng trên CPU (chậm)"
)
_SLOW = Text("slow here", "chậm trên máy này")


@dataclass(frozen=True)
class ModelFacts:
    """What a catalog says of one model, for a picker that draws them apart from its name.

    The cascading model menu shows where a model runs as a badge and a warning in its own
    colour; the one-line ``label`` of :class:`ModelList` carries the same facts for a select.
    """

    #: Where it runs: ``CPU`` or ``GPU``.
    runs_on: str = ""
    #: What else is true of it (served, downloaded, recommended), in the catalog's order.
    notes: tuple[Text, ...] = ()
    #: Why it is not worth running here ("not recommended on CPU (slow)"); empty when it is.
    warn: Text = _NONE
    #: The mode it is listed for (``cpu``/``gpu``) in a catalog with modes; ``""`` otherwise.
    mode: str = ""
    #: Whether the server serves it in that mode now.
    served: bool = False

    def payload(self) -> dict[str, Any]:
        """The facts as the menu reads them, in Omnia's current language."""
        facts: dict[str, Any] = {
            "runs_on": self.runs_on,
            "note": " · ".join(tr(note) for note in self.notes),
            "warn": tr(self.warn),
        }
        if self.mode:
            facts["mode"] = self.mode
            facts["served"] = self.served
        return facts


@dataclass(frozen=True)
class ModeOption:
    """One mode an omnia-infer endpoint offers: whether it can run there, and why not."""

    id: str
    supported: bool
    reason: Text = _NONE

    def payload(self) -> dict[str, Any]:
        """The mode as the pickers read it."""
        return {
            "id": self.id,
            "label": self.id.upper(),
            "supported": self.supported,
            "reason": tr(self.reason),
        }


@dataclass(frozen=True)
class ModelList:
    """What an endpoint answered for one kind: its models, or why there are none."""

    #: ``(value, label)`` pairs, in the order to offer them.
    models: tuple[tuple[str, str], ...] = ()
    error: Text = _NONE
    hint: Text = _NONE
    #: The 0.4 server-wide mode (``cpu``/``gpu``), when its catalog says; ``""`` otherwise.
    mode: str = ""
    #: A catalog's facts, one per entry of ``models`` (a model listed in both modes is two
    #: entries); a plain listing has none.
    facts: tuple[ModelFacts, ...] = ()
    #: The modes a catalog offers (CPU, GPU); none for a plain listing, which has no modes.
    modes: tuple[ModeOption, ...] = ()
    #: Whether the key asking may change what the server serves (an admin key).
    can_setup: bool = False

    def payload(self) -> dict[str, Any]:
        """The list as the picker reads it, its words in Omnia's current language."""
        models: list[dict[str, Any]] = []
        for index, (value, label) in enumerate(self.models):
            entry: dict[str, Any] = {"value": value, "label": label, "name": value}
            if index < len(self.facts):
                entry.update(self.facts[index].payload())
            models.append(entry)
        payload: dict[str, Any] = {
            "models": models,
            "error": tr(self.error),
            "hint": tr(self.hint),
            "mode": self.mode,
        }
        if self.modes:
            payload["modes"] = [mode.payload() for mode in self.modes]
            payload["can_setup"] = self.can_setup
        return payload


@dataclass
class _Cache:
    lists: dict[tuple[str, str, str, str], ModelList] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)
    #: Bumped by :meth:`EndpointModelLister.forget`: an answer asked for before it is not kept.
    generation: int = 0


class EndpointModelLister:
    """Lists an endpoint's models for a kind (see the module docstring).

    Args:
        llm: The LLM settings (``LLMSettings``), where the endpoints and their keys live.
        http: Builds the HTTP client; the default gives up after 8 seconds without a retry.
    """

    #: Answers kept for this Anki process, by ``(endpoint, base URL, kind)``.
    _cache: ClassVar[_Cache] = _Cache()

    def __init__(
        self, llm: Any, http: Optional[Callable[[], HttpClient]] = None
    ) -> None:
        self._llm = llm
        self._http = http or (
            lambda: UrllibHttpClient(timeout=8, retry=RetryPolicy(max_attempts=1))
        )

    def fetch(self, provider: str, kind: str, *, refresh: bool = False) -> ModelList:
        """The models endpoint ``provider`` serves for ``kind``; asked again with ``refresh``."""
        settings = self._llm.subsection(provider) if self._llm is not None else None
        base_url = str(getattr(settings, "base_url", "") or "").strip()
        if not base_url:
            return ModelList(error=_NO_ADDRESS)
        use_key = str(getattr(settings, "api_key", "") or "none")
        # The catalog is asked with the admin key when there is one (it reports what that
        # key may change); the OpenAI listing with the key the endpoint is used with.
        control = str(getattr(settings, "admin_token", "") or use_key)
        # The keys are part of what was asked: a corrected key on the card asks anew.
        secret = hashlib.sha256(f"{control}\n{use_key}".encode()).hexdigest()[:16]
        key = (self._llm.canonical_provider(provider), base_url, kind, secret)
        cache = type(self)._cache
        with cache.lock:
            if not refresh and key in cache.lists:
                return cache.lists[key]
            generation = cache.generation
        waker = self._waker(settings, base_url)
        if refresh and waker is not None:
            # Retry on this computer's runtime starts it (when the learner left it
            # running); merely drawing a picker never does.
            woken = self._wake(waker)
            if woken is not None:
                return woken
        # This computer's runtime, merely drawn: if it does not answer, Retry starts it.
        hint = _START_IT if waker is not None and not refresh else _NONE
        found = self._ask(base_url, control, use_key, kind, hint)
        if not found.error:  # a failure is asked again next time, never kept
            with cache.lock:
                # Not when the lists were forgotten meanwhile (a job changed what the server
                # serves): this answer may be from before.
                if cache.generation == generation:
                    cache.lists[key] = found
        return found

    @staticmethod
    def _waker(settings: object, base_url: str) -> Optional[RuntimeWaker]:
        """The waker of the runtime on this computer that serves the endpoint, or None."""
        from omnia.core.runtime.wakers import endpoint_waker

        return endpoint_waker(str(getattr(settings, "runtime", "") or ""), base_url)

    @staticmethod
    def _wake(waker: RuntimeWaker) -> Optional[ModelList]:
        """Start the runtime behind an endpoint; its refusal as a list, else None."""
        try:
            waker.wake()
        except ProviderError as exc:
            return ModelList(error=Text(str(exc), str(exc)))  # i18n: keep
        return None

    @classmethod
    def forget(cls) -> None:
        """Drop every kept answer (a test, or settings that moved every endpoint)."""
        with cls._cache.lock:
            cls._cache.lists.clear()
            cls._cache.generation += 1

    def _ask(
        self, base_url: str, control: str, token: str, kind: str, hint: Text = _NONE
    ) -> ModelList:
        """Ask the endpoint; ``hint`` goes with an unreachable one.

        omnia-infer's catalog is only a probe: a server that is not one (or refuses it, a
        stock one behind a proxy answering 403 or 405) is listed from ``/v1/models``. Only a
        server that cannot be reached at all is not asked twice, and an omnia-infer older than
        0.6 is said, not listed.
        """
        from omnia.core.providers.infer import ServerTooOldError

        http = self._http()
        caps: Optional[ServerCapabilities] = None
        try:
            caps = self._probe(base_url, control, token, http)
        except ServerTooOldError as exc:
            return ModelList(error=_reason_of(exc))
        except ProviderError as exc:
            if (
                exc.status_code is None
            ):  # unreachable: the listing would wait as long again
                _logger.info("providers: could not list %s models: %s", kind, exc)
                return ModelList(error=_UNREACHABLE.format(reason=exc), hint=hint)
            _logger.info("providers: no omnia-infer catalog (%s); listing models", exc)
        try:
            if caps is not None and kind in caps.models:
                return self._from_catalog(caps, kind)
            return self._from_listing(base_url, token, kind, http)
        except ProviderError as exc:
            _logger.info("providers: could not list %s models: %s", kind, exc)
            return ModelList(error=_UNREACHABLE.format(reason=exc), hint=hint)

    @staticmethod
    def _probe(
        base_url: str, control: str, token: str, http: HttpClient
    ) -> Optional[ServerCapabilities]:
        """omnia-infer's catalog (None: not one), asked with the admin key when there is one."""
        from omnia.core.providers.infer import (
            InferAdmin,
            InferClientFactory,
            NotInferServerError,
        )

        # Drawing a picker never starts a runtime: :meth:`fetch` wakes it when it may.
        admin = InferAdmin(factory=InferClientFactory(http, wake=False))
        try:
            try:
                return admin.catalog({"base_url": base_url, "api_key": control})
            except ProviderError as exc:
                if control == token or exc.status_code not in (401, 403):
                    raise
                # The optional admin key was refused (rotated, mistyped): the list is still
                # the endpoint's to give with the key it is used with.
                return admin.catalog({"base_url": base_url, "api_key": token})
        except NotInferServerError:
            return None

    @staticmethod
    def _from_catalog(caps: ServerCapabilities, kind: str) -> ModelList:
        """omnia-infer's prepared models of ``kind`` in each mode: served, then recommended,
        first; a use-only key's list holds only what is served."""
        from omnia.core.runtime.omnia_infer.report import MODES

        rows: list[tuple[tuple[bool, bool], str, ModelFacts]] = []
        for mode in MODES:
            for model in caps.offered(mode, kind):
                served = caps.served_mode(kind, model.id) == mode
                if not served and not caps.can_setup:
                    continue
                notes: list[Text] = [_SERVED] if served else []
                if model.ready:
                    notes.append(_READY)
                elif model.downloading:
                    notes.append(_DOWNLOADING)
                else:
                    notes.append(_DOWNLOADS_SIZE.format(size=model.weights_mib))
                warn = _NONE
                if model.recommended:
                    notes.append(_RECOMMENDED)
                elif not model.viable:
                    warn = _SLOW_ON_CPU if mode == "cpu" else _SLOW
                facts = ModelFacts(mode.upper(), tuple(notes), warn, mode, served)
                rows.append(((not served, not model.recommended), model.id, facts))
        # Stable: within each mode, served first, then recommended, then the server's order.
        rows.sort(key=lambda row: (MODES.index(row[2].mode), row[0]))
        modes = tuple(
            ModeOption(mode, caps.mode(mode).supported, caps.mode(mode).reason)
            for mode in MODES
        )
        if not rows:
            hint = _PICK_IN_KEYS if caps.can_setup else _NONE
            return ModelList(
                error=_EMPTY.format(kind=_kind_words(kind)),
                hint=hint,
                modes=modes,
                can_setup=caps.can_setup,
            )
        return ModelList(
            models=tuple((value, _label(value, facts)) for _, value, facts in rows),
            facts=tuple(facts for _, _, facts in rows),
            modes=modes,
            can_setup=caps.can_setup,
        )

    @staticmethod
    def _from_listing(
        base_url: str, token: str, kind: str, http: HttpClient
    ) -> ModelList:
        """The OpenAI listing's models of ``kind``; guessed from the ids when it says none."""
        from omnia.core.providers.llm.openai_compatible import OpenAICompatibleProvider

        listed = OpenAICompatibleProvider(
            api_key=token, base_url=base_url, http=http
        ).list_models()
        ids = EndpointModelLister.of_kind(kind, listed)
        if not ids:
            return ModelList(error=_EMPTY.format(kind=_kind_words(kind)))
        return ModelList(models=tuple((model_id, model_id) for model_id in ids))

    @staticmethod
    def of_kind(kind: str, listed: Sequence[Any]) -> list[str]:
        """The ids of ``kind`` in an OpenAI listing (``ListedModel`` entries).

        What the server labelled of the kind wins; only the entries it named no kind for are
        guessed (a stock server's whole list, or the odd unlabelled one) — a stock server
        reports its whisper and tts models as plain ``model`` entries, which would otherwise
        all count as text.
        """
        ids = [m.id for m in listed if m.labelled and m.kind == kind]
        ids += EndpointModelLister.guess(kind, [m.id for m in listed if not m.labelled])
        return ids

    @staticmethod
    def guess(kind: str, ids: Sequence[str]) -> list[str]:
        """The ids of ``kind`` in a listing that names no kind: by name, text the rest."""
        pattern = _GUESSES.get(kind)
        if pattern is not None:
            return [model_id for model_id in ids if pattern.search(model_id.lower())]
        return [
            model_id
            for model_id in ids
            if not any(other.search(model_id.lower()) for other in _GUESSES.values())
        ]


def _label(model_id: str, facts: ModelFacts) -> str:
    """``"whisper-small.en · CPU · downloaded · recommended"``: the model and its facts."""
    words = [model_id, facts.runs_on, *(tr(note) for note in facts.notes)]
    if str(facts.warn):
        words.append(tr(facts.warn))
    return " · ".join(words)


def _kind_words(kind: str) -> Text:
    """How ``kind`` is named inside a sentence (an unknown kind by its own name)."""
    return _KIND_WORDS.get(kind) or Text(kind, kind)  # i18n: keep (a kind's id)


def _reason_of(exc: ProviderError) -> Text:
    """``exc``'s own words as a pair (a :class:`Text` keeps its Vietnamese)."""
    from omnia.core.i18n import text_of

    reason = text_of(exc)
    if isinstance(reason, Text):
        return reason
    return Text(str(reason), str(reason))  # i18n: keep (the failure's own words)

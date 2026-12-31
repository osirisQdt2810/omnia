"""What one of the user's endpoints serves for a kind of AI work, asked of the endpoint itself.

The shared model picker never makes the learner type a model name: choosing **Remote → an
endpoint** lists the models that endpoint has for the picker's kind (``text``, ``image``,
``stt``, ``tts``). :class:`EndpointModelLister` asks, in this order:

1. **omnia-infer's installed models** (``/admin/models`` with ``/admin/machine``): every model
   of the kind the server has INSTALLED in EACH mode (ADR-067: a model runs in the mode chosen
   for it, named in each request's ``X-Omnia-Mode`` header), each labelled with where it runs
   (``· CPU`` / ``· GPU``), its size, and "Loaded now" while it runs; loaded first, then
   recommended. A model that is only supported (not installed) is never listed here: it is
   installed on the endpoint's card in 🔑 Keys. The modes come too, an unsupported one with its
   reason. An omnia-infer older than 0.8 is said plainly.
2. Otherwise **the OpenAI listing** (``GET {base}/models``): the entries of the kind. A server
   that says no ``kind`` (vLLM, Ollama, LM Studio) lists everything as text, so the kind is
   then guessed from the id (``whisper`` is speech recognition, ``sdxl`` an image model, …).

A sounds model (capability ``phonemes``, omnia-infer 1.2, ADR-101) is a speech model that hears
sounds: the kind ``phonemes`` lists only those, and ``stt`` never does. A scoring model (capability
``score``, omnia-infer 1.3: a Whisper model scoring candidate transcripts) is a speech model the
kind ``score`` lists, and only those. A live speech model (capability ``stream``, omnia-infer
1.5, ADR-120) is a speech model marked "live in the Assistant": its microphone transcribes with
it while the learner speaks. Only omnia-infer's catalog says which they are; an OpenAI listing
has none. Translation (kind ``translate``, ADR-176) lists the text models, those made only for
translation first: the ones the server says are, or whose id is a known family's.

An endpoint that cannot be reached, or lists nothing of the kind, gives a reason instead (and,
for an omnia-infer, where to install one: its card for a key that may, its admin otherwise). Answers are kept per endpoint
and kind until a refresh asks again (the learner opening the picker's list), so drawing a
picker twice does not ask twice. Each omnia-infer's catalog is kept too: whether one of its
models scores is then known without asking it again (:meth:`EndpointModelLister.catalog_scores`).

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

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, tr
from omnia.core.system.network.transport import (
    HttpClient,
    RetryPolicy,
    UrllibHttpClient,
)

if TYPE_CHECKING:
    from omnia.core.system.native_runtimes.omnia_infer.report import ServerCapabilities
    from omnia.core.system.native_runtimes.wakers import RuntimeWaker

_logger = get_logger("providers")

#: The empty pair: no reason, no hint.
_NONE = Text("", "")  # i18n: keep (empty)

#: How each kind is named inside a sentence.
_KIND_WORDS = {
    "text": Text("text", "văn bản"),
    "image": Text("image", "hình ảnh"),
    "stt": Text("speech-recognition", "nhận dạng giọng nói"),
    "tts": Text("voice", "giọng đọc"),
    "embeddings": Text("sentence-embedding", "nhúng câu"),
    "ocr": Text("text-in-pictures", "đọc chữ trong ảnh"),
    "phonemes": Text("sounds", "nghe âm"),
    "vad": Text("voice-activity", "nhận biết giọng nói"),
    "score": Text("scoring (Whisper)", "chấm điểm (Whisper)"),
    "translate": Text("translation", "dịch"),
}
#: The kind of model the server lists a picker's kind under: a sounds model and a scoring model
#: are speech ones, and text models translate.
_SERVER_KIND = {"phonemes": "stt", "score": "stt", "translate": "text"}
#: The kinds only omnia-infer's catalog can name: a plain listing says nothing of them.
_CATALOG_ONLY = frozenset({"phonemes", "score"})

#: A model id that names its kind, for a server whose listing says no kind at all.
_GUESSES = {
    "stt": re.compile(
        r"whisper|transcri|speech[-_]?to[-_]?text|\bstt\b|\basr\b|parakeet|moonshine|"
        r"canary|distil"
    ),
    "tts": re.compile(r"\btts\b|text[-_]?to[-_]?speech|kokoro|piper|xtts"),
    "image": re.compile(
        r"dall-?e|sdxl|stable[-_]?diffusion|\bflux\b|imagen|\bsd[-_]?(xl|3|1\.5)|txt2img"
    ),
    "embeddings": re.compile(r"embed|minilm|\bbge\b|\be5[-_]|\bgte[-_]"),
    # Only this family: other "ocr" models a stock server lists are chat models that take pictures.
    "ocr": re.compile(r"pp-?ocr"),
    "vad": re.compile(r"\bvad\b|silero|voice[-_]?activity"),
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
_INSTALL_IN_KEYS = Text(
    "Install one in AI settings → 🔑 Keys → its card.",
    "Hãy cài một model trong Cài đặt AI → 🔑 Key → thẻ của nó.",
)
_ASK_THE_ADMIN = Text(
    "Ask this server's admin to install one.",
    "Hãy nhờ người quản trị server này cài một model.",
)
_START_IT = Text(
    "If it runs on this computer, open the list again to start it.",
    "Nếu nó chạy trên máy tính này, hãy mở lại danh sách để khởi động nó.",
)
_LOADED = Text("Loaded now", "Đã nạp")
#: A speech model that transcribes live (omnia-infer 1.5's ``stream``, ADR-120).
_LIVE = Text("live in the Assistant", "trực tiếp trong Trợ lý")
_RECOMMENDED = Text("recommended", "khuyên dùng")
#: A text model made only for translation, in the translation list.
_TRANSLATES = Text("made for translation", "chuyên để dịch")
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
    #: What else is true of it (its size, loaded now, recommended), in the catalog's order.
    notes: tuple[Text, ...] = ()
    #: Why it is not worth running here ("not recommended on CPU (slow)"); empty when it is.
    warn: Text = _NONE
    #: The mode it is listed for (``cpu``/``gpu``) in a catalog with modes; ``""`` otherwise.
    mode: str = ""
    #: Whether the server runs it in that mode now (a request answers without a load).
    loaded: bool = False

    def payload(self) -> dict[str, Any]:
        """The facts as the menu reads them, in Omnia's current language."""
        facts: dict[str, Any] = {
            "runs_on": self.runs_on,
            "note": " · ".join(tr(note) for note in self.notes),
            "warn": tr(self.warn),
        }
        if self.mode:
            facts["mode"] = self.mode
            facts["loaded"] = self.loaded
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
    #: Whether the key asking may install and remove the server's models (the server says).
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
    #: Each omnia-infer's catalog as last read, by ``(endpoint, base URL, key)``.
    catalogs: dict[tuple[str, str, str], ServerCapabilities] = field(
        default_factory=dict
    )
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
        settings, base_url, use_key = self._endpoint(provider)
        if not base_url:
            return ModelList(error=_NO_ADDRESS)
        endpoint = self._kept_as(provider, base_url, use_key)
        key = (endpoint[0], endpoint[1], kind, endpoint[2])
        cache = type(self)._cache
        with cache.lock:
            if not refresh and key in cache.lists:
                return cache.lists[key]
            generation = cache.generation

        def keep(caps: ServerCapabilities) -> None:
            with cache.lock:
                if cache.generation == generation:  # not one read before a forget
                    cache.catalogs[endpoint] = caps

        waker = self._waker(settings, base_url)
        if refresh and waker is not None:
            # Opening the list of this computer's runtime starts it (when the learner left
            # it running); merely drawing a picker never does.
            woken = self._wake(waker)
            if woken is not None:
                return woken
        # This computer's runtime, merely drawn: if it does not answer, opening the list
        # starts it.
        hint = _START_IT if waker is not None and not refresh else _NONE
        found = self._ask(base_url, use_key, kind, hint, keep)
        if not found.error:  # a failure is asked again next time, never kept
            with cache.lock:
                # Not when the lists were forgotten meanwhile (a job changed what the server
                # has installed): this answer may be from before.
                if cache.generation == generation:
                    cache.lists[key] = found
        return found

    def catalog_scores(self, provider: str, model: str) -> bool:
        """Whether endpoint ``provider``'s omnia-infer catalog, as last read (a model picker
        of it was drawn this session), has ``model`` installed among the models that score
        transcripts: what its Scoring model picker offers (kind ``score``).

        Never asks the endpoint, so the reviewer may ask it on the Qt thread: False when its
        catalog was not read, or it has none (a whisper.cpp, speaches or vLLM server is no
        omnia-infer, and has no ``/v1/audio/score``).
        """
        from omnia.core.system.native_runtimes.omnia_infer.report import MODES

        _settings, base_url, use_key = self._endpoint(provider)
        if not base_url or not model:
            return False
        cache = type(self)._cache
        with cache.lock:
            caps = cache.catalogs.get(self._kept_as(provider, base_url, use_key))
        if caps is None:
            return False
        return any(
            listed.id == model and listed.installed and _fits("score", listed)
            for mode in MODES
            for listed in caps.offered(mode, _SERVER_KIND["score"])
        )

    def _endpoint(self, provider: str) -> tuple[Any, str, str]:
        """``(settings, base URL, key)`` of endpoint ``provider`` (no URL: ``""``)."""
        settings = self._llm.subsection(provider) if self._llm is not None else None
        base_url = str(getattr(settings, "base_url", "") or "").strip()
        # ONE key asks both the catalog (which says what that key may change) and the listing.
        return settings, base_url, str(getattr(settings, "api_key", "") or "none")

    def _kept_as(self, provider: str, base_url: str, key: str) -> tuple[str, str, str]:
        """What an endpoint's answers are kept under: the key is part of what was asked, so a
        corrected key on the card asks anew."""
        secret = hashlib.sha256(key.encode()).hexdigest()[:16]
        return self._llm.canonical_provider(provider), base_url, secret

    @staticmethod
    def _waker(settings: object, base_url: str) -> Optional[RuntimeWaker]:
        """The waker of the runtime on this computer that serves the endpoint, or None."""
        from omnia.core.system.native_runtimes.wakers import endpoint_waker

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
            cls._cache.catalogs.clear()
            cls._cache.generation += 1

    def _ask(
        self,
        base_url: str,
        token: str,
        kind: str,
        hint: Text = _NONE,
        keep: Optional[Callable[[ServerCapabilities], None]] = None,
    ) -> ModelList:
        """Ask the endpoint; ``hint`` goes with an unreachable one, and ``keep`` is handed
        the omnia-infer catalog read on the way.

        omnia-infer's catalog is only a probe: a server that is not one (or refuses it, a
        stock one behind a proxy answering 403 or 405) is listed from ``/v1/models``. Only a
        server that cannot be reached at all is not asked twice, and an omnia-infer older than
        0.8 is said, not listed.
        """
        from omnia.core.intelligence.providers.infer import ServerTooOldError

        http = self._http()
        caps: Optional[ServerCapabilities] = None
        try:
            caps = self._probe(base_url, token, http)
        except ServerTooOldError as exc:
            return ModelList(error=_reason_of(exc))
        except ProviderError as exc:
            if (
                exc.status_code is None
            ):  # unreachable: the listing would wait as long again
                _logger.info("providers: could not list %s models: %s", kind, exc)
                return ModelList(error=_UNREACHABLE.format(reason=exc), hint=hint)
            _logger.info("providers: no omnia-infer catalog (%s); listing models", exc)
        if caps is not None and keep is not None:
            keep(caps)
        if caps is not None and _SERVER_KIND.get(kind, kind) in caps.models:
            return self._from_catalog(caps, kind)
        if kind in _CATALOG_ONLY:
            # Only omnia-infer's catalog says which models hear sounds.
            return ModelList(error=_EMPTY.format(kind=_kind_words(kind)), hint=hint)
        try:
            found = self._from_listing(base_url, token, kind, http)
        except ProviderError as exc:
            if caps is None:
                _logger.info("providers: could not list %s models: %s", kind, exc)
                return ModelList(error=_UNREACHABLE.format(reason=exc), hint=hint)
            found = ModelList()
        if caps is not None and not found.models:
            # An omnia-infer with nothing of the kind installed: it says where to install
            # one (its card, or its admin), with its modes.
            return self._from_catalog(caps, kind)
        return found

    @staticmethod
    def _probe(
        base_url: str, token: str, http: HttpClient
    ) -> Optional[ServerCapabilities]:
        """omnia-infer's catalog (None: not one), asked with the endpoint's key."""
        from omnia.core.intelligence.providers.infer import (
            InferAdmin,
            NotInferServerError,
        )

        # Drawing a picker never starts a runtime: :meth:`fetch` wakes it when it may.
        admin = InferAdmin.for_endpoint(http=http)
        try:
            return admin.catalog({"base_url": base_url, "api_key": token})
        except NotInferServerError:
            return None

    @staticmethod
    def _from_catalog(caps: ServerCapabilities, kind: str) -> ModelList:
        """omnia-infer's installed models of ``kind`` in each mode: loaded, then recommended,
        first. One that is not installed is never listed: it is installed in 🔑 Keys."""
        from omnia.core.system.native_runtimes.omnia_infer.report import (
            MODES,
            size_text,
        )

        rows: list[tuple[tuple[bool, bool, bool], str, ModelFacts]] = []
        for mode in MODES:
            for model in caps.offered(mode, _SERVER_KIND.get(kind, kind)):
                if not model.installed or not _fits(kind, model):
                    continue
                size = size_text(model.size_mib)
                notes: list[Text] = [Text(size, size)]  # i18n: keep (a size)
                if model.loaded:
                    notes.append(_LOADED)
                if kind == "stt" and model.streams:
                    notes.append(_LIVE)
                translates = kind == "translate" and (
                    model.translates or _only_translates(model.id)
                )
                if translates:
                    notes.append(_TRANSLATES)
                warn = _NONE
                if model.recommended:
                    notes.append(_RECOMMENDED)
                elif not model.viable:
                    warn = _SLOW_ON_CPU if mode == "cpu" else _SLOW
                facts = ModelFacts(mode.upper(), tuple(notes), warn, mode, model.loaded)
                order = (not translates, not model.loaded, not model.recommended)
                rows.append((order, model.id, facts))
        # Stable: within each mode, made for translation (its own kind only), loaded first, then recommended, then the server's order.
        rows.sort(key=lambda row: (MODES.index(row[2].mode), row[0]))
        modes = tuple(
            ModeOption(mode, caps.mode(mode).supported, caps.mode(mode).reason)
            for mode in MODES
        )
        if not rows:
            hint = _INSTALL_IN_KEYS if caps.can_setup else _ASK_THE_ADMIN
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
        from omnia.core.intelligence.providers.llm.openai_compatible import (
            OpenAICompatibleProvider,
        )

        listed = OpenAICompatibleProvider(
            api_key=token, base_url=base_url, http=http
        ).list_models()
        ids = EndpointModelLister.of_kind(kind, listed)
        if kind == "stt":
            # A sounds model a listing labels speech cannot write words (ADR-101).
            from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels

            ids = [
                model_id
                for model_id in ids
                if not PhonemeModels.hears_sounds_only(model_id)
            ]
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
        if kind == "translate":
            # The text models translate too, after the ones made for it.
            made_for_it = [m.id for m in listed if m.labelled and m.kind == kind]
            text = EndpointModelLister.of_kind("text", listed)
            return made_for_it + sorted(text, key=lambda m: not _only_translates(m))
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


def _fits(kind: str, model: Any) -> bool:
    """Whether a catalog ``model`` of the server's kind is one a ``kind`` picker lists: only a
    sounds model for ``phonemes``, only a word model that scores for ``score`` (a sounds model
    scores too from omnia-infer 1.4, but Voice Answer offers it under Scoring method By
    sounds, as a ``phonemes`` model), never a sounds model for anything else."""
    if kind == "score":
        return bool(model.scores) and not model.hears_phonemes
    return bool(model.hears_phonemes) == (kind == "phonemes")


def _only_translates(model_id: str) -> bool:
    """Whether ``model_id`` names a known family of models made only for translation."""
    from omnia.core.intelligence.providers.translate.language_model import PromptStyles

    return PromptStyles.only_translates(model_id)


def _label(model_id: str, facts: ModelFacts) -> str:
    """``"whisper-small.en · CPU · 480 MB · recommended"``: the model and its facts."""
    words = [model_id, facts.runs_on, *(tr(note) for note in facts.notes)]
    if str(facts.warn):
        words.append(tr(facts.warn))
    return " · ".join(words)


def _kind_words(kind: str) -> Text:
    """How ``kind`` is named inside a sentence (an unknown kind by its own name)."""
    return _KIND_WORDS.get(kind) or Text(kind, kind)  # i18n: keep (a kind's id)


def _reason_of(exc: ProviderError) -> Text:
    """``exc``'s own words as a pair (a :class:`Text` keeps its Vietnamese)."""
    from omnia.core.language.i18n import text_of

    reason = text_of(exc)
    if isinstance(reason, Text):
        return reason
    return Text(str(reason), str(reason))  # i18n: keep (the failure's own words)

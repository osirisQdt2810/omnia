"""``InferScorer``: how well one clip fits candidate transcripts, by an endpoint's model.

omnia-infer 1.3's ``POST /v1/audio/score`` teacher-forces each candidate through a Whisper
decoder on the clip and answers its mean log-probability per token (length-normalised), so
``exp(a - b)`` says how likely candidate ``a`` is next to candidate ``b`` as what was said. From
1.4 (D49) a sounds model scores too: each candidate's phonemes force-aligned to the clip, the
mean per phoneme, with no prior over words, and it says what it heard
(:class:`~.score_sheet.ScoreSheet`). Only a model whose catalog row lists ``score`` can (every
Whisper and Distil-Whisper model, and the sounds model from 1.4); the Scoring model picker
lists only those (model kind ``score``).

The take goes as small as the transcription's, FLAC first, WAV to a server that refused FLAC
(:class:`~omnia.core.intelligence.providers.stt.upload.FlacSupport`, shared with it). A server
that refused to score at all (no route, or a model that cannot) is remembered for the session
(:class:`ScoreSupport`), so a guess that a speech model scores is not tried on it twice.

Pure, apart from the HTTP client it builds: no ``aqt``/``anki``. Blocking.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import audio_filename
from omnia.core.intelligence.providers.stt.upload import FlacSupport, TakeUpload
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

#: No Scoring model is chosen.
NO_MODEL = Text(
    "No Scoring model is chosen: pick one in Voice Answer → Recognition → Scoring model by "
    "words or by sounds.",
    "Chưa chọn Model chấm điểm: hãy chọn trong Voice Answer → Nhận dạng → Model chấm điểm "
    "theo từ hoặc theo âm.",
)
#: The server has no ``/v1/audio/score`` (older than 1.3).
TOO_OLD = Text(
    "This omnia-infer cannot score transcripts: update it to 1.3 or newer.",
    "omnia-infer này chưa chấm được bản chép lời: hãy cập nhật lên 1.3 trở lên.",
)
#: The model is not one that scores (the server refused it).
CANNOT_SCORE = Text(
    "{model} cannot score transcripts: pick a Whisper model or a sounds model as the Scoring "
    "model.",
    "{model} không chấm được bản chép lời: hãy chọn một model Whisper hoặc một model nghe âm "
    "làm Model chấm điểm.",
)
#: The answer held another number of scores than candidates sent.
_INCOMPLETE = Text(
    "The endpoint answered with fewer scores than candidates sent.",
    "Endpoint trả về ít điểm hơn số bản chép lời đã gửi.",
)


class ScoreSupport:
    """Whether a model on an endpoint scores, as far as its server answered this session.

    A server that refused to score (it has no ``/v1/audio/score``, or the model cannot score)
    is remembered per base URL and model, so the Scoring model Omnia only guessed (Voice
    Answer's speech model, with none chosen) is not tried on it again.
    """

    _refused: ClassVar[set[tuple[str, str]]] = set()
    _lock: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def refused(cls, base_url: str, model: str) -> bool:
        with cls._lock:
            return (base_url, model) in cls._refused

    @classmethod
    def refuse(cls, base_url: str, model: str) -> None:
        with cls._lock:
            cls._refused.add((base_url, model))

    @classmethod
    def forget(cls) -> None:
        """Drop every refusal (a test, or a server that changed)."""
        with cls._lock:
            cls._refused.clear()


class InferScorer:
    """Scores candidate transcripts of a clip with one endpoint's model.

    Args:
        config: The endpoint's flattened config (``base_url``, ``api_key``, ``runtime``) with
            the Scoring ``model`` and its ``mode``.
        factory: Builds the endpoint's clients (DIP; tests inject a fake one).
        http: An HTTP client for the default factory (ignored when ``factory`` is given).
    """

    def __init__(
        self,
        config: Mapping[str, Any],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory(http)

    @property
    def model(self) -> str:
        """The Scoring model's id (``""``: none chosen)."""
        return str(self._config.get("model", "") or "")

    def score(
        self,
        audio: bytes,
        candidates: Sequence[str],
        *,
        language: str = "",
        mime: str = "audio/wav",
    ) -> list[float]:
        """Each candidate's mean log-probability per token (per phoneme, from a sounds model)
        as the transcript of ``audio``, in the order sent (higher: likelier).

        Raises:
            ProviderError: No model is chosen, the server is older than 1.3, the model cannot
                score or is not installed, or the endpoint failed.
        """
        return list(self.weigh(audio, candidates, language=language, mime=mime).scores)

    def weigh(
        self,
        audio: bytes,
        candidates: Sequence[str],
        *,
        language: str = "",
        mime: str = "audio/wav",
    ) -> ScoreSheet:
        """The scores of ``candidates`` against ``audio`` with what a sounds model heard and
        read (:class:`ScoreSheet`).

        Raises:
            ProviderError: As :meth:`score`.
        """
        from omnia.core.intelligence.providers.infer.client import ErrorCode, InferError

        model = self.model
        if not model:
            raise ProviderError(NO_MODEL)
        client = self._factory.client(self._config)
        server = (str(self._config.get("base_url", "") or ""), model)
        try:
            # The same small upload as the transcription's: FLAC, or WAV where it was refused.
            _upload, reply = TakeUpload.shared().send(
                audio,
                mime,
                lambda take: client.score(
                    model,
                    take.data,
                    list(candidates),
                    audio_filename(take.mime),
                    language=language,
                ),
                server=server,
                error=InferError,
                refuses_flac=lambda exc: FlacSupport.about_audio(
                    exc.status, str(exc.message)
                ),
            )
        except InferError as exc:
            from omnia.core.system.native_runtimes.omnia_infer.report import (
                not_installed_text,
                refusal_text,
            )

            if exc.code in (ErrorCode.MODEL_NOT_INSTALLED, ErrorCode.UNKNOWN_MODEL):
                raise ProviderError(not_installed_text(model)) from exc
            if exc.status == 404:
                ScoreSupport.refuse(*server)
                raise ProviderError(TOO_OLD, status_code=404) from exc
            if exc.status == 400:
                ScoreSupport.refuse(*server)
                raise ProviderError(
                    CANNOT_SCORE.format(model=model), status_code=400
                ) from exc
            raise ProviderError(refusal_text(exc.code), status_code=exc.status) from exc
        if len(reply.scores) != len(candidates):
            raise ProviderError(_INCOMPLETE)
        sounds = bool(reply.phoneme_inventory)
        return ScoreSheet(
            tuple(float(row.logprob) for row in reply.scores),
            tuple(tuple(row.phonemes) for row in reply.scores) if sounds else (),
            tuple(reply.heard.split()) if sounds else (),
            str(reply.phoneme_inventory),
        )

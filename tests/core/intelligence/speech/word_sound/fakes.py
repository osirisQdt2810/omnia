"""Fakes for a word's sound: the provider hub that speaks, and the way to Anki."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AIChoice


class _TTS:
    def __init__(self, hub: FakeSoundHub, ext: str) -> None:
        self._hub = hub
        self.audio_ext = ext

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0) -> bytes:
        if self._hub.fail:
            raise ProviderError("offline")
        self._hub.spoken.append((text, lang, voice, speed))
        return b"ID3" + text.encode()


class FakeSoundHub:
    """A feature's provider hub: its sound choice, the Auto-detect voices, a TTS."""

    def __init__(self, choice: AIChoice | None = None, *, ext: str = "mp3") -> None:
        self.choice = choice or AIChoice()
        self.ext = ext
        self.auto: dict[str, tuple[str, str]] = {}
        self.fail = False
        self.built: list[dict] = []
        self.spoken: list[tuple] = []

    def sound_choice(self) -> AIChoice:
        return self.choice

    def resolve_auto_voice(self, lang: str) -> tuple[str, str]:
        if lang not in self.auto:
            raise ProviderError(f"no voice for {lang}")
        return self.auto[lang]

    def tts(self, **pin) -> _TTS:
        self.built.append(pin)
        return _TTS(self, self.ext)

    def tts_speed(self) -> float:
        return 1.0


class FakeSoundBridge:
    """The media folder and the background runner; a job waits for :meth:`run_deferred`."""

    def __init__(self, media: Path) -> None:
        self.media = media
        self.media.mkdir(parents=True, exist_ok=True)
        self.closed = False
        self.deferred: list[tuple[Any, Any, Any]] = []
        self.evals: list[str] = []
        self.asked_from: list[Any] = []
        self.tooltips: list[str] = []

    def media_dir(self) -> Path:
        if self.closed:
            raise AttributeError("no collection")
        return self.media

    def write_media(self, name: str, data: bytes) -> str:
        """As Anki: a name taken by other content is kept, and the new file is renamed."""
        path = self.media_dir() / name
        if path.is_file() and path.read_bytes() != data:
            digest = hashlib.sha1(data).hexdigest()
            path = path.with_name(f"{path.stem}-{digest}{path.suffix}")
        path.write_bytes(data)
        return path.name

    def run_in_background(self, op, on_success, on_failure) -> None:
        self.deferred.append((op, on_success, on_failure))

    def run_deferred(self) -> None:
        jobs, self.deferred = self.deferred, []
        for op, on_success, on_failure in jobs:
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

    def eval(self, js: str, context: Any) -> None:
        self.evals.append(js)
        self.asked_from.append(context)

    def tooltip(self, text: str, _period_ms: int) -> None:
        self.tooltips.append(text)

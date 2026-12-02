# omnia-user-tool: {"prompt": "Tạo audio cho MỌI synonym / antonym của từ (mỗi từ một file dùng chung _ow-<từ>.mp3), để card wordweb và dòng ≈/≠ đọc được từ xoay vòng. Từ nào đã có file thì dùng lại."}
from __future__ import annotations

import hashlib
import html
import os
import re
from typing import ClassVar

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.plugins.smart_notes.engine.generators import GenerationResult
from omnia.plugins.smart_notes.engine.tools import (
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolOutcome,
    ToolRequest,
    register_tool,
)

# The same voices and file names the card templates and the one-off batch use.
_VOICES = ["en-US-AndrewNeural", "en-US-BrianNeural", "en-US-EmmaNeural", "en-US-AvaNeural",
           "en-US-ChristopherNeural", "en-US-JennyNeural", "en-GB-RyanNeural", "en-GB-SoniaNeural"]


class RelationAudioPackParams(PersistedModel):
    """Options for the relation audio pack."""

    sources: str = Field("Synonyms, Antonyms", description="Comma-separated list fields to voice.")
    provider: str = Field("edge_tts", description="TTS provider for the word files.")


@register_tool("user:relation-audio-pack")
class RelationAudioPackTool(Tool):
    """One shared audio file per synonym / antonym word (_ow-<word>.mp3), made once, reused by every note."""

    name: ClassVar[str] = "user:relation-audio-pack"
    label: ClassVar[str] = "Relation Audio Pack"
    description: ClassVar[str] = "Shared _ow-<word>.mp3 files for every listed synonym / antonym."
    kinds: ClassVar[frozenset[str]] = frozenset({"text"})
    deterministic: ClassVar[bool] = False
    params_model: ClassVar[type[PersistedModel]] = RelationAudioPackParams

    @classmethod
    def referenced_fields(cls, params):
        return [s.strip() for s in str(params.get("sources", "") or "").split(",") if s.strip()]

    def run(self, request: ToolRequest, ctx: ToolContext) -> ToolOutcome:
        media = ctx.media_dir()
        if not media:
            return NotApplicable("no media folder")
        words = []
        for name in self.referenced_fields(request.params):
            for entry in _items(_field_value(request.fields, name)):
                word = re.sub(r"\s*\(.*$", "", entry).strip()
                if word and word.lower() not in (w.lower() for w in words):
                    words.append(word)
        if not words:
            return Empty("no synonyms or antonyms to voice")
        tts = ctx.providers.tts(provider=str(request.params.get("provider", "edge_tts") or "edge_tts"))
        made, files = 0, []
        for word in words:
            slug = re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", word.lower()))
            if not slug:
                continue
            fname = f"_ow-{slug}.mp3"
            files.append(fname)
            path = os.path.join(media, fname)
            if os.path.exists(path):
                continue
            voice = _VOICES[int(hashlib.sha1(word.lower().encode()).hexdigest(), 16) % len(_VOICES)]
            try:
                data = tts.synthesize(word, lang="en", voice=voice)
            except Exception as exc:  # one word failing must not lose the others
                ctx.logger.warning("relation-audio-pack: %s failed: %s", word, exc)
                continue
            with open(path + ".part", "wb") as fh:
                fh.write(data)
            os.replace(path + ".part", path)
            made += 1
        ctx.logger.info("relation-audio-pack: %d words, %d new files", len(files), made)
        return Produced(GenerationResult("text", text=" ".join(files)))


def _items(value):
    return [_plain(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", value or "", re.S | re.I) if _plain(li)]


def _plain(value):
    text = html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _field_value(fields, name):
    for key, value in fields.items():
        if key.strip().lower() == name.strip().lower():
            return str(value)
    return ""

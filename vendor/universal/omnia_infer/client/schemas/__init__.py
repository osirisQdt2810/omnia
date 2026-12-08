"""Every request/response shape of omnia-infer's API, as frozen stdlib dataclasses.

    values.py    Kind, Mode, Scope, ModelRef, Health, MODE_HEADER
    openai/      chat, completions, embeddings, transcription, speech, images, models
    admin/       machine, library, engines, jobs, settings, status

Import from the submodule that names the shape (``from omnia_infer.client.schemas.openai.chat
import ChatCompletionRequest``); this package holds no re-exports of its own, to keep one name
for one shape findable by the file that names it.
"""

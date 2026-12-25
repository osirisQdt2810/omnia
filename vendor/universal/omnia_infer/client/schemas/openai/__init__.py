"""The ``/v1`` (OpenAI-compatible) request/response shapes, one module per resource.

    chat.py           ChatMessage, ChatCompletionRequest, ChatCompletion, ChatCompletionChunk
    completions.py    CompletionRequest, Completion
    embeddings.py      EmbeddingRequest, EmbeddingList
    transcription.py  TranscriptionForm, Transcription, VerboseTranscription; the live sockets'
                      StreamStart, StreamEvent (1.5), ActivityStart, ActivityEvent (1.7)
    speech.py         SpeechRequest, VoiceInfo, VoiceList
    images.py         ImageRequest, ImageList; OcrPage (``POST /v1/ocr``, 1.6)
    models.py         ModelObject, ModelList
"""

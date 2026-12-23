"""The ``/v1`` (OpenAI-compatible) request/response shapes, one module per resource.

    chat.py           ChatMessage, ChatCompletionRequest, ChatCompletion, ChatCompletionChunk
    completions.py    CompletionRequest, Completion
    embeddings.py      EmbeddingRequest, EmbeddingList
    transcription.py  TranscriptionForm, Transcription, VerboseTranscription
    speech.py         SpeechRequest, VoiceInfo, VoiceList
    images.py         ImageRequest, ImageList; OcrPage (``POST /v1/ocr``, 1.6)
    models.py         ModelObject, ModelList
"""

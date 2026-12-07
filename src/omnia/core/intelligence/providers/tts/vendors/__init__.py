"""TTS engines that synthesize on another machine's server, reached over the network.

* :mod:`.edge` — Microsoft Edge's read-aloud voices, keyless, over a websocket;
* :mod:`.edge_drm` — the ``Sec-MS-GEC`` token every Edge request carries;
* :mod:`.google_translate` — Google Translate's keyless voice, one per language;
* :mod:`.google_cloud` — Google Cloud Text-to-Speech, with a service account;
* :mod:`.openai_compatible` — the OpenAI-family speech endpoints (OpenAI, OpenRouter, a server
  of your own).

Docstring only, nothing imported: :mod:`omnia.core.intelligence.providers.tts` imports the engines itself, in
the order they register in.

Modules:

- ``edge_drm``: The Edge read-aloud ``Sec-MS-GEC`` DRM token, version 2 (pure stdlib, headless).
- ``edge``: Microsoft Edge neural TTS — free, no API key, strong quality (incl. Vietnamese).
- ``google_cloud``: Google Cloud Text-to-Speech provider (REST).
- ``google_translate``: Free, key-free TTS via the Google Translate speech endpoint
  (gTTS-style).
- ``openai_compatible``: OpenAI-compatible TTS provider (``/audio/speech``).
"""

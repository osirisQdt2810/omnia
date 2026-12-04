"""TTS engines that synthesize on another machine's server, reached over the network.

* :mod:`.edge_tts` — Microsoft Edge's read-aloud voices, keyless, over a websocket;
* :mod:`.edge_drm` — the ``Sec-MS-GEC`` token every Edge request carries;
* :mod:`.google_translate` — Google Translate's keyless voice, one per language;
* :mod:`.google_cloud` — Google Cloud Text-to-Speech, with a service account;
* :mod:`.openai_compatible` — the OpenAI-family speech endpoints (OpenAI, OpenRouter, a server
  of your own).

Docstring only, nothing imported: :mod:`omnia.core.providers.tts` imports the engines itself, in
the order they register in.
"""

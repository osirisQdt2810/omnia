"""TTS engines that run on this computer, in a runtime venv Omnia installs (ADR-005).

* :mod:`.managed_server` — the base of an engine served by a local server Omnia starts and stops;
* :mod:`.kokoro` — Kokoro-82M, with :mod:`.kokoro_server`, the script its runtime venv runs;
* :mod:`.viettts` — VietTTS, Vietnamese;
* :mod:`.piper` — Piper, one ``.onnx`` voice per language, with :mod:`.voice_models`, where a
  voice is found or downloaded.

Docstring only, nothing imported: :mod:`omnia.core.providers.tts` imports the engines itself, in
the order they register in. :mod:`.kokoro_server` stays beside :mod:`.kokoro`, which launches it
by path.

Modules:

- ``kokoro``: Kokoro-82M — open-weight (Apache-2.0) English neural TTS, run locally (MP3
  output).
- ``kokoro_server``: Kokoro-82M speech server, executed INSIDE the add-on-managed ``kokoro``
  venv (ADR-005).
- ``managed_server``: An OpenAI-compatible voice whose server Omnia can start itself in a
  managed venv (ADR-005).
- ``piper``: Piper TTS — local, offline, open-source (WAV output).
- ``viettts``: VietTTS — fully open-source, self-hosted Vietnamese TTS
  (``dangvansam/viet-tts``).
- ``voice_models``: On-demand piper voice models — resolve locally, else fetch once into
  ``user_files``.
"""

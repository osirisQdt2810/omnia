"""TTS engines that run on this computer, in a runtime venv Omnia installs (ADR-005).

* :mod:`.managed_server` — the base of an engine served by a local server Omnia starts and stops;
* :mod:`.kokoro` — Kokoro-82M, with :mod:`.kokoro_server`, the script its runtime venv runs;
* :mod:`.viettts` — VietTTS, Vietnamese;
* :mod:`.piper` — Piper, one ``.onnx`` voice per language, with :mod:`.voice_models`, where a
  voice is found or downloaded.

Docstring only, nothing imported: :mod:`omnia.core.providers.tts` imports the engines itself, in
the order they register in. :mod:`.kokoro_server` stays beside :mod:`.kokoro`, which launches it
by path.
"""

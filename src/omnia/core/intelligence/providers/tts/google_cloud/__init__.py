"""Google Cloud Text-to-Speech, with a service account (REST).

One implementation of :class:`~omnia.core.intelligence.providers.tts.provider.TTSProvider`:
``api`` holds it; importing the package registers it.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.tts.google_cloud.api import GoogleCloudTTS

__all__ = ["GoogleCloudTTS"]

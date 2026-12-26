"""Edge's English voices by country (:data:`MORE_VOICES`), offered to whoever picks a voice.

Apart from the provider's curated voices on purpose: a random voice picks among those, so a new
one there would move notes to another voice (ADR-025). Ids as Edge's ``voices/list`` serves
them; it serves some of them only in some regions, so a voice may be refused elsewhere.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.tts.provider import TTSVoice

_FEMALE, _MALE = "Female", "Male"
#: ``(locale, country, name, gender)``; the plain ids are ``<locale>-<name>Neural``.
_ENGLISH = (
    ("en-US", "US", "Ava", _FEMALE),
    ("en-US", "US", "Andrew", _MALE),
    ("en-US", "US", "Emma", _FEMALE),
    ("en-US", "US", "Brian", _MALE),
    ("en-US", "US", "Jenny", _FEMALE),
    ("en-US", "US", "Christopher", _MALE),
    ("en-US", "US", "Michelle", _FEMALE),
    ("en-US", "US", "Eric", _MALE),
    ("en-US", "US", "Roger", _MALE),
    ("en-US", "US", "Steffan", _MALE),
    ("en-GB", "UK", "Hollie", _FEMALE),
    ("en-GB", "UK", "Oliver", _MALE),
    ("en-AU", "Australia", "Natasha", _FEMALE),
    ("en-AU", "Australia", "WilliamMultilingual", _MALE),
    ("en-CA", "Canada", "Clara", _FEMALE),
    ("en-CA", "Canada", "Liam", _MALE),
    ("en-IE", "Ireland", "Emily", _FEMALE),
    ("en-IE", "Ireland", "Connor", _MALE),
    ("en-NZ", "New Zealand", "Molly", _FEMALE),
    ("en-NZ", "New Zealand", "Mitchell", _MALE),
    ("en-IN", "India", "Neerja", _FEMALE),
    ("en-IN", "India", "Prabhat", _MALE),
)

MORE_VOICES: list[TTSVoice] = [
    TTSVoice(
        "edge_tts",
        f"{locale}-{name}Neural",
        f"English ({country})",
        name.removesuffix("Multilingual"),
        gender,
        "",
        "en",
    )
    for locale, country, name, gender in _ENGLISH
]

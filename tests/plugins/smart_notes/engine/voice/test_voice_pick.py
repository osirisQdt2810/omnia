"""Tests for "Random voice (<Language>)": parsing, the stable pick, the resolver, the catalog.

The pick is what users feel: the same note must keep its voice across devices, runs and entry
paths (Preview has no note id, a batch has one), and a seed list that grows must move as few
notes as possible. Pure logic — no Anki, no network; the pipeline tests run the real ``ai`` and
``cloze_audio`` tools against a recording fake voice.
"""

from __future__ import annotations

import logging
import random
import struct
import unicodedata

import pytest

from omnia.core.audio.wav import SAMPLE_WIDTH, WavClip
from omnia.core.providers.tts import TTSVoice, voices_for
from omnia.plugins.smart_notes.config import (
    CompiledToolSpec,
    SmartNotesFieldConfig,
    SmartNotesFieldRule,
    SmartNotesNoteTypeConfig,
)
from omnia.plugins.smart_notes.engine import GenerationService, compile_field_rule
from omnia.plugins.smart_notes.engine.tools import GenerationPipeline, ToolContext
from omnia.plugins.smart_notes.engine.voice.language import LanguageGuess
from omnia.plugins.smart_notes.engine.voice.voice_pick import (
    RandomVoice,
    RandomVoiceResolver,
    random_voice_catalog,
)

_LOGGER = "omnia.test.voice_pick"


def _voice(voice_id: str, lang: str = "vi", name: str = "", gender: str = "Female"):
    return TTSVoice("fake", voice_id, "Lang", name or voice_id, gender, "", lang)


_VI = [_voice("vi-A"), _voice("vi-B", gender="Male"), _voice("vi-C")]


def _rule(**kwargs) -> SmartNotesFieldRule:
    base = {
        "kind": "tts",
        "base_field": "Word",
        "source_field": "Word",
        "target_field": "Audio",
        "provider": "fake",
        "voice": "random:vi",
    }
    base.update(kwargs)
    return SmartNotesFieldRule(**base)


def _resolver(voices=None) -> RandomVoiceResolver:
    seed = _VI if voices is None else voices
    return RandomVoiceResolver(logging.getLogger(_LOGGER), lambda provider: seed)


def _seeds(count: int) -> list[str]:
    return [f"word{i}\x1fAudio" for i in range(count)]


class TestRandomVoiceParse:
    @pytest.mark.parametrize("value", ["", "vi-VN-HoaiMyNeural", "Random:vi", "x"])
    def test_a_non_random_value_is_none(self, value):
        assert RandomVoice.parse(value) is None

    @pytest.mark.parametrize("value", ["random:vi", "random:VI ", "random: vi"])
    def test_the_language_is_normalised(self, value):
        assert RandomVoice.parse(value) == RandomVoice("vi")

    def test_a_three_letter_code_is_accepted(self):
        assert RandomVoice.parse("random:fil") == RandomVoice("fil")

    @pytest.mark.parametrize(
        "value", ["random:", "random:vi-VN", "random:v", "random:1a"]
    )
    def test_a_malformed_language_parses_as_random_with_no_language(self, value):
        assert RandomVoice.parse(value) == RandomVoice("")

    def test_value_round_trips(self):
        assert RandomVoice.parse("random:VI").value == "random:vi"
        assert RandomVoice.parse(RandomVoice("ja").value) == RandomVoice("ja")


class TestCandidates:
    def test_only_the_language_is_kept_deduplicated_and_sorted(self):
        voices = [_voice("vi-C"), _voice("en-A", "en"), _voice("vi-A"), _voice("vi-C")]

        got = RandomVoice("vi").candidates(voices)

        assert [v.voice for v in got] == ["vi-A", "vi-C"]

    def test_no_language_has_no_candidates(self):
        assert RandomVoice("").candidates(_VI) == []


class TestPick:
    @pytest.mark.parametrize(
        ("seed", "expected"),
        [("run\x1fAudio", "vi-A"), ("ăn\x1fAudio", "vi-B"), ("house\x1fAudio", "vi-C")],
    )
    def test_the_pick_is_pinned(self, seed, expected):
        """Golden values: every device must agree, so the hash may never silently change."""
        assert RandomVoice("vi").pick(_VI, seed).voice == expected

    def test_the_pick_ignores_the_list_order(self):
        shuffled = list(_VI)
        random.Random(7).shuffle(shuffled)
        for seed in _seeds(50):
            assert (
                RandomVoice("vi").pick(shuffled, seed).voice
                == RandomVoice("vi").pick(_VI, seed).voice
            )

    def test_two_voices_split_the_notes_evenly(self):
        picks = [RandomVoice("vi").pick(_VI[:2], seed).voice for seed in _seeds(2000)]

        assert 0.45 <= picks.count("vi-A") / 2000 <= 0.55

    def test_three_voices_split_the_notes_evenly(self):
        picks = [RandomVoice("vi").pick(_VI, seed).voice for seed in _seeds(2000)]

        for voice in _VI:
            assert 0.28 <= picks.count(voice.voice) / 2000 <= 0.39

    def test_adding_a_voice_only_moves_notes_to_it(self):
        before = {s: RandomVoice("vi").pick(_VI[:2], s).voice for s in _seeds(500)}
        after = {s: RandomVoice("vi").pick(_VI, s).voice for s in _seeds(500)}

        moved = {s for s in before if before[s] != after[s]}
        assert moved
        assert {after[s] for s in moved} == {"vi-C"}

    def test_removing_a_voice_only_moves_its_own_notes(self):
        before = {s: RandomVoice("vi").pick(_VI, s).voice for s in _seeds(500)}
        after = {s: RandomVoice("vi").pick(_VI[:2], s).voice for s in _seeds(500)}

        moved = {s for s in before if before[s] != after[s]}
        assert moved
        assert {before[s] for s in moved} == {"vi-C"}

    def test_no_candidate_picks_nothing(self):
        assert RandomVoice("ja").pick(_VI, "run") is None


class TestSeed:
    def test_markup_whitespace_and_case_do_not_matter(self):
        typed = RandomVoiceResolver.seed(_rule(), {"Word": "<b>Run</b>&nbsp; "})
        clipped = RandomVoiceResolver.seed(_rule(), {"Word": "run"})

        assert typed == clipped

    def test_decomposed_and_composed_input_give_one_seed(self):
        # A decomposed Vietnamese keyboard reaches the Add dialog's ✨ un-normalised; Anki
        # NFC-normalises on save, so both forms must seed alike.
        nfd = unicodedata.normalize("NFD", "tiếng")
        nfc = unicodedata.normalize("NFC", "tiếng")
        assert nfd != nfc

        assert RandomVoiceResolver.seed(_rule(), {"Word": nfd}) == (
            RandomVoiceResolver.seed(_rule(), {"Word": nfc})
        )

    def test_decomposed_and_composed_input_pick_one_voice(self):
        words = ["tiếng", "người", "Việt", "đường", "ước"]
        for word in words:
            picks = {
                _resolver()
                .resolve(_rule(), {"Word": unicodedata.normalize(form, word)})
                .voice
                for form in ("NFC", "NFD")
            }
            assert len(picks) == 1, word

    def test_the_target_field_is_part_of_it(self):
        fields = {"Word": "run"}

        assert RandomVoiceResolver.seed(
            _rule(target_field="Audio"), fields
        ) != RandomVoiceResolver.seed(_rule(target_field="Example audio"), fields)

    def test_a_missing_base_gives_a_constant_seed(self):
        assert RandomVoiceResolver.seed(_rule(), {}) == RandomVoiceResolver.seed(
            _rule(), {"Word": ""}
        )
        assert RandomVoiceResolver.seed(_rule(base_field=""), {"Word": "run"}) == (
            RandomVoiceResolver.seed(_rule(), {})
        )

    def test_the_note_id_does_not_matter(self):
        fields = {"Word": "run"}

        picks = {_resolver().resolve(_rule(), fields, n).voice for n in (0, 1, 123)}

        assert len(picks) == 1


class TestResolver:
    @pytest.mark.parametrize(
        "rule",
        [
            _rule(kind="text"),
            _rule(voice="vi-VN-HoaiMyNeural"),
            _rule(voice=""),
        ],
    )
    def test_anything_but_a_random_tts_voice_is_the_same_object(self, rule):
        assert _resolver().resolve(rule, {"Word": "run"}) is rule

    def test_a_random_voice_becomes_a_candidate(self):
        rule = _rule(language="")

        got = _resolver().resolve(rule, {"Word": "run"}, 7)

        assert got.voice in {v.voice for v in _VI}
        assert got.language == ""
        assert rule.voice == "random:vi"  # the input is not mutated

    def test_two_resolvers_agree(self):
        fields = {"Word": "ăn"}

        assert (
            _resolver().resolve(_rule(), fields).voice
            == _resolver().resolve(_rule(), fields).voice
        )

    def test_no_provider_falls_back_to_auto_detect_in_that_language(self, caplog):
        caplog.set_level(logging.WARNING, logger=_LOGGER)

        got = _resolver().resolve(_rule(provider=""), {"Word": "run"})

        assert (got.voice, got.language) == ("", "vi")
        assert len(caplog.records) == 1

    def test_no_candidate_falls_back_and_warns_once(self, caplog):
        caplog.set_level(logging.WARNING, logger=_LOGGER)
        resolver = _resolver()

        got = [resolver.resolve(_rule(voice="random:ja"), {"Word": w}) for w in "abc"]

        assert {(r.voice, r.language) for r in got} == {("", "ja")}
        assert len(caplog.records) == 1
        assert "run" not in caplog.text  # never note content

    def test_a_malformed_value_keeps_the_rules_language(self, caplog):
        caplog.set_level(logging.WARNING, logger=_LOGGER)

        got = _resolver().resolve(
            _rule(voice="random:vi-VN", language="en"), {"Word": "run"}
        )

        assert (got.voice, got.language) == ("", "en")
        assert len(caplog.records) == 1

    def test_a_single_candidate_is_used_without_a_warning(self, caplog):
        caplog.set_level(logging.WARNING, logger=_LOGGER)

        got = _resolver([_voice("vi-A")]).resolve(_rule(), {"Word": "run"})

        assert got.voice == "vi-A"
        assert caplog.records == []

    def test_the_pick_is_logged_at_debug_without_content(self, caplog):
        caplog.set_level(logging.DEBUG, logger=_LOGGER)

        got = _resolver().resolve(_rule(), {"Word": "secretword"}, 42)

        assert got.voice in caplog.text and "42" in caplog.text
        assert "secretword" not in caplog.text


class TestCatalog:
    def test_edge_offers_vietnamese_with_both_voices(self):
        entries = {
            e["value"]: e for e in random_voice_catalog(["edge_tts"])["edge_tts"]
        }

        vi = entries["random:vi"]
        assert vi["label"] == "Random voice (Vietnamese)"
        assert vi["lang"] == "vi"
        assert vi["voices"] == ["HoaiMy · Female", "NamMinh · Male"]

    def test_entries_are_sorted_by_label(self):
        labels = [e["label"] for e in random_voice_catalog(["edge_tts"])["edge_tts"]]

        assert labels == sorted(labels)

    def test_a_single_candidate_language_is_not_offered(self):
        seed = [_voice("vi-A"), _voice("vi-B"), _voice("ja-A", "ja")]

        got = random_voice_catalog(["fake"], lambda provider: seed)

        assert [e["value"] for e in got["fake"]] == ["random:vi"]

    def test_a_voice_with_no_name_or_gender_is_labelled_by_its_id(self):
        seed = [
            TTSVoice("fake", "vi-A", "Lang", "", "", "", "vi"),
            _voice("vi-B", name="B"),
        ]

        got = random_voice_catalog(["fake"], lambda provider: seed)

        assert got["fake"][0]["voices"] == ["vi-A", "B · Female"]

    def test_a_code_the_resolver_would_reject_is_not_offered(self):
        seed = [_voice("a", "zh-Hans"), _voice("b", "zh-Hans")]

        assert random_voice_catalog(["fake"], lambda provider: seed) == {}

    def test_a_provider_with_no_named_voices_offers_none(self):
        assert random_voice_catalog(["google_translate"]) == {}

    def test_a_language_missing_from_languages_uses_its_code(self):
        seed = [_voice("x-A", "xx"), _voice("x-B", "xx", gender="")]

        got = random_voice_catalog(["fake"], lambda provider: seed)

        assert got["fake"][0]["label"] == "Random voice (xx)"
        assert got["fake"][0]["voices"] == ["x-A · Female", "x-B"]

    def test_it_reads_the_curated_seed_by_default(self):
        vi = [v.voice for v in voices_for("edge_tts") if v.lang_code == "vi"]

        assert len(vi) >= RandomVoice.MIN_OFFERED


# --- through the real pipeline -------------------------------------------------------------


class _RecordingTTS:
    """A WAV voice recording which voice id every synthesis was asked for."""

    audio_ext = "wav"

    def __init__(self) -> None:
        self.voices: list[str | None] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.voices.append(voice)
        frames = struct.pack("<h", 1000) * (2205 * max(len(text), 1))
        return WavClip(1, SAMPLE_WIDTH, 22050, frames).to_bytes()


class _Hub:
    """A ProviderHub-shaped stub: every TTS provider is the one recording voice."""

    def __init__(self, tts: _RecordingTTS) -> None:
        self._tts = tts
        self.tts_providers: list[str] = []

    def tts(self, *, provider: str = ""):
        self.tts_providers.append(provider)
        return self._tts

    def tts_speed(self):
        return 1.0

    def resolve_auto_voice(self, lang: str, *, reason: str = ""):
        return "fallback", "auto-voice"


class _NoDetector:
    def detect(self, providers, text):
        return LanguageGuess()


_EDGE_VI = {v.voice for v in voices_for("edge_tts") if v.lang_code == "vi"}


def _audio_field(**kwargs) -> SmartNotesFieldConfig:
    base = {
        "field": "Audio",
        "enabled": True,
        "type": "tts",
        "provider": "edge_tts",
        "voice": "random:vi",
    }
    base.update(kwargs)
    return SmartNotesFieldConfig(**base)


class TestPipelineResolvesRandomVoice:
    def test_notes_are_spread_over_both_voices(self):
        tts = _RecordingTTS()
        service = GenerationService(_Hub(tts), detect_tts_language=False)
        rule = compile_field_rule(_audio_field(), "Word")

        for i in range(40):
            service.generate(rule, {"Word": f"từ {i}"})

        assert set(tts.voices) == _EDGE_VI

    def test_the_same_note_keeps_its_voice(self):
        tts = _RecordingTTS()
        service = GenerationService(_Hub(tts), detect_tts_language=False)
        rule = compile_field_rule(_audio_field(), "Word")

        service.generate(rule, {"Word": "ăn"})
        service.generate(rule, {"Word": "<i>Ăn</i>"})

        assert len(set(tts.voices)) == 1

    @pytest.mark.parametrize("word", ["ăn", "uống", "ngủ", "chạy", "đi"])
    def test_preview_and_a_saved_note_agree(self, word):
        """Preview has no note id; a batch/editor run has one. Both must pick the same."""
        preview_tts, note_tts = _RecordingTTS(), _RecordingTTS()
        config = SmartNotesNoteTypeConfig(
            note_type="Vocab", base_field="Word", fields=[_audio_field()]
        )

        GenerationService(_Hub(preview_tts), detect_tts_language=False).generate(
            compile_field_rule(_audio_field(), "Word"), {"Word": word}
        )
        _results, blocked, failed = GenerationService(
            _Hub(note_tts), detect_tts_language=False
        ).generate_note(config, {"Word": word, "Audio": ""}, note_id=123)

        assert (blocked, failed) == ([], [])
        assert preview_tts.voices == note_tts.voices
        assert preview_tts.voices[0] in _EDGE_VI

    def test_cloze_audio_speaks_every_piece_in_one_concrete_voice(self):
        tts = _RecordingTTS()
        ctx = ToolContext(
            providers=_Hub(tts),
            detector=_NoDetector(),
            logger=logging.getLogger(_LOGGER),
        )
        rule = SmartNotesFieldRule(
            kind="tts",
            base_field="Word",
            target_field="Sentence (audio)",
            provider="edge_tts",
            voice="random:vi",
            tools=(
                CompiledToolSpec(
                    name="cloze_audio", params={"source_field": "Sentence"}
                ),
            ),
        )

        result = GenerationPipeline(ctx).run(
            rule, {"Word": "sat", "Sentence": "The cat {{c1::sat}} down."}
        )

        assert result.produced is not None, result.summary
        assert len(tts.voices) >= 2
        assert len(set(tts.voices)) == 1
        assert tts.voices[0] in _EDGE_VI

    def test_an_injected_resolver_is_used(self):
        tts = _RecordingTTS()
        ctx = ToolContext(
            providers=_Hub(tts),
            detector=_NoDetector(),
            logger=logging.getLogger(_LOGGER),
        )
        resolver = RandomVoiceResolver(
            logging.getLogger(_LOGGER), lambda provider: [_voice("only", "vi")]
        )

        GenerationPipeline(ctx, resolver).run(
            compile_field_rule(_audio_field(), "Word"), {"Word": "ăn"}
        )

        assert tts.voices == ["only"]


_KOKORO_EN = {v.voice for v in voices_for("kokoro") if v.lang_code == "en"}


class TestKokoroRandomVoice:
    """``random:en`` on a kokoro row draws from Kokoro's curated English voices."""

    def test_the_picker_offers_random_english_for_kokoro(self):
        (entry,) = random_voice_catalog(["kokoro"])["kokoro"]

        assert entry["value"] == "random:en"
        assert entry["label"] == "Random voice (English)"
        assert len(entry["voices"]) == len(_KOKORO_EN) >= 13
        assert "Heart · Female" in entry["voices"]

    def test_the_resolver_pins_a_curated_kokoro_voice(self):
        resolver = RandomVoiceResolver(logging.getLogger(_LOGGER))
        rule = _rule(provider="kokoro", voice="random:en")

        got = resolver.resolve(rule, {"Word": "leadership"})

        assert got.voice in _KOKORO_EN
        assert got.provider == "kokoro"

    def test_notes_are_spread_over_american_and_british_voices(self):
        tts = _RecordingTTS()
        service = GenerationService(_Hub(tts), detect_tts_language=False)
        rule = compile_field_rule(
            _audio_field(provider="kokoro", voice="random:en"), "Word"
        )

        for i in range(80):
            service.generate(rule, {"Word": f"answer {i}"})

        picked = set(tts.voices)
        assert picked <= _KOKORO_EN
        assert len(picked) >= 8
        assert {voice[0] for voice in picked} == {"a", "b"}

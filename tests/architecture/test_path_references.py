"""Every path-like reference in tracked prose resolves: a comment, a docstring, a guide.

A move rewrites an import (something runs it); it does not rewrite a sibling pointer sitting in
a comment or a guide, and nothing short of reading every file catches those by hand — which is
exactly how round after round of this PR's own review kept finding one more. This is the
general form of that check: every ``src/omnia`` Python comment and docstring, every JS/CSS/HTML
comment, every guide and every top-level ``.claude`` doc, and every test module's comments and
docstrings, scanned for three shapes —

* a dotted ``omnia.…`` module or attribute chain, checked by actually importing the longest
  module prefix and checking the attribute remainder — :class:`~.test_import_paths._PathResolver`,
  the same resolver :mod:`tests.architecture.test_docstring_refs` already reuses across test
  modules, not a weaker lookalike: ``"omnia"`` alone is a real module (``src/omnia/__init__.py``),
  so a check that stops at "some prefix is A module" is a tautology — every such token would
  "resolve" through the package root no matter what garbage follows it;
* a slash path rooted at ``core``/``gui``/``plugins`` (``src/omnia``-relative), with or
  without a real extension on the last segment — ``gui/shell/kit/assets.with_tokens`` is read as
  the path ``gui/shell/kit/assets``, the ``.with_tokens`` left unchecked, since this shorthand
  names a module and one of its functions, not a file;
* a bare dotted chain written relative to the surrounding package — this repo's most common and
  most fragile style (`` ``feedback.recheck_choice.RecheckChoice`` `` inside
  ``voice_answer/config.py``, a sibling's name with no ``omnia.`` or section prefix at all).
  Resolved against the *referencing* file's own package and its ancestors first (the file that
  writes ``domain.answer_source`` is itself ``omnia.plugins.reviewing.voice_answer``, so that is
  tried, then ``…reviewing``, then ``…plugins``, then ``omnia`` — a deleted ``domain/`` resolves
  at none of them and is correctly reported dangling, not waved through because *some* package
  named ``domain`` happens to still exist elsewhere in the tree); only once that fails is it
  matched loosely as a suffix of any real module's dotted name, for the cross-package references
  that style is also used for (``smart_notes.toolbox.user.naming`` written in
  ``library/install/smart_notes_entry.py``, nowhere near ``smart_notes`` itself). A short,
  finite list of first words (``self``, ``window``, …) is never a reference at all — a local
  variable, a JS global, a Qt/Anki API entry point — and is skipped before either check runs.

— and asserts each one names something real. A floor and a bite test (below) keep this file from
silently going vacuous the way the dotted branch above once did for an entire round.

:data:`_ALLOWED` is the escape hatch for a token that reads like a path but is not one — a
hypothetical example illustrating a naming rule (``tests/architecture/test_names.py``'s own
``hub/hub.py``), a real file outside this check's reach (a dotted module path that is not under
``omnia`` at all, such as a packaging artefact's own name), never a real reference left dangling
by a move. ``.claude/DECISIONS.md``, ``JOURNAL.md`` and ``FEATURE_LOG.md`` are append-only logs
whose entire content is a history of paths that used to exist; excluded here rather than
threaded with per-entry exemptions.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Optional

import pytest

from tests.architecture.source_tree import SourceTree
from tests.architecture.test_import_paths import _PathResolver
from tests.conftest import REPO_ROOT

SRC = REPO_ROOT / "src" / "omnia"
#: How many distinct tokens the walk must find at least, so this cannot go quietly vacuous the
#: way the dotted branch once did for a whole round (~500 dotted + ~250 slash/relative today).
MIN_TOKENS = 700

#: The kinds of file this test reads comments/docstrings out of.
_SCANNED_EXTS = (".py", ".js", ".css", ".html")
#: Every real extension a slash path's last segment, or a bare basename, is checked against.
_FILE_EXTS = (*_SCANNED_EXTS, ".json", ".sh")

#: ``{root segment: where it resolves from}``. ``core``/``gui``/``plugins`` are ``src/omnia``-
#: relative (the convention every docstring already writes them in); ``tests``/``scripts`` spell
#: their own repo-root-relative path in full, since nothing else would tell the two apart.
_ROOTS = {
    "core": REPO_ROOT / "src" / "omnia",
    "gui": REPO_ROOT / "src" / "omnia",
    "plugins": REPO_ROOT / "src" / "omnia",
    "tests": REPO_ROOT,
    "scripts": REPO_ROOT,
}

#: A dotted ``omnia.`` module/attribute chain.
_DOTTED = re.compile(r"\bomnia(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
#: A slash path rooted at one of :data:`_ROOTS`'s keys, 2+ segments, an optional real extension
#: on the last one, with a word boundary after so a longer extension (``.json`` after ``.js``)
#: is never cut short. A trailing ``.attr`` that is not a real extension is not consumed: the
#: path up to it is what gets checked (``gui/shell/kit/assets.with_tokens`` reads as the path
#: ``gui/shell/kit/assets``, the ``.with_tokens`` left unchecked — this shorthand names a module
#: and one of its functions, not a file).
_REPO_PATH = re.compile(
    r"\b(?:core|gui|plugins|tests|scripts)(?:/[\w-]+)+(?:\.(?:py|js|css|html|json|sh)\b)?"
)
#: A bare dotted chain written relative to the surrounding package, or to one of
#: ``core``/``gui``/``plugins`` with no ``omnia.`` prefix (``core.providers.registry`` rather
#: than ``omnia.core.providers.registry`` — a style this repo's own docstrings already use,
#: e.g. ``core.components.services.lookup``), always inside a double-backtick literal (the
#: convention every such reference in this repo already uses), 2+ segments.
_RELATIVE_DOTTED = re.compile(r"``([a-z_][a-zA-Z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)``")
#: The root words :data:`_DOTTED` already owns (``omnia``, matched with or without backticks),
#: plus ``tests``/``scripts`` (they spell their own repo-root-relative path in full; this shape
#: does not handle them). A :data:`_RELATIVE_DOTTED` match starting with one of these is the
#: same reference, read twice, and is dropped. ``core``/``gui``/``plugins`` are deliberately NOT
#: here: unlike :data:`_DOTTED` and :data:`_REPO_PATH`, neither requires an ``omnia.`` prefix or
#: a slash, so a bare ``core.providers.registry`` is caught by no other shape and must be kept —
#: resolved in :func:`_resolves` against ``omnia.<token>``.
_RESERVED_ROOTS = frozenset({"omnia", "tests", "scripts"})
#: :data:`_ROOTS` keys that are ``src/omnia``-relative (unlike ``tests``/``scripts``, which spell
#: their own repo-root path in full): the heads a bare :data:`_RELATIVE_DOTTED` match may name
#: instead of ``omnia.`` itself.
_SECTION_ROOTS = frozenset({"core", "gui", "plugins"})

#: Logs whose entire content narrates paths that used to exist; excluded rather than threaded
#: with a per-entry exemption (CONVENTIONS: these are append-only history).
_HISTORY_LOGS = frozenset({"DECISIONS.md", "JOURNAL.md", "FEATURE_LOG.md"})

#: A dotted ``omnia.…`` token whose *last* segment is one of these is a real filename, not a
#: module: ``omnia.toml``/``omnia.example.toml`` (the config), ``omnia.log`` (the crash log),
#: ``omnia.ankiaddon`` (the built distributable), ``omnia.git`` (a bare clone URL). Dozens of
#: comments/guides name these; nothing under ``src/omnia`` is itself named any of them, so this
#: is a blanket rule rather than a per-file :data:`_ALLOWED` entry for each mention.
_FILENAME_SUFFIXES = frozenset({"toml", "log", "ankiaddon", "git"})

#: ``(file relative to the repo root, token)`` a human confirmed is not a dangling reference —
#: a deliberately historical mention (past tense, narrating what a path used to be) or a
#: hypothetical example, never a live reference a move could leave dangling.
_ALLOWED: frozenset[tuple[str, str]] = frozenset(
    {
        # R8's own illustration of a name repeating its path's last word: invented, not real.
        ("tests/architecture/test_names.py", "hub/hub.py"),
        ("tests/architecture/test_names.py", "guard/scope_guard.py"),
        # "generic layer packages under plugins/gui" — prose shorthand for "plugins or gui",
        # not a path (there is no package literally named ``plugins/gui``).
        ("tests/architecture/test_names.py", "plugins/gui"),
        # "once stayed at `plugins/smart_notes`" (ADR-039) — explicitly past tense.
        ("tests/architecture/test_sections.py", "plugins/smart_notes"),
        # "the venv-side servers that used to be exempted here (…) are gone" — explicitly past
        # tense; the two tokens are a single path split across a wrapped ``#:`` comment line.
        (
            "tests/architecture/test_module_length.py",
            "core/system/native_runtimes/speech/server",
        ),
        (
            "tests/architecture/test_module_length.py",
            "core/intelligence/providers/tts/local/kokoro_server.py",
        ),
        # "handy for tests/JS docs" — "tests and JS docs", not a path.
        ("src/omnia/core/reviewer/web_injector.py", "tests/JS"),
        # A templated output filename (``live_100notes_<date>.json``); ``<date>`` is not a word
        # character, so the token the regex sees stops mid-name. Nothing to resolve: it names no
        # file until a real date is substituted in.
        (
            "tests/benchmarks/smart_notes_live.py",
            "tests/benchmarks/data/live_100notes_",
        ),
        # ``tests/i18n/pending/*.txt`` is read with ``directory.glob(...) if directory.is_dir()
        # else []`` (i18n_collect.Pending.load): the folder need not exist while no lane has an
        # unfinished area, which is the state today.
        (".claude/CONVENTIONS.md", "tests/i18n/pending"),
        ("tests/i18n/test_completeness.py", "tests/i18n/pending"),
        ("tests/i18n/i18n_collect.py", "tests/i18n/pending"),
        # A docstring's own placeholder for "some attribute of some class" — invented, not real.
        ("tests/architecture/test_import_paths.py", "omnia.x.Class.method"),
        # test_mechanical_diff.py's fixture is a fabricated ``BASE`` source string the test
        # mutates to exercise the diff tool; its crude ``#.*`` comment scan (``_py_blocks``)
        # cannot tell that string's contents apart from a real comment. ``omnia.core.config``
        # (the fixture's "old" path) and ``omnia.a.b``/``omnia.a.b.models`` (its "new" ones,
        # after a simulated rename) are both invented for the fixture, never a real reference.
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.core.config"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.core.config.models"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.a.b"),
        ("tests/scripts/ci/test_mechanical_diff.py", "omnia.a.b.models"),
        # ``ImportRef``'s own docstring example of a relative import's absolute form — invented.
        ("tests/architecture/source_tree.py", "a.b"),
        # ``target_problem``'s own docstring naming the general shape it resolves — invented.
        ("tests/architecture/test_import_paths.py", "module.attr.attr"),
        # CONVENTIONS illustrating the three ways a docstring may cite a sibling module by its
        # bare stem — ``stem``/``stem.py``/``stem.Class`` are all placeholders, not a real file.
        (".claude/CONVENTIONS.md", "stem.Class"),
        (".claude/CONVENTIONS.md", "stem.py"),
        # A sound-tag example (``[sound:plunge.mp3]``) illustrating the field-text convention,
        # not a real shipped file.
        (
            "src/omnia/plugins/editing/note_maintenance/tasks/extract_audio_file_name/rewrite.py",
            "plunge.mp3",
        ),
        # Below: found once the bare-dotted-chain check stopped accepting ANY prefix match
        # (round 7's "head.garbage" gap) and started validating the remainder as a real
        # attribute chain. None of these heads went in :data:`_NON_REFERENCE_HEADS` — unlike
        # that set's existing entries, each one below IS also a real module's own bare stem
        # somewhere in this tree (``card.py``, ``session.py``, ``choice.py``…), so excluding the
        # head outright would blind this check to a genuinely dangling reference through that
        # real module instead.
        #
        # A real Anki ``Card``/reviewer-JS object's own attribute, described in prose — the
        # object lives in ``anki``/the webview, never a module this tree indexes.
        ("src/omnia/plugins/reviewing/memory_stage/asking/recall.py", "card.ivl"),
        ("src/omnia/plugins/reviewing/memory_stage/asking/recall.py", "card.type"),
        ("src/omnia/plugins/general/word_lookup/search/card_ranking.py", "card.type"),
        ("src/omnia/plugins/grading/answer_grading/__init__.py", "card.did"),
        ("src/omnia/plugins/grading/answer_grading/__init__.py", "card.odid"),
        ("src/omnia/core/system/anki_compat/cards.py", "card.custom_data"),
        ("src/omnia/core/system/anki_compat/cards.py", "card.decay"),
        ("src/omnia/core/system/anki_compat/cards.py", "card.last_review_time"),
        ("src/omnia/core/system/anki_compat/cards.py", "card.mod"),
        ("tests/smoke/run_smoke.py", "card.mod"),
        ("tests/smoke/run_smoke.py", "card.type"),
        ("src/omnia/plugins/progress/cultivation/scoring/memory.py", "cards.data"),
        ("src/omnia/core/system/anki_compat/reviewer.py", "changes.note_text"),
        ("src/omnia/core/system/anki_compat/reviewer.py", "document.body"),
        # Anki's real ``Editor`` object (``aqt.editor``), described the same way.
        (
            "src/omnia/plugins/intelligence/smart_notes/generation/field_menu.py",
            "editor.currentField",
        ),
        (
            "src/omnia/plugins/intelligence/smart_notes/generation/editor.py",
            "editor.note",
        ),
        # A local variable's own attribute, described in a docstring — ``store``/``rule``/
        # ``entry``/``choice``/``settings``/``summary``/``runner``/``session``/``web``/
        # ``payload`` name an instance in scope, not a module.
        ("src/omnia/plugins/intelligence/smart_notes/config.py", "store.save"),
        ("tests/plugins/intelligence/smart_notes/test_smart_notes.py", "store.save"),
        (
            "tests/plugins/intelligence/smart_notes/generation/records/test_store.py",
            "store.save",
        ),
        (
            "tests/plugins/intelligence/smart_notes/engine/voice/test_language.py",
            "rule.language",
        ),
        (
            "tests/plugins/intelligence/smart_notes/engine/batching/test_batching.py",
            "entry.get",
        ),
        ("src/omnia/core/intelligence/providers/hub/builder.py", "choice.model"),
        (
            "src/omnia/core/intelligence/providers/hub/builder.py",
            "settings.endpoint_model",
        ),
        (
            "src/omnia/plugins/intelligence/smart_notes/generation/batch/write_back.py",
            "summary.processed",
        ),
        (
            "src/omnia/core/system/native_runtimes/venvs/interpreter.py",
            "runner.which",
        ),
        ("src/omnia/core/components/logs/session.py", "session.enable"),
        ("src/omnia/core/reviewer/web_injector.py", "web.eval"),
        ("src/omnia/gui/grading/settings/grading_status/web/pill.js", "payload.bar"),
        ("src/omnia/core/language/i18n/ui_setting.py", "ui.language"),
        ("src/omnia/core/system/anki_compat/tasks.py", "progress.timer"),
        ("tests/plugins/reviewing/auto_flip/test_auto_flip.py", "progress.timer"),
        # ``NativeRuntimeSpec``'s own fields, described from the argument named ``spec`` —
        # the SAME word also names three real, unrelated ``spec.py`` modules elsewhere in the
        # tree (``omnia_infer``, Sample Library's thread-view, Memory Stages' overlay), so this
        # is a local-parameter reading, not a reference to any of those.
        ("src/omnia/core/system/native_runtimes/runtime.py", "spec.label"),
        ("src/omnia/core/system/native_runtimes/runtime.py", "spec.name"),
        ("src/omnia/core/system/native_runtimes/runtime.py", "spec.section"),
        ("src/omnia/core/system/native_runtimes/runtime.py", "spec.size_hint"),
        ("src/omnia/core/system/native_runtimes/venvs/manager.py", "spec.mode"),
        ("src/omnia/core/system/native_runtimes/venvs/manager.py", "spec.name"),
        ("src/omnia/core/system/native_runtimes/venvs/manager.py", "spec.port"),
        (
            "src/omnia/core/system/native_runtimes/omnia_infer/spec.py",
            "selection.choices",
        ),
        (
            "src/omnia/core/system/native_runtimes/omnia_infer/spec.py",
            "selection.on_gpu",
        ),
        # A namespaced STRING identifier (a config path or a published service-capability
        # name, e.g. ``CAPABILITY = "word_lookup.port"``), never a Python dotted path, even
        # though it is written the same way.
        ("src/omnia/gui/reviewing/auto_flip/deck_options.py", "auto_flip.per_deck"),
        (
            "src/omnia/plugins/reviewing/auto_flip/timing/delays.py",
            "settings.per_deck",
        ),
        (
            "src/omnia/gui/shell/settings/form/kinds.py",
            "overdue_guard.force_again_after_days",
        ),
        ("src/omnia/gui/shell/settings/form/kinds.py", "word_lookup.port"),
        ("tests/conftest.py", "smart_notes.regeneration"),
        (
            "tests/plugins/general/word_lookup/sources/test_regeneration.py",
            "smart_notes.regeneration",
        ),
        # A bottom-bar button id (``"<plugin id>.<button name>"``), not a path.
        (
            "src/omnia/plugins/reviewing/voice_answer/panel/check_button.py",
            "voice_answer.pron",
        ),
        ("src/omnia/core/reviewer/bottom_bar/button.py", "voice_answer.pron"),
        (
            "src/omnia/plugins/reviewing/voice_answer/panel/answer_by.py",
            "voice_answer.answer_by",
        ),
        # ``llm``/``tts`` naming which SIDE of the provider layer owns the class, not an
        # (unexported) import path — the real class lives deeper, in each side's own
        # ``openai_compatible`` package.
        (
            "src/omnia/core/intelligence/providers/openai_family.py",
            "llm.OpenAICompatibleProvider",
        ),
        (
            "src/omnia/core/intelligence/providers/openai_family.py",
            "tts.OpenAICompatibleTTS",
        ),
        # A TOML config path (``[llm.openai] api_key = …`` / ``[tts.openai] api_key = …``), not
        # a Python one.
        (
            "src/omnia/core/components/config/repository/provider_writer.py",
            "llm.openai.api_key",
        ),
        (
            "src/omnia/core/components/config/repository/provider_writer.py",
            "tts.openai.api_key",
        ),
        # A real hostname, not a reference.
        ("src/omnia/core/intelligence/providers/registry.py", "api.openai.com"),
        # A wire-protocol string/literal filename example, not a Python path: a refused upload
        # content type, an Edge-TTS message header, an OpenAI SSE object type.
        ("src/omnia/core/intelligence/providers/stt/provider.py", "audio.bin"),
        (
            "src/omnia/core/intelligence/providers/tts/edge/__init__.py",
            "speech.config",
        ),
        (
            "src/omnia/core/intelligence/providers/llm/openai_compatible/stream_decoder.py",
            "chat.completion.chunk",
        ),
        # rslib's own Rust source, outside this Python tree entirely.
        (
            "tests/plugins/samples/library/learning_quiz_page.py",
            "template.rs",
        ),
        # Anki's real ``col.models`` manager (``anki.collection``), not a module this tree owns
        # — unlike Omnia's own, unrelated ``core/components/config/models.py``.
        ("tests/plugins/samples/library/library_fakes.py", "models.new"),
        # A literal Windows executable name, not a reference.
        ("src/omnia/core/sync/tailscale/detector.py", "tailscale.exe"),
        # ``envs.py``'s own docstring illustrating its general read pattern — ``NAME`` is a
        # placeholder for "any knob", and ``OMNIA_LLM_TEMPERATURE`` the naming CONVENTION a
        # per-call knob follows (``OMNIA_{PLUGIN}_{FUNCTION}_TEMPERATURE``), not a knob that
        # exists under that exact bare name.
        ("src/omnia/envs.py", "envs.NAME"),
        ("src/omnia/envs.py", "envs.OMNIA_LLM_TEMPERATURE"),
        # A literal recording filename example (``take.wav`` → ``take-1.wav`` → …), not a path.
        (
            "src/omnia/plugins/intelligence/smart_notes/toolbox/user/media_sample.py",
            "take.wav",
        ),
    }
)


def _py_blocks(text: str) -> list[str]:
    """Every ``#`` comment (crudely — no string-literal awareness) and docstring in ``text``."""
    blocks = [m.group(0) for m in re.finditer(r"#.*", text)]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return blocks
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            doc = ast.get_docstring(node)
            if doc:
                blocks.append(doc)
    return blocks


def _comment_blocks(text: str, suffix: str) -> list[str]:
    """Every comment-ish block of ``text``, by its file kind — never a string or code body."""
    if suffix == ".py":
        return _py_blocks(text)
    if suffix in (".js", ".css"):
        return re.findall(r"/\*.*?\*/", text, re.DOTALL) + re.findall(r"//[^\n]*", text)
    if suffix == ".html":
        return re.findall(r"<!--.*?-->", text, re.DOTALL)
    if suffix == ".md":
        return [text]
    return []


def _tokens(blocks: list[str]) -> set[str]:
    found: set[str] = set()
    for block in blocks:
        found.update(m.group(0) for m in _DOTTED.finditer(block))
        found.update(m.group(0) for m in _REPO_PATH.finditer(block))
        found.update(
            m.group(1)
            for m in _RELATIVE_DOTTED.finditer(block)
            if m.group(1).split(".", 1)[0] not in _RESERVED_ROOTS
        )
    return found


#: First words a bare dotted chain can start with that are never an Omnia-relative reference —
#: found by sweeping every :data:`_RELATIVE_DOTTED` match across the *whole* tree (not just the
#: four plugin trees the round-6 review swept) and reading each one by hand, once a deleted
#: package's name (``domain``) could no longer vacuously "resolve" by merely existing
#: *somewhere*. Every real Python module name here, every stdlib one included, so this never
#: goes stale as the stdlib does.
_STDLIB_HEADS = frozenset(sys.stdlib_module_names)
#: What is left after the stdlib: a local variable's name in a docstring describing its own
#: attribute (``note.fields``, ``request.note_id``, ``provider.name``, ``exc.body``…), a
#: self/cls/Qt-or-JS-API entry point (``self.x``, ``window.omniaVoice``, ``col.sched``,
#: ``aqt.qt``, ``mw.addonManager``, ``validity.badInput``), a real but external package this
#: tree does not index (``anki.*`` — the real Anki package, not Omnia's own; ``edge_tts`` — the
#: upstream reference implementation a test cross-checks against, never vendored here), or a
#: literal filename/model name/URL this shape also matches (``prefs21.db``, ``small.en``,
#: ``pkgs.tailscale.com``, ``__init__.py``). None is a package name this codebase would ever
#: give one of its own modules — Omnia's naming convention favours specific, descriptive,
#: often-compound names (CONVENTIONS, "Package structure"), not a bare common noun.
_NON_REFERENCE_HEADS = _STDLIB_HEADS | frozenset(
    {
        "self",
        "cls",
        "window",
        "col",
        "ctx",
        "aqt",
        "mw",
        "myview",
        "sample",
        "anki",
        "taskman",
        "webview",
        "option",
        "field_info",
        "note",
        "run",
        "extensions",
        "build",
        "request",
        "dag",
        "state",
        "logic",
        "pkgs",
        "metrics",
        "decks",
        "sched",
        "mpv",
        "sound",
        "python",
        "parts",
        "exc",
        "provider",
        "generationConfig",
        "delta",
        "prompt_tokens_details",
        "stream_options",
        "data",
        "message",
        "validity",
        "repo",
        "profile",
        "prefs21",
        "db",
        "edge_tts",
        "small",
        "fake_dom",
        "mock",
        "patch",
        "pytest",
        "monkeypatch",
        "__init__",
        # The managed sidecar's OWN package (ADR-049/061): installed into its runtime venvs,
        # never this dev venv, so it cannot be indexed — unlike Omnia's own
        # ``core/system/native_runtimes/omnia_infer`` (the control logic for it), which is
        # always spelled in full, never bare.
        "omnia_infer",
    }
)


def _relative_to_package(token: str, package: str, resolver: _PathResolver) -> bool:
    """Whether ``token`` resolves written relative to ``package`` or one of its ancestors.

    ``voice_answer.config`` (``omnia.plugins.reviewing.voice_answer``) writing
    ``feedback.recheck_choice.RecheckChoice`` tries
    ``…voice_answer.feedback.recheck_choice.RecheckChoice`` first, then ``…reviewing.feedback…``,
    then ``…plugins.feedback…``, then ``omnia.feedback…`` — the file's own package is always tried
    before any of its ancestors, so a name that exists both there and, coincidentally, higher up
    the tree still resolves at the closest, intended one.
    """
    parts = package.split(".")
    return any(
        not resolver.target_problem(".".join([*parts[:cut], token]))
        for cut in range(len(parts), 0, -1)
    )


#: A bare dotted chain's trailing segment that names a real but unindexed sibling FILE, never a
#: Python attribute: :data:`_FILENAME_SUFFIXES` (``toml``/``log``/``ankiaddon``/``git``) plus
#: every non-``.py`` :data:`_SCANNED_EXTS`/``json``/``sh``. Trusted blanket, same as an
#: ``omnia.``-prefixed token ending in one of these — this check indexes no file but a real
#: ``.py`` module, so it could never confirm or deny one either way.
_UNINDEXED_EXTS = frozenset({"js", "css", "html", "json", "sh"} | _FILENAME_SUFFIXES)


class _RelativeIndex:
    """What a bare, package-relative dotted reference (``domain.recheck_choice.RecheckChoice``,
    no ``omnia.``/section prefix at all) is checked against: the referencing file's own package
    and its ancestors first (precise — a deleted package resolves at none of them), a known-noise
    skiplist next, and only then the LONGEST real module suffix the token starts with, its own
    remainder resolved as that module's real attribute chain — never just assumed, the way
    checking an ever-shorter prefix for *membership alone* once let ``head.garbage`` resolve the
    moment ``head`` alone matched some unrelated real module, silently dropping everything written
    after it — for a reference written relative to a different package than the one that holds
    the file.
    """

    def __init__(self, tree: SourceTree, resolver: _PathResolver) -> None:
        self._resolver = resolver
        #: Every real module's OWN dotted name, by every dotted suffix it owns (itself
        #: included): ``omnia.plugins.reviewing.voice_answer.feedback.recheck_choice`` is filed
        #: under ``recheck_choice``, ``feedback.recheck_choice``,
        #: ``voice_answer.feedback.recheck_choice``… up to its own full name, so the longest
        #: matching suffix can be resolved back to the real module(s) it names.
        self._suffixes: dict[str, list[str]] = {}
        for name in tree.modules:
            parts = name.split(".")
            for cut in range(len(parts)):
                self._suffixes.setdefault(".".join(parts[cut:]), []).append(name)

    def resolves(self, token: str, package: Optional[str]) -> bool:
        """Whether ``token`` is a real reference, ``package`` being the referencing file's own
        dotted package (``None`` for a file this check cannot anchor, e.g. a guide or a doc).
        """
        parts = token.split(".")
        if parts[0] in _NON_REFERENCE_HEADS:
            return True
        if len(parts) > 1 and parts[-1] in _UNINDEXED_EXTS:
            return True
        if len(parts) > 1 and parts[-1] == "py":
            # ``registry.py`` names the sibling module ``registry`` itself (CONVENTIONS' bare-
            # stem idiom), not a real ``.py`` attribute: resolve the stem, drop the extension.
            parts = parts[:-1]
            token = ".".join(parts)
        if package is not None and _relative_to_package(token, package, self._resolver):
            return True
        for cut in range(len(parts), 0, -1):
            candidates = self._suffixes.get(".".join(parts[:cut]))
            if not candidates:
                continue
            remainder = parts[cut:]
            if not remainder:
                return True
            # The longest real module this token starts with: its remainder must be a real
            # attribute chain on it (never a shorter, weaker, coincidental prefix instead).
            return any(
                not self._resolver.target_problem(".".join([name, *remainder]))
                for name in candidates
            )
        return False


def _resolves(
    token: str,
    tree: SourceTree,
    resolver: _PathResolver,
    relative: _RelativeIndex,
    package: Optional[str] = None,
) -> bool:
    """Whether ``token`` names a real ``omnia`` module/attribute or a real repo path."""
    if token.startswith("omnia."):
        if token.rsplit(".", 1)[1] in _FILENAME_SUFFIXES:
            return True
        return not resolver.target_problem(token)
    if "/" not in token:
        # ``core.providers.registry`` names the same module as ``omnia.core.providers.registry``:
        # a bare dotted chain rooted at a ``src/omnia`` section, not a package-relative one.
        if token.split(".", 1)[0] in _SECTION_ROOTS:
            return not resolver.target_problem(f"omnia.{token}")
        return relative.resolves(token, package)
    base = _ROOTS[token.split("/", 1)[0]]
    if token.endswith(_FILE_EXTS):
        return (base / token).is_file()
    # A bare basename: a directory (a package), or any real extension — the ``.{css,js}``/
    # ``.*`` shorthand a comment uses for "both of this module's assets" or "whichever it is".
    return (base / token).is_dir() or any(
        (base / f"{token}{ext}").is_file() for ext in _FILE_EXTS
    )


#: This file's own prose is full of the very tokens it is checking the SHAPE of (``hub/hub.py``,
#: ``gui/shell/kit/assets.with_tokens``…) — excluded for the same reason ``table.py`` was
#: excluded from the legacy-path sweep it replaced: a module whose whole purpose is naming the
#: pattern is not an instance of the defect the pattern catches.
_SELF = Path(__file__)


def _files() -> list[Path]:
    found: list[Path] = []
    for ext in _SCANNED_EXTS:
        found += SRC.rglob(f"*{ext}")
    found += (REPO_ROOT / "docs").rglob("*.md")
    found += (
        p for p in (REPO_ROOT / ".claude").glob("*.md") if p.name not in _HISTORY_LOGS
    )
    found += (REPO_ROOT / "tests").rglob("*.py")
    return [p for p in found if "__pycache__" not in p.parts and p != _SELF]


def _rel(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


@pytest.fixture(scope="module")
def resolver(tree) -> _PathResolver:
    return _PathResolver(tree)


@pytest.fixture(scope="module")
def relative(tree, resolver) -> _RelativeIndex:
    return _RelativeIndex(tree, resolver)


@pytest.fixture(scope="module")
def packages_by_path(tree) -> dict[Path, str]:
    """``{a module's file: its own dotted package}`` — the anchor :class:`_RelativeIndex` tries
    first, for every file this walk reads that is itself an indexed Python module."""
    return {module.path: module.package for module in tree.modules.values()}


def _all_tokens() -> set[str]:
    found: set[str] = set()
    for path in _files():
        found |= _tokens(_comment_blocks(path.read_text(encoding="utf-8"), path.suffix))
    return found


class TestEveryPathLikeReferenceResolves:
    """A comment, a docstring or a guide naming a path a move left behind fails here."""

    def test_every_reference_names_something_real(
        self, tree, resolver, relative, packages_by_path
    ):
        broken = []
        for path in _files():
            rel = _rel(path)
            package = packages_by_path.get(path)
            text = path.read_text(encoding="utf-8")
            for token in sorted(_tokens(_comment_blocks(text, path.suffix))):
                if (rel, token) in _ALLOWED or _resolves(
                    token, tree, resolver, relative, package
                ):
                    continue
                broken.append(f"{rel}: {token}")

        assert broken == [], "dangling path-like references:\n" + "\n".join(broken)

    def test_the_walk_finds_at_least_the_known_floor(self):
        """Passes on an empty walk too (``any(...)``) — this is the floor the round-5 review
        asked for, so the dotted half going quietly vacuous again fails here on its own,
        without waiting for a human to notice the count.
        """
        found = _all_tokens()

        assert len(found) >= MIN_TOKENS, (
            f"only {len(found)} tokens found (floor {MIN_TOKENS}); "
            "is the walk still reading every file kind?"
        )

    def test_a_known_dead_reference_of_each_shape_is_reported(
        self, tree, resolver, relative
    ):
        """Non-vacuous: a dotted path, a slash path and a relative path this PR deleted must
        all still fail — the dotted/slash cases are round 5's gap (the dotted branch resolved
        through the bare package root no matter what followed it); the relative case is round
        6's (a reference into a deleted package was waved through as merely "out of scope"
        because *some* unrelated package of that name still existed somewhere in the tree).
        """
        dead_dotted = "omnia.core.providers.registry"  # pre-regroup; this PR moved it
        dead_slash = "core/providers/registry.py"  # the same move, slash-shaped
        dead_relative = (
            "domain.answer_source"  # voice_answer's domain/ — this PR deletes it
        )
        voice_answer = "omnia.plugins.reviewing.voice_answer"

        assert not _resolves(dead_dotted, tree, resolver, relative)
        assert not _resolves(dead_slash, tree, resolver, relative)
        assert not _resolves(dead_relative, tree, resolver, relative, voice_answer)

    def test_a_bare_core_gui_plugins_dotted_reference_is_caught(
        self, tree, resolver, relative
    ):
        """Round 7's gap (a): a bare dotted chain headed by ``core``/``gui``/``plugins`` — no
        ``omnia.`` prefix, no slash, this repo's own docstrings already write it this way (e.g.
        ``core.components.services.lookup``) — matched neither :data:`_DOTTED` nor
        :data:`_REPO_PATH`, and :data:`_RESERVED_ROOTS` then dropped it from :func:`_tokens`
        outright, on the wrong assumption it was "the same reference, read twice." The same
        pre-regroup move :func:`test_a_known_dead_reference_of_each_shape_is_reported` already
        pins as ``dead_dotted``, just spelled the way this shape actually occurs: kept by the
        walk, and still reported dangling.
        """
        dead = "core.providers.registry"

        assert dead in _tokens([f"``{dead}``"])
        assert not _resolves(dead, tree, resolver, relative)

    def test_a_short_prefix_match_does_not_resolve_a_longer_garbage_tail(
        self, relative
    ):
        """Round 7's gap (b): checking ``parts[:cut]`` for a shrinking ``cut`` let
        ``head.garbage`` resolve the moment ``head`` alone matched some real module's own bare
        suffix (``config`` is many real ``config.py`` modules' own name) — silently dropping
        ``garbage``, never a real attribute of any of them.
        """
        assert (
            "config" in relative._suffixes
        )  # the degenerate match needs a real ``head`` first

        assert not relative.resolves("config.garbage", None)

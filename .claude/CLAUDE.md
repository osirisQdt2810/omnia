# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this is

**Omnia** is an all-in-one, **pluginized Anki add-on**. One add-on hosts many independent
"feature plugins" (auto-flip, typed-accuracy, smart-notes, …). A clean settings UI lists
every plugin with an enable toggle; ticking one activates that feature. New features are
added by the same "pluginize" method — drop a `FeaturePlugin` subclass into `plugins/`,
register it, and it shows up in the UI.

The whole point of the architecture is **shared seams**: features are thin, and the
repetitive/interacting parts (rewriting a card's ease, injecting JS into the reviewer,
calling an LLM/TTS provider, reading namespaced config) live in `core/` and are reused.

## Stack & runtime reality (read this before anything else)

- **Language:** Python 3.13 — the latest Anki's bundled interpreter (Anki 25.09+/26.x).
  Keep code 3.10+-compatible (Anki's minimum supported Python).
- **GUI:** PyQt6 (bundled with Anki). Anki APIs: `anki` (backend/collection/scheduler) and
  `aqt` (Qt GUI, hooks, reviewer, main window `mw`).
- **This is NOT a server.** There is **no Flask, no Celery, no Redis, no Supabase, no
  Docker runtime**. The add-on runs *inside the user's Anki* on macOS **and** Windows.
- **Background work** uses `aqt.operations.QueryOp` / `mw.taskman` / `mw.progress.timer`,
  never a task queue. The Qt main thread must never block on network/LLM/TTS calls.
- **Third-party deps are vendored** into the repo-root `vendor/` (assembled next to the
  package at deploy) and added to `sys.path` at startup — Anki does not `pip install` for you.
  Vendored deps **must be pure-Python and cross-platform** (no compiled wheels), or the add-on
  breaks on Windows.
- **Config** is typed (Pydantic + TOML) and stored in the Anki collection or live `*.toml`
  files (ADR-006; never `mw.addonManager.getConfig/writeConfig` from a feature), accessed
  only through the namespaced `ConfigRepository` (`core/config/repository/`) — never scattered raw calls.

### Where commands run
On the **host (macOS)**, in the repo's dev virtualenv. There is no container. Install dev
deps with `pip install -r requirements/requirements-dev.txt`. The `anki` package is
pip-installable for testing collection/scheduler logic; `aqt` (the GUI) is **not** run
headless — its hooks are stubbed in tests (`tests/conftest.py`). Docker (`deploy/Dockerfile`)
exists only to run the test suite + linters in a pinned, reproducible environment for CI /
cross-platform sanity — it never runs the add-on itself.

## Architecture (modular monolith, plugin-oriented)

```
src/omnia/                  # SOURCE-ONLY add-on package — assembled into Anki's addons21/ by scripts/packaging/install_addon.py
├── __init__.py             # Anki entry point: vendor sys.path, build PluginManager, run enabled plugins
├── manifest.json           # Anki add-on manifest
├── envs.py                 # environment/runtime helpers
├── core/                   # SHARED SEAMS — reused by every feature; never imports plugins
│   ├── __init__.py         # the root holds ONLY the plugin framework (pinned by tests/architecture/test_core_root.py)
│   ├── registry.py         # COMPONENT_REGISTRY + @register: one id namespace, one activation order (ADR-063)
│   ├── plugin.py           # Component, FeaturePlugin(Component) + PluginContext (handed to each component)
│   ├── manager.py          # PluginManager: instantiates every component, enable/disable lifecycle
│   ├── anki_compat/        # Anki version shims: host, tasks, cards, collection, media, reviewer, ui
│   ├── i18n/               # interface language + the EN/VI Text pairs (text, labels, ui_language)
│   ├── sections/           # Section + @register_section, SectionSetting, SectionFacility (ADR-063)
│   ├── services/           # process-wide registry of capabilities one plugin publishes for another
│   ├── config/             # typed config: models, schema, fields (form descriptors), repository/ (ConfigRepository), storage/
│   ├── providers/          # LLM + TTS + STT provider abstraction
│   │   ├── base.py            # ProviderBase: name / requires_api / from_config (kind-agnostic)
│   │   ├── registry.py        # ProviderRegistry: ONE registration+build mechanism, per kind
│   │   ├── llm/   (base, registry, + concrete providers)
│   │   ├── tts/   (base, registry, local/ + remote/ concrete providers)
│   │   ├── stt/, endpoints/, usage/
│   │   ├── hub/               # ProviderHub: builds configured providers (ProviderConfigs, ProviderCache, AutoVoiceMap)
│   │   ├── presets.py         # per-feature AI presets (AINeed, which model a feature uses per kind)
│   │   └── views/             # provider data for the settings pages (accounts.py: KEY_CARD_SPECS, catalog, labels)
│   ├── reviewer/
│   │   ├── ease_pipeline.py   # ONE wrap of Reviewer._answerCard; ordered ease transformers
│   │   ├── web_injector.py    # inject JS/CSS into the reviewer webview; route pycmd messages
│   │   └── bottom_bar/, placement/, voice_input/   # where reviewer widgets sit; spoken answers
│   ├── runtime/            # code that cannot run in Anki's interpreter: native_runtime/ (sidecar venvs, ADR-005),
│   │                       #   speech/, omnia_infer/ (the managed local omnia-infer runtime, ADR-049, ADR-061)
│   ├── agent/              # a generic tool-calling agent: Tool, ToolRegistry (read-only policy), AgentPolicy, AgentTrace, AgentLoop (ADR-070)
│   ├── assistant/          # the Omnia Assistant: knowledge, retrieval, guard, prompting, collection, tools/, service/ (ADR-047, ADR-058, ADR-070)
│   ├── guides/             # guides read purely (GuideCatalog, GuideSections) — one ## splitter for reader + indexer
│   ├── speech_input/       # one spoken turn → text: VAD, listener, SpokenTurn (ADR-055)
│   ├── pronunciation/      # what a speech model heard, word by word, against what was meant (pure)
│   ├── sync/               # pulling part of one machine's Omnia setup onto another (ADR-020)
│   ├── network/            # http/ (client, retry, multipart, throttled), websocket, pinned downloads
│   ├── logging/            # add-on logger + crash diagnostics + run-capture session
│   └── audio/, concurrency/, lang/   # shared PCM/WAV, batch runners + progress, text transforms
├── plugins/                # plugins/<section>/<plugin>/ — one package per settings section (ADR-062, ADR-063)
│   ├── __init__.py         # imports every component so its @register runs at load time (order = registration order)
│   ├── reviewing/          # audio_speed, auto_flip, voice_answer, word_mastery
│   ├── grading/            # typed_accuracy, overdue_guard, settings/{display_interval, grading_status} (section settings)
│   ├── editing/            # note_maintenance
│   ├── intelligence/       # phrase_check (the AI section)
│   ├── progress/           # cultivation
│   ├── samples/            # sample_library (a section facility)
│   ├── general/            # word_lookup (a section facility)
│   └── smart_notes/        # AI section by its group; path kept for the user-tool import surface (ADR-039)
└── gui/                    # settings window (panes for every plugin, sample and Omnia surface)
    ├── settings/           # the window: form/ (config_panel), controllers/ (op handlers), page/ (incl. overview/)
    └── assistant/          # the Assistant pane (opened beside Sync)

# Non-source data lives at the repo ROOT (not under src/omnia, which is source-only). The
# install/build scripts assemble these in next to the package as siblings:
vendor/                     # vendored pure-Python deps (committed; on sys.path at startup)
models/                     # TTS voice models for DEV (piper .onnx via Git LFS + small json/README).
                            #   The .onnx weights are NOT packaged (they were ~99% of a 59 MB
                            #   .ankiaddon); only the .onnx.json + README ship. At runtime a voice
                            #   resolves user_files/models/piper/ -> models/piper/ -> download on
                            #   first use (core/providers/tts/local/voice_models.py).
config/                     # tracked *.example.toml templates + secrets.README.md (live *.toml/.secrets are runtime, gitignored)
docs/guidance/              # the in-app user guides (shipped as guidance/ beside the package)
docs/samples/               # the Sample Library's samples (shipped as samples/ beside the package)

tests/                      # pytest; conftest.py stubs aqt/anki so logic tests run headless
scripts/                    # a package of tools by job, one class per tool, run as `python -m scripts.<group>.<tool>`:
                            #   packaging/ (build_addon -> dist/*.ankiaddon, install_addon -> addons21/, vendor_deps)
                            #   release/ (publish_ankiweb, coverage_badge), dev/ (sync_to_anki, run_tests.sh),
                            #   evaluation/ (assistant_eval)
requirements/               # requirements-dev.txt (host tooling), requirements-vendor.txt (deps to vendor)
deploy/Dockerfile           # CI/test image only
```

### The four shared seams (this is the design — protect it)
1. **Plugin system** (`core/registry.py`, `core/plugin.py`, `core/manager.py`,
   `core/sections/`; ADR-063): everything Omnia hosts is a `Component` (one id, one config
   section, one `on_enable`/`on_disable` lifecycle, a `PluginContext` with config, logger,
   the reviewer seams and providers). Three kinds: a `FeaturePlugin(Component)` is a feature
   the learner switches on (a card, a pane, an entry in the `enabled` map); a
   `SectionSetting` is always on and drawn as a tab of its section's settings window
   (Display Interval, Grading Status); a `SectionFacility` is always on with no switch and
   no tab (Sample Library, Word Lookup). A `Section`, declared with `@register_section` in
   `plugins/<section>/__init__.py`, lists its settings and facilities by id. All kinds
   register with `@register("<id>")` into ONE `COMPONENT_REGISTRY` (one id namespace, one
   activation order). `PluginManager.plugins()` returns features only;
   `components()` / `component(id)` return every kind.
2. **Reviewer ease pipeline** (`core/reviewer/ease_pipeline.py`): `Reviewer._answerCard` is
   wrapped **exactly once**. Features that want to change the graded ease register an
   ordered *ease transformer* `(card, requested_ease) -> new_ease`. typed-accuracy and
   overdue-guard both use this — they cooperate instead of fighting over the monkeypatch.
3. **Web injector** (`core/reviewer/web_injector.py`): one place to inject JS/CSS into the
   reviewer webview on show-question / show-answer, and one `pycmd` router that dispatches
   `omnia:<plugin>:<op>` messages to the owning plugin. auto-flip, typed-accuracy, and
   display-interval all use this.
4. **Provider layer** (`core/providers/`): `LLMProvider` and `TTSProvider` base classes, so
   smart-notes (and future AI features) work against an interface. Adding a provider = one
   subclass + one registration, no feature code changes. Both kinds self-register onto ONE
   generic `ProviderRegistry` (`core/providers/registry.py`), bound per kind in
   `core/providers/llm/registry.py` (`@register_llm`) and `core/providers/tts/registry.py`
   (`@register_tts`) — see ADR-014.

### Coupling rule (enforced in review)
`plugins/*` depend on `core/*`; **`core/*` never imports `plugins/*`**. Seams don't know
which features use them. Pure logic modules (accuracy math, overdue rule, provider HTTP)
must not import `aqt`/`anki` at top level so they unit-test headless.

## Adding a new feature plugin
1. Create `src/omnia/plugins/<section>/<name>/` under the settings section it belongs to
   (`reviewing`, `grading`, `intelligence`, `editing`, `samples`, `progress`, `general`), and
   set the class's `group` to that section's (a test keeps folder and `group` in step).
   Layer it: `__init__.py` holds ONLY its component (pinned by
   `tests/architecture/test_plugin_init.py`), `config.py` its settings model, `domain/` pure
   logic (no `aqt`/`anki` at import), and `services/` / `integration/` / `ui/` as needed.
   A plugin never imports another plugin or its own section package.
2. Subclass `FeaturePlugin`, set `name`/`description`/`group`, implement `on_enable(ctx)` /
   `on_disable(ctx)`, and set `config_model` (the default `config_schema()` derives the
   settings form from it).
3. Decorate the class with `@register("<name>")` from `core/registry.py`.
4. Import it in `src/omnia/plugins/__init__.py` so the decorator runs. That block is the
   registration order (alphabetical by id, pinned by `test_registration_order`), not sorted
   by section; a new one goes in its alphabetical place.
5. Use the seams — ease pipeline / web injector / providers / `ConfigRepository` — not raw Anki.
6. Add tests under `tests/plugins/<section>/<name>/`, mirroring the source tree (pure logic;
   stub Anki); the file names drop the plugin prefix the folder already carries.
7. Mirror the settings model's defaults in a `[<name>]` block of `config/features.example.toml`.

## Adding a section setting or facility
A section's own setting (always on, a tab of the section's settings window) or a shared
facility (always on, no switch, no tab) is a component, not a feature (ADR-063):
1. Subclass `SectionSetting` or `SectionFacility` (`core/sections/`) in
   `plugins/<section>/<name>/__init__.py` (settings sit under `plugins/<section>/settings/`,
   as Grading's do), and decorate it with `@register("<name>")`.
2. List its id in the section's `Section` — `settings` (in tab order) or `facilities` — the
   class declared with `@register_section` in `plugins/<section>/__init__.py`. A new section
   is a new `plugins/<section>/` package with its own `Section`.
3. Import it in `plugins/__init__.py` as for a feature. Other code reaches it with
   `PluginManager.component(id)`, never `plugins()` (which lists features only).

## Adding a new provider (LLM or TTS)
1. Subclass `LLMProvider` in `core/providers/llm/<name>.py` (or `TTSProvider` in
   `core/providers/tts/local/<name>.py` / `tts/remote/<name>.py`).
2. Implement the abstract methods; keep network calls in pure modules (vendored HTTP lib
   or stdlib), no UI imports.
3. Register it — **one recipe, both kinds** (they share `ProviderRegistry`; ADR-014):
   - Implement `from_config(cls, config, http)` **on the class itself** — never inherit a
     parent's (that trap is why `GeminiVertexProvider` defines its own; a test pins it).
   - Decorate it `@register_llm("<name>")` / `@register_tts("<name>")` from the kind's
     `core/providers/<kind>/registry.py`. Several names may share one class (the openai family).
   - Import the module in the kind's `__init__.py` so the decorator runs — the registry is
     empty until it does, and every generation then fails with "Unknown provider".
   - **TTS only:** declare `CURATED_VOICES` (so it shows in the voice pickers / Auto-detect map).
   - Add the matching `[llm.<name>]` / `[tts.<name>]` subsection to `LLMSettings`/`TTSSettings`
     and to `config/providers.example.toml` — a registered name with no settings field gets
     built with zero credentials (pinned by `test_provider_metadata`).
   - **LLM only:** add it to `LLM_PROVIDERS`/`_TEXT_MODELS` (`core/providers/llm/__init__.py`)
     if it should appear in the picker, and to `KEY_CARD_SPECS` in
     `core/providers/views/accounts.py` or it gets no key-entry card in Settings.
4. Add tests with the HTTP layer mocked — never hit a real API in unit tests.

## Branching & PRs (branch + PR for everything non-trivial — ALL repos)

**Rule (since 2026-07-15): never commit directly to `main`/`master` for non-trivial work, in
ANY repo** (`omnia`, `omnia-web-clipper`, `omnia-desktop-clipper`, and any future one). For
every **large feature, new feature, or bug fix**, behave like a professional engineer:

1. If on `main` (or the tree carries unrelated staged work), **create a branch first** —
   `git checkout -b feat/<short-kebab-topic>` (use `fix/…` for bug fixes, `chore/…` for
   maintenance, `docs/…` for documentation) — then implement on that branch.
2. **Push the branch and let the user merge the PR themselves** — surface the PR / compare URL.
   Do **not** merge into main yourself unless explicitly told to.
3. **Small standalone edits NOT tied to any feature** — adding a `.gitignore` entry, editing
   `.claude/*`, a one-line housekeeping fix — go **directly on main** (no branch/PR). The
   branch+PR rule is for feature/fix/refactor work; everything else a reviewer would want to see
   still goes through a branch + PR.
4. Push only when the work is ready; use the SSH alias `github-osirisqdt` for pushes to the
   osirisQdt2810 account.

This is the default even when the user does not say "make a branch" — non-trivial work implies
its own branch and its own PR.

### PR description format (MANDATORY — all repos, since 2026-08-14)

Every PR body uses `.github/pull_request_template.md`: **Context → Content / Changes → Test
Plan** (with `### Test Details` and `### Test Output / Feature Demonstration`), then the
repo's own checklist. GitHub pre-fills it in the web UI, but **`gh pr create --body` bypasses
the template**, so when opening a PR from the CLI, fill the template explicitly:

```bash
# Start FROM the template so no section is ever dropped
sed -e 's/^<!--.*-->$//' .github/pull_request_template.md > /tmp/pr-body.md   # then fill it in
gh pr create --base main --title "…" --body-file /tmp/pr-body.md
```

Rules for filling it:
- **Never quote the requester verbatim in Context — paraphrase.** Whatever language a request
  arrives in (and it is often Vietnamese), the PR states the *problem* in the author's own
  English words: what was wrong, for whom, and why it mattered. Do not paste the original
  message into `Context`, not even as a blockquote or an "original request" aside. A PR is a
  permanent public artefact read by people who were not in the conversation; a pasted chat
  message is context they cannot use, and it drags the conversation's register into the
  repository's. The same applies to ADRs, FEATURE_LOG entries and commit messages — see
  **Documentation Language** above, which this is a specific case of.
- **Never delete a heading.** A section that truly does not apply gets `N/A — <reason>`, not a
  silent removal; the CI `pr-body` check fails a PR missing any required heading.
- **Test Output is evidence, not a claim.** Paste the actual `pytest` tail, the lint result,
  the CDP/manual-run output, or a screenshot. "Tests pass" on its own is not a test plan.
- The checklist at the bottom is where the recurring bugs live (ADR-010 config compatibility,
  cross-platform vendoring, `core/*` blast radius) — answer it, don't tick it blindly.

## Common Commands

```bash
# Dev deps (host venv)
pip install -r requirements/requirements-dev.txt

# Run tests (Anki stubbed; logic only)
pytest tests/ -vv

# A single test file (plugin tests live in tests/plugins/<section>/<plugin>/)
pytest tests/plugins/grading/overdue_guard/test_overdue_guard.py -vv

# Lint / format / types (pre-commit runs these on staged files)
pre-commit run            # staged
pre-commit run --all-files
mypy src/omnia            # manual (strict; not a commit gate yet)

# Vendor third-party deps into the add-on (pure-Python only)
python -m scripts.packaging.vendor_deps      # installs requirements-vendor.txt into vendor/universal (repo root)

# Install into local Anki for manual testing (assemble src/omnia + vendor/models/config -> addons21/)
python -m scripts.packaging.install_addon     # --copy to copy instead of linking
python -m scripts.dev.sync_to_anki            # fresh clone -> working add-on in your Anki (wraps the above)

# Build the distributable add-on
python -m scripts.packaging.build_addon       # -> dist/omnia.ankiaddon

# The suite exactly as CI runs it (live-endpoint tests deselected)
scripts/dev/run_tests.sh

# Run the full check suite in the CI/test container
docker build -f deploy/Dockerfile -t omnia-ci . && docker run --rm omnia-ci
```

## Documentation Language
All documentation (README, `docs/`, `.md` describing a process/feature, code docstrings,
comments) **must be in English**, regardless of the conversation language. Exception: only
when the user explicitly asks for Vietnamese in a specific file.
Standing exceptions the user asked for: `docs/guidance/**/README.vi.md` (the in-app guide's
VI tab) and `docs/samples/*/guide.vi.md` are Vietnamese translations of their English siblings.

**User guides (`docs/guidance/`) are usage only:** what the feature does, where it is, how to
set it up and use it, and what to do when it looks wrong. No code, no scripts, no test
commands; those belong in the code, its tests and `.claude/`. Never a real host, address, port
of a private server, user name or token: placeholders only (this repository is public).

## Coding Conventions
**Code organisation is OOP and hierarchical (MANDATORY, the maintainer has asked for it many
times).** Classes that own their data and behaviour, not loose functions; nested packages by
responsibility, never a flat folder of 10+ sibling modules; a feature plugin is layered
(`domain/` pure logic, `services/`, `integration/` Anki glue, `ui/`); one primary class per module;
tests mirror the source tree; split a package BEFORE adding its 8th module. Details and the move
rules (what must never be renamed): CONVENTIONS.md → "Package structure".

Standards live in **`.claude/CONVENTIONS.md`** — read it in full before non-trivial work.
Part 1 = universal Python (PEP 8, Google style, type hints, Black/Ruff/isort/mypy).
Part 2 = project-specific (FeaturePlugin/@register, config namespacing, vendoring &
cross-platform, logic/glue separation, the provider interface) + the **Agent Working
Principles** adapted from the karpathy guidelines (think before coding, simplicity first,
surgical changes, goal-driven execution).

## Project State Files (DYNAMIC — read at session start)
- **`.claude/JOURNAL.md`** — daily work log; newest on top. Read first to get recent context.
- **`.claude/FEATURE_LOG.md`** — one entry per large feature (append-only, newest on top).
- **`.claude/DECISIONS.md`** — ADRs; read before changing core patterns. Append-only.
- **`.claude/WORKFLOW.md`** — startup, agent workflow, pre-commit details.

**Feature-log rule:** after any large feature/change (a new feature plugin, a new
provider, a change to a shared seam), append an entry to `.claude/FEATURE_LOG.md`. Skip it
for tiny edits, typo fixes, and pure docs.

## Sub-agent Workflow

> **STATUS: ENABLED.** Use the specialist subagents for non-trivial feature/refactor work.
> `planner` and `reviewer` run on **Claude Opus 5.5**; `coder` and `debugger` run on **Claude Sonnet 5** (cheaper; design and review stay on Opus, and CI's Opus review still gates merges). No Codex, no Fable. Small tasks (<~20 lines) or obvious
> fixes: do them directly in the main session.

| Phase  | Agent                | Tools                   | Purpose |
|--------|----------------------|-------------------------|---------|
| Search | `Explore` (built-in) | read-only               | Locate code/patterns before planning. |
| Plan   | `planner`            | Read, Grep, Glob        | Produce the implementation plan; writes no code. |
| Build  | `coder`              | Bash, Read, Write, Edit | Implement the plan + tests directly; validates with the tooling. |
| Verify | `reviewer`           | Read, Grep, Bash        | Senior **solution-architecture** review: abstraction, reuse, cohesion, coupling — plus correctness, conventions, tests. |
| Fix    | `debugger`           | Read, Grep, Bash, Edit  | Root-cause a failing test/error; minimal fix. |

Typical order: **Explore → planner → coder → reviewer**, invoking `debugger` only when a
test or run fails. The `reviewer` is deliberately a solution architect: it judges whether
the design achieves abstraction, reuse, high cohesion, and low coupling — not just whether
the code runs.

## Slash Commands
- `/resume` — read JOURNAL.md and brief on where work left off
- `/daily-wrap` — update JOURNAL.md with today's session summary
- `/adr` — create a new Architecture Decision Record in DECISIONS.md

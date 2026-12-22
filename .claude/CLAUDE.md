# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this is

**Omnia** is an all-in-one, **pluginized Anki add-on**. One add-on hosts many independent
"feature plugins" (auto-flip, answer-grading, smart-notes, …). A clean settings UI lists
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
  only through the namespaced `ConfigRepository` (`core/components/config/repository/`) — never scattered raw calls.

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
├── core/                   # SHARED SEAMS — reused by every feature; never imports plugins or gui
│   ├── __init__.py         # root = exactly __init__/plugin/manager/registry + 6 groups (pinned by tests/architecture/test_core_root.py)
│   ├── registry.py         # COMPONENT_REGISTRY + @register: one id namespace, one activation order (ADR-063)
│   ├── plugin.py           # Component, FeaturePlugin(Component) + PluginContext (handed to each component)
│   ├── manager.py          # PluginManager: instantiates every component, enable/disable lifecycle
│   ├── components/         # what every component is built with: sections/ (Section, SectionSetting, SectionFacility),
│   │                       #   services/ (cross-plugin capabilities), config/ (typed config, repository/, storage/), logs/
│   ├── language/           # words Omnia reads and shows: i18n/ (EN/VI Text pairs), notes/ (field text, language guess,
│   │                       #   word forms — the user-tool surface; items/: a field's items — rules, reader, custom rules), guides/ (GuideCatalog, GuideSections)
│   ├── system/             # Anki and the machine: anki_compat/ (version shims), concurrency/, network/ (transport/, limiter),
│   │                       #   native_runtimes/ (NativeRuntime base + registry; venvs/, audio_codec/, omnia_infer/ — ADR-079)
│   ├── intelligence/       # models and what Omnia builds on them
│   │   ├── providers/      #   ProviderRegistry; llm/ tts/ stt/ infer/ (omnia-infer client), endpoints/, hub/ (ProviderHub,
│   │   │                   #   usage/, views/), presets.py (per-feature AI presets)
│   │   ├── assistant/      #   the Omnia Assistant: agent/ (tool-calling loop, ADR-070), answering/, knowledge/, guard/,
│   │   │                   #   collection/, tools/, service.py (ADR-047, ADR-058)
│   │   └── speech/         #   audio/ (PCM/WAV, recorder), listening/ (one spoken turn, ADR-055), pronunciation/
│   ├── reviewer/           # ease_pipeline/ (ONE wrap of _answerCard), web_injector.py (JS/CSS + pycmd router),
│   │                       #   bottom_bar/, placement/, voice_input/
│   └── sync/               # pulling part of one machine's Omnia setup onto another (ADR-020)
├── plugins/                # plugins/<section>/<plugin>/ (ADR-062, ADR-063); every plugin root = __init__.py + config.py
│   ├── __init__.py         #   only; the rest are subpackages named for what the code does (no fixed template)
│   ├── reviewing/          # audio_speed, auto_flip, voice_answer/{listening,matching,feedback,panel,reviewer}, memory_stage
│   ├── grading/            # answer_grading/{scoring,stats}, overdue_guard, settings/{display_interval, grading_status}
│   ├── editing/            # note_maintenance
│   ├── intelligence/       # phrase_check, smart_notes/{engine,toolbox,authoring,generation,clippers,transfer}
│   ├── progress/           # cultivation
│   ├── samples/            # library/ (the Sample Library facility), sample/<name>/ (each sample's features)
│   └── general/            # word_lookup (a section facility)
└── gui/                    # mirrors plugins/ by section: gui/<section>/<feature>/ (+ web/ assets beside their Python)
    ├── shell/              # the settings window (settings/), shared widgets (kit/), guides/, assistant/, sync/
    ├── intelligence/settings/  # the AI settings (Keys, models, Local models → Models)
    └── reviewing/ grading/ editing/ intelligence/ progress/ samples/ general/

# Non-source data lives at the repo ROOT (not under src/omnia, which is source-only). The
# install/build scripts assemble these in next to the package as siblings:
vendor/                     # vendored pure-Python deps (committed; on sys.path at startup)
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
   `core/components/sections/`; ADR-063): everything Omnia hosts is a `Component` (one id, one config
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
2. **Reviewer ease pipeline** (`core/reviewer/ease_pipeline/`): `Reviewer._answerCard` is
   wrapped **exactly once**. Features that want to change the graded ease register an
   ordered *ease transformer* `(card, requested_ease) -> new_ease`. answer-grading and
   overdue-guard both use this — they cooperate instead of fighting over the monkeypatch.
3. **Web injector** (`core/reviewer/web_injector.py`): one place to inject JS/CSS into the
   reviewer webview on show-question / show-answer, and one `pycmd` router that dispatches
   `omnia:<plugin>:<op>` messages to the owning plugin. auto-flip, answer-grading, and
   display-interval all use this.
4. **Provider layer** (`core/intelligence/providers/`): `LLMProvider` and `TTSProvider` base classes, so
   smart-notes (and future AI features) work against an interface. Adding a provider = one
   subclass + one registration, no feature code changes. Both kinds self-register onto ONE
   generic `ProviderRegistry` (`core/intelligence/providers/registry.py`), bound per kind in
   `core/intelligence/providers/llm/registry.py` (`@register_llm`) and `core/intelligence/providers/tts/registry.py`
   (`@register_tts`) — see ADR-014.

### Coupling rule (enforced in review)
`plugins/*` depend on `core/*`; **`core/*` never imports `plugins/*`**. Seams don't know
which features use them. Pure logic modules (accuracy math, overdue rule, provider HTTP)
must not import `aqt`/`anki` at top level so they unit-test headless.

## Recipes (read when doing the task)
Step-by-step recipes live in **`.claude/RECIPES.md`** — read the relevant one before you start:
adding a feature plugin, a section setting or facility, or a provider (LLM / TTS / STT).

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

### Tech debt (MANDATORY — all repos)
Each repo has a pinned GitHub issue titled "Tech debt" (label `tech-debt`), filled automatically with
non-blocking review findings. Before opening a PR, list only the open items in the files it touches with
`python -m scripts.dev.tech_debt_touched [--repo osirisQdt2810/<repo>]` (never dump the whole issue with
`gh issue view --comments`: ticked items waste context), fix them (plus at most ~3 small others), and list each
as a `Fixes td:<id>` line in the PR body. Details: **`.claude/WORKFLOW.md` → CI**.

### PR description format (MANDATORY — all repos)
Every PR body follows `.github/pull_request_template.md` (Context → Content / Changes → Test Plan → checklist),
filled explicitly when using `gh pr create`. Never quote the requester (paraphrase, English); never delete a heading
(`N/A — <reason>`); Test Output is pasted evidence. Full rules: **`.claude/WORKFLOW.md` → PR description format**.
**Push once per PR when the work is complete** — every push re-runs CI and its Opus review.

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

# Install into local Anki for manual testing (assemble src/omnia + vendor/config -> addons21/)
python -m scripts.packaging.install_addon     # --copy to copy instead of linking
python -m scripts.dev.sync_to_anki            # fresh clone -> working add-on in your Anki (wraps the above)

# Build the distributable add-on
python -m scripts.packaging.build_addon       # -> dist/omnia.ankiaddon

# The suite exactly as CI runs it (live-endpoint tests deselected)
scripts/dev/run_tests.sh

# Run the full check suite in the CI/test container
docker build -f deploy/Dockerfile -t omnia-ci . && docker run --rm omnia-ci
```

## Privacy in public repos (MANDATORY — all repos)
Every repo here is PUBLIC: files, commit messages, PR titles/bodies/comments, CI review comments, images and
release notes. NEVER put in any of them:
- **company information** — any employer's names, domains, products, internal repos or hosts;
- **personal information** — real names, OS user names, home paths, personal emails (only the GitHub noreply),
  IPs, host names, other people's user names;
- **the maintainer's personal or professional background** — CV, job or interview details, and any material
  from their own study collection (cards, notes, screenshots).

Use neutral stand-ins (`work.example.com`, `custom:home-server`, `/Users/learner`). Samples, examples and
screenshots stay generic and come only from a scratch Anki seeded with the shipped samples. Private reference
material is never quoted in public text. Before every push, check the diff and the PR body; `tests/architecture`
guards the generic patterns. If something slips through, stop and tell the maintainer.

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
(subpackages named for what the code does; only `__init__.py` + `config.py` at a plugin's root; pure modules marked `Pure:`); one primary class per module;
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
> `planner`, `coder` and `reviewer` run on **Claude Opus 5.5**; `debugger` runs on **Claude Sonnet 5** (cheaper for minimal fixes; CI's Opus review still gates merges). No Codex, no Fable. Small tasks (<~20 lines) or obvious
> fixes: do them directly in the main session.

| Phase  | Agent                | Tools                   | Purpose |
|--------|----------------------|-------------------------|---------|
| Search | `explorer` (Haiku)    | read-only               | Locate code/patterns before planning (cheap; use instead of the built-in Explore). |
| Plan   | `planner`            | Read, Grep, Glob        | Produce the implementation plan; writes no code. |
| Build  | `coder`              | Bash, Read, Write, Edit | Implement the plan + tests directly; validates with the tooling. |
| Verify | `reviewer`           | Read, Grep, Bash        | Senior **solution-architecture** review: abstraction, reuse, cohesion, coupling — plus correctness, conventions, tests. |
| Fix    | `debugger`           | Read, Grep, Bash, Edit  | Root-cause a failing test/error; minimal fix. |

Typical order: **explorer → planner → coder → reviewer**, invoking `debugger` only when a
test or run fails. The `reviewer` is deliberately a solution architect: it judges whether
the design achieves abstraction, reuse, high cohesion, and low coupling — not just whether
the code runs.

## Slash Commands
- `/adr` — create a new Architecture Decision Record in DECISIONS.md

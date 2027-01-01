# Architecture Decision Records (ADRs)

This file records significant architectural and design decisions. Each ADR captures the context, the decision, and its consequences so future contributors understand the **why**, not just the **what**.

Add new ADRs at the **bottom** with the next sequential number.

## Format

```
## ADR-NNN: <short decision title>

**Date**: YYYY-MM-DD
**Status**: Proposed | Accepted | Deprecated | Superseded by ADR-XXX

### Context
<What is the issue we're seeing? What forces are at play?>

### Decision
<What did we decide to do?>

### Rationale
<Why did we decide this? What alternatives were considered?>

### Consequences
<Positive and negative outcomes. What becomes easier? What becomes harder?>

### Alternatives considered
<List of options that were evaluated and rejected, with reasons.>
```

Use `/adr` slash command to have Claude help draft a new ADR.

---

## ADR-001: Omnia is a client-side Anki add-on, not a server

**Date**: 2026-06-28
**Status**: Accepted

### Context
The repository was scaffolded from `a prior project`, a Flask/Celery/Redis/Supabase backend. Omnia
is an Anki add-on: it runs inside the user's Anki (bundled Python + PyQt6) on macOS and
Windows, distributed as a folder/`.ankiaddon` with vendored dependencies.

### Decision
Strip all server infrastructure (Flask, Celery, Redis, Supabase, Manim, Docling, the
multi-service docker-compose stack, the "run inside the a prior project-dev container" rule). The
add-on does background work with `QueryOp`/`mw.taskman`/`mw.progress.timer`. Persistence is
Anki's per-add-on JSON config and the user's collection. Docker remains only as an optional
CI/test image.

### Rationale
None of the server components can run inside Anki, and the add-on must not depend on an
external service to function. Keeping them would be dead weight and actively misleading to
future contributors.

### Consequences
- (+) The codebase matches the runtime; no false affordances.
- (+) Cross-platform by virtue of pure-Python + PyQt6.
- (−) No server-side compute; heavy AI calls go straight to provider REST APIs from the
  client, off the Qt main thread.

### Alternatives considered
- **Keep a thin backend** (like smart_notes' Railway server): rejected — adds an operational
  dependency and a hosting cost for what can be done client-side with the user's own keys.

---

## ADR-002: Pluginize via a FeaturePlugin registry + a PluginManager lifecycle

**Date**: 2026-06-28
**Status**: Accepted

### Context
Omnia must host many independent features, each individually enable/disable-able from one
settings UI, and adding a feature later must be cheap and uniform ("pluginize").

### Decision
Each feature is a `FeaturePlugin` subclass registered with `@register("<id>")`. A single
`PluginManager`, built once at startup, reads the `enabled` map from config and drives
`on_enable(ctx)`/`on_disable(ctx)`. Each plugin gets a `PluginContext` exposing the config
store, logger, and the shared reviewer seams. Plugins must fully tear down on disable.

### Rationale
A registry + base class + lifecycle manager is the smallest structure that makes features
uniform, discoverable by the GUI, runtime-togglable, and independent. It mirrors the
`@register` pattern the team already knows.

### Consequences
- (+) New feature = subclass + register + import; the GUI lists it automatically.
- (+) Features are isolated; one can't silently break another.
- (−) Plugins carry the discipline of clean teardown; reviewed explicitly.

### Alternatives considered
- **Separate add-ons per feature**: rejected — defeats the "all-in-one" goal and duplicates
  the shared seams in every add-on.
- **Feature flags inside one monolithic module**: rejected — low cohesion, high coupling,
  no clean runtime toggle.

---

## ADR-003: One reviewer ease pipeline; features register ordered transformers

**Date**: 2026-06-28
**Status**: Accepted

### Context
Multiple features change the ease a card is graded at (typed-accuracy maps typing accuracy
to again/hard/good/easy; overdue-guard forces overdue cards to hard/again). The reference
add-on monkeypatched `Reviewer._answerCard`. If two features each wrap that method
independently, ordering is undefined and they corrupt each other.

### Decision
Wrap `Reviewer._answerCard` **exactly once** in `core/reviewer/ease_pipeline.py`. Features
register an ordered ease transformer `(card, ease) -> ease`. The pipeline folds the
requested ease through the enabled transformers in priority order. Reviewer JS/CSS and the
`pycmd` bridge are likewise centralized in `core/reviewer/web_injector.py`.

### Rationale
The reviewer is the single most contended Anki seam. Centralizing the patch removes the
ordering/conflict hazard, lets features compose, and keeps each feature's logic pure and
testable (a transformer is a pure function).

### Consequences
- (+) typed-accuracy and overdue-guard cooperate deterministically.
- (+) Pure transformers/rules are unit-testable without Anki.
- (−) The pipeline owns priority ordering; new ease features must pick a sensible priority.

### Alternatives considered
- **Each feature patches `_answerCard` itself**: rejected — the exact conflict this avoids.

---

## ADR-004: LLM/TTS provider abstraction adapted from a prior project, vendored & pure-Python

**Date**: 2026-06-28
**Status**: Accepted

### Context
smart-notes generates text/images (LLM) and voice (TTS). The user has no OpenAI/Google keys
but has the provider configurations used in `a prior project`. a prior project's provider design
(`LLMProvider`/`BaseTTSProvider` + factory + concrete providers) is clean, but its code
depends on `pydantic-settings` and a server settings system, and the SDKs (`google-genai`,
`openai`) are heavy and may carry binary deps unsuitable for a vendored cross-platform
add-on.

### Decision
Adapt a prior project's **interface and provider-selection design** rather than import its code.
Define `LLMProvider`/`TTSProvider` base classes + factories in `core/providers/`. Implement
providers with lightweight HTTP (stdlib / a small vendored client) against the providers'
REST APIs, plus key-free TTS options (e.g. edge-tts/gTTS-style) so the add-on works without
paid keys. Provider keys/config live in the config store, never in code or env at import.

### Rationale
This gives the same "add a provider = one subclass" extensibility the user wants, keeps the
add-on light and cross-platform (no heavy/binary SDK vendoring), and lets smart-notes work
with free providers out of the box while still supporting the a prior project-style configured ones.

### Consequences
- (+) Easy to add providers; features depend only on the interface.
- (+) No paid key required to try the feature (free TTS path).
- (−) We maintain thin HTTP clients instead of leaning on vendor SDKs; API drift is on us.

### Alternatives considered
- **Vendor the full `google-genai`/`openai` SDKs**: rejected for size and binary-wheel /
  transitive-dep risk inside Anki's Python.
- **Import a prior project directly**: impossible at the user's machine — a prior project isn't installed
  inside Anki and pulls in `pydantic-settings`/server deps.

---

## ADR-005: Native-runtime providers run in an add-on-managed sidecar venv

**Date**: 2026-06-30
**Status**: Accepted

### Context
Some open-source providers need a **native** runtime: `piper` needs `onnxruntime` (compiled
C++), `viet-tts` needs PyTorch. These cannot be vendored — compiled wheels are specific to each
OS / CPU arch / Python ABI and are huge, which violates ADR-004's pure-Python, cross-platform
vendoring rule. They also must not be `pip install`-ed into Anki's **frozen bundled
interpreter**: it often has no pip/venv, the install is fragile and can break Anki, and a native
wheel only loads if it matches that interpreter's exact ABI. `vendor/` therefore works for
pure-Python deps only, and the default providers (edge_tts, google_translate, cloud) already run
zero-install via the stdlib HTTP/WebSocket transports — but there is no clean way to offer the
offline, self-hosted native providers.

### Decision
Run native-runtime providers as **out-of-process sidecars in an add-on-managed, per-provider
virtualenv**, behind a new `NativeRuntimeManager` seam. The manager: detects a host Python
(system `python3`/`py`, else an optionally downloaded python-build-standalone), creates and
caches a venv under `user_files/native_envs/<provider>/`, `pip install`s the provider's declared
deps into it, launches the provider's local server process, then health-checks, reuses, and
cleans it up. Each native provider declares `{pip_packages, server_cmd, port/transport}`; Anki
talks to the sidecar over a localhost socket/HTTP using the **existing** provider transports.
This is an **opt-in advanced** path (first run downloads + installs, run off the Qt thread with
progress); the defaults stay zero-install. It generalizes the existing viet-tts subprocess+HTTP
pattern.

### Rationale
The venv's own interpreter owns the native ABI, so the wheels match by construction — decoupling
native code from Anki's interpreter entirely. Process isolation means a bad install or a runtime
crash stays contained in the venv/sidecar and never touches Anki's Python or the app. It is
cross-platform (venv + pip + a local socket are portable), and it keeps the shipped add-on light
(no native wheels bundled; `vendor/` stays pure-Python per ADR-004).

### Consequences
- (+) piper / viet-tts become usable offline without polluting or risking Anki's interpreter;
  install/crash failures are isolated to the sidecar.
- (+) No ABI coupling to Anki's interpreter; genuinely cross-platform.
- (+) `vendor/` and the default zero-install providers stay light and pure.
- (−) Needs a host Python to bootstrap the venv — users with only the packaged Anki may have to
  install Python 3.x (or we ship python-build-standalone, which is heavy). This is the main UX gate.
- (−) First-run setup is slow and network-dependent (viet-tts/torch ~GB); requires progress UI +
  robust handling of no-python / no-network / install-failure / port-conflict.
- (−) More moving parts: venv + process lifecycle, port management, cleanup on Anki exit.

### Alternatives considered
- **Vendor native wheels into `vendor/`**: rejected — per-OS/arch/ABI and huge; breaks ADR-004.
- **`pip install` into Anki's bundled interpreter**: rejected — frozen / no pip, fragile, can
  break Anki, and ABI-locked to that interpreter.
- **Ship per-platform native binaries in the add-on**: rejected — heavy and a cross-OS/arch
  maintenance burden.
- **Make Anki itself run in a venv**: rejected — packaged Anki uses an embedded interpreter you
  cannot redirect, and it would not solve the ABI problem anyway.
- **Remote-only (no local native runtime)**: that is the zero-install default; it gives no
  offline/self-hosted option for these providers, so the sidecar venv is the opt-in complement.

---

*(Add new ADRs below this line)*

## ADR-006: DB-backed persistence via swappable storage backends (Hybrid)

**Date**: 2026-07-07
**Status**: Accepted — refined by ADR-008 (usage now defaults to synced `col` config, not a `col.db`
table; the sync mechanism is per-concern closures — `write_file(read_file())` for config,
`save(load())` for usage/voices — not the `write_all`/`read_all` this ADR's body sketches)

### Context
Omnia persisted almost everything to files under the add-on folder: the config lived in three
live TOML files (`omnia.toml` = log level + plugin enable flags, `features.toml` = per-feature
settings, `providers.toml` = LLM/TTS + secret refs), provider usage stats in `user_files/usage.json`,
and the fetched-voice cache in `user_files/voices.json`. Two concerns already used the collection
DB (`smart_notes` rules via `col.set_config`; `typed_accuracy` via a `typed_answer_log` SQLite
table). The user wants the remaining file-based state moved into "the database" so settings follow
the user and the add-on folder stops accumulating JSON/TOML — **except** `providers.toml` + the
`.secrets/` store, which must stay files (secrets must never enter a synced collection).

Two forces complicate a naive "write to the DB" change:
1. **Provider credentials** must not sync — `providers.toml`/`.secrets` are deliberately local.
2. **Usage is written from background generation threads** — the reason it uses a self-owned
   file + lock today. `col.set_config` / `mw.addonManager.writeConfig` are not safe to call
   per-record off the Qt main thread.

### Decision
Introduce a **storage-backend abstraction per persistence concern** (extend, don't replace): keep
each existing base interface + its file implementation, and add a DB/collection implementation
selected at bootstrap. Each concern's two backends are **100% independent implementations of one
ABC — neither composes or reads the other's storage**. The default routing is **Hybrid**:
- **Settings + enable flags** (`omnia.toml` = log level + `[plugins]`; `features.toml` = per-feature
  sections) → `col.get_config`/`set_config` (synced across devices). `ConfigRepository` is
  unchanged — it still talks to the `read_file`/`write_file`/`load`/`load_merged` contract, now an
  ABC (`BaseConfigLoader`). `TomlConfigLoader` (alias `ConfigLoader`) is the all-files backend;
  `CollectionConfigLoader` is a **separate** class that keeps `omnia`/`features` **only** in `col`
  (never touches those two files) and reads/writes **`providers.toml` from disk directly** (its own
  minimal TOML I/O via shared stateless helpers — it does NOT wrap `TomlConfigLoader`). Because the
  settings live in `col`, a new device gets them via collection **sync** — no config files needed.
- **Voice cache** → `col.set_config` (`omnia:voices`, synced) via `CollectionVoiceCache`.
  **Usage** → a dedicated `col.db` **aggregate table** (`omnia_usage`, one row per
  `kind|provider|model`) via `ColUsageStore`, mirroring the `typed_accuracy` `col.db` table
  pattern. So **everything now lives in Anki's collection DB** — the earlier `mw.addonManager` /
  `meta.json` (`AddonConfigStore`) layer is **DROPPED**; only `providers.toml` + `.secrets/` stay
  as files. `JsonUsageStore` / `JsonVoiceCache` remain the selectable file backends.
  *(Chosen over the `meta.json` Hybrid: `meta.json` is still a file, whereas `col` is the real DB
  and keeps everything consistent. The voice cache now syncs across devices (a harmless
  re-fetchable cache stored via `col.set_config`); the `omnia_usage` table is device-local and does
  NOT sync — AnkiWeb replicates only the collection tables it knows about, so a custom add-on table
  behaves like the `typed_accuracy` `col.db` table: per-device approximate stats. See the
  2026-07-13 amendment below.)*
- **Usage** uses a `BufferedUsageRecorder`: it folds each call into a thread-safe in-memory
  aggregate and **flushes on the Qt main thread** (coalesced `run_on_main` after each record + a
  synchronous flush on profile close), so background generation threads never touch `col`.
  Per the review, usage collapses to **one `UsageStore` seam** (`JsonUsageStore` / `ColUsageStore`)
  with `JsonUsageRecorder` delegating its I/O to `JsonUsageStore` (no duplicated file I/O), a shared
  `_fold_call` row-aggregation helper, and `snapshot()` lifted onto the `UsageRecorder` ABC
  (`NullUsageRecorder` returns `[]`).
- **No migration / no convert.** The DB backends are created **fresh from defaults** — legacy files
  are never read or converted into the DB (the file world and the DB world are separate). The
  existing dev live files (`omnia.toml`, `features.toml`, `usage.json`, `voices.json`, plus the
  orphaned `typed_accuracy_stats.json`) were **deleted** as part of the cutover; the shipped code
  simply ignores any legacy file it finds. `providers.toml` + `.secrets/` are untouched.
  `typed_accuracy`/`smart_notes` are already DB-backed.

- **Dispatch is env-driven** via `envs.py` — one knob per concern, precise `*_STORAGE` names:
  `OMNIA_CONFIG_STORAGE` (`"database"` | `"toml"`), `OMNIA_USAGE_STORAGE` (`"database"` | `"json"`),
  `OMNIA_VOICE_CACHE_STORAGE` (`"database"` | `"json"`); default `"database"`. The file backends
  (`TomlConfigLoader`, `JsonUsageStore`, `JsonVoiceCache`) stay first-class and selectable.
- **Sync on dispatch change** (distinct from the legacy cutover above): a `PersistenceDispatcher`
  records the **last-used** storage per concern in a marker kept in a small local
  `user_files/.storage.json` (device-local dispatch bookkeeping — `col` config is *synced*, so it
  cannot hold a per-device marker; `user_files/` is local + preserved across add-on updates). At
  startup it compares the marker
  to the current `envs` value per concern: missing marker → first run, no sync; equal → no-op;
  **changed → copy ALL data from the last-used backend to the newly-selected one, then update the
  marker.** Because both backends implement the same ABC, the copy is generic
  (`new.write_all(old.read_all())`); switching back and forth never loses data because the sync
  always reads from the last-used store (which holds the latest edits). `providers.toml` is a file
  in both config backends, so a config sync moves only `omnia`/`features`. This is NOT a convert of
  the legacy files (those are gone) — it is a same-shape copy between two backends of the new system.

### Rationale
The `read_file`/`write_file` filename-keyed contract the `ConfigRepository` already used is a
natural polymorphism seam — making it an ABC and adding a collection backend keeps the repository
and every caller unchanged. Keeping the two backends fully independent (rather than the DB backend
delegating to the file backend) means the DB path has **no hidden dependency on the settings files**
— the exact failure mode of a device that syncs `col` but has no `omnia.toml`/`features.toml`.
Mirrors the proven `smart_notes` `col.set_config` pattern and the `UsageRecorder`/`JsonUsageRecorder`
ABC already in the tree, so it's the established OOP shape extended, not a rewrite. Buffering usage
is the correctness-critical piece: it preserves the "never touch shared state from a bg thread"
invariant while still moving usage off its own file. Skipping data conversion keeps the two worlds
cleanly separate; for a dev cutover a fresh default store is preferable to a fiddly one-shot import.

### Consequences
- (+) Plugin settings + enable flags sync across devices (like the smart_notes rules already do);
  a fresh device works from `col` sync alone, with no settings files present.
- (+) The add-on folder stops accumulating `usage.json`/`voices.json`/`omnia.toml`/`features.toml`;
  only `providers.toml` + `.secrets/` remain, which is correct.
- (+) Backends are swappable and independent — the file path stays supported and testable headless
  (tests keep constructing `ConfigLoader(tmp_path)` = the Toml backend; fakes inject a dict-backed
  col/config). No cross-backend coupling to reason about.
- (−) **No carry-over**: switching to the DB backend starts settings from defaults (plugins must be
  re-enabled / features re-configured once). Accepted for a dev cutover; the legacy files were
  deleted rather than kept as a backup, so there is no recovery of the old values from disk.
- (−) Usage durability weakens slightly: a hard crash in the sub-second window before a flush can
  lose the last few uncounted calls (negligible for approximate stats).
- (−) More types/indirection (a base + 2 impls per concern). A profile with no collection loaded has
  no settings source for the DB backend (returns defaults; in practice bootstrap runs on
  `profile_did_open`, so `col` is always available then).

### Alternatives considered
- **DB backend delegates to / falls back to the file backend** (the first draft): rejected — it made
  the DB path silently depend on `omnia.toml`/`features.toml`, which breaks on a synced-but-fileless
  new device. The two backends are kept 100% independent instead.
- **One-time convert (import legacy files into the DB, rename `*.migrated`/`.bak`)**: rejected — the
  user wants the DB store created fresh, not converted; the two worlds stay separate and the old
  files were deleted outright.
- **Everything into `col` (including usage/voices)**: rejected — usage's background writes are
  unsafe against `col`, and device-local caches don't belong in the synced collection.
- **Everything into `mw.addonManager` config**: rejected — settings then wouldn't sync, losing a
  key benefit; and it's still a single local file, no better than the TOML for the sync goal.
- **A new SQLite table per concern** (like `typed_accuracy`): rejected as overkill for small
  key/value blobs; `col.set_config` / addon config already give durable, synced/local JSON stores.
- **Keep usage.json as a file exception** (like `providers.toml`): considered and offered; the
  user chose to move it to the DB with buffered main-thread flushing.

### Amendment (2026-07-13) — correct the cross-device sync claim
The original Decision/Consequences implied that **both** the voice cache and usage "sync across
devices." That is only half true, and this amendment corrects the record (the chosen design is
unchanged — usage still lives in `col.db` for durability and to stop accumulating files):
- **Voice cache — DOES sync.** Stored via `col.set_config` (`omnia:voices`), which AnkiWeb
  replicates as part of the collection config.
- **Usage — does NOT sync.** `ColUsageStore` writes a **custom** `col.db` table (`omnia_usage`).
  AnkiWeb syncs only the collection tables it recognizes; a custom add-on table is **not**
  replicated, and a full-download sync (server → client) can **drop** it. So usage is
  **device-local**, exactly like the `typed_accuracy` `col.db` table — per-device approximate
  stats, not a cross-device aggregate. The earlier "aggregated usage across devices" expectation
  does not hold.

---

## ADR-007: System-wide desktop clipper as a standalone PyQt6 tray app (AnkiConnect client)

**Date**: 2026-07-14
**Status**: Accepted

### Context
The `3rdparty/omnia-web-clipper` browser extension lets a user double-click/select text on a web
page, see a floating "+", and add a note (word + surrounding context) to Anki — which the Omnia
add-on's integration gateway then auto-generates. The user wants the SAME capability **outside the
browser**: on macOS/Windows/Ubuntu, in ANY app that shows text (PDF viewers, Word, editors, …),
select or double-click text → a "+" → add to Anki with the word + its context phrase. A browser
extension cannot reach other apps; this needs a native, cross-platform desktop helper.

### Decision
Build a **standalone desktop app** at `3rdparty/omnia-desktop-clipper/` (a sibling of the web
clipper — it is likewise a *client* of Omnia-Anki, not part of the add-on package). Stack:
**Python + PyQt6** (reuses the project's language/GUI toolkit; overlay + tray are straightforward).
It is a **front-end only** — the Anki side is reused unchanged: the app POSTs to **AnkiConnect**
(`addNote`) with the exact same payload + tags the web clipper uses (`tags: ["omnia-web-clipper",
"omnia-autogen"]`), so the add-on's `IntegrationGateway` recognizes it and auto-generates. No
Anki-side change.

Two capture concerns, each behind a small seam so backends swap per-OS and per-phase:
- **Selection capture** — `SelectionCapture` ABC. **v0**: `ClipboardCapture` (save clipboard →
  synth Cmd/Ctrl+C → read → restore) — works in almost any app on all three OSes. **v1**:
  accessibility backends (macOS `AXSelectedText`, Windows UIA `TextPattern`, Linux X11 PRIMARY)
  that read the selection + its enclosing sentence WITHOUT touching the clipboard.
- **Trigger** — **v0**: a global **hotkey** (via `pynput`) → capture → a small popup near the
  cursor (word + editable context) → add. **v1**: a global **mouse hook** (double-click / drag
  mouse-up) → a floating **"+"** overlay (always-on-top borderless PyQt6 window) → add.

Ship **all three OSes** from the start; deliver **phased** (v0 hotkey MVP first, then v1 floating-+).

### Rationale
Reusing AnkiConnect + the existing gateway means the hard part (generation, note-type mapping,
autogen) is already built and shared with the web clipper — the desktop app only adds a new
capture front-end. PyQt6 keeps it in the project's stack. The hotkey+clipboard MVP is the only
approach that works *everywhere* with no special permissions or per-app fragility, so it de-risks
"any app on any OS" immediately; the floating-"+" (mouse hook + accessibility) is a strictly
additive nicety layered on the same core. Seams (`SelectionCapture`, trigger, `AnkiConnectClient`)
let each OS/phase plug in without rewrites.

### Consequences
- (+) Same add-to-Anki + auto-generation UX as the web clipper, now in PDFs/Word/editors/etc.
- (+) Zero Anki-side work — the gateway already handles the tagged notes; the two clippers converge.
- (+) v0 works on all three OSes on day one (clipboard copy is near-universal).
- (−) **Wayland (newer Ubuntu)** blocks global input hooks + reading another app's selection, so
  the floating-"+" (v1) is largely unavailable there; X11 works, and the hotkey MVP degrades but is
  limited. macOS needs Accessibility + Input Monitoring permissions; some sandboxed/Java apps expose
  neither copy nor accessibility; scanned-image PDFs have no text layer (would need OCR — future).
- (−) A second app to package/sign/distribute per-OS (tray app), separate from the add-on.
- (−) v0 clipboard capture briefly clobbers the clipboard (saved + restored) and gets only the
  selection; rich auto-context waits for the v1 accessibility backends.

### Alternatives considered
- **Browser extension only**: rejected — cannot reach non-browser apps (the whole point).
- **Tauri (Rust) / Electron**: viable and lighter (Tauri) or easier-libbed (Electron), but Tauri is
  a new language with no Python reuse, and Electron bundles Chromium (heavy); PyQt6 reuses the stack.
- **Accessibility-first (no clipboard) for v0**: rejected as the MVP — it's app-dependent and
  permission-gated; clipboard copy is the robust "works everywhere" baseline, with accessibility as
  the v1 upgrade for clean, auto-context capture.
- **A new backend endpoint instead of AnkiConnect**: rejected — AnkiConnect + the existing gateway
  already do exactly this; reusing them keeps the two clippers on one contract.

---

## ADR-008: Usage aggregate syncs by default (collection config, not a col.db table)

**Date**: 2026-07-15
**Status**: Accepted (refines ADR-006)

### Context
ADR-006 stored the self-tracked LLM/TTS **usage aggregate** in a dedicated `col.db` table
(`omnia_usage`), matching the `typed_accuracy` pattern. But a custom `col.db` table is **not** synced
by AnkiWeb (only Anki's own tables sync), so usage was device-local — a user's counts did not
aggregate across their machines. The user wants usage to follow them across devices (and to be
readable from a future web view), while config and voices already sync via `col.set_config`.

### Decision
Store the usage aggregate in the **synced collection config** (`col.set_config` under `omnia:usage`)
by default, via a new `CollectionUsageStore` that mirrors `CollectionVoiceCache`. The aggregate is a
small bounded `{kind|provider|model: row}` map, so it is a fine fit for `col` config and rides along
with AnkiWeb sync. `OMNIA_USAGE_STORAGE` still selects `json` (a device-local file) for anyone who
wants it. The `col.db`-table `ColUsageStore` is removed. The `BufferedUsageRecorder` is retained —
`col.set_config` is also Qt-main-thread-only, so background generation threads still buffer in memory
and flush on the main thread.

Also (correcting ADR-006's sketch): the backend-switch sync is a **per-concern closure**, not a
generic `write_all`/`read_all`. Config copies `write_file(name, old.read_file(name))` per domain
(`omnia`/`features`, never `providers.toml`); usage/voices copy `new.save(old.load())`. `UsageStore`/
`VoiceCache` `save()` now **return a bool** (did it persist?), and the dispatcher advances the
`.storage.json` marker **only when the copy actually persisted** — a col-less boot leaves the marker
so the copy retries next boot instead of orphaning the old backend's data.

### Consequences
- **Positive**: usage aggregates across a user's devices; usage/voices/config all live in `col` config
  by default (one consistent, synced home); the marker can no longer advance past a no-op copy.
- **Negative**: existing `col.db` `omnia_usage` rows from the prior build are not migrated (usage is
  non-critical accounting, and the project follows "migrate = start fresh, not convert"); usage now
  contributes to collection-config size (bounded + tiny, so negligible).

### Alternatives considered
- **Keep the col.db table**: rejected — it never syncs, defeating the cross-device goal.
- **Add a third "coldb" knob value**: rejected as needless surface; `database` (synced) + `json`
  (device-local file) already cover both intents.

## ADR-009: Word lookup is served to the clipper over a read-only loopback endpoint

**Date**: 2026-08-07
**Status**: Accepted — refined by ADR-020 (the loopback rule is this SERVICE's, not the add-on's:
a listener may bind beyond loopback under the conditions ADR-020 sets out)

### Context
The companion desktop clipper (ADR-007) floats a "+" over whatever app the user is reading. We
added a second action — look the selected word up in the collection and show the card Anki
already has. That needs three things the clipper cannot know on its own:

* **which note types are searchable** (the user's choice, stored with the collection),
* **which of a note type's fields are worth showing** — the user's `AnkiVocabulary` has ~35
  fields, mostly empty on a given note, with values full of raw HTML, `[sound:…]`, `<img>` and
  cloze markup,
* **how hits are ranked** (exact title beats prefix beats substring).

AnkiConnect can return raw notes/cards, so the clipper *could* do all of this itself. But then
every client re-implements the triage, and improving it means rebuilding and reinstalling the
clipper app. CLAUDE.md is also explicit that omnia is **not a server** — so adding any listening
socket to the add-on is a pattern change that needs recording.

A further hard constraint: Anki's collection is **main-thread-only**, while any socket handler
runs on a worker thread.

### Decision
The omnia add-on gains a `word_lookup` **feature plugin** that owns the logic and exposes
**one read-only endpoint**, `GET /lookup?word=…`, on **127.0.0.1 only**, from a stdlib
`ThreadingHTTPServer` on a daemon thread started/stopped by the plugin's enable/disable.
The clipper is a thin renderer: it calls the endpoint and draws the display-ready JSON.

Guard rails baked into the implementation:

* `LookupService.start()` **refuses to bind a non-loopback host** — the collection is never
  exposed to a network.
* There is **no write path**: one GET, no mutation, no eval.
* Every request marshals its collection read onto the Qt main thread via
  `anki_compat.run_on_main` and **waits with a timeout**, answering `503` if Anki is busy rather
  than hanging the clipper.
* A bind failure (port taken) is logged and reported, never raised — the feature degrades to
  "unavailable" instead of breaking plugin activation.

### Rationale
The split follows the user's explicit direction ("logic in omnia, UI in the clipper") and the
repo's own coupling rule: decisions about the collection belong with the collection. Because the
payload is display-ready, a client never has to understand Anki's field HTML or scheduler
internals, and the triage can improve without touching the clipper at all.

A loopback HTTP endpoint is the same mechanism AnkiConnect itself uses, so it is familiar,
debuggable with `curl`, and language-agnostic for any future client. "Not a server" in CLAUDE.md
targets web frameworks and background job queues; a ~150-line stdlib listener bound to loopback
for one read-only query is a different thing in kind — but it is a genuine pattern change, hence
this ADR.

### Consequences
**Positive**
* One place owns searchability, triage and ranking; the clipper stays a renderer.
* Any future client (another app, a script, a second clipper) gets the same answer for free.
* The pure logic (`logic.py`) unit-tests headless; the service tests over real sockets without
  Anki (45 tests total).

**Negative**
* The add-on now listens on a port while the plugin is enabled — a new surface, mitigated by
  loopback-only binding, no write path, and being off when the plugin is off.
* A port can collide; the port is therefore configurable and a failure is surfaced, not fatal.
* Lookups are unavailable while Anki is closed. This is inherent — the collection lives in Anki
  — and the clipper says so instead of failing silently.

### Alternatives considered
* **Clipper queries AnkiConnect directly.** Rejected: it duplicates the triage/ranking in every
  client, and the clipper still could not read the user's searchable-note-type choice, which is
  stored in the collection config.
* **Share config through a file** the add-on writes and the clipper reads. Rejected: it only
  moves the *config*, leaving the logic duplicated, and deriving the add-on's `user_files` path
  from the clipper is fragile across profiles and platforms.
* **Piggyback on AnkiConnect** by registering a custom action. Rejected: it makes omnia depend
  on another add-on's internals, which change without notice.
* **Poll a request/response file pair.** Rejected: laggy and racy for an interactive gesture.

## ADR-010: Persisted config models tolerate unknown keys (`PersistedModel`), payload models stay strict

**Date**: 2026-08-14
**Status**: Accepted (two exceptions: the `typed_accuracy` → `answer_grading` rename and its one-way migration, ADR-094; the `word_mastery` → `memory_stage` rename, with the data moved once by hand, ADR-131)

### Context
Every Omnia setting now lives in the **synced collection config** (ADR-006/ADR-008): `omnia.toml`
(log level + the `[plugins]` enable map) and `features.toml` (every per-feature section) are stored
via `col.set_config`, and `smart_notes` keeps its own blob there (`omnia:smart_notes`). The user
runs Anki on **macOS, Windows and Ubuntu**, and those devices are **not upgraded at the same time** —
AnkiWeb happily syncs a blob written by a newer Omnia down onto a device running an older one.

Every config model was `extra = "forbid"` — the same `_Strict` base copy-pasted into
`core/config/models.py` and all six `plugins/*/config.py`. So a key a newer release added was a
`ValidationError` on the older device, and each place it surfaced failed quietly:

* `ConfigRepository.feature_settings()` is called from inside `PluginManager._activate`'s
  try-block → the exception is logged and the **feature simply never enables**.
* `OmniaConfig.parse_obj` runs at load → an unknown `[llm.<provider>]` key **bricks config load**.
* `SmartNotesStore.load()` runs inside note-add / review hooks → smart-notes dies mid-review.

The first attempt at a fix flipped smart_notes' models to `extra = "ignore"`. Review proved that is
worse than it looks: `store.save` persists `settings.dict()`, so an "ignoring" old client **loads a
blob, silently drops the keys it did not understand, and writes the stripped version back** —
destroying the newer device's settings on the next sync. Silent data loss instead of a loud crash.

### Decision
One seam, `src/omnia/core/config/base.py`, exporting the two possible answers; every config model
picks one:

* **`PersistedModel`** (`extra = "allow"`) — anything parsed from or serialized into persisted
  config: `OmniaConfig` + all `[llm]`/`[tts]`/`[plugins]` models, all six plugin settings models,
  and the whole smart_notes tree (`SmartNotesSettings`, `SmartNotesNoteTypeConfig`,
  `SmartNotesFieldConfig`, `FieldDep`). Unknown keys are retained as extra attributes **and
  round-trip through `.dict()`/`.copy()`**, verified against the vendored pydantic 1.10.26.
* **`StrictModel`** (`extra = "forbid"`) — models that never reach storage, where an unknown key
  really is a typo: today only `SmartNotesFieldRule`, the in-memory rule the engine compiles.

Unknown **values** of known fields are also **kept verbatim** — never rewritten on load — and
neutralized where they are CONSUMED, so the older device is a pass-through for values it cannot
interpret exactly as it is for keys:

* `SmartNotesFieldConfig.type`: a generation type this version does not implement loads as-is.
  Two consumption seams disarm it: `SmartNotesNoteTypeConfig.generatable_fields()` skips the row
  (so this version never generates the WRONG content into a field the newer version means to fill
  differently), and `compile_field_rule` degrades `kind` to `"text"` (so the graph/consistency
  views, which compile every row, don't trip the strict `SmartNotesFieldRule.kind`). A third
  consumer, `account.py`, already skipped unmapped types. Rewriting the row on load instead was
  tried and rejected — see *Alternatives considered*.
* `FieldDep.kind`: same rule. Every consumer asks "is this edge `hard`?", so an unknown kind
  already degrades to the weaker `soft` behaviour — it can order generation, never block it — and
  the older device hands the edge back to the newer one unchanged.

### Rationale
* **Why `allow` beats `ignore`**: both let the old client load, but only `allow` survives the
  **round trip**. Omnia's writes are whole-object (`col.set_config(KEY, settings.dict())`), so with
  `ignore` the older device is a data shredder — the failure is silent, cross-device, and only
  noticed after the newer device's settings are gone. With `allow` the older device is a faithful
  pass-through for config it cannot interpret.
* **Why fix the seam, not the leaf**: the identical `_Strict` base was duplicated in seven files;
  patching only smart_notes left the same hazard on every plugin section, where the symptom
  ("the feature just doesn't turn on") is even harder to diagnose.
* **Why keep a strict base at all**: for a model built from a GUI payload or compiled in memory,
  an unknown key is a bug in *our* code and should fail loudly. Deleting strictness everywhere
  would trade one silent failure mode for another.
* Declared fields are still fully validated — this is about unknown keys, not loose typing.

### Consequences
* **Positive**: a mixed-version fleet is safe in both directions — the newer device's settings
  survive an older device loading and rewriting them, and an older device no longer loses a whole
  feature (or its whole config) to a key it has never heard of. New keys can be shipped without a
  migration or a "everyone must upgrade first" step.
* **Negative**: a genuine typo in a hand-edited `features.toml` section is now silently ignored
  instead of raising (mitigated: the settings GUI writes those sections, and the schema-derived
  form only offers real fields).
* **Bounded loss remains at exactly one spot, and it is user-initiated**: the smart-notes dialog
  rebuilds the **edited** note type's rows from its JS payload, so that one note type's unknown row
  keys (and an unknown `type` the dropdown cannot show) collapse when the user saves that note
  type — every other note type and the top level pass through untouched. Loading, enabling a
  feature, generating, or saving a *different* note type never rewrites anything.
* Future changes should **arrive as a new KEY**, not as a new value of an existing enum-ish field,
  unless that field's consumers neutralize unknown values (today: `type`, `kind`). Note
  `TypedAccuracySettings.pass_ease` is a `Literal` and still rejects an unknown value.

### Alternatives considered
* **`extra = "ignore"`** (the first attempt): rejected — loads fine, then silently erases the newer
  device's keys on the next save. Forward compatibility without round-trip fidelity is a data-loss
  bug wearing a compat hat.
* **Keep `forbid` and version the blob** (write a `schema_version`, migrate on read): rejected as
  far more machinery for the same outcome, and it still cannot help an OLD client read a FUTURE
  version it has no migration for.
* **Catch `ValidationError` at each call site** and fall back to defaults: rejected — it turns a
  newer device's real settings into defaults (data loss again) and scatters the same `try` over
  the manager, the loader and every smart-notes hook instead of fixing the model contract.
* **Neutralize an unknown value on LOAD** (a `pre` root validator rewriting `SmartNotesFieldConfig.type`
  to the default + `enabled = False`; the symmetric idea for `FieldDep.kind`): implemented first,
  then rejected — it reintroduces the very bug this ADR exists to kill. `store.save` persists the
  WHOLE `settings.dict()`, and the settings dialog re-serializes all of it whenever the user saves
  ANY note type, so a load-time rewrite means editing note type B silently destroys note type A's
  row on the authoring device. Neutralizing at the consumption seams costs two small guards and
  keeps the data intact.

## ADR-011: A safety-critical tool fails closed — no decline, no rival, no degraded value

**Date**: 2026-08-14
**Status**: Superseded by ADR-012

### Context
The smart-notes **tools** seam is built on falling through: a field carries an ordered chain
(`SmartNotesFieldRule.tools`) and `GenerationPipeline.run` tries each tool until one produces —
a deterministic tool declines (`NotApplicable`), the paid `ai` tool takes over, nobody notices.
That default is right for `cloze`: if the word is not in the sentence, letting the LLM write the
cloze is merely a different, more expensive answer.

`cloze_audio` broke the assumption. It exists because plain TTS of a cloze field speaks the
answer out loud (`core/text.strip_markup` unwraps `{{c1::survive}}` to `survive` before the text
reaches a provider), so it synthesizes the sentence in pieces with the answer replaced by
silence. For this tool "the next tool fills the field instead" is not a different answer — it is
the exact card-ruining outcome the tool exists to prevent, arriving silently, with a green batch
summary and nothing in the trace.

Three review rounds each found a different door left open, and all three were the same mistake —
a *local* judgement that falling through was harmless:

1. **A value it could not parse.** `ClozeAudioParams` is a `PersistedModel` (ADR-010), so an
   unknown KEY survives. But a known key holding an unparsable VALUE (`beep_hz: "auto"` from a
   newer release, a hand-edited blob, or the picker's own `Number("1e999")` → `Infinity` →
   `null`) made `Tool.parse_params` raise inside the pipeline's attempt guard — one failed
   attempt, chain continues, `ai` speaks the sentence.
2. **The "one safe decline".** It returned `NotApplicable` when its own `source_field` held
   nothing speakable, reasoning "no sentence, so no answer to leak". The next tool does not
   speak `source_field`; it speaks `tts_text(rule, fields)` — the RULE's prompt refs. Prompt
   `{{Sentence}} {{Hint}}` with `Sentence = "&nbsp;"` (or `<br>`, `[sound:x.mp3]`, `<b></b>` —
   everyday field contents, all non-blank so the hard-prerequisite gate does not block) and the
   answer in `Hint` leaks exactly as loudly.
3. **The other ordering.** `TerminalToolError` (which stops the chain) only protects the tools
   that come AFTER. The picker APPENDS a newly ticked tool, so ticking AI and then Cloze audio
   builds `[ai, cloze_audio]` — `ai` simply wins first. The first guard against this was a
   picker warning that hard-coded `entry.tool === "cloze_audio"` and inspected only the entries
   *after* it: one feature tool's safety semantics living in shared UI infrastructure, checking
   one ordering.

### Decision
A tool whose replacement is HARMFUL rather than merely different declares that on the class, and
the seams enforce it generically. Three rules, all now on `Tool`/`cloze_audio`, none in the UI:

* **Unparsable params are terminal, not one bad attempt.** A safety-critical tool overrides
  `parse_params` and re-raises `ValidationError` as `TerminalToolError`. ADR-010 still holds for
  KEYS (unknown keys survive the round trip); it does not extend to a known key whose VALUE this
  build cannot interpret when acting on the wrong interpretation is unsafe.
* **It never returns `NotApplicable`.** A tool cannot see what a later tool would generate, so
  it cannot prove a decline is harmless. Every inability to produce raises `TerminalToolError`,
  stated in the class docstring so the next contributor cannot re-add a "safe" decline.
* **It refuses to share a chain.** `Tool.exclusive: ClassVar[bool] = False` means "this tool must
  not share a chain with another tool that can generate the same kind, because a sibling
  producing instead of it would be unsafe". `cloze_audio` sets it; `registry.chain_conflict`
  finds such a pairing (rivals scoped to the field's `kind`; tools this build lacks are skipped,
  since nothing here can know what they would produce) and `GenerationPipeline.run` refuses the
  chain BEFORE any tool runs, in either order, failing the field with a message naming the
  problem. `tools_catalog` surfaces the flag so the picker warns from the declared property —
  no tool name in the JS.

### Rationale
* **Fail closed beats fail open** when the failure is silent and the artifact is a card the user
  will study for years. A refused field is one red count in the batch summary and a note kept for
  retry; a leaked answer is invisible until review time and indistinguishable from a bad prompt.
* **A warning is not a control.** The user can save the chain anyway, the config syncs to other
  devices, and a device on an older Omnia resolves the entry to `unknown_tool` and lets the rival
  produce. The runtime refusal is the only part of that story this build controls; the warning
  stays as the *explanation*, shown in BOTH orderings.
* **The property belongs on the tool.** The picker's hard-coded tool name is what made the guard
  cover exactly one ordering: shared infrastructure was re-deriving a rule it had no business
  knowing. Declared on the class, the same fact drives the pipeline and the picker, and the next
  tool with the same need is one `ClassVar` away.
* **Scoped to the kind, not the chain.** An image tool sitting in a tts field's chain can never
  produce there, so it is not a rival — the refusal stays as narrow as the hazard.

### Consequences
* **Positive**: `[cloze_audio, ai]` and `[ai, cloze_audio]` both fail loudly instead of one of
  them producing audio that reads the answer. Every branch of the tool is now terminal, so a
  future edit cannot reintroduce a leak by adding a decline. The picker names no feature tool
  (a test asserts `"cloze_audio" not in` the built page).
* **Negative**: a field whose source is legitimately empty now FAILS instead of quietly falling
  back to the LLM. That is a real regression in convenience, accepted because "quietly" is the
  problem; the empty case is largely already blocked upstream by the hard-prerequisite gate.
* **Negative**: a user who genuinely wants "cloze audio, else plain TTS" cannot express it. That
  configuration is precisely the leak, so it is refused by design, not by omission.
* **Bounded by intent**: everything here is opt-in per tool. `cloze`, `ai` and every future tool
  keep the fall-through semantics the chain exists for; `exclusive` defaults to False and
  `NotApplicable` remains the normal way to decline.
* The three rules are one idea and travel together: a tool that fails closed must fail closed on
  its inputs (params), on its own inability (never decline), and on its neighbours (exclusive).
  Adopting one without the others leaves a door open — which is how each of these was found.

### Alternatives considered
* **Warn in the picker only** (the first attempt at ordering safety): rejected — a warning does
  not stop a save, does not survive a sync to a device with an older build, and covered only the
  ordering the hard-coded check looked at.
* **Refuse the chain at SAVE time** (block the dialog): rejected as insufficient on its own — a
  chain also arrives by sync and by hand-editing the blob, so the runtime must refuse regardless;
  and blocking the save would prevent a user from editing a chain that arrived already broken.
* **Degrade an unparsable param to its default** (the ADR-010 reflex): rejected — "hide the
  answer with the settings I guessed" is exactly the silent wrong action this tool cannot take.
  Unknown KEYS still survive; only an uninterpretable VALUE of a known key is fatal, and only
  for a tool that declares itself safety-critical.
* **Let `cloze_audio` produce silence / skip the field quietly** instead of failing: rejected —
  it writes a plausible-looking media file (or nothing) into the note and the user discovers it
  at review time, which is the same silent-failure class as the leak.
* **A pipeline-level "never fall through after tool X" config knob**: rejected — it is the same
  hard-coded knowledge, moved from the JS into config, and it would need to be set correctly on
  every field by every user.


## ADR-012: The tool chain has exactly one rule — run in order, fall through on failure

**Date**: 2026-08-14
**Status**: Accepted
**Supersedes**: ADR-011

### Context
ADR-011 gave the tools seam two exceptions to falling through, both existing to protect one
tool. `cloze_audio` speaks a sentence with the answer replaced by silence; when it cannot mask,
a chain of `[cloze_audio, ai]` would hand the same field to plain TTS, which reads the answer
aloud (`strip_markup` unwraps `{{c1::survive}}` to `survive`). The two mechanisms were:

* `TerminalToolError` — a failure that STOPS the chain rather than falling through;
* `Tool.exclusive` + `registry.chain_conflict` — a tool that refuses to share a chain with any
  other tool serving the same kind, checked before anything runs.

Both worked. Both were also invisible from the settings UI: the picker showed an ordered list
that the runtime would sometimes decline to run, and sometimes stop halfway, for reasons
belonging to one tool. Reviewing the picker, the project owner ruled that a chain should
simply run its tools in the configured order and move to the next one whenever a tool fails —
and that this needs no exception.

### Decision
A chain runs its tools in the configured order. Every failure — a decline, an empty result, a
raised `ToolError`, an unparsable params dict, a tool this build does not have — moves to the
next tool. There are no exceptions, no tool can halt the chain, and no chain is refused before
it runs. `TerminalToolError`, `Tool.exclusive` and `chain_conflict` are removed.

A tool's guarantee is therefore about ITSELF, never about what follows it. `cloze_audio`'s is
unchanged and absolute: *it* never speaks the answer — it masks or it raises, and it never
returns `NotApplicable`.

### Rationale
A rule with one special case is a rule nobody can predict from the UI. The picker presents an
ordered list; "these run top-down until one produces" is a sentence a user can hold, and every
exception to it is behaviour they can only discover by hitting it. The previous design also put
safety semantics for one tool into the shared pipeline and the shared picker, which is the
coupling the seam exists to avoid.

The protection was narrower than it looked. Halting only guards the tools ordered AFTER the
failing one, so `[ai, cloze_audio]` — the ordering the picker's append-to-end made easiest to
build — was never covered by it at all; that ordering needed the separate `exclusive` check.
Two mechanisms for one hazard, neither complete alone.

### Consequences
**Positive**: one rule, stated in one sentence, identical in the picker and at runtime. The
pipeline no longer carries any tool's semantics. `Tool` loses two class attributes and the
registry loses a function.

**Negative, and stated plainly**: a field configured `[cloze_audio, <any tts tool>]` whose
`cloze_audio` fails WILL have the next tool speak the sentence, answer included. This is a real
way to ruin a card, and it is now a configuration decision rather than something the runtime
prevents. Mitigations that remain: the tool raises (never declines) so the trace always names
the failure; its `description` and module docstring say to put no tts tool after it; and its
`required_params` stop the commonest cause — a blank `source_field`/`word_field` guessing at
the wrong field.

### Alternatives considered
- **Keep ADR-011.** Rejected by the ruling above.
- **Keep only `exclusive` (refuse the chain, drop the halt).** Still a special case in the
  shared picker and pipeline, and still a chain the UI offers but the runtime will not run.
- **An advisory-only warning in the picker.** Not adopted here, but compatible with this ADR —
  advice in the UI is not a special case in the chain. Worth revisiting.


## ADR-013: The import allowlist is not the boundary — the informed review is

**Date**: 2026-08-15
**Status**: Accepted

### Context
A user-authored tool is Python the user describes in plain English, an LLM writes, and the user
reads and test-runs before it is saved to `user_files/tools/`. `ImportGuard` restricted it to a
small allowlist — no `os`, no `subprocess`, no `pathlib`, and `open` was a flagged call.

That list was presented as a safety boundary, and it was not one. An Anki add-on runs
unrestricted Python in Anki's own process; Omnia itself can do anything the user can. The Tools
tab has always said so on screen: *"Everything here runs with the same access as the add-on
itself, which is why nothing is saved until you have read the code and run it."* The narrow
list bought no containment while the surrounding reality was wide open.

What it did cost was the feature's point. A transform that CONVERTS rather than rewrites — pull
the audio out of a video, resize a picture, read a sidecar file — cannot be written without
touching a file. Asked for one, the model could not comply and could not refuse (the output
rules demanded a module), so it produced the nearest plausible thing: a tool that renamed
`".mp4"` to `".mp3"` in a string, created no file, saved cleanly, and wrote a reference to
something that did not exist.

### Decision
The allowlist admits the filesystem and process modules (`os`, `subprocess`, `pathlib`,
`shutil`, `io`, `tempfile`, `wave`, …), and `open` stops being a flagged call.

The guard is kept, with a smaller and honest job:

* **the source you read is the source that runs.** An import outside the list is refused at
  LOAD, not only at save, so a file edited after review cannot silently gain a capability; and
  `eval`/`exec`/`compile`/`__import__` stay refused — not for containment, but because building
  code from a string defeats exactly that guarantee.

The control that replaces it is the **informed review**, which was always the real gate:

* `risky_operations()` reads the module and states what it reaches for in the reader's words —
  "reads and writes files", "runs other programs on your computer" — rendered above the code.
* It must arrive **before the code runs**, not after. The review gate requires pressing Run, and
  Run executes; a summary computed from the test RESULT describes damage already done. So it
  ships with the source on every path that ends in Run: generate, edit an existing tool, and
  paste into the editor.
* A tool that only reshapes text raises nothing, so the banner appearing is itself the signal —
  which makes an empty banner a positive claim, and any path that leaves it empty over risky
  code a bug rather than an omission.

A **test run** is treated as more dangerous than a real one, because it executes code the user
has not finished reviewing. Its `media_dir()` resolves only to a temp stage of copies, never to
the collection. Testing against a file that IS in the collection stays one click — the picker
opens there and returns a copy — so a tool that writes over its own input during a test damages
a copy instead of the user's media.

### Rationale
A boundary nobody can rely on is worse than no boundary, because it is budgeted for. The
allowlist looked like containment, so the review looked optional; in fact the review was
load-bearing and uninformed. Widening the imports and informing the review moves the honesty
and the protection to the same place.

The alternative shapes were considered and are worse for this codebase: a curated media API
(`ctx.media.read`/`write`) constrains what the next transform can be, and this is a feature
whose whole premise is that the next request is unpredictable; a path-confined filesystem is
real containment but does not survive `subprocess`, which the conversions people ask for
require.

### Consequences
**Positive**: the feature can express what users ask it for. The reviewer is told what to look
for instead of being expected to spot an import on line 3 of forty. A test cannot damage the
collection.

**Negative, stated plainly**: an approved user tool can do anything the user running Anki can
do. It can read `~/.ssh`, delete documents, or corrupt the collection — and a corrupted
collection SYNCS. The mitigations are the mandatory read-and-run review, the pre-run summary,
and that tools are files on disk in `user_files/` rather than synced config, so approving one
never executes code on another device.

### Alternatives considered
- **Keep the allowlist narrow.** Rejected: it contained nothing and blocked the feature.
- **A curated media API on `ctx`.** Rejected as the primary mechanism: it presumes the shape of
  transforms nobody has asked for yet. `ctx.audio` remains for the audio runtime specifically,
  because that is Omnia's own managed process rather than a tool reaching out.
- **A path-confined filesystem (media folder only, no delete, no overwrite).** Genuinely safer
  and genuinely flexible, and the right answer if `subprocess` were off the table. It is not:
  conversion means running a codec.
- **Refuse the request instead.** What the previous release did, and correct while the
  capability was absent. Once it exists, refusing is as wrong as inventing.


---

## ADR-014: One generic `ProviderRegistry`; LLM drops its builder table

**Date**: 2026-08-15
**Status**: Accepted

### Context
The provider layer had two kinds and two mechanisms for the same job. TTS self-registered:
`@register_tts("<name>")` bound a class into `TTS_REGISTRY`, and `create_tts_provider` called
`cls.from_config(config, http)`. LLM did not — `core/providers/llm/factory.py` carried a
hand-maintained `_BUILDERS` dict of `_build_*` closures **plus** a second `_PROVIDER_CLASSES`
dict mapping the same names to classes, because the closures alone could not answer "does this
provider need a key?" without building one. Two dicts, one truth: a test existed purely to
assert they had not drifted apart.

The duplication had already leaked out of `core/`. `plugins/smart_notes/account.py` needed the
provider CLASS name to join usage rows onto the models a collection uses, and the only way to
get it was to import the private `_PROVIDER_CLASSES` — a feature reaching into a seam's
internals, which is exactly what the coupling rule exists to prevent.

A third kind is foreseeable, and would have arrived to a choice between two patterns with no
stated reason to prefer either.

### Decision
Lift the mechanism to the root of `core/providers`, and bind it once per kind.

* **`core/providers/base.py`** — `ProviderBase`, the kind-agnostic contract: `name`,
  `requires_api`, `from_config(config, http)`. `LLMProvider` and `TTSProvider` now subclass it
  and keep only what is theirs (`generate_text`; `synthesize`/`audio_ext`/`CURATED_VOICES`).
* **`core/providers/registry.py`** — `ProviderRegistry`, one instance per kind, carrying
  `register`, `create`, `names`, `classes`, `requiring_api`, `keyless`. It subclasses
  `collections.abc.Mapping`, so every existing read of a registry (`registry[name]`,
  `dict(registry)`, `set(registry)`, `.items()`, `.values()`, truthiness, `dict == registry`)
  kept working untouched — the whole TTS suite passed unedited across the change, which is what
  proved the swap was source-compatible rather than merely plausible.
* **`llm/registry.py`** binds `LLM_REGISTRY` (`default="openai_compatible"`); `tts/registry.py`
  binds `TTS_REGISTRY` (`default="google_translate"`). The per-kind default is a constructor
  argument because it is data, not logic.
* **`factory.py` is deleted, with no shim.** The three `_build_*` bodies moved verbatim into
  `from_config` classmethods on the providers they built. `account.py` now calls the public
  `get_llm(name)`.

No provider was renamed, added, or removed. That is deliberate and is what leaves ADR-010
config, `.secrets/llm.<name>.*`, synced `SmartNotesFieldConfig.provider` values, and
`omnia:usage` rows untouched.

### Rationale
A second mechanism is a second thing to keep correct, and this one had already produced a
drift-guard test and a private-symbol import from a plugin. Registering *is* the abstraction —
it is not per-kind — so the kinds should differ only where they genuinely differ:
`tts_providers_with_ext` reads `audio_ext` and has no LLM analogue, so it stays in the TTS
binding; the curated GUI subsets and the per-kind default stay per kind.

Deleting the factory rather than leaving a shim was the sharper call. A shim would have meant
two doorways to one mechanism, a doc that could not state one recipe, and — worse — the
drift-guard tests would have kept importing a dead module and passing, still pointed at the
thing that no longer ran.

### Consequences
**Positive**: one recipe to document and to follow; a third kind costs one line
(`ProviderRegistry("CV", default=...)`) instead of a design decision. The last plugin→core
private reach is gone. The mechanics are now testable on a throwaway registry, so registration
rules are covered without mutating the live ones.

**Negative / constraints this imposes**:
- **`register` must never stamp `cls.name`** (unlike `core/registry.py`, which stamps `cls.id`).
  One class serves several names; the usage rows and the Account tab's join read that single
  class name, and stamping would both corrupt them and make the last registered name win.
- **`from_config` must stay pure construction.** `ProviderHub.llm()` calls `create` while
  holding its cache lock. (`GeminiVertexProvider.from_config` reads the service-account file
  when `credentials_path` is set — that already happened inside the lock before this change and
  sits at the identical point in the call chain, so it is preserved, not worsened. Do not add
  more I/O there.)
- **`from_config` must be defined on the class, not inherited.** `GeminiVertexProvider`
  subclasses `GeminiProvider`; inheriting its builder would reject a valid Vertex project with
  "Gemini provider requires an api_key". Pinned by a test over `registry.classes()`.
- **A registered name still needs its own `LLMSettings`/`TTSSettings` subsection**, or the hub
  hands the provider `{"provider": name}` with no credentials and the user sees an auth error
  where a config error belongs. Pinned by `test_every_registered_name_has_a_config_subsection`.
- `create` raises for an unknown name and never falls back to the default class — a config
  synced from a newer device must fail loudly, not silently generate on another provider
  (ADR-010's world, where unknown keys survive a round-trip).
- `ProviderRegistry` instances are unhashable (`Mapping` sets `__hash__ = None`). Nothing
  hashes them today.

### Alternatives considered
- **Keep two mechanisms, just make LLM's private dicts public.** Rejected: it fixes the
  coupling symptom and leaves the duplication, plus the drift-guard test, in place.
- **Migrate LLM onto a copy of the TTS registry module.** Rejected: three copies of the
  mechanism once a third kind lands.
- **Keep `factory.py` as a deprecation shim re-exporting the new functions.** Rejected — see
  Rationale; the shim's main effect would have been to keep dead imports passing.
- **Also migrate `smart_notes/engine/tools/registry.py` and `note_maintenance/registry.py`
  onto `ProviderRegistry`.** Rejected: they stamp attributes (`cls.task_id`) and preserve
  registration order for the UI, both of which this registry deliberately does not do — and
  `core/*` may not know about `Tool`/`MaintenanceTask` anyway.

---

## ADR-015: A run path may fetch inert DATA on first use; it still never installs a RUNTIME

**Date**: 2026-08-15
**Status**: Accepted (refines ADR-005)

### Context
ADR-005 gave native-runtime providers an add-on-managed sidecar venv and one hard invariant,
repeated in three docstrings and in `native_runtime`'s module header: **the synthesis/run paths
never auto-install**. Installing is an explicit user toggle; a run path that finds the runtime
missing raises "enable it in Smart Notes → Options → Advanced" and stops. The stated reason is
that this "keeps the slow, network-heavy first-run install out of the synthesis path".

Shipping the piper voice weights inside the `.ankiaddon` then became untenable: the package was
59 MB, ~99% of it one Vietnamese voice, re-downloaded by every user on install *and on every
update*, for a voice most of them will never play. The weights moved out, and the first
synthesis with a piper voice now fetches them into `user_files/models/piper/`.

That is a run path reaching the network on first use — close enough to the ADR-005 invariant
that a reader is entitled to think the rule was quietly abandoned. It was not. But recording
that only in FEATURE_LOG left the next contributor reading ADR-005 and three `require_installed`
docstrings with an invariant the code appears to break, and no stated boundary.

### Decision
Draw the line at **what is being acquired**, not at how long it takes:

* **A RUNTIME is never auto-acquired.** A venv + `pip install` needs a host interpreter Omnia
  may not find, pulls arbitrary transitive code, can fail in a dozen ways a user cannot read,
  and costs up to gigabytes. It stays an explicit toggle. ADR-005 is unchanged.
* **Inert DATA may be fetched once, on the run path**, when it is: a single URL, pinned by exact
  byte count *and* SHA-256, written atomically, cached in `user_files` (so it survives every
  add-on update and is fetched once per machine, not once per release), and reportable in the
  progress dialog the op already owns. A voice model is data: nothing is executed, nothing is
  installed, and a wrong or truncated byte stream is rejected rather than used.
* **The cheap check runs FIRST.** Any provider whose run path can fetch data must verify its
  runtime is available *before* resolving anything expensive. `PiperRunner.ensure_ready()` is
  that seam: `PiperTTS.synthesize` calls it, and only then resolves the voice.
  `NativeRuntimeManager._require_installed` became public `require_installed` so the runner
  reuses the one message rather than re-wording it.

### Rationale
The ordering is the whole point of ADR-005's rationale, and reversing it produced the worst
possible outcome: piper's runtime is opt-in and **off by default**, so a user who had never
enabled it downloaded all 63 MB — minutes, with a ticking progress label — and *then* read
"piper isn't installed". The expensive step ran exclusively for people it could not help.

With the check first, the two costs are correctly ordered: an unavailable runtime fails in one
`is_dir()`, and the 63 MB is only ever spent by a user who can actually synthesize with it.

The data/runtime distinction is not a loophole for convenience — it is the difference between
"the add-on downloaded a file it verified against a digest" and "the add-on installed and ran
software on the user's machine". The first is what any add-on with a model does; the second is
what ADR-005 exists to keep opt-in.

### Consequences
- (+) The 59 MB package is ~1 MB; nobody re-downloads a voice on every add-on update.
- (+) A user without the piper runtime gets the actionable "enable it in Advanced" message
  immediately, having spent no bandwidth.
- (−) The first piper synthesis on a new machine is slow (a ~60 MB fetch) — reported in, and
  cancellable from, the progress dialog on the interactive paths. Review-time pre-generation has
  no dialog by design, so there the fetch is silent; that is stated in the README rather than
  papered over with a dialog that would interrupt a review.
- (−) One more thing that can fail at synthesis time. Contained by construction: every failure
  (dead network, truncated chunked body, over-long body, full disk, bad digest, user cancel)
  becomes ONE `ProviderError` naming the voice, and leaves no partial file behind.

### The rule this imposes on the next provider
A new native provider that wants first-use data must: (1) pin size + digest, (2) write via
temp-file → verify → `fsync` → `os.replace` into `user_files`, (3) implement `ensure_ready()`
and have the provider call it before resolving the data, and (4) funnel every failure into one
message that names the asset. If any of those is impractical, the data is not "inert" enough
and belongs behind the install toggle with the runtime.

### Alternatives considered
- **Keep bundling the weights.** Rejected: 59 MB per install and per update, over AnkiWeb's
  practical limit, for a voice most users never play.
- **Make the voice download part of the runtime install toggle.** Rejected: it welds an
  8 MB-ish decision to a ~50 MB one, forces users who already have a voice on disk (developers
  with Git LFS, anyone who dropped in their own `.onnx`) through an install they do not need,
  and still leaves the run path needing a fallback when a *different* voice is selected later.
- **Ship a smaller default voice.** Rejected: it shrinks the problem without changing its shape
  — every user still pays for a voice on every update — and costs audio quality.
- **Auto-install the runtime too, "since we're downloading anyway".** Rejected: that is exactly
  ADR-005's decision, and none of the properties that make a voice safe (one URL, pinned digest,
  inert bytes) hold for a pip install.

## ADR-016: Generation concurrency is bounded at the HTTP seam; the provider interface grows by new method, never by new keyword

**Date**: 2026-08-21
**Status**: Accepted

### Context
Smart-notes generation was entirely sequential. `BatchGenerator` chunked notes only to poll
cancel and update progress (`_CHUNK_SIZE = 5`, whose comment claimed the chunking avoided
"flooding the provider"), then ran notes one at a time; `GenerationService.generate_note` ran
rules one at a time. On the note type this was measured against — 35 fields, 17 with generation
on, 8435 notes — that is 17 serial round trips per note, when the dependency graph puts those 17
fields in only **5 levels** (widths 2/4/6/4/1). Fields inside a level are independent by
construction, so the sequential floor is 5 round trips, not 17, and nothing overlaps two notes
at all.

Where that shape comes from, stated because everything downstream rests on it: it is the
author's own collection, read once, and there is **no artefact of it in this repo** — no export,
no fixture, nothing to re-derive it from. The benchmark's workload is a hand-built replica of
those counts (`_WORKLOAD` in `tests/benchmarks/smart_notes_throughput.py`), so every number this
ADR quotes is exact for that replica and only as representative as the replica is. A deck with
fewer AI fields sharing one template, or more dependency levels, moves both the L1 speed-up and
the L3 call-count win.

Making it concurrent raises three questions that have to be answered together, because getting
any one wrong is worse than staying slow:

1. **What bounds the provider?** Sequential execution was an accidental throttle. Remove it and
   nothing stands between N workers and a systematic 429. `RetryPolicy` is not that thing — it
   absorbs an occasional 429; it cannot prevent a systematic one, and under fan-out it amplifies.
2. **Where do threads live?** `engine/` is pure and unit-tests headless; a `ThreadPoolExecutor`
   in it would be both a layering violation and a lifetime bug (nothing may outlive the `QueryOp`
   that owns it — and the test harness runs `op()` inline, so a leaked pool would pass CI).
3. **What must not change?** The dependency order, the block gate, the silent-skip predicate,
   the progress/cancel behaviour, and — above all — which note each result and each error belongs
   to. This feature has just spent a release removing a "no output, no error" bug; introducing
   "wrong output, no error" would be strictly worse.

### Decision

**The limiter lives at the HTTP request boundary, and there is exactly one of it.**
`core/network/limiter.py` holds a `ProviderLimiter` (a re-sizable counting gate over a
`threading.Condition`) and a module-level `PROVIDER_LIMITER`; `core/network/http.py` holds a
`ThrottledHttpClient` decorator, and `DEFAULT_HTTP_CLIENT` is now
`ThrottledHttpClient(UrllibHttpClient(), PROVIDER_LIMITER)`.

Rejected homes, and why:
* **`GenerationService`** — four construction sites, and the authoring/preview paths call
  `hub.llm().generate_text` directly. A limiter here does not exist for a user previewing a
  prompt while a batch runs.
* **`ProviderHub`** — three construction sites, one per dialog. Per-hub means per-dialog, which
  is exactly the per-note/per-notetype scoping the quota forbids.
* **Per rule, or per `generate_text`** — one rule is not one provider call. A voice-less TTS rule
  makes an extra LLM call for language detection; `cloze_audio` synthesises N segments in one
  run; a tool chain may call a provider several times before one produces. A bound sized "rules
  in flight" under-counts, and a rule holding a permit while its nested detector call waits for
  one is a self-deadlock.
* **The HTTP boundary** — every provider call passes through `HttpClient`, and an HTTP request
  never contains another HTTP request. So the bound is complete AND acquisition cannot nest.
  (`get_json` delegates to the *inner* client's `get_bytes`, so one round trip spends one permit;
  a test pins that.)

**The permit is held across `RetryPolicy`'s backoff.** That is natural backpressure and it is the
split made real: the limiter prevents a systematic 429, retry absorbs an occasional one.
Releasing during the sleep would let the pool refill inside the rate-limit window.

**Capacity is `request_capacity(workers)`, and the previous value is restored on exit.**
`pooled_dispatch` — the one place that knows both numbers — narrows the limiter for the duration
of a run and puts it back afterwards.

> **AMENDED after review (2026-08-21).** This paragraph originally read *"capacity is
> `workers + 1`, and the `+1` is a reserved lane for an interactive call"*. Both halves were
> wrong. The lane was unreachable — every interactive path goes through a `QueryOp` on Anki's
> single-worker collection executor, so nothing can run alongside a batch — and a capacity one
> greater than the maximum number of permits anybody can hold is a bound that provably never
> binds: measured at N=1/2/4/8/16, the limiter's peak was always exactly `capacity − 1` and its
> total wait was tens of microseconds. LAYER 1's stated bound was being delivered entirely by
> the pool width. The `+1` is gone; the capacity is now `workers`, which is honest but still
> only a restatement of the pool unless it can be set independently — so
> `OMNIA_MAX_CONCURRENT_REQUESTS` overrides it, and expresses the case that motivated a
> separate mechanism in the first place: *run 8 fields at once, keep 3 requests in flight*, for
> a note type where one unit is several calls. `tests/plugins/smart_notes/test_concurrency.py`
> now drives 8 pool workers at a bound of 3 through the real `ThrottledHttpClient` and asserts
> the observed peak is 3 where an unthrottled control run observes 8.
>
> The RESTING capacity also changed, from 1 to 16 (the widest fan-out this build starts). At 1
> the limiter serialised two unrelated interactive calls process-wide — an Account credit fetch
> and a Test key — which were concurrent before this module existed. Nothing fans out at rest,
> so nothing needs bounding there; the bound belongs to the run, and now goes away with it.

**The engine gets a `Dispatch` seam, defaulting to sequential.**
`core/concurrency/dispatch.py` defines `Dispatch.run(units) -> list[result | Exception]`,
order-preserving and never-raising, plus `SequentialDispatch`. The `ThreadPoolExecutor`-backed
`PooledDispatch` and the `pooled_dispatch` context manager live in `core/concurrency/pool.py`.
`engine/` imports no `concurrent.futures`, no `aqt`.

> **AMENDED after review (2026-08-21).** Both modules originally sat under
> `plugins/smart_notes/` (`engine/dispatch.py` and `integration/dispatch.py`). Neither contained
> one line of smart-notes: they run argument-less callables and bound a process-wide limiter, so
> the next plugin that needs bounded work would have had to import them THROUGH smart_notes or
> copy them. They are now `core/concurrency/{dispatch,pool}.py`, and the split between the two
> files is unchanged and still load-bearing — it is what keeps a pure-logic module able to
> depend on the protocol without pulling in `concurrent.futures`. The limiter's docstring also
> stopped naming a plugin, in prose as well as in code: `core/*` must not know which feature
> uses it.
>
> Moving the pool into `core` surfaced a latent import cycle it had been hiding behind: importing
> `core.network.limiter` ran `core/network/__init__`, which eagerly imported `http`, which
> imports `core.providers.errors` for `ProviderError`, whose package imports every concrete
> provider, each of which imports `core.network.http` — half-built. It only ever worked because
> every import path in the tree happened to reach `core.providers` first. `core/network/__init__`
> now resolves its re-exports lazily (PEP 562, as `envs.py` does), so importing a submodule costs
> that submodule and nothing else; a cold-interpreter test pins it.

> **AMENDED (2026-08-21), superseded in part by ADR-017.** This sentence originally also said
> "no `threading`", and that stopped being true in the same change set that shipped it:
> `engine/batching.py` imports `threading` for `FieldBudget`'s lock. ADR-017 records the fact,
> but an ADR nobody has amended is the one people grep, and a rule a grep falsifies is worse
> than no rule. The invariant that actually holds, and the one to enforce in review, is
> **`engine/` imports no `aqt`, no `anki`, and no `concurrent.futures`** — no Anki, and no
> threading POLICY. A lock over the engine's own state is not policy; deciding how many threads
> exist is, and that still lives in `integration/`.

**Levels come from the same edge set `order_rules` walks.** `ordering._build_adjacency` is
extracted and shared by `order_rules` and the new `order_rule_levels`, so the two can never
disagree about a dependency. `order_rules` is deliberately NOT redefined as the flattening of the
levels: for the golden fixture, flattening gives `[Def, Pic, Audio, Usage]` where three tests pin
`[Def, Usage, Pic, Audio]`. `order_rules` stays the authority on ORDER; levels supply only
PARALLELISM. Levels are also not derived from `FieldGraph._layered_columns`, which is a *display*
layering: cycle-tolerant, includes the base field, and does not drop cyclic soft edges.

**`NoteRun` owns one note's semantics, once.** `engine/note_run.py` splits the old per-rule loop
into the two phases it always had implicitly: a READ phase (block gate + skip predicate, over a
frozen `MappingProxyType` snapshot of the working map) and a WRITE phase (results, `produced`,
chaining, `materialize`). Both run on the driver thread; only the tool chains are dispatched.
`finish()` sorts all three output lists back into `order_rules` order, so nothing observable
depends on the level structure, the worker count or completion order. The batch's cohort runner
drives many `NoteRun`s rather than mirroring their gates — a second implementation would drift,
and the drift would be silent.

**`materialize` — hence `add_media_file` — is called only from the driver thread.** That is what
makes the per-note materializer memo safe without a lock, and what makes a cancelled wave unable
to orphan a media file. `core/anki_compat`'s comment on this was corrected in passing: what
serialises a QueryOp's collection access is `TaskManager._collection_executor =
ThreadPoolExecutor(max_workers=1)`, not "the backend".

**Cancel means: finish the cohort you are in, start no more.** `progress_was_cancelled` reads
an app-wide flag, so it is polled once per COHORT, before that cohort starts, and latched. Notes
never started emit **no outcome at all** — an outcome with no results lands in `empty_note_ids`,
which the integration gateway feeds to `_discard_unfilled` → `col.remove_notes`, so a cancel
that let an untouched note look "empty" would delete the user's clips.

> **AMENDED after review (2026-08-21).** This originally read *"stop submitting, drain the
> in-flight wave, commit it"*, with the poll once per ROUND. A round is a dependency LEVEL, not
> a note, so that cut notes mid-walk: a 17-field note type in 5 levels came out with levels 1–2
> written and 3–5 empty, written to the collection and counted in no summary bucket — the
> tooltip said "Cancelled — Processed 3" while seven notes had been modified. Before
> concurrency a cancel could only land between whole notes, and that contract is restored by
> moving the poll to the cohort boundary. `_NoteOutcome.cancelled` is gone with it: no note can
> reach that state any more, and leaving the branch in place invited the bug back. The price is
> responsiveness — a cancel now takes up to one cohort (at most `max(workers, K)` notes, run
> concurrently) instead of up to five sequential notes.
>
> Note what changed is the SHAPE of the guarantee, not just a number. Cancel used to be polled
> every 5 notes; it is now polled once per cohort, which at the shipped defaults (1 worker,
> K = 10) is a cohort of 10 — coarser than the old 5 on the poll, finer than it on the promise,
> because no note is ever left half-written. Progress is likewise coalesced to one publish per
> 0.25 s instead of one per 5 notes, with a guaranteed final publish at the total, so the
> counter still ends exactly where it should. A run that also raises the worker count buys
> throughput with cancel latency, and that trade should be stated to anyone who does.

**The setting is `SmartNotesSettings.max_concurrent_generations`, default 1, and carries no
pydantic range.** The bound is applied where the value is used (`SmartNotesSettings.workers()`,
the single read site all three generation paths go through) and at the GUI boundary.

> **SUPERSEDED (2026-08-22): the default is now 8** — see ADR-018 for the measurement. Everything
> else in this paragraph stands: the same single read site, the same absence of a pydantic range,
> the same clamp at the GUI boundary. The two Consequences below that argue FROM the default of 1
> ("reverting is the shipped default"; "default 1 also means nobody meets this without opting
> in") no longer hold — `= 1` is still the revert, but it is now something a user has to choose.

> **AMENDED after review (2026-08-21).** The default was 3. That shipped concurrency ON for
> every existing user: someone who changed no setting got 3-thread pools and up to 4 requests in
> flight against a key that previously saw 1, and the add-on's own settings page describes 1 as
> "the old behaviour". A performance feature that raises the load on a shared provider account
> has to be opted into. The editor and review-time paths also read the raw field and were
> bounded by nothing; they go through `workers()` now, so a value from a release that raised the
> ceiling cannot make them fan out wider than the batch runner. A `ge`/`le` on a field of a blob that SYNCS turns a value from a future release
into a `ValidationError`, and `SmartNotesStore.load` has no `try` around `parse_obj` — so
`PluginManager` would swallow it into "the feature silently never enables" (ADR-010). Clamping on
load is no better: it would rewrite the other device's value on the next save. The key is also
pruned from `dict()` while it equals the default, so a user who never opens Advanced keeps
writing a blob byte-identical to today's.

> **Superseded by ADR-018.** The prune sentence above is no longer true: pruning on *equality
> with the default* meant that moving a default onto a value silently deleted the stored choice
> of every user who had deliberately set exactly that value — and ADR-018 moves two defaults.
> The prune is now on PROVENANCE (`__fields_set__`). The byte-identical-blob promise for a user
> who never opens Advanced is unchanged; only the mechanism that keeps it is.

### Consequences
- (+) Measured on the real workload shape (50 notes × 17 fields, 5 levels, 50 ms per call):
  38.2 s sequential → 13.0 s at N=3 (2.9×) → 5.1 s at N=8 (7.6×), with identical output, identical
  call counts (700) and zero lost fields.
- (+) The bound is process-wide and real, and now demonstrated rather than asserted. **One
  workload, named, and the same four numbers the FEATURE_LOG entry quotes** — they used to differ
  by ~5× because each document reported a different (unnamed) run:
  `tests/benchmarks/smart_notes_throughput.py --notes 50 --latency 0.01 --workers 8
  --output-share 0.5`, reading each run's `+L1 (N=8, …)` row.

  | run | wall (s) | 429s | limiter peak | limiter wait (s) |
  |---|---:|---:|---:|---:|
  | baseline (sequential) | 10.02 | 0 | 1 | 0.00 |
  | N=8, provider 429s above 4, no request bound | 33.88 | 91 | 8 | 0.00 |
  | N=8, same, `--request-limit 4` | 2.64 | 0 | 4 | 7.89 |
  | N=8, no rate limit, `--request-limit 3` | 3.55 | 0 | 3 | 13.09 |

  Against a provider that 429s above 4 concurrent, an unbounded N=8 takes 91 rate-limit errors
  and finishes **3.4× SLOWER than sequential** — retry absorbs every one of them, so nothing is
  lost (850/850 fields, 50/50 identical), but the backoff is the cost; bounded to 4 requests the
  same run takes zero 429s and is 12.8× faster than unbounded. The last row is the bound biting
  with no rate limit in sight: peak 3 out of 8 workers, 13.09 s of measured wait. Wall clocks are
  machine- and load-dependent; the ordering is not.
- (+) Reverting is the shipped default: `max_concurrent_generations = 1` is exactly the old
  execution (no pool is even created).
- (−) **One path escapes the limiter, and one provider needed an explicit permit.** `edge_tts`
  speaks WebSocket through `core/network/websocket.py` and never touches an `HttpClient`; rather
  than exempt the provider most likely to answer a burst by closing the connection, it now takes
  a `PROVIDER_LIMITER.permit()` around each synthesis chunk. What genuinely cannot be covered is
  **user-authored tools** in `user_files/tools/*.py`: real Python that may `import urllib`
  directly. The limiter's module docstring names both, so the hole is documented where the
  mechanism is.
- (−) **An undeclared read is now a race.** `tool_referenced_fields` contributes nothing for a
  tool this device cannot resolve, and `Tool.referenced_fields` defaults to `[]`. A user tool that
  reads a field it does not declare produces no edge, so it can share a level with its de-facto
  producer. Sequentially it happened to run in config order; now the answer can differ per run.
  The fix is to declare the dependency; there is no way to infer it.
- (−) **A user tool now runs concurrently with itself, and its side effects are its own.** The
  engine guarantees a tool's INPUTS (a frozen read-only field map per level, a fresh instance per
  resolve) and can guarantee nothing about what it writes — while the import allowlist
  deliberately permits `subprocess`, `shutil`, `tempfile` and `os`. A tool written against the
  sequential engine that names a scratch file after the FIELD rather than the note will race
  itself across notes and put one note's output in another note's field, with no error anywhere.
  Stated in `Tool`'s docstring, in `user_tools`' module docstring and as rule 8b of the authoring
  system prompt; unenforceable for a hand-edited file, where the escape hatch is
  `max_concurrent_generations = 1`. Default 1 also means nobody meets this without opting in.
- (=) **`RecordingLLMProvider` still forces `temperature = 0.7`, and that is now deliberate.**
  A revision of this change set removed the literal default so the user's configured
  per-provider temperature would finally reach the model. It is a real bug and the fix is
  correct — and it was REVERTED here, because it changes generated text for anyone who
  configured another value, and a throughput change is not where someone's model output should
  start differing. (At defaults nothing differs: the configured default is 0.7 too.) The
  constant is now named `_RECORDED_TEMPERATURE`, applied to all three text methods so the plain,
  cached and batched paths sample alike, and a test pins it with the reason. Fix it in its own
  change, with a release note.
- (−) The cohort runner synchronises on rounds, so a cohort whose notes have different level
  counts leaves some workers idle at the tail. With one note-type config per cohort they do not.
- (−) **A note that breaks partway is now partially WRITTEN.** `_apply` writes the results a
  broken note had already committed instead of discarding them, so a note whose fourth field
  raises keeps its first three, is counted failed, and syncs. Deliberate — throwing away work the
  user paid a provider for, to keep a note pristine, is the worse of the two — but it is a change
  in what the collection looks like after a failed note, and worth a release note.
- (−) **Execution order inside a note is no longer `order_rules`' order, even at one worker.**
  `generate_note` walks LEVELS and dispatches a whole level per round, so provider-call order,
  usage-record order and `materialize()` order all follow the level flattening (A, C, D, B where
  the old order was A, B, C, D). The returned triple is re-sorted, so every reported list is
  unchanged. The one case with teeth is the undeclared read above: a user tool that reads a field
  it does not name in its params can now share a level with that field's producer and read the
  pre-level value.

### Alternatives considered
- **A limiter inside `RetryPolicy`.** Rejected: it conflates the two mechanisms the brief
  separates, and it would not bound the first attempt at all.
- **Submitting whole notes to the pool** (instead of a level's fields). Rejected: `materialize`
  would then run on N threads, which is a media write per thread against one collection, and the
  per-note memo would need a lock. Levels-in-a-wave keeps every write on one thread.
- **More `QueryOp`s instead of a pool.** Rejected: Anki queues every collection-using QueryOp on
  a single-worker executor, so it would change nothing; and `.without_collection()` is not
  available to us because the op genuinely touches the collection.
- **A `[llm]` home for the setting** (`providers.toml`), which is arguably where a
  per-provider-account bound belongs. Deferred: smart_notes is today the only consumer and the
  Options UI already exists. The migration path is a read that prefers `[llm]` when present —
  worth taking the first time a second AI feature needs the same bound.

---

### LAYER 2 — prompt caching (same ADR, because it is the same interface decision)

**Context.** Every note of a note type is generated from the same prompt TEMPLATE; only the
interpolated values differ. `prompt_for` interpolates before the provider ever sees the string,
so by then the instructions and one note's values are a single blob and there is nothing for any
cache — implicit or explicit — to match on. Bounded concurrency (above) made the batch faster;
it did nothing about the fact that the same instruction head is billed 8435 times.

**Decision: a NEW METHOD on `LLMProvider`, never a new keyword on `generate_text`.**
`generate_cached_text(parts: PromptParts, …) -> (text, usage)`, whose base implementation
concatenates and delegates to `generate_text_with_usage` — today's exact call, today's exact
bytes. Two reasons a keyword was rejected outright: twenty-plus test fakes pin
`generate_text`'s signature with no `**kwargs`, so a new keyword from a shared call site
`TypeError`s every one of them; and more importantly the concatenating default makes "a provider
that cannot cache behaves exactly as today" true *by construction* rather than by everyone
remembering to make it so. `supports_prompt_cache` is a class-level declaration for reporting,
not a switch anything branches on.

**`PromptParts` is lossless, and that is the whole safety argument.** `prefix + suffix` is
byte-for-byte what `interpolate` returns. `split_prompt` cuts at the FIRST `{{ref}}`: literal
head, then the rest. **Rejected:** restructuring the prompt into "instructions with the refs left
uninterpolated" plus a values block. It would maximise the cacheable prefix, but it changes the
string the model reads — and therefore the output — for every existing user on every field, in
exchange for a latency/cost win. Not a trade worth making silently. The honest cost of the
conservative split: a template that LEADS with `{{Word}}` gets an empty prefix and no benefit.

**No smart-notes-level setting.** The split changes nothing observable, so a kill switch would be
a persisted key that does nothing — one more ADR-010 surface for no behaviour. The single change
that *is* visible on the wire has its own provider-level flag (below), and the benchmark A/Bs
L2 by constructing the fake with and without a cache, not by flipping a user setting.

**Per provider, only what that provider actually needs:**
* **Gemini (both registered names, one `_build_payload`)** — caches implicitly on a shared
  leading prefix, which is exactly what `PromptParts` produces, so it needs **no override**: it
  needs the *measurement*. `usageMetadata.cachedContentTokenCount` is reported as
  `usage["cached"]`. EXPLICIT `cachedContents` is out of scope — it needs a create POST and a
  DELETE to clean up, and `HttpClient` has no DELETE; adding one is a `core/network` change with
  blast radius across both provider kinds.
* **OpenAI-compatible (three names, one class)** — OpenAI-hosted models cache automatically with
  nothing on the wire, so again just parse `usage.prompt_tokens_details.cached_tokens`.
  Anthropic-family models via OpenRouter need an explicit `cache_control` marker, and a marker
  can only ride a content PART — which means sending `content` as an array instead of a string.
  That is gated behind `[llm.<name>].prompt_cache_control`, **default false**, because support is
  per MODEL: a model that rejects the array fails generation outright, which is far worse than
  paying full price for the prefix. With an empty prefix the marker is skipped too — marking the
  whole prompt would cache one note's values and can never hit.
* **`usage["cached"]` is reported only when non-zero**, so a provider that reports no cache at all
  returns the exact three-key dict it always did.

**The recording wrapper forwards it explicitly, and a test now enumerates the interface.**
`RecordingLLMProvider` is a hand-written decorator, and the dangerous failure is not a crash but
a BYPASS: a method left to the base default runs on the *wrapper* and delegates to the wrapper's
other methods, so the wrapped provider's own override never executes — the cache marker is
dropped and nothing errors. `TestRecordingProviderForwardsEveryPublicMethod` enumerates
`LLMProvider`'s public callables and pins, for each, which method of the wrapped provider the
call must land in, exactly once.

**`last_usage` is now documented as closed to new code.** It is per-instance mutable state and the
hub hands one cached instance to every concurrent note. Recording already reads the return value;
the class docstring now says plainly that nothing new may depend on the attribute, because
"stash the result on the provider and read it back" is the natural way to write the next feature
and is exactly the shape that produces "wrong output, no error" under Layer 1.

**Consequences (L2).**
- (+) Measured on the same 50-note workload: prompt characters are unchanged at 211,082, of which
  **184,436 (87.4%) are a repeated instruction prefix** — 490 prefix hits against 10 misses (one
  miss per AI field, then 49 hits). The prefix is the 378 characters before the benchmark
  template's first `{{ref}}`, not the 386 of the whole interpolated template; 87.4% is a property
  of THAT length (34.1% on the one-line template) and of no one's deck. Wall clock, provider calls (700) and fields written (850) are
  identical with and without the cache, and all 50 notes stay byte-identical to the baseline.
- (+) L2 composes with a future L3: the K-note envelope's stable head is the same shape.
- (−) The benchmark cannot report TOKENS. There is no tokenizer in the fake, so it counts
  characters (exact) and offers chars/4 as a labelled estimate. Real token savings depend on the
  provider's cache TTL and minimum-cacheable size, neither of which a fake can model honestly.
- (−) The repeated-prefix figure is an OPTIMISTIC bound: the ledger has no TTL and no minimum
  prefix length, so it measures what a cache *could* serve, not what one *did*.
- (−) A prompt that starts with a `{{ref}}` gains nothing. Surfacing that as a hint in the field
  editor ("prompts that start with instructions cache better") is a follow-up, not part of this.
- (−) Only the smart-notes TEXT rule path is split. The authoring/tool-authoring paths and the
  language detector still call `generate_text`: their prompts are one-off, not per-note
  templates, so there is no repeated prefix to cache and no reason to touch them.

---

## ADR-017: A K-note batch matches by opaque id, or it falls back per note

**Date**: 2026-08-21
**Status**: Accepted

### Context
LAYER 1 (ADR-016) removed the idle time between a note's round trips, but it did not change how
many round trips there are. On the measured note type, 10 of the 17 enabled fields are pure-AI
text sharing ONE provider/model pair, and every note of the type is generated from the same
prompt TEMPLATE — only the interpolated values differ. Fifty notes therefore spend 500 separate
completions asking the same ten questions with fifty different words in them.

The only clean axis for merging those is **same field, many notes**. Those calls share a
provider, a model and a template by construction, and they sit in the same dependency level, so
grouping them re-orders nothing. Batching across FIELDS is never an option: it would mix
provider/model pairs and dependency levels in one request.

Which leaves one question, and it is not "how do we merge them" — it is **how does a merged
answer get back onto the right note**. Send K items, get K-1 back, pair the answers with the
notes by POSITION, and every note after the gap silently receives a different note's content,
which is then written to the collection. No exception, no counter, nothing in the log. This
add-on has just spent a release removing a "no output, no error" bug; "wrong output, no error"
is strictly worse, because the user cannot even see that something is missing.

### Decision

**Match by an explicit id, never by position, and fall back individually for anything unmatched.**
Every item in a chunk carries a fresh `secrets.token_hex(3)` generated per chunk. The parser
reads the response array's index for iteration and for nothing else; `match_items` maps content
onto notes purely through the id map it was handed. An id that is unknown, repeated, or attached
to a non-string/blank content is DISCARDED, and its note goes to an individual call. The failure
mode is therefore always "extra calls", never "wrong content".

> **CORRECTED after review (2026-08-21).** The paragraph above stated the rule; the code did not
> implement it. `match_items` skipped a duplicated id only from its SECOND occurrence, applying
> the first — so a chunk whose model had lost the id↔item correspondence wrote one note's content
> onto another, silently, and the note that was actually answered fell back to a correct solo
> call and made the run look clean. Reproduced end to end. A repeated id now discards EVERY copy
> of itself (a `Counter` pre-pass): the first copy is not "the good one", it is the one that
> arrived first.
>
> A second shape was added, because the id discipline provably cannot see it. A **collapsed
> answer** — one `content` string returned for two or more items whose own interpolated values
> DIFFER — is the commonest failure in K-item batching, and `collapsed_indexes` discards every
> item in such a group. Items with identical INPUTS are excluded, or a deck with duplicate words
> would fan out forever. This was previously dismissed in the Consequences below as
> undetectable; that was wrong for the degenerate case, which is the case that actually happens.
>
> **AMENDED again after a second review (2026-08-21): the question is asked per GROUP, not per
> chunk.** The first version asked "did EVERY matched item come back with the same string?",
> which only fires on a totally collapsed reply. A model that answers items 1-4 with item 1's
> text and gives item 5 its own answer defeats it completely: two distinct strings in the chunk,
> every id present, unique and correct, nothing discarded — and three notes are written a fourth
> note's content, committed, with `field_failures = 0` and a clean summary. Verified end to end
> before the fix. Per group, full collapse is simply the case where the one group is the whole
> chunk, and it still lands on the same "arrived but nothing could be routed" rung; a partial
> collapse now costs the affected notes their own individual calls and leaves the items the model
> really did answer alone. Which of a collapsed group was the one being answered is not knowable,
> so the whole group goes. The cost is extra calls on a legitimately low-cardinality field ("part
> of speech" honestly answering "noun" for half the deck) — the trade this module makes
> everywhere: never wrong content, sometimes more calls.

The id is deliberately not the note id (a 13-digit epoch a model may reformat or truncate, and a
stable identifier we would be leaking into a prompt) and deliberately not an ordinal (`n0..n9`
invites renumbering, and a hallucinated ordinal looks entirely plausible). An opaque token that
does not come back is unambiguously a miss.

**Eligibility is narrow, and computed as a full key.** The chunk key is
`(note type, field, provider, model, template)`. Within a cohort and a round the first and last
are already fixed, so provider/model could not differ either — the full tuple is computed anyway
so a future per-note provider override cannot silently merge two different models into one call.
It is the same `(provider, model)` pair `ProviderHub.llm` caches on, which guarantees one chunk
maps to exactly one provider instance. A rule is ineligible — and runs alone — when it is not
`text` (image and tts return BYTES: one synthesis per note), when its chain is not the lone
parameter-less `ai` tool (a deterministic or user tool may make no provider call at all, and a
chain has fallbacks one merged request cannot express), or when it has no template (its prompt IS
one field's value, so there is no shared instruction to amortise). A group that comes out one
note wide is a solo call, not a one-item chunk: the envelope would cost tokens and add a parse
step that can only lose.

**"Only notes that actually need the field" is free.** The block gate, the skip predicate and the
overwrite rule all ran on the driver thread in `NoteRun.next_dispatch()` before the wave was
built (ADR-016), so a note that was going to be skipped is not in the wave to be chunked.

**The envelope quotes the user's template verbatim and uninterpolated.** Nothing rewrites what
the user wrote. Each item carries only the values its own template's `{{refs}}` name — a smaller
payload, and less of another note's material in front of the model. The envelope's head is
identical for every chunk of a field, which is exactly the shape LAYER 2 caches, so L2 and L3
compose rather than compete.

**The fallback ladder**, in order:

| situation | action |
|---|---|
| every id matched | done — one call for K notes |
| some ids matched | apply those; the rest fall back to individual calls |
| an answer arrived but nothing routed | halve the chunk ONCE, then individual calls |
| collapsed, or every id duplicated | same rung: nothing was usable |
| provider error, not 429 | straight to individual calls |
| provider error, 429 | **no fan-out** — every note in the chunk gets a field `error` |

Two rungs need their reasoning recorded. **Halving is once, never recursive** — unbounded
halving turns one broken provider into a 2K-call storm — and it applies only when an answer
actually ARRIVED and could not be routed. A call that never produced an answer is a provider
problem, and half of a failing request is still a failing request, so that goes straight to
individual calls where `RetryPolicy` and per-field isolation apply. **A 429 does not fan out**,
because K individual retries inside a rate-limit window amplify precisely the thing that limited
us; and the resulting `FailedField(kind="error")` is what keeps those notes out of
`empty_note_ids`, whose consumer *deletes* clipped notes. A chunk failure miscategorised as
`"unproductive"` would turn a provider outage into deleted captures.

**K adapts within the run, and is not persisted.** `FieldBudget` starts from a pessimistic
512-token-per-item estimate against an 8192-token output cap and refines it per
`(note type, field)` from the longest answer observed. The estimate only ever GROWS, so K only
ever shrinks: a heuristic that could grow K back on one short answer would oscillate for the rest
of a long batch. A field whose chunk ever had to halve keeps the smaller size for the rest of the
run. None of it is written to config — a persisted heuristic is drift with no UI to explain or
reset it.

**JSON mode is an optimisation the contract never depends on.** `LLMProvider.generate_json(parts,
schema=…)` defaults to an ordinary (still prefix-cacheable) text call. Gemini overrides it with
`responseMimeType` + `responseSchema` (one override, both registered names — Vertex inherits the
wire format); the OpenAI family sends `response_format`, gated behind a new
`[llm.<name>].json_output`, default false, because support there is per MODEL and a model that
rejects the envelope fails the call. Every caller parses defensively regardless, because even a
native JSON mode can return a refusal or a near-miss. `RecordingLLMProvider` forwards the new
method explicitly, and `TestRecordingProviderForwardsEveryPublicMethod` is what caught it: a
method left to the base default runs on the *wrapper*, so the wrapped provider's override is
never entered and the schema is silently dropped.

**The env knob is K, and it decides.** `envs.OMNIA_SMART_NOTES_BATCHING` is an INT:
`-1` (or anything below 1) is off, and any value `>= 1` is the ceiling the synced
`SmartNotesSettings.batch_notes_per_call` is clamped to. `SmartNotesSettings.notes_per_call()` —
the single place either knob is read — returns `min(stored, env, MAX_NOTES_PER_CALL)`, or 1 when
the env says off. The stored number is never rewritten, so a machine can force a collection's K
down (including to off) without that decision syncing to every other device.

> **AMENDED TWICE (2026-08-21).** First the synced setting alone was the switch; then a bool env
> flag was added in front of it, default off. It is now one int, default **10**, and the feature
> ships ON. Two things changed the answer. (a) `max_concurrent_generations` also defaults to 1,
> and at one worker a chunk has no parallelism to serialise — the reason batching loses wall
> clock at N=8 simply does not exist at N=1, so the −64% request saving is free there. (b) The
> quality residual that justified "off by default" is bounded by K, and K is exactly what this
> knob now sets, so the same decision is expressible without a second key. **10** is not a taste:
> the measured deck's binding field is "Synonyms (explained)" at ~385 output tokens p95 and ~677
> at its longest, a chunk asks for K answers inside one completion, and 8192/677 ≈ 12 — 10 stays
> under the cap even when every answer in the chunk is the longest ever seen.

`SmartNotesSettings.batch_notes_per_call = 10` is the width the user asks for, one key rather
than a bool plus an int, because "off" is exactly what K = 1 expresses and every extra persisted
key is another ADR-010 surface. Like
`max_concurrent_generations` it carries no `ge`/`le` (a value from a release that raised the
ceiling must degrade, not raise a `ValidationError` that `PluginManager` swallows into "the
feature never enables"), is clamped where it is used, and is pruned from the serialized blob
while it holds its default so a user who never opens Advanced keeps writing byte-identical
config. Off is the pre-batching CODE PATH, not the batching code path at width one:
`batch_planner(notes_per_call=1)` returns `SOLO_PLANNER`, which knows nothing about envelopes,
ids or parsing.

> **SUPERSEDED IN PART (2026-08-22) — see ADR-018.** Everything above about the id discipline,
> the fallback ladder, eligibility and the env knob's SHAPE still holds. Two things in this ADR
> do not, and both are stated here so a reader who stops at ADR-017 is not misled:
>
> 1. **The Consequences below say batching is a request-count optimisation that costs wall clock
>    above one worker, and that raising the worker count should lower K.** That came from
>    `smart_notes_throughput.py` charging a chunk per OUTPUT ITEM, which makes K answers in one
>    call cost exactly what K calls cost — grouping could not have measured any other way. It was
>    an artefact of the rig. It was then briefly replaced by the opposite claim (grouping is
>    faster everywhere, from one live session at K = 20); that did not reproduce either. **The
>    effect of K on wall clock is UNPROVEN in both directions** and no default may rest on it.
>    What IS measured, and reproduces, is the request saving: 1300 → 794.5 at K = 10 and → 574.5 at
>    K = 20, at 8 workers over 100 real notes.
> 2. **`max_concurrent_generations` no longer ships at 1; it ships at 8**, on evidence that does
>    reproduce (see ADR-018). So the sentence "shipping K = 10 ON is coherent only because
>    `max_concurrent_generations` ships at 1" no longer describes the build. K = 10 stays for the
>    reason that never depended on the timing study at all — the output budget quoted in the
>    amendment above, 8192/677 ≈ 12.
>
> The prune sentence above ("pruned from the serialized blob while it holds its default") is also
> superseded: the prune is now on PROVENANCE, not on equality with the default. See ADR-018.

### Consequences

- (+) **The robust win is the CALL COUNT: 700 → 250** on the 50-note / 17-field workload, i.e.
  64% fewer provider requests, with 850/850 fields written and 50/50 notes byte-identical to the
  baseline. That number does not depend on any latency model.
- (−) **The wall-clock win largely evaporates once output size is modelled, and at N=8 it is a
  LOSS.** The original figure (13.77 s → 5.33 s, 2.6×) came from a fake that charged per HTTP
  REQUEST with no dependence on how much text the request asked for — so a K=10 chunk slept
  exactly as long as one completion, and the wall-clock column was a restatement of the call
  count. Re-measured with latency as *fixed round trip + per-output-item* (a solo call still
  costs the same at every setting, so the rows compare):

  | share of a call spent generating | N=3, L1+L2 | N=3, +L3 (K=10) | N=8, L1+L2 | N=8, +L3 (K=10) |
  |---|---:|---:|---:|---:|
  | 0% — output free (the old model) | 13.79 s | 5.31 s (2.6×) | 5.38 s | 2.74 s (2.0×) |
  | 50% — half fixed, half generated | 13.79 s | 10.34 s (1.33×) | 5.38 s | 7.20 s (**0.75×**) |
  | 100% — output-dominated | 13.79 s | 15.94 s (**0.87×**) | 5.38 s | 12.82 s (**0.42×**) |

  The mechanism is plain in hindsight: a chunk serialises K answers' worth of generation into one
  worker, and a pool that wide would have generated them in parallel. **Batching is a request-count
  optimisation, not a speed one.** It is worth turning on to stay under a rate limit or to cut
  per-request overhead — not to make a batch finish sooner, and at N=8 it will make it finish
  later. Reproduce with `smart_notes_throughput.py --output-share 0 0.5 1`.

  > **RETRACTED (2026-08-22), see ADR-018.** The table above is the FAKE rig's, and its latency
  > model is an assumption rather than a calibration: `--output-share` says what fraction of a
  > call is spent generating, nothing in this repo measures that fraction for any real model, and
  > at `output-share 0` the same rig has batching winning everywhere. Charging a chunk per output
  > item makes K answers in one call cost exactly what K calls cost — so this table could only
  > ever have concluded what it concluded. **"Batching is a request-count optimisation, not a
  > speed one" was never established, and neither is its opposite.** Two live sessions against
  > the real provider disagreed with each other; the rows are in `tests/benchmarks/data/`. Treat
  > K's effect on wall clock as unmeasured. The REQUEST saving in the bullet above this one is
  > untouched by any of it — that number depends on no latency model, which is exactly why it is
  > the one the shipped comments and the UI are allowed to quote.

  Two things follow, and the defaults encode both. Shipping K = 10 ON is coherent only because
  `max_concurrent_generations` ships at **1**, where there is no parallelism for a chunk to
  destroy and the −64% is free; **raising the worker count should lower K**, and the Advanced
  pane says so. The conclusion itself is conditional on the output share: at s = 0 batching wins
  everywhere, and it is at s ≥ ~0.3 that it stops. Nothing in this repo measures the real
  TTFT-vs-output split for any provider, so 0.5 is an assumption chosen as the middle of a
  defensible range, not a calibration — the table prints all three so the reader can pick.

  > **RETRACTED with the table (2026-08-22), see ADR-018.** `max_concurrent_generations` ships at
  > **8**, and "raising the worker count should lower K" is advice derived from the retracted
  > latency model — the Advanced pane no longer says it, because nothing measured supports it.
  > K = 10 ships for the output-budget reason alone.
- (−) **LAYER 3 can INCREASE the input tokens sent.** On the long template the envelope amortises
  (211,082 → 92,442 prompt chars); on a one-line template the envelope's own boilerplate is
  larger than what it replaces and the total goes UP (33,664 → 73,424). It also drops the
  prefix-cache hit count from 490 to 40, because one chunk replaces K cacheable calls. A short
  template is a bad candidate for batching on every axis.
- (+) The correctness property is measured, not asserted. The benchmark's `--corrupt` modes make
  every batched response hostile; all five keep 850 fields and 50/50 identical notes, at a cost of
  roughly 300 calls (`drop-one`, `duplicate-id`), ~840 (`collapse`) or ~940 (`renumber`,
  `truncate` — i.e. **worse than the 700-call baseline**). A provider that always answers badly
  makes batching a net loss, and the numbers say so rather than hiding it. The COUNTS are
  load-dependent and stated as approximate on purpose: which notes share a wave depends on
  thread timing, so `renumber` measured 940 on most runs and 890 under light instrumentation.
  What is exact in every mode, and is the actual claim, is 850/850 fields and 50/50 identical
  notes.
- (−) **Context bleed is real and is not fixed here.** A model given ten items at once can let
  one item's subject matter drift into another's answer. That is a QUALITY risk no parsing
  discipline can detect, let alone repair — its degenerate cases (one answer returned for several
  items with different inputs, whether that is the whole chunk or part of it) are caught by
  `collapsed_indexes`, but the ordinary case, a slow drift in wording or subject matter, is not
  and cannot be. It is addressed only in the prompt (an explicit isolation instruction;
  each item carrying nothing but the values its own template names) and mitigated by a smaller K.
- (−) **Batching widens one poisoned note's blast radius from 1 to K.** A note's content is
  interpolated into a request shared with K−1 others, so instruction-shaped text inside one field
  — and smart-notes' first-class input path is a web CLIPPER, i.e. text a stranger wrote — is read
  by the model as part of the same conversation answering for its neighbours. `json.dumps`
  escaping protects the envelope's structure and cannot stop a model reading what it is shown.
  Solo generation contains such a note to itself. This, with context bleed, is why K is bounded
  and why one environment variable can switch the feature off everywhere without a sync.
- (−) **A batched chunk sends an explicit `max_tokens`; the solo path sends none.** Deliberate,
  and the two are different requests: a solo call produces one answer and the provider's own
  ceiling bounds it sensibly, while a chunk produces K answers inside ONE completion, where that
  ceiling is shared between them and the token that runs out cuts the last item in half. The cap
  is `per-item estimate × K` (`FieldBudget.tokens_for`), so truncation becomes a stated contract
  rather than a property of a vendor default — the same field truncates at every K or at none.
  An unusable reply both halves K and DOUBLES the per-item estimate, because with a proportional
  cap, half the items asking for half the tokens would retry with exactly the room that just
  failed.
- (−) The Account dialog's `calls` column drops by roughly K when batching is on: `usage` records
  one call per request, and K notes are now one request. Token counts stay whole. This is a
  deliberate reporting change, not a bug — but it means "calls" and "notes generated" stop being
  the same number.
- (−) A per-note fallback runs inside the worker that owned the chunk, so K fallbacks are
  sequential. Fanning them into the pool would mean a worker submitting to the pool it is running
  in, which ADR-016 forbids outright. The cost shows up as wall clock in the `--corrupt` rows.
- (−) Gemini's JSON mode is provider-level, not per model. A model too old for `responseSchema`
  answers 400, which the ladder handles as an ordinary chunk failure — correct, but it means one
  wasted call per chunk for the whole run. The OpenAI family avoids this by being opt-in.
- (−) `FieldBudget` is the first piece of engine state written from a dispatch worker, and it
  takes a `threading.Lock` for two dict operations. `engine/` stays free of `aqt`/`anki` and of
  `concurrent.futures`, but it is no longer free of `threading`.

---

## ADR-018: A generation default ships on evidence that reproduced — the worker count did, K did not

**Date**: 2026-08-22
**Status**: Accepted (supersedes parts of ADR-016 and ADR-017)

### Context

ADR-016 shipped bounded concurrency with `max_concurrent_generations = 1`, and ADR-017 shipped
K-note batching with `batch_notes_per_call = 10`. Both defaults were chosen from
`tests/benchmarks/smart_notes_throughput.py`, a fake-provider rig whose latency model is a
parameter (`--output-share`) rather than a measurement. Its central batching conclusion —
"batching is a request-count optimisation, not a speed one, and at 8 workers it makes a run
finish later" — is an artefact of charging a chunk per OUTPUT ITEM: under that model K answers
inside one call cost exactly what K separate calls cost, so grouping cannot win. Set the same
knob to 0 and the same rig has grouping winning everywhere. Nothing in this repo measures the
real fixed-overhead-vs-generation split for any model, so neither setting of that knob is the
provider.

So the defaults were built on an assumption, and the assumption had been quoted forward into a
shipped source comment, an ADR, a FEATURE_LOG entry and a user-facing tooltip that told people
grouping was "measurably SLOWER".

A live benchmark was then written (`tests/benchmarks/smart_notes_live.py`): real notes from a
read-only copy of a real collection, the user's own settings and prompts, the real Vertex
endpoint, every arm run twice. Its first session (100 notes, six arms, 4 h 14 m of measured arm
time) produced the opposite conclusion — grouping faster at every worker count — and that
conclusion was, briefly, shipped: `batch_notes_per_call` moved 10 → 20 and the tooltip was
rewritten to sell the time saving.

**That did not reproduce.** A second session, same harness, same collection, same settings, same
account, at 8 workers: ungrouped 213.9 s (206.3–221.5), K = 20 215.2 s (175.0–255.4 — a tie),
K = 10 476.5 s (435.4–517.6 — 2.2x SLOWER). Two sessions, opposite answers, each arm's own
run-to-run spread as wide as the gap between arms. Two samples of a network-bound arm is not a
measurement of it.

### Decision

**A shipped default may cite only a result that reproduced across independent sessions. Anything
else is recorded as unproven, in those words, everywhere it is quoted.**

Applied to the three knobs:

- **`max_concurrent_generations = 8`** (was 1). The one comparison that reproduces. At the same
  K, in both sessions, the 4-worker and 8-worker ranges do not overlap: 1851.8–1958.4 s against
  1210.4–1297.8 s over 100 notes, and 370.9–393.7 s against 206.3–221.5 s over 20. Not 16, and
  the three reasons are ranked by what kind of thing they are: (1) JUDGMENT — the zero in the
  429 column is one Vertex project's quota, not a property of the world, and the widest thing
  that worked on a generous key is a rate-limit bill on a free-tier one; (2) 16 is `MAX_WORKERS`,
  so shipping it leaves the Advanced control able only to go down; (3) THIN, n = 1 — the only
  arm that lost a field was 16x10, to an `edge_tts` WebSocket timeout in one of its two runs,
  which is a flake on Microsoft's keyless TTS endpoint rather than on the LLM this knob bounds.
  16 was also only ever run at K = 10, whose cohort (`max(16, 10) = 16`) splits 10 + 6, so it was
  never measured at a K that divides its cohort cleanly.
- **`batch_notes_per_call` / `OMNIA_SMART_NOTES_BATCHING` = 10** — reverted from the 20 the
  non-reproducing session justified. 10 stands on the OUTPUT BUDGET, which is independent of any
  timing study: a chunk asks for K answers inside one completion, the measured deck's binding
  field runs ~677 output tokens at its longest, and 8192/677 ≈ 12.
- **`OMNIA_MAX_CONCURRENT_REQUESTS = 0`**, unchanged. Twelve real runs at 4, 8 and 16 workers
  returned zero 429s; the limiter's peak equalled the pool width in every arm and its total wait
  was 0.0 s. There is no measured load at which it needs to bind below the pool.

**What batching buys is REQUESTS, and that half does reproduce**: 1300 provider calls ungrouped,
794.5 at K = 10 (−39%) and 574.5 at K = 20 (−56%), at 8 workers over 100 notes; the second session's
20-note runs came out at −41% and −59%. It is the only batching number the shipped comments and the UI may quote.

**The evidence is committed.** `tests/benchmarks/smart_notes_live.py` and the raw rows of all
three sessions live in `tests/benchmarks/data/`, with a README stating what each session does and
does not establish. A default whose evidence exists only in one machine's scratch directory
cannot be audited, re-derived, or re-checked when the next model changes the answer — and four
tracked files were, for a while, citing exactly that.

**An instrument reports its own sensitivity next to its number.** The bleed column is a headword
scan: it fires only when the bleeding text restates the other note's headword. Against a
constructed neighbour swap on the measured deck it catches ~42% of deliberate mis-attributions —
~100% on `Synonyms (explained)`, `Word (family)`, `Example 1`, `Phrasal Verb`, but 12% on
`Definition` and `Antonyms` and 0–2% on `Meaning (vi)`, part of speech and IPA. The harness now
computes that recall from the collection itself, for free, before the first arm, and prints it
beside every bleed number; the tooltip says the check is blunt. "No bleed detected by an
instrument that catches two in five" is a different sentence from "no bleed", and only the first
one is true.

**A column says what it cannot see.** Roughly a third of each run's provider calls are `edge_tts`,
which speaks a WebSocket and never enters the HTTP client, so the 429/retry columns describe the
urllib providers only — and throttling there arrives as a socket timeout no classifier can
recognise. The gap is now its own printed column (`not HTTP-metered`) rather than something a
reader must derive. Token counts (in / out / prompt-cached) are captured from the usage the
provider already returns, so a defaults change on a metered API stops using call counts as a
proxy for cost. Mean answer length is captured too: `fields_filled` scores a half-length answer
as a success, and batched answers measured ~20% shorter than solo ones at both K.

**Not writing to the user's collection is enforced, not incidental.** The harness's safety used
to rest on `aqt` being absent from the dev venv — run it where `aqt` imports with a profile open
and an unpatched seam writes to the real collection with nothing to notice. `WriteGuard` now
blocks the `aqt`/`anki` imports outright for the duration of a run and installs recording raisers
over every public `anki_compat` seam, with `InertCollection`'s inert versions layered on top
during an arm; reaching a mutating seam fails the run, and reaching any other is reported.

**The prune that hides a default is on PROVENANCE, not on equality.**
`SmartNotesSettings.dict` omits `max_concurrent_generations` / `batch_notes_per_call` while
nobody has ever SET them (`__fields_set__`), instead of while they equal the current default.
Equality was safe only while these defaults could not move; the moment one moved to 8, an
equality prune deleted the stored 8 of every user who had deliberately chosen it, leaving a blob
indistinguishable from one belonging to a user who never opened Advanced — so another device on a
build with a different default silently ran something else, and the value could not be pinned at
all (only 7 or 9 survived a save). The GUI save controller cooperates: it names these keys in its
`copy(update=…)` only when the posted value DIFFERS from the stored one, so opening the dialog
and pressing Save on an untouched Advanced pane still writes nothing and the ADR-010 promise
stays attached to "the user never touched it".

### Consequences

- (+) **The one number the study settled ships**: 4 → 8 workers, from ranges that do not overlap
  in two independent sessions. On the measured deck that is 1905.1 s → 1254.1 s for a hundred
  notes at K = 1, and the pre-concurrency default itself (1 worker, K = 10 — a pairing absent
  from the 100-note table) measured 167.1 s for ten notes against 8x1's 110.1 s and 8x20's
  100.0 s in a session of its own.
- (+) **Two opposite overstatements are retired at once.** The fake rig's "batching is slower" and
  the first live session's "batching is faster" are both marked unproven in `envs.py`,
  `config.py`, ADR-016, ADR-017, `FEATURE_LOG.md`, the Advanced tooltip and the tests that pin
  it. The pane's test pins the half that reproduced (the request figure), pins the sentence
  saying the time effect is unsettled, and names each retired claim so it cannot come back
  by that wording. It does NOT ban the words "sooner" and "slower" outright: the tooltip
  needs them to report honestly that two sessions disagreed, and a ban would forbid the
  true sentence along with the false ones.
- (−) **The K question is left open, and the cost of settling it is real.** Answering it needs
  more repeats per arm than two, ideally across sessions and hours, on an endpoint whose
  time-to-first-token is not stable within a session — several more hours of paid Vertex spend.
  Until someone spends it, K is chosen by the output budget, which is a bound rather than an
  optimum.
- (−) **8 workers is a load increase for every existing user**, including one who never opens
  Advanced: the same collection now opens up to 8 connections against their provider account
  where it opened 1. The 429 column that says this is safe belongs to one generous Vertex
  project. `max_concurrent_generations = 1` remains the exact revert, and is now something the
  user has to choose rather than what they already had.
- (−) **The blast radius of a poisoned note is still K, and the instrument for it is weak.**
  ADR-017's context-bleed residual is unchanged; what changed is that the number reported against
  it now carries its own recall. A batching bug that mis-attributes one to five text fields per
  hundred would still read as noise in this table.
- (−) **A user who wants to pin the shipped default from a blob that never carried the key cannot
  do it in one step.** The controller writes only a CHANGE, so picking 8 when 8 is already the
  effective value is a no-op; setting 7 and then 8 stores it. Deliberate — the alternative is
  every dialog save writing two keys a pre-ADR-010 device rejects with a crash on every note-add
  hook — and the residual is one dialog visit rather than a lost setting.
- (=) **`smart_notes_throughput.py` keeps its job and loses one column's authority.** Call counts,
  prompt-cache hits, field identity and the hostile-provider ladder are what it proves; its
  wall-clock column may not decide a batching default. Its docstring now says so.

## ADR-019: A plugin offers a capability through a core registry, never through an import

**Date**: 2026-09-07
**Status**: Accepted

### Context

The clippers need to ask Smart Notes to regenerate a note's fields from their own lookup panel.
The panel is served by the `word_lookup` plugin's loopback HTTP server, so one plugin now has to
call another — the first time that has been necessary.

Three facts made the obvious routes unusable:

- **`plugins/*` may not import `plugins/*`.** The coupling rule in CLAUDE.md is about `core` not
  importing `plugins`, but a plugin importing a sibling is the same defect wearing a different
  hat: it welds two features that the plugin system exists to keep separable, and the reviewer
  already treats "no plugin↔plugin import" as a property to check.
- **`PluginContext` deliberately carries no handle to other plugins** (`core/plugin.py`), and
  `PluginManager` keeps its instances in a private dict with no public get-by-id. Adding one
  would let any plugin reach into any other, which is the coupling we are trying to avoid.
- **The answer has to change at runtime.** The product rule is that turning Smart Notes off
  leaves word lookup working — search needs no AI — but makes generation unavailable with a
  message that says so. An import binds at load time and cannot express "this feature is
  currently switched off".

### Decision

`core/services.py` holds a tiny process-wide registry: `provide(name, service)`,
`revoke(name)`, `lookup(name) -> object | None`. A plugin publishes a capability object in
`on_enable` and withdraws it in `on_disable`. A consumer asks `core` by name and gets `None`
when nobody is offering.

Smart Notes publishes `"smart_notes.regeneration"`, a `RegenerationService` exposing
`can_regenerate()`, `field_states(note_id)` and `regenerate(note_id, fields)`. `word_lookup`
consumes it and degrades to "generation unavailable" when the lookup returns `None`.

### Rationale

The registry inverts the dependency: both plugins depend on `core`, neither on the other, and
`core` knows nothing about either — it never learns what `"smart_notes.regeneration"` means.
Adding a second consumer, or replacing the provider, changes no import anywhere.

It also makes the lifecycle question answerable, which is the part an import could never do.
"Is Smart Notes available right now?" becomes one lookup that reflects the enable toggle
automatically, because `on_disable` revokes. The disabled-plugin case stops being something
each consumer has to remember to check and becomes the natural shape of the API — the same
reason `set_mpv_speed` returns a bool rather than assuming mpv is there.

The capability object is a deliberate narrowing. The consumer sees three methods chosen for it,
not `GenerationService`, not the settings model, not the collection. The provider can rework
its internals freely; the seam is the object, and it is small enough to stub in a test, which
is what keeps the consumer's tests hermetic.

### Consequences

**Easier.** A feature can offer a service without becoming importable. A consumer's tests stub
one small object instead of standing up Smart Notes. The "provider is switched off" path is
uniform and impossible to forget. Future cross-feature needs have a route that does not require
re-litigating the coupling rule.

**Harder.** The dependency is no longer visible to static analysis: nothing in `word_lookup`
mentions Smart Notes, so a grep for callers of `RegenerationService` finds only the
registration. Both ends must therefore name the service in a comment pointing at the other, and
the name string is a contract that no type checker will police — it is pinned by a test on each
side instead. The registry is process-global mutable state, which is exactly the shape that
leaks between tests; it needs a fixture that clears it, and `revoke` has to be idempotent so a
double teardown is harmless. It is also read from a non-Qt HTTP worker thread while written from
the Qt main thread, and it carries NO lock: each of `provide`/`revoke`/`lookup` performs exactly
one dict operation, and a single dict get/setitem/pop is atomic in CPython, so a reader sees
either the previous object or the new one and never a half-written map. `core/services.py` states
that reasoning where the decision lives. (Corrected 2026-09-07: this sentence previously claimed
the opposite of the code it describes. The decision itself is unchanged — only this factual
account of the implementation.)

**A limit worth stating.** This is a registry, not an event bus and not a plugin API. It holds
objects one feature hands another; it does not broadcast, queue, or version. If a second and
third capability appear and start needing negotiation, that is the signal to design a real
extension point, not to grow this file.

### Alternatives considered

- **Import `smart_notes` from `word_lookup`.** Simplest, and wrong: it couples two features
  permanently, and the import succeeds whether or not Smart Notes is enabled, so the consumer
  would have to reach into the manager anyway to find out.
- **A public `PluginManager.get(plugin_id)`.** Solves the lifecycle question but hands every
  plugin a key to every other, with no statement of what may be called. The registry exposes one
  named capability instead of a whole feature object.
- **Move the lookup server into Smart Notes.** Removes the cross-plugin call entirely, and
  breaks the product requirement outright: the server would die with Smart Notes and search
  would stop working, which is precisely what must not happen.
- **Merge the two plugins.** Same objection, plus it would make a keyless, offline, read-only
  feature depend on a feature that needs LLM credentials.
- **A `gui`-level bridge**, where only the dialog layer knows both. It works for settings — the
  Smart Notes panel already edits the `word_lookup` config section this way — but generation is
  requested from an HTTP handler with no GUI in the call stack.

---

## ADR-020: A sync listener may leave loopback — under a session, a token, and read-only

**Date**: 2026-09-14
**Status**: Accepted (condition 3 restated by ADR-021)

### Context
Two machines, one collection too large to move whole. The user keeps a main machine and a second
one that must hold only SOME decks, plus all of the Omnia configuration. AnkiWeb already syncs the
whole collection — note types, decks, cards, media — and Omnia's own settings ride along in it
(`omnia:config:omnia`, `omnia:config:features` and `omnia:smart_notes` are collection config, not
files). What AnkiWeb cannot do is take a subset: it is all or nothing, and "all" is the thing
being avoided. What it deliberately never carries is the provider credentials and the
user-authored tools.

So the second machine needs a way to PULL a chosen part of the first: selected decks with their
note types, and the configuration that applies to what arrived. The user's requirement was
explicit — over the internet, free, and no export-a-file-and-carry-it step.

That lands on a listening socket, and ADR-009 says Omnia does not have one of those off loopback:
`LookupService.start()` refuses to bind a non-loopback host, on the reasoning that the collection
must never be exposed to a network.

### Decision
Omnia gains a **sync service**, separate from the lookup service, that MAY bind beyond loopback.
Five conditions, all of them enforced in code rather than documented as advice:

1. **Off until the user turns it on.** Nothing binds at startup, at enable, or on a schedule. The
   source machine serves only while its owner has switched sharing on, and that switch is off in
   a fresh profile.
2. **The machine's ID is the key.** Every request carries the key the ID contains, and one that
   does not is refused before anything reads the collection. The ID is REGENERATED on demand, and
   that is the revoke: a code someone wrote down last month stops working the moment a new one is
   made.
3. **Read-only, always.** The source machine is never written to by a peer. There is no endpoint
   that mutates anything — the machine being changed is the one that initiated the pull.
4. **The user only ever handles an ID.** Not an address, not a port, not a token, and not the
   name of whatever makes the two machines reachable. The ID is one opaque string per machine;
   the interface asks for the other machine's ID and says nothing else about how it connects.
5. **It says what it is doing.** The source shows that sharing is on and logs every pull it
   served.

The ID is stable per machine rather than per session, which is a deliberate trade. A per-session
token would be tighter, and it would also mean someone has to be sitting at the SOURCE machine to
read a fresh code out to the target every time — and the shape this feature is for is a second
machine pulling from a main machine that is simply switched on. A stable ID keeps the user's
model to the one thing they asked for ("mỗi máy có 1 id, nhập id của máy kia"), and the regenerate
button is what makes it revocable.

ADR-009 is **refined, not superseded**: its reasoning holds completely for the lookup service,
which serves a local clipper, has no session, and needs no reachability beyond the machine. What
stopped holding is the generalisation that grew around it — "Omnia never listens off loopback" —
which was never a decision anyone took; it was one service's constraint read as the add-on's.

### Rationale
The alternatives all failed on a requirement the user had already set.

A **rendezvous server** would give the short pairing code the user pictured, and Omnia has no
server to host one on; renting one to move a user's own decks between their own machines is a
running cost and a new place their data passes through.

**Carrying a file** is what the Smart Notes transfer already does and it is genuinely safer, but
the user ruled it out: they want this to work between two machines that are not in the same room.

**AnkiWeb as the carrier** is the thing being escaped. A second AnkiWeb account for the subset
would work and means maintaining two collections by hand forever.

Direct HTTP costs nothing, needs nothing hosted, and works across the internet as soon as the two
machines can address each other — which is what a mesh VPN on the free tier already gives this
user on both machines. Omnia does not depend on any particular one: the pairing code carries a
host and a port, so a LAN address works identically and no product name is wired into the code
path or shown in the interface.

### Consequences
**Positive.** A subset sync becomes possible at all. The transport is dumb — HTTP and JSON — so
the interesting logic (what is applicable, what gets skipped and why) stays pure and testable.
Read-only on the source means the worst outcome of a mistake is on the machine the user is
sitting at, which is also the machine they are watching.

**Negative.** There is now a socket that can be reachable from outside the machine, and that is a
genuinely larger surface than ADR-009 allowed. It is bounded by the five conditions above, but
"bounded" is not "absent": an ID pasted into the wrong window is a key handed over, and a stable
ID stays valid until someone regenerates it. That is the cost of the user only ever handling an
ID; the mitigations are that sharing is off by default, that the switch is visible on the machine
serving, and that regenerating takes one click.

A second consequence is a trap worth writing down: if the TARGET profile is signed into the same
AnkiWeb account, everything pulled into it is pushed up on its next sync and lands back on the
source — the subset undone, silently, by a mechanism this feature has nothing to do with. The
target must therefore check for that and say so before writing.

### Alternatives considered
- **Reuse the lookup service's port and loosen its bind rule.** Rejected: one service would then
  serve two purposes with two different threat models, and the narrower one would inherit the
  wider one's exposure.
- **Push from the source instead of pulling from the target.** Rejected: the machine being
  modified should be the one driving, and it is also the one that can see the result.
- **Mutual sync with conflict resolution.** Rejected for now; the user asked for one direction
  ("máy A cần lấy data và config từ máy B") and two directions cost a per-item version history
  and a resolution UI that nothing yet needs.

---

## ADR-021: The sync listener's third condition is "a peer cannot change this collection", not "both GET"

**Date**: 2026-09-14
**Status**: Accepted — restates condition 3 of ADR-020

### Context
ADR-020 allowed one listener off loopback under five conditions, and wrote the third as: *"Read-only,
always. Two endpoints, both `GET`. There is nothing here that writes."*

Then the feature needed its third endpoint: the target names a **selection** — the decks it picked and
the note types that survived — and asks the source to pack it. That selection is a list of full deck
names. A realistic pick is a parent with a few hundred sub-decks under it, and their names are long,
non-ASCII and contain `::`. Carrying it in a query string means percent-encoding several kilobytes into
a URL, which lands in every log line and every proxy's length limit, and which `http.server` reads as a
single request line. Deck **ids** are shorter but are per-collection integers that mean nothing to the
machine asked to export them.

So the choice was: a `POST` whose body is the selection, or keeping the letter of "both GET" by making
the wire worse.

### Decision
**Condition 3 is that nothing a peer sends can change this machine's collection.** The verb is not the
control; the handler is. `POST /sync/package` is allowed: it parses a selection, runs an export to a
temporary file, and hands the bytes over. It writes a temp file and nothing else — no note, no card, no
deck, no config on the source is touched by anything a peer can say.

The other four conditions are unchanged, and the new endpoint is behind all of them: it is refused
before the body is read unless the access code matches, it is subject to the same guessing lockout, and
it is logged with the peer and the size it produced.

### Rationale
- "Both GET" was never the property worth protecting; it was a cheap way to describe one. A `GET` that
  deletes a note would satisfy the letter and violate everything the condition was for, and a `POST`
  that only reads violates the letter and nothing else.
- The real invariant is auditable in one place: the handler for every endpoint takes the collection
  read-only, and `core/sync/service.py` imports nothing that could write.
- Two steps (pack, then fetch) rather than one streaming response, because the target needs the **size**
  before a byte moves. Without it there is no percentage and no estimate, and a pull that carries media
  runs for minutes — long enough that "it is working" is not an acceptable answer.
- A packed selection is fetched **once** and deleted, and everything uncollected is deleted when sharing
  stops. The source is not a file host, and hundreds of megabytes per abandoned attempt is not an
  acceptable way to discover that.

### Consequences
**Positive**
- Deck names travel as data, in a body, with no length limit to design around and no encoding in a log.
- The size arrives before the transfer, so the user gets a percentage and a time rather than a spinner.
- The condition now says what it means, so the next endpoint is judged by whether it can change the
  collection rather than by which verb it uses.

**Negative**
- "Read-only" can no longer be checked by reading the method names; it has to be checked by reading the
  handlers. Mitigated by keeping all three in one small module that touches Anki only through an
  injected callable.
- A source that is mid-export holds a temp file the size of the selection, media included. Deleted on
  collection, on a failed send, and on stop — but a machine that crashes mid-pack leaves one behind.

### Alternatives considered
- **Selection in the query string.** Kept the letter of ADR-020 and broke on the first user with a few
  hundred sub-decks; also puts every deck name in the request line and therefore in any log.
- **Deck ids instead of names.** Shorter, but ids are per-collection: the target reads them out of the
  inventory it was handed, so they would work — at the cost of a selection that is meaningless if the
  inventory is a minute stale, and unreadable in a log when diagnosing.
- **One endpoint that streams the export as it runs.** Fewer round trips, and no temp file. Rejected
  because the size is not known until the export finishes, which is exactly the number the progress
  display is built on, and because a failure half way would have already written a partial `.apkg` the
  target might keep.

---

## ADR-022: A retired provider slot is converted in place on each machine; its id stays a read-only alias; no migration writes the synced collection

**Date**: 2026-09-30
**Status**: Accepted — makes an exception to ADR-006/ADR-008's "migrate = start fresh" for a
retired provider slot

### Context
Keys showed a built-in **Self-hosted / OpenAI-compatible** card, backed by the single
`[llm.openai_compatible]` slot, beside the named endpoints #111 added (`[llm.custom.<label>]`, as
many as needed). That was two ways to do one thing: the same server could be configured twice,
and both provider pickers offered the bare `openai_compatible` id next to the endpoints. The card
is being removed, so a named endpoint becomes the only way to connect a server of your own.

One requirement shapes the rest: a user who filled the card in must keep working without doing
anything.

The slot is named in three places, and they are stored differently:

1. `[llm.openai_compatible]` and its key under `.secrets/` — local files that never sync
   (ADR-006).
2. `[llm].provider`, the default model, in the same local `providers.toml`.
3. `SmartNotesFieldConfig.provider` on each generated field — inside `omnia:smart_notes`, ONE key
   in the synced collection, read and written by every device the user runs, each on whatever
   build it has (ADR-010).

ADR-006 and ADR-008 settled earlier storage moves with "no migration: start fresh". That was
acceptable for settings a user re-enters once. Here it would drop a working server configuration
and break every field pinned to the slot, which is what the requirement rules out.

`openai_compatible` also cannot be unregistered: every named endpoint is built through the class
registered under that name, and ADR-014 kept every registered name because persisted values —
synced field pins, `.secrets/` file names — hold them.

### Decision
1. **Convert the local slot in place, once per machine.** At startup, before the
   `PluginManager`, `ConfigRepository.migrate_legacy_endpoint()` moves a slot that has a base URL
   into a new endpoint, `Self-hosted` (`Self-hosted 2`, … when the name is taken, compared
   case-insensitively; an endpoint the user made is never edited or merged into). Every key is
   carried verbatim, unknown ones included, and nothing is added: a model id the slot left to its
   default resolves the same on the endpoint, so the endpoint sends the requests the slot sent.
   The key moves to one secret file named for the endpoint, which both tables then reference; an
   inline key moves out of the TOML. The new key is stored before the TOML naming it is written,
   and the old one forgotten only after; every start also forgets the slot's old key file once
   nothing names it after the slot has moved, which clears one left by a crash between
   those steps. The slot is marked `moved_to = "<label>"`, which is what
   makes the move happen once. The raw `providers.toml` is edited in place, and written only
   when something changed, because tomli_w drops the user's comments; before the one write that
   moves the slot, the file is copied once to `.secrets/providers.toml.pre-022`. A slot with no
   base URL never worked and is left untouched.
2. **Re-point the default on every start.** When `[llm].provider` is `openai_compatible` and the
   endpoint the slot moved to exists, the provider becomes `custom:<label>`. Running this on
   every start also corrects an older build on the same machine writing the old id back.
3. **Keep the id as a read-only alias, resolved where it is consumed.**
   `LLMSettings.canonical_provider` maps `openai_compatible` to `custom:<moved_to>` once the slot
   has moved — even after that endpoint is removed, so a removal stays removed and a pin reports
   the endpoint as unknown. `subsection()` and `ProviderHub._llm_config` resolve through it, and
   so do writes (`_provider_table`), so a write through the old id lands where it is read. An
   unmoved slot with a URL still builds from the slot; one without a URL fails with a message
   pointing at Keys → Add endpoint.
4. **No migration writes the synced collection, and neither does a save.** A field pinned to
   the slot keeps `openai_compatible` in `omnia:smart_notes`. The dialog *shows* it as the
   endpoint (`SmartNotesNoteTypeConfig.with_llm_providers`), and saving the note type gives every
   row the user did not re-pin its stored id back (`with_stored_aliases`, the inverse). So the
   collection keeps the stored id unless the user picks another provider for that row, and only
   that choice is written. The Provider picker now keeps a saved id it does not list as
   "<id> (saved)", so a save on this build cannot un-pin a field either.
5. The registration, the `LLMSettings.openai_compatible` subsection (now
   `LegacyEndpointLLMSettings`, which adds `moved_to`) and the TTS `openai_compatible` provider all
   stay. Removing the slot and the alias is left to a future ADR.

Named endpoints also stop inheriting OpenAI's image and embedding ids:
`CustomEndpointLLMSettings` defaults them to empty, which is what put `gpt-image-1` in a new
endpoint's Image model box. With no image model the provider sends its own fallback, the same
`gpt-image-1`, so no request changes. The text model keeps the inherited `gpt-4o-mini`, because
the hub always sends a table's text model: an empty default would have made a hand-written
endpoint without one send no model at all.

### Rationale
- **Convert rather than start fresh**: the requirement is "keep working with no action", and the
  data is small, local and fully understood — a table copy and one key file, with the old table
  left readable for a downgrade.
- **Per machine**: `providers.toml` and `.secrets/` never leave the machine, so nothing synced
  could convert them; each device converts its own slot the first time this build starts there.
- **Why not rewrite the collection automatically**:
  - `omnia:smart_notes` is one synced key. A background write on this device competes with
    edits another device has not synced yet; sync keeps one side, and the other side's edits to
    every note type are lost.
  - Older devices would lose every pinned field at once: they resolve `custom:Self-hosted` only
    if they have an endpoint of that name, and they will not until they run this build.
  - Older devices keep writing `openai_compatible` whenever they save a note type, so the alias
    would still be needed. The rewrite would remove nothing.
- **Why a save gives the stored id back**: `custom:<label>` is a label THIS machine chose when it
  moved its slot, while `openai_compatible` resolves on every device through that device's own
  slot or endpoint. A device whose slot took another label (`Self-hosted 2` after a clash) would
  read the written id as someone else's server, and send its content and token there. The
  previous release does not list the id, so its picker shows "(inherit)" and its next save
  persists that — the field silently un-pinned on every device, falling to the default
  provider, which may be a paid one.
- **Why the alias outlives a removed endpoint**: falling back to the slot would bring back a
  configuration the user deleted, with no card left to see it on.

### Consequences
**Positive**
- A configured slot keeps working on each machine with no action; the default model and every
  pinned field follow it.
- The synced blob keeps `openai_compatible` on every row pinned to it, through saves too,
  unless the user picks another provider for that row; every device goes on resolving the pin
  with its own slot or endpoint, and no new keys appear.
- A downgrade to the previous release (#111 or later) keeps working: the old table is intact,
  `moved_to` rides along as an unknown key (`PersistedModel`), its key reference resolves, and
  the default builds the endpoint.

**Negative**
- The move's write drops every comment in `providers.toml`: tomli_w writes none. The file as it
  was is copied once, first, to `.secrets/providers.toml.pre-022`, and the path is logged. The
  copy lives in `.secrets/` because it may hold an inline key — which it then keeps until the
  user deletes it, even after the endpoint and its key file are removed.
- The alias is permanent until a later ADR removes it, and so are the registration and the
  settings subsection that serve it.
- Changes made to the old card on a downgraded build are not carried over again: `moved_to`
  makes the move happen once.
- On the previous release a migrated file shows two cards for one server, "Self-hosted /
  OpenAI-compatible" and "Self-hosted". Both tables name one key file, so removing "Self-hosted"
  there also shreds the old card's key and resets the default provider; the old card then fails
  with "requires an api_key".
- Older builds fare worse, as checked against their code. A build from before #111 cannot
  resolve `[llm].provider = "custom:Self-hosted"`: every field left on "(inherit)" fails with
  "Unknown LLM provider" until the default is picked again, though fields pinned to
  `openai_compatible` still work. A build from before ADR-010 (2026-08-14) refuses the file
  outright, because `moved_to` and `[llm.custom]` are unknown keys to its strict models, so the
  add-on does not load until `providers.toml` is restored from `.secrets/providers.toml.pre-022`
  and the key entered again.
- On a machine whose slot never had an address, a field still pinned to the old id fails with a
  message until the user picks an endpoint for it.
- The alias cannot fade out on its own: a row keeps `openai_compatible` until the user re-pins
  it, so retiring the alias later needs its own answer for those rows. Re-selecting the endpoint
  a row already resolves to looks the same as leaving the row alone, so it keeps the stored id
  too — the same server on this machine.
- One endpoint can be named two ways in the collection: `openai_compatible` on a row pinned
  before the move, `custom:Self-hosted` on a row the user pins to the endpoint afterwards.

### Alternatives considered
- **Start fresh (ADR-006/ADR-008's rule).** Rejected: it discards a working server configuration
  and breaks every pinned field, the opposite of the requirement.
- **Rewrite `omnia:smart_notes` automatically at startup.** Rejected: see Rationale — edits lost
  between devices, every pin broken on older builds, and the alias still needed.
- **Write the endpoint's id when the user saves the note type** (this ADR's first version).
  Rejected: see Rationale — a pin every device resolves is replaced by a label only some
  devices have, and the previous release's picker then un-pins the field everywhere.
- **Keep the card beside the endpoints.** Rejected: two ways to configure one server, and the
  slot's OpenAI defaults kept leaking into what an endpoint showed.
- **Merge the slot into an existing endpoint of the same name.** Rejected: it would overwrite
  the address and key of an endpoint the user made.
- **Unregister or rename `openai_compatible`.** Rejected: every named endpoint is built through
  it, and persisted values name it (ADR-014).
- **Migrate inside the `ConfigRepository` constructor.** Rejected: building a repository would
  then write files as a side effect, in every test and tool that builds one, not just in Anki.

---

## ADR-023: A measured grade outranks a rule of thumb in the ease pipeline

**Date**: 2026-11-18
**Status**: Accepted — extends ADR-003

### Context
ADR-003 folds the requested ease through every transformer in priority order, and each may
override the last. typed_accuracy (100) reads the grade off how much of the typed answer was
right; overdue_guard (200) then capped any overdue card to Hard, or forced Again past
`force_again_after_days`. So a perfect typed answer on a late card was recorded as Hard, and
with the escalation as a lapse.

With FSRS that is not a harmless nudge. FSRS learns from the grades it is given: Hard means
"recalled, with difficulty", Again means "forgotten", and a successful recall at low
retrievability is exactly what should raise stability most — FSRS already accounts for
lateness. A rule overriding a measurement writes false history that shapes the card's memory
state and the optimiser's parameters. The user grades almost everything automatically (Auto
Flip, Typing Accuracy), so "press the right button yourself" is not the remedy.

### Decision
Transformers come in two kinds. One that measured this answer's recall returns a
`MeasuredEase` (an `int` subclass, so nothing else needs to know). One that applies a rule of
thumb registers with `add_transformer(..., yields_to_measured=True)` and is skipped for the rest
of the fold once a measured grade exists. typed_accuracy returns `MeasuredEase`; overdue_guard
yields. Unmeasured grades — a button press, Auto Flip's Good on a card with no typing box — are
capped as before.

### Rationale
The distinction is about evidence, not priority: reordering cannot express "cap a guess, keep a
measurement", and having overdue_guard ask whether typed_accuracy ran would couple two plugins
`core` must keep apart. The marker travels with the value, so the seam stays unaware of which
plugins exist, and the `int` subclass keeps every existing transformer and caller unchanged.

### Consequences
- (+) A typed grade reaches FSRS as measured; a lateness guess no longer overwrites it.
- (+) Default `yields_to_measured=False`: every transformer registered before this behaves as
  before.
- (−) Behaviour change for anyone running both plugins: overdue typed cards are no longer
  capped. A user who wants that cap back has no switch (none was asked for).
- (−) "Measured" is sticky for the fold: a later non-yielding transformer may change the ease,
  and yielding rules after it still step aside.

### Alternatives considered
- **Swap priorities (overdue_guard first)**: rejected — typed_accuracy would replace the cap
  outright, but only when it staged a grade; the order already does that, and the cap still had
  to know not to undo a measurement.
- **overdue_guard checks the template for `{{type:}}`**: rejected — a typing box with Typing
  Accuracy off measures nothing, and the guard would skip cards it should cap.
- **Disable Overdue Guard under FSRS**: rejected — it still has a job for unmeasured grades.


## ADR-024: A narrowed setting vocabulary is translated on load, never rejected

**Date**: 2026-12-01
**Status**: Accepted — refines ADR-010 for VALUES

### Context
Typing Accuracy's grading became one track with three cutoffs and four bands whose grades are
fixed by position (Again | Hard | Good | Easy); each band's toggle is now only its own grade or
`"no"`. Before, each toggle was a free choice: `fail_ease` could be `again`, `pass_ease` could be
`easy`, `high_ease` could be `good`. Narrowing the `Literal`s makes those three stored values
invalid, and these settings live in the synced collection: an older device keeps writing them,
and ADR-010's rule (a persisted model tolerates what another build wrote) was written for unknown
KEYS, not for a known key whose value has left the vocabulary. A `ValidationError` there switches
the feature off on this device, silently, for as long as the other device keeps writing.

### Decision
A `pre=True` root validator on `TypedAccuracySettings` translates each retired value into the
band layout that grades the same, on every load:

| Rule | Stored | Becomes |
|---|---|---|
| R3 | `high_ease="good"` | `high_ease="easy"`, `high_threshold=0` (no Easy band) |
| R2 | `pass_ease="easy"` | `pass_ease="good"`, `high_threshold=threshold`, `high_ease="easy"` |
| R1 | `fail_ease="again"` | `fail_ease="hard"`, `again_threshold=threshold` |

Applied R3 → R2 → R1, on a shallow copy, adding keys only when a rule fires (idempotent; a blob in
the new vocabulary passes through untouched). Nothing is written back on load — only a save from
the settings panel persists the translation. A value no build ever wrote (`"medium"`) is still
rejected; an unparseable `threshold` skips R1/R2 and is left for field validation to report.

To make R2 exact, `high_threshold == threshold > 0` now reads as "Easy from the pass mark" (every
pass Easy). It used to read as "no Easy band"; the old two-handle control could never store it.

### Rationale
Translation keeps every existing profile grading as it did (pinned against a frozen copy of the
old grader over a ratio grid) while letting the settings page draw fixed grades that cannot
contradict their position. Doing it at load, in the model, means every consumer — grader, panel,
save validation — sees one vocabulary.

### Consequences
- (+) A profile in the old vocabulary keeps loading and grading the same, on every device.
- (−) Three layouts have no fixed-grade equivalent and translate to the nearest one: a pass of
  Easy under a top band of Good becomes "every pass Easy"; a pass of Easy with a top band of `no`
  grades that top band Easy (decided deliberately: the literal R2 reading); a pass of `no` under
  a top band of Good loses the Good top band (R3 closes it). At `threshold == 0`, R2 yields no
  Easy band (a 0 Easy mark means none), so every pass grades Good.
- (−) Cross-version: an older build ignores `again_ease="no"` (it grades that band Again), and
  reads an Easy mark equal to the pass mark as no Easy band; its range control would also write
  `high_threshold=0` on its next save. A newer device's `again_ease` survives an older save as an
  extra key (ADR-010).
- (−) A hand-edited `features.toml` with an Easy mark EQUAL to the pass mark was documented as
  "ignored" (no Easy band); it now means every pass is Easy. The old settings page could never
  store that pair, so only a hand edit carries it; pinned by a test.
- (−) The translation is code that must stay as long as any device might write the old values.

### Alternatives considered
- **Keep the wide `Literal`s and neutralise at consumption**: rejected — the fixed-grade track
  cannot show `"easy"` in the Good band, so the panel and the grader would disagree about what a
  stored value means, and every consumer would carry its own mapping.
- **Reject the legacy values**: rejected — on a mixed fleet the feature dies on the newer device
  for as long as the older one keeps writing.

## ADR-025: A "random" voice is a reserved value in the synced voice field, and the curated voice seed is part of its contract

**Date**: 2026-12-02
**Status**: Accepted

### Context
Smart Notes can give a sound field a mix of speakers: each note is voiced by one of the voices a provider offers for a language. The choice has to be stored somewhere every device reads, has to come out the same on every generation path (batch, Add dialog, review time, clipper regenerate, Preview) and on every device, and has to survive an older Omnia that knows nothing about it.

### Decision
- The choice is stored in the existing synced `voice` string as `random:<lang>` (ISO 639-1). It is resolved to a concrete voice at the start of `GenerationPipeline.run`, so no tool, provider or media name ever sees the reserved value.
- Candidates are the row provider's `CURATED_VOICES` for that language, nothing fetched at runtime. The pick is rendezvous hashing over `sha256(seed + voice id)`, where the seed is the NFC-normalised, markup-free base-field value plus the target field name, not the note id (the Add dialog and Preview have none).
- No new key is added.

### Rationale
- A value inside an existing key loads on every build, including those from before ADR-010; a new key would fail to load there and would be silently dropped by an older settings dialog.
- Curated voices are identical on every device running the same build; fetched voice lists are not, so they cannot make a stable choice.
- Rendezvous hashing is independent of list order and, when the list changes, moves only the notes whose winning voice changed.

### Consequences
- (+) Every generation path and every device on the same build agrees on a note's voice; regenerating keeps it.
- (−) `CURATED_VOICES` is now part of a contract: adding or removing a voice for a language moves about 1/(n+1) (or 1/n) of that language's random-voiced notes to another voice at their next regeneration, and two devices on builds with different curated lists can pick differently for those notes. Edit the lists knowing this; every curated id a random choice can land on must exist in the provider's live list (pinned by an integration test). The Edge list differs by region (the fr-FR voices served from the US and from Asia do not overlap), so a language is given a second voice only when the pair is served everywhere; French keeps one voice and gets no random choice.
- (−) An older Omnia treats `random:<lang>` as a voice id: that one field fails to generate there (edge_tts, google_cloud), or may fall back to the server's default voice (viettts). Sibling fields still generate; nothing is lost.
- (−) Editing a note's base word can change its voice at the next regeneration.

### Alternatives considered
- **A separate `random_voice` key, with `voice` keeping a fixed fallback voice**: rejected. Builds from before ADR-010 reject the unknown key and stop loading Smart Notes settings, an older dialog drops it on save, and it needs two controls per row.
- **Seeding by note id**: rejected. A note voiced in the Add dialog has no id yet, so it would usually change voice on its first regeneration after saving.

## ADR-026: Card templates are bridge clients, and Omnia keeps per-card state in custom data

**Date**: 2026-12-02
**Status**: Accepted — extends ADR-003 and ADR-023

### Context
Word Mastery is the first feature whose other end is the user's own CARD TEMPLATE, not Omnia's
JavaScript. A template reads what Omnia tells it about the card on screen (`window.omniaMastery`)
and reports the result of its own quiz back (`pycmd`), so the template's grade replaces the button
press — including Auto Flip's timed Good. Templates are written by hand in Anki's card editor, are
synced to every device, and are not upgraded when the add-on is. They are also rendered outside
the reviewer: Card Layout and the Previewer draw the same HTML and provide the same `pycmd`.

The same feature keeps per-card state across sessions and devices: which relation cards Omnia
suspended (so it can unsuspend them, and never anything the user suspended), which ones it already
released, and the stage each card last showed (the anchor of the stage hysteresis). That state must
sync, must cost no schema, and must be undoable with the action that caused it.

### Decision
**(a) Templates as bridge clients.**
- The web injector's router also accepts a compact message, `omnia:<plugin>:<op>[:<arg>...]`
  (snake_case names), delivered as `data = {"args": [...]}` — a template author can write one
  readable string instead of a JSON envelope. The JSON form is unchanged.
- What Omnia publishes to templates is a contract: `window.omniaMastery`'s keys are APPEND-ONLY.
  A key may be added; none is renamed, removed or changes meaning, because a template written
  against it cannot be upgraded with the add-on.
- A message from a template that changes anything (a score that grades the card) is accepted only
  when its sender is the reviewer itself (`context is mw.reviewer`) while it shows a card, and,
  when the message names a card id (the payload carries `card_id` for this), only for that card.
  Anything else is refused with `{ok: false, error}`.

**(b) Per-card state in card custom data.**
- Omnia stores its per-card state in the card's `custom_data` object under short keys prefixed
  `omw` (word mastery: `omwl` the relation-card mark, `omws` the last stage shown). The backend caps
  a key at 8 bytes and the whole object at 100 bytes, shared with a v3 custom-scheduling script;
  Omnia keeps every other key it finds, and a write that would exceed the budget is not made — and
  then neither is the state change that depended on it (a suspension without its mark would be
  indistinguishable from the user's).
- A suspension Omnia makes carries a mark; Omnia only ever unsuspends cards carrying its mark, and
  never touches an unmarked suspended card. Switching the feature off removes every mark and
  unsuspends what Omnia locked; a profile close or settings reload does not.
- A write CAUSED by an answer joins that answer's undo step (captured at answer time, joined only
  while it is still on top of the stack); every other batch is one named undo step of its own; an
  empty batch opens no step.

**(c) Addendum to ADR-023: two measured transformers.** When two transformers both return a
`MeasuredEase` for one answer, the later priority wins, as the fold already does: word_mastery
(110) over typed_accuracy (100). A template that reports its own score knows more about the card
than a character diff of the type-in box. Rules of thumb (`yields_to_measured`) still step aside
for either.

### Rationale
- A template is a third-party client of Omnia shipped on its own release cycle; treating its
  interface like a public API (additive only, validated input) is the only way it stays working.
- The context check is the cheapest proof of origin the bridge offers: the `context` handed to the
  `pycmd` handler is the object owning the sending webview. A score from the previewer would
  otherwise grade whatever card the reviewer has open behind it.
- Custom data is synced, per card, schema-free and covered by Anki's own undo; a mark there is
  what lets "Omnia's suspension" and "the user's suspension" be told apart at all.
- Joining the causing step keeps Ctrl+Z honest: undoing an answer also undoes the locking or
  burying it triggered, and a background follow-up never becomes the thing the next Ctrl+Z undoes.

### Consequences
- (+) Template authors get a readable message format and a stable payload; scores cannot leak
  across cards or from the editor.
- (+) Omnia's suspensions are reversible by Omnia and only by Omnia; the user's are never touched.
- (−) Two keys of a 100-byte budget are Omnia's; a custom-scheduling script that already uses most
  of it can leave a relation card unlocked (logged, retried on the next sweep).
- (−) Removing the add-on while the feature is on leaves its locked cards suspended; the guide says
  to switch it off first.
- (−) Staging a "measured grade that arrives after the answer is shown" is now implemented twice
  (typed_accuracy, word_mastery); a shared seam for it is a recorded follow-up, not done here.

### Alternatives considered
- **Only the JSON envelope for templates**: rejected — hand-built JSON inside a card template is
  error-prone, and a malformed message is silently not routed.
- **A far-future due date instead of suspension**: rejected — it rewrites scheduling data and is
  invisible as "locked" in the Browser.
- **Omnia state in a tag or a field**: rejected — notes, not cards, carry tags and fields, and a
  relation card's state is per card; editing notes also triggers note-change redraws.
- **A separate undo step after every answer**: rejected — Ctrl+Z after an answer would undo
  Omnia's follow-up instead of the answer.

---

## ADR-027: A plugin's default-on lives on its class; cross-plugin data is written as merged raw JSON

**Date**: 2026-12-02
**Status**: Accepted

### Context
Sample Library is passive UI and should be on for a new user. The default collection-backed config
never reads `config/omnia.example.toml` (only providers.toml is seeded), so a template entry cannot
make a plugin default-on; a plugin with no stored toggle was simply off. Separately, installing a
sample must write into data another plugin owns — Smart Notes' `omnia:smart_notes` blob and Word
Mastery's `word_mastery.note_types` — while ADR-019 forbids plugin-to-plugin imports.

### Decision
(a) `FeaturePlugin.enabled_by_default` (default False) is a second default source next to the example
TOML. `ConfigRepository.is_enabled` uses it only when no `enabled` is stored (checked through
`__fields_set__`, so a table holding only a newer key still falls back). It is never persisted: a
stored toggle, including `false`, always wins, and turning the plugin off writes `false`.
(b) A plugin may write another plugin's persisted data only as RAW JSON, by merging onto what is
stored (never rebuilding it from its own model), through the config seam or the collection-config
key — never through an import. Every restated contract (key, prefix, entry shape) is pinned by a
test that parses the result with the OWNER's model (Sample Library: the shipped Smart Notes entry
parses with `SmartNotesNoteTypeConfig`; Smart Notes' key/prefix/slug are pinned). Word Mastery's
mirror test is added when both plugins are on main.

### Consequences
+ Passive features can be default-on under both config backends without a migration.
+ Cross-plugin writes keep unknown keys (ADR-010) and stay decoupled (ADR-019).
- The default now has two sources (class attribute, example TOML); the TOML still wins where read.
- A restated contract can drift silently without its pin test; each one needs one.

### Alternatives considered
- Seed `omnia.toml` in the collection on first run: writes synced config on every device for a default.
- `always_on`: removes the user's ability to switch the feature off and hides its card.
- A core service per owner (ADR-019 style): fits runtime calls, but here the data is persisted config
  that the owner reads anyway; a service would add lifecycle coupling for no gain.

---

## ADR-028: The ease pipeline explains itself — describers, a status bus, a traced answer-side decision

**Date**: 2026-12-03
**Status**: Accepted (extends ADR-003 and ADR-023)

### Context
Several features change the grade a card gets (Typing Accuracy, Word Mastery's template score, Overdue
Guard, plus Auto Flip pressing Good on a timer). A learner could not tell which ones were on, nor why
a card ended up Hard. Features that redraw on a grade change (Display Interval) found each other through
`core.services` lookups copied into every grader.

### Decision
1. A grader may register a **describer** (`card -> GraderStatus | None`) beside its transformer.
   `GraderStatus` is a value object carrying display strings (plugin, label, state, reason, `applies`,
   and `presses` — the button a feature presses on the learner's behalf, so Auto Flip can be credited
   without core knowing it). `describe_all(card)` lists them in priority order; a raising describer is
   logged and skipped.
2. **The fold is traced** (`trace_ease` → `EaseDecision` with steps, `yielded`, `decided_by`).
   `decided_by` is the last step that measured or changed the ease — a rule that hands back the ease
   it was given decided nothing.
3. **The fold runs only on the answer side** (`reviewer.state == "answer"`): a question-side key press
   reaches Anki untouched and consumes no staged grade. `last_decision` is the trace of the last real
   answer, cleared when the reviewer ends.
4. **A status bus** (`add_status_listener` / `announce_status_change`) is the one way to say "the grade
   for the card on screen changed"; display consumers (Grading Status, Display Interval) listen to it
   and never look graders up through `services`.

### Consequences
+ The Grading Status label and Display Interval stay correct with no plugin-to-plugin coupling.
+ One place owns "which grade wins and why", testable without Anki.
- Display strings live in a core value object; translations would need a key-based variant later.
- Every grader must keep its describer in step with its transformer (each is unit-tested beside it).

### Alternatives considered
- Each display feature re-deriving the rules: duplicates every grader's logic and drifts.
- Keeping `services` lookups for the refresh: two copies already existed; the bus replaces both.

---

## ADR-029: Data a managed runtime needs is fetched and verified by that runtime, inside its venv

**Date**: 2026-12-03
**Status**: Accepted (refines ADR-015 for providers that run in an ADR-005 managed venv)

### Context
ADR-015 lets a run path fetch inert data on first use, and its closing rule tells the next provider
how: Omnia itself downloads the file into `user_files`, through temp-file → verify → `fsync` →
`os.replace`. That rule was written for piper, whose `.onnx` voice is read by a runtime that takes a
path.

The Kokoro TTS provider (and Voice Answer's local speech-to-text after it) is different. Its model is
a set of Hugging Face files that only the runtime's own libraries can load, and the runtime is a server
process in its own venv. Writing the files from Anki's process would mean re-implementing the Hugging
Face layout (revisions, cache folders, per-file URLs) in stdlib inside the add-on, for files Anki's
process never opens.

### Decision
When the data is only usable by a managed runtime, the **runtime fetches it, inside its venv**, under
the same guarantees ADR-015 asks for, met in a different place:

* **Pinned.** Every file is fetched at one fixed repository revision (never a moving `main`) and is
  also pinned to its exact byte count and SHA-256, kept in the server script.
* **Verified before use.** The server checks size and digest after the download. A file that does not
  match is deleted and reported in a message naming it, and is never loaded. A file not in the pin table
  (an unknown voice, for example) is refused rather than fetched unpinned.
* **Atomic.** The download goes through `huggingface_hub`, which writes to an `.incomplete` file and
  renames it only once complete. A crash leaves no file that looks finished.
* **Cached with the runtime.** Files live under `<venv>/models`, so unticking the runtime frees them
  together with the runtime.
* **The cheap check still runs first** (ADR-015 is unchanged). The provider confirms the runtime is
  installed, and validates what it can (Kokoro: the voice name), before starting the server or
  triggering any download. Download progress is polled from the server's `/health`, and the work can
  be cancelled.

Data that Anki's process reads itself (piper voices) still follows ADR-015 exactly.

### Rationale
The guarantees in ADR-015 are what matter: pinned bytes, verified before use, no half-written file,
fetched once, and only for a user who can use it. Where the writing happens is a detail. Doing it in the
runtime keeps the Hugging Face specifics in the one process that already depends on `huggingface_hub`,
keeps Anki's process free of model files it never reads, and keeps the "unticking removes everything"
property of ADR-005.

### Consequences
- (+) No second downloader in the add-on. A new managed provider gets pinned, verified downloads by
  listing revision, size and digest.
- (+) Removing the runtime removes its models; nothing is left behind in `user_files`.
- (−) The pin tables live in server scripts, which run in a venv rather than in Anki. Their verification
  is tested by running the script's functions in the test suite, not through the add-on's own writer.
- (−) Re-installing the runtime downloads the models again (the cache lives in the venv).
- (−) Atomicity relies on `huggingface_hub`'s download behaviour; the runtime pins a major version
  (`huggingface_hub<3`) so that behaviour cannot change underneath.

### Alternatives considered
- **Download from Anki's process into `user_files`, as ADR-015 describes.** Rejected: it duplicates the
  Hugging Face URL and cache layout in stdlib for files Anki never reads, and the files would outlive an
  unticked runtime.
- **Fetch the model as part of the runtime install toggle.** Rejected for the same reason as in ADR-015:
  it ties a large download to the install, and Kokoro voices are fetched one at a time as they are first
  used.
- **Bundle the weights.** Rejected: hundreds of MB, far beyond what an add-on package can carry.

---

## ADR-030: Provider-level settings are an Omnia-level window, not a plugin tab; a settings category may carry actions

**Date**: 2026-12-03
**Status**: Accepted

### Context
Provider choice, keys, usage, the playground and the native runtimes lived inside Smart Notes'
Options modal ("Usage & Keys" and part of "Advanced"). Phrase Check already used the same
providers, and Voice Answer (speech-to-text) and Kokoro (TTS) do too. Configuring them meant opening
a feature the learner might not use; with Smart Notes switched off the controls were unreachable,
and every message elsewhere had to send users into another feature's settings.

### Decision
- The provider-level settings are one window, `gui/ai_settings/`. It is not a FeaturePlugin: no
  `@register`, no `enabled` key, nothing to tear down, and it works whatever is switched on.
- Its pure helpers live in `core/providers/accounts.py` (Keys card specs, key cards, defaults, usage
  join, central models, credit notes). Its controllers take an `AiSettingsContext`, which
  `SmartNotesContext` extends. A feature that pins models (Smart Notes' `models_in_use`) adds rows on
  top of `accounts.central_models`; the window reads Smart Notes' rules lazily, with a fallback to the
  central defaults, so it never fails to open.
- A settings category may carry its own actions: `settings_html.CATEGORY_ACTIONS` maps a group name
  to `(op, label, style)` buttons, drawn on that category's header and answered by
  `SettingsDialog.HANDLERS`. The AI category's "AI settings" is the first.
- A feature keeps a link where the controls were: Smart Notes opens the window on a subtab (deferred
  off the bridge callback) and, when it closes, pushes the rebuilt catalog through
  `window.__snCatalogRefreshed`.

### Rationale
Shared configuration belongs with what shares it: one place to edit providers, reachable from the
category its features live in, with no feature-to-feature dependency (ADR-019's spirit). Putting the
button on the category rather than the landing header keeps the header for actions that belong to the
whole add-on (Sync), and keeps the grid a list of features you switch on.

### Consequences
- (+) Every AI feature, present and future, sends users to one path: Tools → Omnia → AI →
  AI settings → 🔑 Keys / Native runtimes.
- (+) No config key, file or synced value changed (ADR-010/022 untouched).
- (−) The window's page copies a few of Smart Notes' JS helpers and base CSS (marked `ponytail:`);
  extract a shared fragment when a third page needs them.
- (−) The usage table only knows Smart Notes' pinned models; another feature's picks show up through
  recorded usage until features publish them (a `core.services` capability, ADR-019).
- (−) The `window.__sn*` hook names outlive their origin.
- (−) The playground runs through Smart Notes' generation engine (a gui-level import, lazily,
  with an error boundary); a provider-level one-shot on ProviderHub would remove it.

### Alternatives considered
- **Keep the tab in Smart Notes and link to it from other features.** Rejected: unreachable with
  Smart Notes off, and every new AI feature would depend on Smart Notes' UI.
- **Make it a FeaturePlugin ("AI providers").** Rejected: there is nothing to switch on, and an off
  switch that hides every AI feature's configuration is a trap.
- **Put the button on the landing header beside Sync.** Rejected: the header is for actions that
  belong to the whole add-on; this one belongs to the AI category.

---

## ADR-031: A plugin's user guide is its docs/guidance page, shipped as guidance/

**Date**: 2026-12-03
**Status**: Accepted

### Context
Only the Sample Library had an in-app, bilingual guide. Every other feature explained itself through
a hover popover on its settings card, or through a `docs/guidance` page the learner had to find on
GitHub. The learner asked for a short "how to use" line on every card and a Details window with the
full guide and examples, in English and Vietnamese, like the sample study guides.

### Decision
- A feature's user guide is the folder `docs/guidance/<slug>/` in the repository, shipped beside the
  package as `guidance/` (by the build zip and the dev-install link). English `README.md` is the
  source; `README.vi.md` is its translation, and a missing translation falls back to English.
- A plugin names its guide with `FeaturePlugin.guide = "<slug>"` and gives a one-line, plain-text
  `FeaturePlugin.usage`, both declared on the class (ADR-027 style). The card shows the usage line, and
  a Details button only when the guide ships.
- Details opens a non-modal `GuideDialog`; the Sample Library draws its guides with the same
  `GuideView`. The pure `GuideCatalog` decides every link: web links go to the browser, relative `.md`
  pages inside the root open in the same window, anything else (absolute paths, other schemes,
  anything leaving the root, symlinks included) goes nowhere.
- The reader's language is an Omnia-level `[guides] language` setting.

### Rationale
One source of truth: GitHub readers and the in-app window read the same files, and the existing
usage-only rule for `docs/guidance` already describes what an in-app guide should be. Markdown in a
`QTextBrowser` needs no webview and no new dependency, and the pages weigh tens of kilobytes.

### Consequences
- (+) A new feature gets a card line and a Details window by declaring two attributes and writing its
  guide; a registry-wide test can enforce both languages.
- (+) Guides for windows that are not plugins (AI settings, Sync) ship too, ready for a later Details link.
- (−) Guide pages must stay usage-only and link relatively, since they are now part of the add-on.
- (−) Three language preferences coexist (`guides.language`, `sample_library.guide_language`,
  `word_mastery.help_language`) until they are merged (a `ponytail:` note on `GuideLanguage`).
- (−) Heading anchors are not supported: a `#fragment` link opens the page at the top.

### Alternatives considered
- **Guide files inside each plugin package (`plugins/<id>/guide/{en,vi}.md`).** Rejected: it splits
  user docs across two homes and puts prose into the source-only package.
- **A separate root `guides/` folder.** Rejected: a second copy of `docs/guidance`.
- **Longer hover popovers instead of a window.** Rejected: a popover cannot hold steps, examples and a
  troubleshooting table, nor switch language.

---

## ADR-032: Every user-visible string carries its Vietnamese inline; one Omnia-level language

**Date**: 2026-12-03
**Status**: Accepted (supersedes ADR-031's "three language preferences coexist" consequence and
ADR-028's remark that translating `GraderStatus` would need a key-based variant)

### Context
Omnia's learners read English or Vietnamese. Until now only three windows spoke Vietnamese (the
guide window, the Sample Library guides, Memory Stages help), each with its own language key, while
the settings page, every plugin card and popover, the config forms, the Smart Notes / AI settings /
Sync / Cultivation pages, the reviewer overlays and every error stayed English. Translating
thousands of strings scattered over Python, Qt dialogs, HTML templates, page JavaScript and
reviewer-injected scripts needed one mechanism that every one of those surfaces could use, that a
test could check, and that did not slow down writing the next feature.

### Decision
1. **Pairs live next to the code that shows them**, never in a catalog. `core/i18n.py` (pure):
   - `Text(en, vi)` is a **`str` subclass**: it IS the English string (compare, hash, log, store,
     `json.dumps` all see English) and carries `.vi`. Anything defined at import time is a `Text`:
     plugin `description`/`usage`/`tooltip`, `Field(title=, description=)` (pydantic v1 keeps it),
     `choice_labels`, band labels, category styles, module tables. `Text.format` fills both halves,
     and a `Text` argument fills each half with its own language.
   - `t(en, vi, **params)` inside function bodies (eager); `tr(value)` at every render boundary;
     `message_of(exc)` where a UI shows an exception (raised with a `Text`, it still logs English).
   - Whole sentences with `{placeholders}`, never fragments glued with `+` or f-strings.
2. **One language, module-level state.** `i18n.language()` / `set_language()` is process-wide, set
   at bootstrap and by the switch — the `usage.set_default_recorder` shape — instead of a language
   threaded through every constructor. Pages bake it in when built (`gui/assets.with_i18n`:
   `window.__OMNIA_LANG`, the global `t()` and `applyStaticText()` over `data-vi*` attributes);
   reviewer scripts get strings resolved by Python as JSON.
3. **The setting is `[ui] language` in `features.toml`**, so it syncs with the collection.
   `UiLanguage.get()`: the stored value, else Vietnamese when any of the three legacy per-window
   keys (`guides.language`, `word_mastery.help_language`, `sample_library.guide_language`) says
   so, else Anki's own interface language, else English. The legacy keys are read, never written.
   The switch is EN | VI beside Sync on the settings header; the EN / VI buttons in the guide
   window, the Sample Library and Memory Stages are mirrors of it (`UiLanguage.choose`). A switch
   redraws the settings page and every open child window with a `relanguage()`; other windows
   follow on their next open, the reviewer on the next card.
4. **Tests hold the line.** `tests/i18n/i18n_collect.py` inventories every pair and every bare
   user-visible string (AST for Python sinks, regex for page JS, an HTML parser for templates,
   the live registry and schemas). `test_completeness` allows no bare string anywhere;
   `test_glossary` checks protected terms, placeholders, shortcuts, `→` paths, popover shape, the
   standard words (`STANDARD_VI`, mirrored by the CONVENTIONS table) and that one English reads as
   one Vietnamese everywhere. `# i18n: keep` / `// i18n: keep` / `<!-- i18n: keep -->` opts out
   one line, with a reason when it is not obvious.
5. **Never translated:** anything sent to a model (prompts, auto-smart instructions), op names,
   CSS classes, config keys, stored choice values, pydantic validation text, provider HTTP error
   bodies, Anki's own dialogs, log lines, and the clippers' loopback replies (the clipper speaks
   its own language). Long-form guides stay `README.vi.md` / `guide.vi.md` files (ADR-031) and
   Memory Stages help stays `help_en.py` / `help_vi.py`. Protected terms (plugin, provider and
   model names, Anki's buttons and nouns, the Memory Stages roles) stay English inside Vietnamese.

### Consequences
+ A new string is one line where it is used; the completeness test makes forgetting the
  Vietnamese a red build, not a review comment.
+ Nothing that stores, compares or logs strings changed: `Text` is the English `str`.
+ `GraderStatus` and every other core value object carry display text in both languages without
  keys (this replaces ADR-028's expectation of a key-based variant).
+ One synced setting replaces three per-window keys (this resolves ADR-031's coexisting
  preferences; the per-window `GuideLanguage` / `HelpLanguage` classes are gone).
- A third language would mean a second field on every pair, not a new file. Accepted: Omnia's
  audience is English and Vietnamese, and the pair can grow a mapping if that ever changes.
- `Text + str` silently loses the Vietnamese; only the convention and review catch it.
- Module-level language state is global; tests reset it per test (`tests/conftest.py`).

### Alternatives considered
- **gettext / `.po` catalogs.** Rejected: Anki offers add-ons no translation catalog of its own,
  `.po` files need a compile step and a key per string, and they cannot reach page JavaScript or
  pydantic fields without a second mechanism. Inline pairs are greppable and reviewed with the code.
- **Per-area JSON catalogs keyed by id.** Rejected: keys drift from the code that uses them, a
  removed string leaves a dead entry, and a sentence's placeholders live in two files.
- **Keeping per-window language keys.** Rejected: three switches that disagree is the bug this
  fixes; one synced setting is what the learner expects.

---

## ADR-033: A cued self-mark is a measured grade

**Date**: 2026-12-03
**Status**: Superseded by ADR-094 (the self-mark panel is gone; Memory Stages grades nothing)

### Context
Memory Stages' answer overlay now has a spoken mode (`answer_mode = "say"`). On a cued card the
learner says the whole answer from a hint that hides its key phrases, presses "Show the missing
parts", unticks the phrases they did not say, and presses Done. The panel then reports
`omnia:word_mastery:score:<ticked>:<total>:<ms>:<card_id>` through the same template-score
seam a choice uses, and Memory Stages stages it as a `MeasuredEase`. Under ADR-023 a measured
grade makes Overdue Guard (a rule of thumb, `yields_to_measured`) step aside, and under
ADR-026 (c) the later of two measured graders wins (Memory Stages 110 over Voice Answer 105).
Those ADRs were written for evidence a program checks (a typed diff, a template's quiz, a
click on one of four options). A self-mark is the learner's own report, so whether it counts
as "measured" had to be decided, not assumed.

### Decision
A cued self-mark is staged as a measured grade, exactly like a template score: all parts
ticked → Good (Hard past `slow_answer_ms`, timed until "Show the missing parts"), some → Hard,
none → Again. Overdue Guard steps aside for it, and it outranks Voice Answer's coverage grade
for the same answer. It is drawn (and holds Auto Flip's question timer) only when no timer will
turn the question over (`auto_flip.runtime.flips_question(card)` false: Auto Flip off, paused,
off for the deck, or in Semi-auto); in Auto mode the cue is a plain hint and nothing is
measured. A spoken produce card ("say it, then show it") stays unmeasured.

### Rationale
The marks are itemised evidence about THIS answer: which listed phrases were recalled, out of
how many, against the answer shown right after. That is the information Hard/Again exist to
carry, and it is more specific than a button pressed after reading the model answer. Overdue
Guard's cap exists to stop a lateness-blind Good from overstating recall; a learner who unticks
the phrases they missed has already stated recall, so capping it again would overwrite evidence
with a guess (the failure ADR-023 fixed). Voice Answer counts phrases in a transcript and cannot
tell a paraphrase the learner judged equivalent; the learner's own item-by-item judgment is the
better-informed of the two, which is ADR-026 (c)'s rule.

### Consequences
- (+) Spoken cued reviews reach FSRS as Again/Hard/Good from per-phrase evidence, including after
  a break, instead of Auto Flip's unconditional Good.
- (+) No new seam: the score op, `TemplateScore`, `ScoreGrader` and the ease pipeline are reused.
- (−) The measurement is self-reported: a learner who ticks everything gets Good. Mitigated by
  the guide (be honest; a phrase said by half is missed) and by the cap at Good (never Easy).
- (−) Semi-auto users get it, Auto-mode users do not; the behaviour depends on another plugin's
  runtime, asked by name (ADR-019) with a fallback to `grades()` for an older Auto Flip.

### Alternatives considered
- **Treat the self-mark as unmeasured** (a plain button press): rejected — Overdue Guard would cap
  an honest "all phrases said" to Hard after every break, and an honest "none" could be raised by
  nothing but would lose its per-phrase basis.
- **Mark only, never grade** (show the result, let the learner press a button): rejected — it
  asks for the same judgment twice and Auto Flip's Good would override it on the answer side.
- **Grade from Voice Answer's transcript instead**: optional already (coverage grading); it needs
  a speech runtime and misses paraphrases, so it cannot be the default.

---

## ADR-034: A feature declares its AI needs; core resolves a synced per-feature choice ahead of Omnia's default

**Date**: 2026-12-03
**Status**: Accepted — applies ADR-024 (translate on read) to two plugins' own model settings

### Context
Smart Notes, Phrase Check and Voice Answer all reach the same providers, and until now one global
default per kind (`[llm]`, `[stt]` in `providers.toml`) decided for all of them. The learner wants
a feature to have its own: a cheap model for Phrase Check's short, frequent corrections, a stronger
one for Smart Notes, a cloud speech service for Voice Answer only. Two features had already grown
their own knob, each with its own meaning: Phrase Check's `model` (a model id on whichever provider
Omnia was set to) and Voice Answer's `speech_provider` + `local_model` (a provider, else the
machine's; a size only for the local engine). A third AI feature would have grown a third.

### Decision
1. **A plugin declares, core resolves.** `FeaturePlugin.ai_needs` is a tuple of
   `AINeed(kind, purpose)` (`core/ai_presets.py`), kinds `text`, `image`, `stt`. A plugin never
   reads a preset itself: its `ctx.providers` is `ProviderHub.for_plugin(plugin_id)`, a view that
   shares the hub's settings, HTTP client, usage recorder and one `ProviderCache`, and whose calls
   resolve the plugin's choice — `llm()` the text one, `image_llm()` the image one, `stt()` the
   stt one.
2. **Order.** A caller's pin wins as a PAIR (a Smart Notes field pinned to a provider keeps that
   provider's own model); else the plugin's stored choice; else its older setting, translated;
   else Omnia's default — exactly the fall-through every call had before. A stored blank choice
   ("Omnia's default", picked on purpose) beats the older setting by presence.
3. **Storage.** One core-owned section of `features.toml`, `[ai_presets]` =
   `{plugin_id: {kind: {provider, model}}}`, synced with the collection. Not typed on
   `OmniaConfig`: read raw and parsed tolerantly (`AIPreset.from_raw` skips what it cannot read),
   written by merging onto the stored map (`AIPresetBook.with_choice`), so another device's
   plugins, kinds and keys survive (ADR-010, ADR-027). `ConfigRepository.set_ai_choice` refuses a
   plugin or kind nothing would read.
4. **Older settings are translated on read, never rewritten** (ADR-024).
   `FeaturePlugin.legacy_ai_choices(section, active)` turns the plugin's raw section into choices:
   Phrase Check's `model` becomes that model on Omnia's text provider; Voice Answer's two fields go
   through the same table `speech_request` applied. The fields stay on the models for older builds
   and leave the generic forms. A hook that raises is logged and ignored.
5. **What stays out.** Hardware (`[stt.faster_whisper].device`, compute type) stays per provider
   per machine: two features asking a single-process runtime for two devices would reload its
   model between them. No `sound` kind (Smart Notes' inherited voice is the per-language
   Auto-detect map) and no `embedding` kind yet.
6. **A missing provider is an error, never a fallback.** A choice naming a provider this machine
   has no key or endpoint for fails with the provider's own message, as a pinned field always did.
7. **The window.** AI settings gains a **Per feature** subtab (one card per feature with
   `ai_needs`, built by `accounts.feature_preset_cards`) and a **Speech recognition** subtab for
   Omnia's `[stt]` default, which had no picker. The AI settings playground stays unscoped: it
   tests Omnia's default. Smart Notes' own windows build a hub scoped to it.

### Rationale
- **Declare, don't configure per plugin.** The choice is the same decision in every feature, so
  it gets one mechanism, one storage and one screen; a feature adds one class attribute and gets
  its card. The resolution lives where providers are built, so no feature can forget a step.
- **Synced, while keys stay local.** Which model a feature should use is the learner's intent and
  follows them; a key is a secret of one machine. The price is a computer without that key (see
  Consequences), which the guide names.
- **A view per plugin over one cache.** The views resolve differently but build identical
  providers for identical requests; one cache keeps one warm token source per provider.

### Consequences
- (+) A new AI feature declares `ai_needs`, calls `ctx.providers`, and appears under Per feature.
- (+) Every older per-feature setting keeps working on every device, and shows as the starting
  choice; nothing is written to the collection without the learner's click.
- (−) A computer without the key for a synced choice fails there until the key is added or the
  row is set back to Omnia's default (the guide's troubleshooting table says so).
- (−) Phrase Check keys its cache on `provider/model` once a provider is named. An older `model`
  setting translates onto Omnia's provider, so a miss on that key also reads (never writes) the
  bare-model key every answer was remembered under before; with no provider named the key is
  unchanged.
- (−) An older build ignores `[ai_presets]`: on it, a feature follows its old field or Omnia's
  default until the device upgrades. An older build's form can still edit the old fields; a
  stored choice outranks them on a newer build.
- (−) The usage table still lists only Omnia's defaults and Smart Notes' pinned models; a model
  chosen under Per feature appears there once it has been called.

### Alternatives considered
- **Keep a model field per plugin.** Rejected: three spellings of one decision, each with its own
  fall-through, and no single place to see what a feature will reach.
- **Store the choices in `providers.toml`.** Rejected: per machine, so a learner would set every
  feature on every computer; the per-machine part (keys, hardware) already lives there.
- **Migrate the old fields into `[ai_presets]` on load.** Rejected: a write to the synced
  collection nobody asked for, raced by older devices that keep writing the old fields
  (ADR-022's reasoning); translating on read gets the same result with no write.
- **A typed `ai_presets` model on `OmniaConfig`.** Rejected: core's config model would have to
  know plugin ids, and a rebuilt map would drop another device's entries; raw-and-merge is the
  shape ADR-027 already settled for cross-owner data.
- **One cache per view.** Rejected: duplicate token sources and duplicate warm-ups for the same
  provider.

---

## ADR-035: An always-on plugin may replace its old switch with a setting

**Date**: 2026-12-03
**Status**: Accepted (refines ADR-027; numbered after ADR-033/034, which land first)

### Context
Grading Status (the reviewer label saying which features will grade the card) was a plugin card with an
on/off switch in the Grading category. It is an explanation of the ease pipeline, not a feature to switch
on, so the learner asked for it to be a settings entry — a "Grading status" button on the Grading category
header, like the AI category's settings button (ADR-030) — with the label always available. People who had
switched it off must not suddenly see it, and no stored key may be renamed or rewritten (ADR-010/022).

### Decision
- `FeaturePlugin.switch_setting: str = ""` names the bool setting that replaced an always-on plugin's old
  switch. Grading Status sets `always_on = True` and `switch_setting = "show_label"` (a new field, default
  true).
- `ConfigRepository.feature_settings` resolves it on read: while `show_label` is not stored, its value
  comes from the old stored `enabled` flag; with no stored flag the model default applies. Nothing is
  written — the old flag stays untouched, and the new setting is stored only when the learner saves it.
  The plugin and the settings panel both read through `feature_settings`, so they cannot disagree.
- The plugin's settings open from a `CATEGORY_ACTIONS["Grading"]` button ("Grading status"), which returns
  the same config panel Configure… opens; the Grading tile counts only its real features.

### Rationale
Resolving in the config read keeps the migration in one place, needs no write (so a synced collection is
never changed behind the learner's back), and works for any future plugin that becomes always-on.

### Consequences
- (+) Grading Status no longer competes with real features in the grid; its settings are one click away.
- (+) A learner who had it off keeps it hidden; nothing stored changes until they save.
- (−) Until "Show the label" is saved once, a device still running an older Omnia that toggles the old
  switch changes this device's label too (the old flag is the fallback).
- (−) The plugin's tooltip is no longer shown anywhere (it has no card); kept for its Details guide text.

### Alternatives considered
- **Rewrite the old flag into the new setting on first run**: rejected — an automatic write to synced data
  (ADR-022) and it loses the old value an older device still reads.
- **Keep the plugin card and just add the category button**: rejected — two ways to reach one thing, and a
  switch the learner said should not exist.

---

## ADR-036: A sample is one generated Markdown document, read strictly and written byte-exact

**Date**: 2026-12-03
**Status**: Accepted (changes the sample folder layout ADR-027's cross-plugin writes start from;
the manifest's raw `word_mastery` block is carried unchanged)

### Context
A sample shipped as `manifest.json`, `note_type.json` (every card template and the whole
stylesheet escaped into JSON strings), `smart_notes.json` and one `tools/<slug>.py` per user
tool. A template change reviewed as a one-line JSON diff of `\n`-escaped HTML, and the parts
that describe one note type lived in up to eight files. The learner asked for one readable file
per sample that gathers its scripts, with large data kept apart.

### Decision
- `samples/<id>/sample.md` holds, in a fixed order: `# <title>` (not read back), `## Manifest`
  (a `json manifest` block), optionally `## Note type` (a `json note-type` block: the shape
  minus templates and CSS, unknown keys kept) with `## Card templates` (`### <name>` +
  `html front` / `html back` blocks, card order) and `## Styling` (`css`), and optionally
  `## Tools` (`### <slug>` + `python`, sorted). `smart_notes.json` (data, named by the manifest)
  and the guides stay separate files.
- `plugins/sample_library/document.py` (`SampleDocument`, pure, stdlib only) is the one reader
  and writer. Read strictly: outside a block only blank lines, `#`–`###` headings and fence
  openers; anything else is an error naming its line. Written byte-exact: the fence is one
  backtick more than the longest run in the body (at least three), a body is written line for
  line, line ends are `\n`; the writer refuses what it could not read back (a carriage return, a
  template name a heading cannot carry, a template key beyond name/front/back, a non-slug tool
  name, a manifest holding a key a section carries).
- The manifest block never holds `note_type` or `tools` (`SampleDocument.DERIVED_KEYS`); the
  catalog validates `manifest_data()` (the block plus the Tools slugs). Unknown manifest keys and
  the `word_mastery` block pass through verbatim (ADR-010, ADR-027).
- The legacy layout is dropped, not read: the catalog lists a folder only when it holds
  `sample.md`. Both shipped samples were converted in the same change (a golden test in the
  converting commit proved the documents equal the old files' raw dicts); their versions were
  not bumped, as nothing a user installs changed.
- `.gitattributes`: `samples/** -text`, so no checkout converts line ends.

### Rationale
- Generated, strict and byte-exact is what keeps the exporter's promise that re-exporting an
  unchanged note type leaves `git diff` empty. A note someone types between two blocks would
  vanish on the next export, so it is refused at read time instead of skipped.
- Markdown with fenced blocks renders with syntax highlighting where the code is reviewed and
  diffs line by line; JSON blocks keep a machine-checked manifest without a new dependency.
- One reader for one format: a fallback for the old layout would be a second code path for two
  samples converted in the same change.

### Consequences
- (+) A template, the CSS or a tool reads and diffs as itself; a sample is one file to review.
- (+) No new dependency; the format is pinned by unit tests, and a canonical test holds every
  shipped `sample.md` to what the writer writes.
- (−) The file must stay canonical: a hand edit the writer would format differently fails that
  test (re-render it through `SampleDocument`, or re-export).
- (−) Anything that read `manifest.json`, `note_type.json` or `tools/` directly must switch to
  `SampleDocument.read(...)`.
- (−) A body cannot hold a carriage return.

### Alternatives considered
- **Pretty-printed JSON**: still escaped HTML, no highlighting, no line diff of a template.
- **YAML front matter + Markdown**: needs a vendored YAML parser, and YAML's implicit typing can
  change values (`no` reads as false).
- **One file per template (`templates/<name>.front.html`…)**: readable, but multiplies files
  where the request was to gather them.
- **Lenient parsing that skips prose**: loses text silently on the next export.
- **Keeping a reader for the old layout**: dead code once both samples are converted.

---

## ADR-037: Corner widgets in the reviewer share one placement (core/reviewer/corner.py)

**Date**: 2026-12-04
**Status**: Accepted

### Context
Grading Status' label and Conversation View's 💬 button both float in a corner of the reviewer's card
webview. Each restated the same placement in its own stylesheet: 44px down at the top (below Anki's flag
and mark star), 72px from the right at bottom right (clear of Auto Flip's ring), and upward stacking at
the bottom. A change to Anki's chrome or to another corner occupant would have to be made in every copy,
and plugins may not import each other (ADR-019).

### Decision
- `core/reviewer/corner.py` owns the corner widgets' shared rules: `CORNERS`, `CORNER_LABELS`,
  `normalize_corner(value, default)` and `corner_css(selector, modifier)`. The last generates
  `position: fixed; display: flex` plus one rule per corner class `<modifier><corner>` (offsets,
  flex-direction, align-items).
- A corner widget puts `corner_css(...)` at the start of its own sheet, which keeps only its look and no
  offsets. Its script sets the class `<modifier><normalized corner>`.
- The docstring lists what else lives in each corner (Anki's flag and star at the top, Auto Flip's ring
  at bottom right, Voice Answer's microphone at bottom left).
- The reviewer's two sides get the same treatment in `core/reviewer/side.py` (`QUESTION`, `ANSWER`,
  `SIDES`, `normalize_side`; an unknown side reads as the question side, which hides more).

### Consequences
- (+) One place to move every corner widget; a third widget gets the same corners, words and offsets.
- (+) Stored corner values and the reading of an unknown one (ADR-024) are shared.
- (−) Two widgets set to the same corner still overlap; the guides tell learners to keep them apart.

### Alternatives considered
- **A shared stylesheet injected once**: rejected, because the web injector injects per plugin, and a
  sheet owned by nobody would outlive the widget that needed it.
- **Keep the offsets in each sheet**: rejected, because that copy is exactly what drifted.

---

## ADR-038: Reviewer widgets: Anki's bottom bar and card slots

**Date**: 2026-12-04
**Status**: Accepted
**Amends**: ADR-037. No widget lives in a corner by default any more, and Voice Answer's
microphone no longer sits at bottom left. The corners and `corner_css` stay, for a learner who
picks one and as the card slot's fallback.

### Context
Three reviewer widgets floated in corners of the card webview (ADR-037): Grading Status' label,
Voice Answer's 🎤 and Conversation View's 💬. A corner widget covers the card it sits on, and
three of them compete for four corners. Anki's own bottom bar has room right after its Edit
button. It is a separate webview (`mw.reviewer.bottom.web`, shared with the deck browser and the
overview), built once per review session; per card Anki replaces only its `#middle` cell. It is
only as tall as its buttons, so anything opened from it is clipped. The 💬 belongs to one kind of
card (interview threads) whose template has a row of chips it can sit in.

One other widget already lives in that webview: Display Interval's `interval: <X>` label. It
stays outside this seam. It is a non-interactive label (no click, hover or panel), shown on the
answer side only and fixed to the top right of the bar, away from Edit. It has nothing to order,
route or open, and it never competes for the room after Edit.

### Decision
- **`core/reviewer/bottom_bar/`** is a seam, handed to every plugin as `ctx.bar` (`BottomBar`).
  - A plugin declares a `BarButton(order, click_op | panel)` on enable. It pushes a `ButtonLook`
    (icon, label, tip, state) whenever the look changes, and removes the button on disable.
  - The seam keeps one row right after Edit and redraws it after Anki rebuilds the bar (checked
    on every show).
  - The row is positioned absolutely at its in-flow spot, so it takes no width from the bar's
    table and the answer buttons never move.
  - Taking no width also means nothing in the table keeps the row off the answer buttons, so
    `bar.js` measures. The row's room is the left edge of the first button in `#middle` (Show
    Answer, or Again), minus the row's own left edge, minus 8px. It is fitted again after every
    draw, on resize, and from a `MutationObserver` on `#middle`, which Anki swaps per side. As
    the room shrinks, labels are cut with an ellipsis (no icon is squashed); then the row shows
    icons only, with narrower padding; then the last buttons are left out whole. The row is
    clipped as a backstop. Each button also takes Edit's height.
  - Nothing is evaluated outside the review screen.
- **The order is fixed** by each button's key: **10 Voice Answer 🎤, 20 Grading Status ⚖**. The
  row reads `Edit 🎤 ⚖`, or `Edit ⚖` with Voice Answer off. Equal keys sort by plugin id.
- **Popovers render in the card webview.** A panel button's panel is the plugin's own element in
  the card webview, marked `data-omnia-panel="<id>"`. The plugin's sheet starts with
  `POPOVER_CSS`, which keeps the panel hidden until it is opened. The popover opens it above the
  bar at the button's left edge, on hover ("peek") or click ("pin"). That edge travels as a
  fraction of the bar's width (`at`, clamped to 0..1) and is placed at that fraction of the card
  webview's width: both webviews span the window, but only the card webview zooms (View → Zoom
  In), so a pixel count would miss. The popover closes on Esc in either webview (in the bar, only
  after a click pinned something), on a click outside it, and on the next card, and closing
  everything drops every pin. A button without a panel shows its tip there too, never a native
  tooltip below the bar. The tip of a panel button is its accessible name.
- **Routing.** A click on a click button sends the plugin's own `omnia:<plugin>:<op>` through the
  web injector's router, with Anki's `ReviewerBottomBar` as the context
  (`anki_compat.is_reviewer_bottom_bar`). Hover, leave, pin and close are the seam's own messages
  under the router namespace `bottom_bar`, accepted only from the live reviewer's bar. The
  registry refuses `bottom_bar` as a plugin id (`RESERVED_IDS`), so no plugin can share or
  remove the seam's handlers.
- **`core/reviewer/card_slot.py`: the slot contract.** A template keeps a place with
  `<span class="omnia-slot" data-omnia="<plugin id>"></span>`. The widget's script prepends
  `SLOT_JS`, which mounts the widget there. A `MutationObserver` on all of `#qa` mounts it again
  whenever Anki replaces `#qa` (asynchronously, sometimes after Omnia's show-time scripts) or a
  template rebuilds the row its slot is in. Once nothing is placed, the library removes itself.
- **The corner fallback.** A slotted widget on a card without a slot goes to the top LEFT
  corner, through ADR-037's `corner_css`. Top right is where many synced configs keep Grading
  Status' label (a stored corner wins over the new default), and the two must not overlap.
- **Settings.** `Placements(home, label)` (`core/reviewer/placement.py`) offers each widget its
  home first, then the
  four corners, under each plugin's existing `position` key (a new key for Voice Answer):
  - Grading Status and Voice Answer: `bottom_bar`, the default (`BAR_PLACEMENTS`).
  - Conversation View: `card_slot`, the default (`SLOT_PLACEMENTS`).

  An unknown value reads as the home (ADR-024). A stored corner is kept and draws in that corner.
- The Interview Speaking sample (1.1.0) ends every `.iv-top` row with Conversation View's slot.

### Consequences
- (+) No widget covers the card by default. The bar buttons take Anki's own button look in light
  and dark mode, and their order is the same whichever plugins are on.
- (+) A future bar widget is one `BarButton`, one order key and its looks. A future slotted
  widget is one `CardSlot` and a template element.
- (+) The bar and the slot are core seams. Plugins still never import each other (ADR-019).
- (−) A corner stored by an earlier build (a saved form, or a config seeded from the example) is
  kept. That learner has to pick the bar or the slot once; the guides say so.
- (−) In a narrow window the row gives way to Anki's buttons: first the labels are cut, then only
  the icons show, then buttons are left out. Below about 580px Anki hides the Edit cell itself,
  and "Hide bottom bar during review" hides the whole bar until it is hovered. The guides say so
  and point to a corner.
- (−) Measuring the room costs a layout read per draw, per resize and per swap of `#middle`.
- (−) The panel and its button live in two webviews, so a hover is a `pycmd` round trip.
  Pointer movement inside the panel is not hover on the button: hover only peeks, and a click
  pins.

### Alternatives considered
- **Draw the panels inside the bottom webview**: rejected, because that webview is only as tall
  as its buttons and clips them.
- **Let the bar's row take its width in the table**: rejected, because every label change moved
  the answer buttons in `#middle`.
- **A fixed CSS cap on the row's width** (`calc(50vw - 280px)`): rejected after it was measured.
  It ignored where the row starts (after Edit), and ran up to 49px under Again below 1400px.
- **Use each plugin's own pycmd namespace for hover and pin**: rejected. The seam would register
  handlers in namespaces the plugins tear down, and each would need its own removal.
- **Put the 💬 in the bar too**: rejected. It belongs to the thread card's own content, beside the
  chips that say what the card is, and a bar button would be on every card.

---

## ADR-039: User tools import a frozen surface of Omnia; those module paths never move

**Date**: 2026-12-04
**Status**: Accepted (an exception to CONVENTIONS "Package structure": moves need no shims,
except on this surface)

### Context
CONVENTIONS "Package structure" lets a module move with `git mv` and no re-export shim,
because an add-on's internal modules have no importers outside the add-on. A package
restructure is about to move many modules into responsibility-named subpackages on that rule.

Smart Notes user tools (ADR-012, ADR-013) break the premise. A user tool is a Python module
Omnia loads from outside its package, and it imports Omnia by dotted path:
- the learner's own tools in `user_files/tools/*.py`, written once and never rewritten by an
  upgrade;
- the tools a sample ships in its `## Tools` section (`samples/ankivocabulary/sample.md`,
  ADR-036). The install record keeps a fingerprint of each tool's text, so an edit to that text
  reads as a new tool;
- tools carried by Smart Notes transfer bundles, possibly to a machine on another Omnia version;
- the example the tool author gives the model (`authoring/tool_author.py`), which teaches it
  which imports to write.

`ImportGuard.ALLOWED_MODULES` admits only these Omnia prefixes. If a move renamed one of the
modules, every saved tool importing it would fail to load on the learner's machine, with an
`ImportError` in code the learner did not write.

### Decision
- These module paths are a frozen import surface. They never move or rename, and every name a
  tool imports from them stays importable from the same path:
  - `omnia.core.config.base`
  - `omnia.core.audio`
  - `omnia.core.lang`, `omnia.core.lang.text`
  - `omnia.plugins.smart_notes.config`
  - `omnia.plugins.smart_notes.engine`, and under it `.generators`, `.rules`,
    `.interpolation`, `.markdown`, `.tools`, `.tools.base`, `.tools.registry`,
    `.tools.pipeline`
- A restructure may move modules around them. A package on the list keeps re-exporting what
  tools import from it, and a module on the list stays a module.
- A move never edits a tool's imports inside `samples/*/sample.md`.
- An architecture test resolves the surface: the `omnia.*` entries of
  `ImportGuard.ALLOWED_MODULES`, the tool author's example, and the `python` blocks of every
  `samples/*/sample.md`. A move that breaks one fails CI.
- A new path joins the surface by amending this ADR. Removing one breaks learners' tools and
  needs its own ADR.

### Rationale
The learner's tools are the one outside importer the add-on has, and they cannot be migrated:
they live in `user_files/`, in other machines' bundles and in sample text whose fingerprint
must not change. A small frozen list is cheaper than shims scattered over every move, and it
leaves the rest of the restructure mechanical.

### Consequences
- (+) Saved, shipped and transferred tools keep loading across the restructure and after it.
- (+) The rest of the package can move by the mechanical rule, with no shims.
- (−) `engine/` can grow subpackages, but the listed modules stay where they are, even where a
  layout would otherwise move them.
- (−) The surface is part of the public contract: a change to a listed module's public names is
  reviewed as a breaking change.

### Alternatives considered
- **Re-export shims at the old paths after each move**: rejected. They spread compatibility code
  over many internal modules, and they are easy to delete by accident in a later move.
- **Rewrite the imports of saved tools on upgrade**: rejected. It edits the learner's own files
  and changes the fingerprinted text of installed sample tools.
- **Narrow `ImportGuard.ALLOWED_MODULES` to one facade module**: rejected for now. Tools already
  saved import the current paths, so the facade would need these paths frozen anyway.

---

## ADR-042: Settings controls are declared by the schema; a shortcut is recorded by Qt

**Date**: 2026-12-04
**Status**: Accepted (numbered in the settings plan's order: ADR-040 and ADR-041 land after it)

### Context
The settings page draws a feature's options from its Pydantic model: the field's type picks the
control (a switch for a `bool`, a slider for a bounded number, a dropdown for offered choices).
A type cannot say what a value MEANS. Eight shortcuts (Audio Speed's seven, Voice Answer's
record key) are `str`, so they were drawn as text boxes: a learner had to know Qt's spelling, a
typo bound an empty or odd key sequence without a word, and nothing was checked when it was
saved. The same gap covers decks, note types and fields, which are also `str`.

Recording a shortcut on the page itself does not work either. Qt matches a shortcut through its
own key mapping, per platform and per keyboard layout: in Qt's portable text, `Ctrl` is ⌘ on
macOS and `Meta` is Control, and a shifted punctuation key arrives as the character it produces
on that layout. A browser key event knows none of that.

### Decision
- A field says what it holds with `Field(..., renders_as="<kind>")`, read by
  `core/config/schema.py` like `bands` and `choice_labels`. `renders_as` takes a kind name or an
  `Enum` whose value is one; a value that is not a kind leaves the inferred kind (Note
  Maintenance's own `OptionKind` values, which its panel draws itself). The kinds grow as the
  controls do: `shortcut` now; deck, note type and field pickers next.
- Stored types never change. Every such kind is a `str` in the model and in the synced section,
  so an older build reads the value exactly as before (ADR-010).
- What only the host knows is supplied by the host, never read by `core`: the settings dialog
  passes `describe_shortcut` (and, for the pickers, the collection's names) into the pure
  `panel_payload`.
- A shortcut is recorded by Qt. The page's control shows the keys as this platform writes them
  (`⇧⌘R` on macOS) and its Record…/Change… button sends `capture-shortcut`; the dialog opens
  `ShortcutCaptureDialog` (`gui/settings/controls/shortcut_capture.py`) on a 0 ms timer, like
  every window opened from the page, and answers through `window.omniaSettings.setShortcut`.
  The dialog's `QKeySequenceEdit` keeps one chord and stores
  `QKeySequence.toString(PortableText)`, the format shortcuts were always stored in. Esc alone
  cancels, Backspace or Delete alone clears; `""` is unbound, as both plugins already read it.
- A clash is warned about, never refused: another main-window action that holds the keys
  (`anki_compat.shortcut_already_taken`, skipped when the keys are unchanged) and another
  shortcut on the same panel are named under the control. Voice Answer still refuses a clash
  with a reviewer key when it binds, as before.
- Nothing is saved by recording: the panel's Save writes the section, and a shortcut that was
  not re-recorded goes back exactly as stored.
- A guard test keeps it true: every generic-form field whose key contains `shortcut` has the
  `shortcut` kind.

### Rationale
The model is already the one place a feature declares its options; saying what a value means
there keeps the page, the Qt form and any later host in step, with no table to keep in sync.
Recording through `QKeySequenceEdit` stores exactly what Qt will match on this computer, which
no amount of JavaScript key mapping could promise across platforms and layouts.

### Consequences
- (+) No shortcut is typed any more; what is stored is what Qt will bind.
- (+) Stored values and their format are unchanged; older builds read them as before.
- (+) The pickers that follow (deck, note type, field) reuse the same declaration and the same
  host-supplied-data rule.
- (−) Recording opens a small native modal over the webview page: one extra window, styled by
  Anki's palette rather than the page's.
- (−) A recorded combination is what Qt saw on THIS computer and layout. On another layout it
  may mean another key; the learner can re-record it there.
- (−) Only main-window `QAction` holders are detectable; a key held through the reviewer's own
  shortcut list is still caught only when Voice Answer binds.

### Alternatives considered
- **Record keys in the page with JavaScript**: rejected. It would re-implement Qt's key mapping
  per platform and per layout, and get the macOS modifiers and shifted punctuation wrong.
- **A typed text box with validation on save**: rejected. It still asks the learner for Qt's
  spelling, and a well-formed but unintended sequence passes any validation.
- **A new stored type for shortcuts (a list of keys, a structured object)**: rejected. An older
  build's `str` field would refuse it and switch the feature off (ADR-010).

---

## ADR-041: Settings that are not features are tabs of their category's settings window

**Date**: 2026-12-04
**Status**: Accepted (generalises ADR-035; numbered in the settings plan's order, so it follows
ADR-042 in this file)

### Context
ADR-035 turned Grading Status into an always-on plugin whose old switch became a setting, opened
by a one-off "Grading status" button on the Grading category. Display Interval was still a
Reviewing card with an on/off switch, although it is a way of showing the grade, not a feature to
choose; it has no business beside Auto Flip or Audio Speed. The rule now is: a plugin is a
feature that applies to every note type and is switched on; a setting is not. The settings page
had no place for more than one such setting, and a button per setting would not scale.

### Decision
- `FeaturePlugin.settings_section = True` marks an `always_on` plugin, with a `config_model` and a
  `switch_setting`, as a setting of its `group`. Grading Status and Display Interval are the first;
  Display Interval moves to the Grading group and its old switch becomes `show_interval`.
- `CategorySettings` (`gui/settings/category_window/sections.py`) derives, from the registry alone,
  which categories have settings and their tabs (ordered as cards are). The page derives a
  **Settings** button for each such category (`CATEGORY_SETTINGS_ACTION`, op `category-settings`,
  the category in `data-for`); the old `grading-status` op is gone (an op is not persisted).
- The button opens **a separate window**, `CategorySettingsDialog`, modal like the AI "Settings"
  window (ADR-030): one tab per setting, each drawn by the settings page's own form script
  (`FORM_JS_PARTS`: the controls, the rows, `buildForm`) on the settings page's sheet, so a tab
  reads exactly as the panel did. More tabs come by marking more plugins; the window needs no edit.
- **Save** sends only the tabs that changed (`save-sections`). Every sent section is validated
  before any is written (`section_rejects`), then each is written and its plugin re-applied; an
  error names its tab.
- The migration is ADR-035's: `ConfigRepository.feature_settings` reads the old stored
  `[plugins.<id>] enabled` as the `switch_setting` until that is saved, and nothing writes the old
  flag. Display Interval's `show_interval` defaults to off, as the card did: whoever had it on keeps
  the label, whoever never turned it on does not get it.

### Rationale
A setting is reached where the features it serves are (the category), without pretending to be
one of them in the grid. A window with tabs is the shape the AI "Settings" window already taught,
and it grows by a tab per setting instead of a button per setting. Reusing the page's form script
keeps one renderer for declared fields, so a tab and a panel cannot drift apart.

### Consequences
- (+) The Reviewing category loses a card that was not a feature; Grading's header gets one
  Settings button for every setting it has, present and future.
- (+) No stored key changes, and nothing is written until the learner saves a tab (ADR-010).
- (−) Until "Show the interval" is saved once, an older Omnia toggling Display Interval's card on
  another device changes this device's label too (ADR-035's consequence, now for two settings).
- (−) A learner who looked for Display Interval under Reviewing has to learn its new place; the
  guides say where.
- (−) The window answers no `capture-shortcut`; a section with a shortcut field needs that op
  first (a test refuses one until then).

### Alternatives considered
- **An in-page pane on the settings page** (the earlier plan and the UI design): rejected by the
  maintainer for a separate window like the AI "Settings" one.
- **Keep Display Interval a card**: rejected; it is not a feature one chooses, and a card for it
  sits among features that are.
- **One button per setting on the category header**: rejected; it does not scale, and the header is
  for the category's few shared windows.

---

## ADR-040: A feature made for one sample's note type is a sample feature, hosted by the Sample Library

**Date**: 2026-12-04
**Status**: Accepted (numbered in the settings plan's order, so it follows ADR-041 in this file)

### Context
A plugin is a feature that applies to every note type and is switched on. Conversation View was a
plugin, but it only ever served the Interview Speaking sample's interview threads: its defaults
named that note type's fields, and its button was drawn on any card with a `thread::` tag whatever
the note type. The Sample Library was a plugin too, with a card and a switch, although it is not a
feature one chooses: it is the library of note types Omnia designs. A feature that belongs to a
sample's note type needed a home that is neither a plugin card nor a global switch, and a way to
be used on another note type with that note type's own fields.

### Decision
- **Sample features** live in `plugins/sample_library/features/`: `SampleFeature` (`attach(ctx,
  scope)` / `detach(ctx)`, a feature-wide `config_model`, a per-note-type `note_type_model`, an
  optional `legacy_plugin_id`), a plugin-local registry (`@register_sample_feature`, the precedent
  of Note Maintenance's tasks) whose ids never collide with plugin ids, since both name a config
  section, a card slot and a `pycmd` namespace.
- **A sample's manifest declares them**: `"features": {"<id>": {"default_on": true, "note_type":
  {...entry defaults...}}}`. The catalog checks the shape; an id this build does not have is
  logged and not offered (the sample is still offered); a field name the sample's note type lacks
  is dropped and logged. `MANIFEST_VERSION` stays 1 and no sample version is bumped: nothing a
  learner installs changes, the declaration is read on every start.
- **Where a feature runs is decided per note type** by `FeatureScopeResolver` (pure): a stored
  entry's `enabled`; else, on a note type a sample declaring the feature is installed as (the
  install record's, else the sample's own name in the collection), the declaration's `default_on`
  unless the old `[plugins.<legacy id>] enabled` is stored `false`; else off. An entry's values
  layer the model defaults, the section's stored flat keys of the same names (the old global
  values), the declaration's `note_type`, then the stored entry. The reviewer (through
  `SampleFeatureHost`) and the library's tab read the same resolver.
- **The Sample Library is not a plugin to the learner**: it is `always_on` (no card, no switch; a
  stored `[plugins.sample_library] enabled` is kept and read by nothing), opened by a **Samples**
  button on the settings page (op `sample-library`), and the HOST of every sample feature: its
  enable starts them, its disable stops them, one failing feature leaves the others running. It
  restarts them (`ctx.reload_self`) after the library saves a feature's settings or installs a
  sample. It stays registered because the manager is the one place a `PluginContext` is built.
- **The library edits them** on a sample's **Note type features** tab: the note types the feature
  can run on (`NoteTypeMapEditor`, the native twin of the page's per-note-type map), each with its
  entry, and the settings shared by every note type. Save writes only what changed: an untouched
  row writes nothing (it keeps following the declaration and the old switch), an edited row writes
  its changes and `enabled`; the table is merged onto the stored one (`NoteTypeMap`).
- **Conversation View is the first** and keeps `thread_view` as its section, slot id and `pycmd`
  namespace. `[thread_view]` gains `note_types` (`{enabled, question_field, answer_field,
  fallback_field}`, values `Any`); the flat `question_field`/`answer_field`/`fallback_field` stay,
  read as the fields of a note type without an entry. Each note of a thread is read with its own
  note type's entry.
- **Config ownership**: `FeaturePlugin.config_sections()` names the sections a plugin owns (its own
  by default); the library adds its features', so Sync keeps offering `[thread_view]`.
  `ConfigRepository.stored_enabled` is public, for the switch of a plugin that is gone.

### Rationale
A feature made for one note type belongs with that note type, and the library already knows which
samples are installed and as which note types. Hosting the features in the library reuses the
seams (each feature draws through the web injector under its own id) and the plugin-local registry
pattern, and the per-note-type entry reuses the map control Voice Answer's settings introduced. The
old switch and the old flat keys are read, never rewritten, so a device still on the plugin build
keeps working (ADR-010).

### Consequences
- (+) Conversation View no longer draws on note types it was never meant for, can be turned on for
  any note type with that note type's own fields, and reads a thread that spans note types note by
  note.
- (+) No stored key is renamed or rewritten; an older Omnia keeps its global plugin and keeps the
  `note_types` map it does not read (PersistedModel).
- (−) A learner who tagged `thread::` on a note type of their own loses the button until they add
  that note type in the library; the guide says so.
- (−) A learner who had switched Conversation View off finds it off on Interview Speaking until
  they tick it there (deliberate: the old choice is kept).
- (−) Where a feature runs is resolved when the library starts; a note type renamed in Anki keeps
  its entry under the old name, shown as not in the collection, until it is added again.
- (−) The library is still a registered (always-on) plugin internally, so its class keeps the
  card-only attributes (tooltip, usage) that the registry-wide tests require.

### Alternatives considered
- **Keep Conversation View a plugin and filter by note type**: rejected; a plugin is for every note
  type, and its per-note-type settings would have no place on a card.
- **A core-hosted sample feature manager**: rejected; core would learn what a sample is.
- **Old switch on = on for every note type** (a legacy mode): rejected; it brings back the
  one-note-type problem this fixes.
- **The library as a window owned by no plugin**: rejected for now; its features need a
  `PluginContext` (the web injector, a reload), which only the plugin manager builds.

---

## ADR-043: A per-note-type setting resolves entry → stored global → the card → the old default

**Date**: 2026-12-04
**Status**: Accepted (written after #190; Voice Answer is the first user). Amended by ADR-095.

### Context
Voice Answer compares what the learner said with a card's model answer. Its settings named the
answer and key-phrase fields once, globally (`answer_fields = "Back, Say"`, `key_phrases_field`),
which fits one note type and silently compares with nothing on any other (Basic, reversed cards,
Cloze, custom types). The feature must work on every note type: each note type chooses which field
is the answer and which holds the key phrases, and a note type nobody configured must still do the
right thing. Learners who saved the old global form must keep what they saved.

### Decision
- **Order of resolution** (`plugins/voice_answer/domain/answer_source.py`, `ModelAnswerResolver`):
  1. the note type's own entry in `[voice_answer] note_types`;
  2. the older global value, only if the learner stored it;
  3. what the card itself shows: Cloze answers for a cloze card, else the first field only the
     back shows that has text and no picture;
  4. the older default (`Back, Say`).
- **Blank versus absent**: a blank answer in an entry means "detect from the card" and skips the
  stored global. A field a note type does not have never stops the search; the next rule answers.
  "(none)" is the one explicit blank (key phrases).
- **No automatic write**: nothing is written until the learner saves the form; the global keys left
  the form but are still read when stored (ADR-010).
- The entries are edited with the shared per-note-type map control (`NoteTypeMap`, S4a) and its
  field pickers; a sample may preset its note type's entry.

### Rationale
The entry is the learner's explicit choice and wins. The stored global keeps the old behaviour for
anyone who relied on it, but only where it can apply. Reading the card is the best default for a
note type nobody configured: it is what the learner sees as the answer. Skipping picture fields
matters because a sample's back may show a figure before the answer.

### Consequences
- (+) Voice Answer works on any note type with no setup; a reversed card compares with its own back.
- (+) No stored key is lost or rewritten; older builds read their own defaults.
- (−) Detection follows the back template's field order, so a template that shows a text field
  before the answer needs an entry.
- (−) A note type whose stored global names no field of its own falls through to detection, which
  can surprise a learner who expected the global to apply everywhere.

### Alternatives considered
- **Reading Memory Stages' `answer_field`**: rejected; one plugin would read another's settings
  (ADR-019).
- **Writing a per-note-type entry for every note type on upgrade**: rejected; it writes synced
  config nobody asked for.
- **A blank entry falling back to the stored global**: rejected; "Detect from the card" would then
  be untrue for anyone who once saved the old form.

---

## ADR-044: A feature's settings page draws a live preview from the plugin's own pure rules; the schema carries UI hints

**Date**: 2026-12-04
**Status**: Accepted (written after #200, UI-5 of the settings redesign)

### Context
The settings redesign (UI_DESIGN §1, §6.3) wants every feature's page to open with a picture of what
its settings do, drawn the way the feature looks in Anki. Some of those pictures depend on a rule
only the plugin knows: the grade a late card gets, or the words the reviewer's label says.
Re-implementing those rules in page JavaScript would drift from the reviewer. The overview's
one-line status per feature was a gui-side table keyed by plugin id, and it drifted from the settings
models it read. Several values could not be drawn by meaning from their type alone: a delay's unit, a
fraction that reads as a percentage, a choice whose options each need a sentence, a number whose 0
means "never".

### Decision
1. `FeaturePlugin.settings_preview(values, example) -> dict` is an optional, pure method (default
   `{}`). The settings pages ask it through one `preview` op, answered by
   `gui/settings/previews.Previews.answer`, with the unsaved values on screen. A refusal
   (`TypeError`/`ValueError`) is answered `{}`, and the preview then draws from the values alone.
   The preview itself is a page script that lives with the feature's GUI
   (`gui/<feature>/web/preview.{css,js}`), is listed in `Previews.PACKAGES`, and is inlined (CSP).
   It registers with the shared form piece `05-preview.js`, which attaches it above the feature's
   form wherever that form is drawn: a pane, or a settings window's tab.
2. `FeaturePlugin.status_summary(values, *, describe_shortcut) -> str` is an optional, pure method
   (default `""`) that writes the feature's overview line next to the model it reads. The gui only
   calls it, and leaves out a line that raises.
3. `ConfigField` carries four presentation hints read from `Field(...)` extras: `unit`, `format`
   (`percent` | `multiplier`), `choice_help` and `off_label`. They never change what is stored:
   `off_label` stores 0 as typing 0 did, and `format` scales only what is shown and typed. A hint of
   the wrong shape is dropped by the schema deriver; an unknown `format` on a hand-written field is
   refused.

### Rationale
A preview that calls the plugin's own pure rule cannot show something the reviewer would not do. A
status line written by the plugin next to its model cannot drift from it. Presentation hints in the
schema let one renderer draw every field by meaning.

### Consequences
- (+) Adding a preview is one listed GUI folder and, only if it needs a rule, one pure method.
- (+) Core gains two methods with defaults and four append-only attributes; no plugin has to change.
- (−) The `preview` op runs on every change on the page, so `settings_preview` must stay cheap and
  pure (no collection, no network).
- (−) An interval Anki's scheduler would give is not known on a settings page; a preview that shows
  one estimates it and says "about".

### Alternatives considered
- Previews computed entirely in JS: rejected; they drift from the rules.
- One hero per plugin declared in `core`: rejected; core would know about pages.
- A status-line table in the gui: rejected; it drifts from the models.

---

## ADR-045: Hands-free answers: a pure energy VAD endpoints a turn beside Anki's own recorder


**Date**: 2026-12-04
**Status**: Accepted

### Context
Voice Answer recorded between two presses of a key. The maintainer wants the voice chat of current
LLM apps: the question appears, the learner just speaks, and the answer ends by itself. That needs
three things the add-on did not have:

- **Live audio.** `MicRecorder` is Anki's own recorder. It hands the recording over only once it
  has stopped, and on Apple Silicon Anki records through its native macOS helper, which writes a
  file and reports no levels, so nothing can listen while it runs.
- **Turn detection** (endpointing) with no compiled dependency. `webrtcvad` and every serious VAD
  ship native wheels, which cannot be vendored (ADR-004). The local speech runtime's faster-whisper
  has a VAD of its own, but it runs after the recording, in another process, and only when the
  local engine is the one chosen.
- **Knowing when the card has stopped talking**, so the microphone does not record the card. Auto
  Flip already knows (`wait_for_audio`): Anki's sound hooks, `av_player`'s queue, and an HTML5
  media watcher that lived in Auto Flip's own GUI folder.

How voice-chat apps detect a turn (OpenAI's Realtime API server VAD is the reference: `threshold`
0.5, `prefix_padding_ms` 300, `silence_duration_ms` 500): a turn starts when speech rises above a
threshold, the audio just before that is kept, and a turn ends only after a continuous silence of
a set length, so a pause shorter than that is hesitation, not the end. Its semantic mode waits
longer when an utterance trails off. A VAD's classic errors are front-end clipping (losing the
first syllable), mid-speech clipping (ending on a pause), and hangover overrun (waiting too long).

### Decision
- **Recording stays Anki's.** A hands-free take records with `MicRecorder` from the moment it
  listens, so nothing said before speech is detected is lost (no prefix padding is needed) and
  the audio transcribed is exactly what a pressed recording would give, on every platform.
- **A second reader measures.** `core/audio/live_input.py` (`LiveMicInput`) opens the default
  microphone with Qt's `QAudioSource` (16 kHz mono 16-bit when offered, else the device's format;
  `PcmFormat` says which). Qt delivers chunks on the main thread; they are only queued there.
- **A pure energy VAD**, in Voice Answer's domain (`domain/listening/`): `FrameLevels` reads one
  RMS level per 20 ms frame in dBFS with `array` (no `audioop`, removed in 3.13; no numpy);
  `TurnDetector` measures the room's noise floor over the first 300 ms (its lower quartile, so
  speech inside it does not lift it), lets it follow the room while listening (fast down, slow up)
  and freezes it once speech starts. Speech starts at a sensitivity's margin above the floor (low
  13 dB, medium 9, high 6; never below an absolute minimum) and continues 3 dB lower
  (hysteresis). A start needs 300 ms of speech (a click or a cough is not one), dropped by a gap
  over 150 ms. Time is the audio's own, so the same frames always give the same events.
- **Off the main thread**: `services/turn_listener.py` (`TurnListener`) runs the frames and the
  detector on a daemon thread of its own (the recorder's-own-thread pattern of Word Lookup and
  Sync: a turn lasts up to two minutes, too long for a `QueryOp`, whose background-op count
  pauses the Browser's table) and posts each event back with `taskman.run_on_main`. Each listen
  is a session with its own queue; a late event carries the take it belongs to.
- **Defaults**: wait for speech 6 s (2–30), end-of-speech silence 1.2 s (0.5–3), longest answer
  60 s (10–90) from the start of speech, minimum speech 0.3 s, sensitivity medium. 1.2 s rather
  than OpenAI's 0.5 s: a learner recalling an answer pauses to think, and a pause is not the end.
  At most 30 s of waiting plus 90 s of answer keeps a take inside the two minutes a pressed
  recording is capped at (and the cloud APIs' 25 MB upload limit). Two clocks guard a turn: the
  detector's, which the settings mean, and the main thread's, which ends a listen the detector
  never decided (a microphone that sends nothing is said so) and a turn past its maximum.
- **The card's own audio** (`integration/audio_gate.py`, `QuestionAudioGate`) is read from the
  signals Auto Flip arms on: `reviewer_will_play_question_sounds`, `av_player_did_end_playing`
  with `audio_still_playing`, and the HTML5 media watcher, which moves to **core**
  (`core/reviewer/media_watch.py` + `web/media_watch.js`): one watcher per page reports
  `media_busy` / `media_idle` to every plugin that asked, each in its own namespace. Auto Flip
  keeps its ops and its behaviour, including the re-sync that drops a pending idle on a new side.
  `av_player_will_play` (R pressed) sends a listen that heard nothing yet back to waiting.
- **The empty answer** is an answer: nothing said within the start timeout (or a take the
  recogniser found no words in) is delivered like any other with `""` for a transcript, never
  sent to the provider. The panel says "No answer"; a typing box is submitted empty; with
  coverage grading on it is a measured Again, key phrases or not; otherwise the learner grades.
- **Structure**: `HandsFreeController` extends `VoiceController` (template method) instead of
  growing it: the base keeps record → transcribe → deliver and learns only an empty delivery,
  Esc's `cancel` and two hooks (`_accepts_empty`, `_stop`/`_reset` overrides).
- **Interplay**: Auto Flip's question timer is held through its published `hold_question`
  (ADR-019), as Memory Stages holds it. A press or a key in a control of the card (Memory Stages'
  choice, a typing box), or the answer shown before speech, stands the take down; Esc cancels it.
  A typing card listens too, because a spoken answer is already typed into its box.
- **Settings** (new keys only, ADR-010): `mode` (`manual` | `auto`), `start_timeout_seconds`,
  `end_silence_seconds`, `max_duration_seconds`, `sensitivity` (`low` | `medium` | `high`), and a
  per-note-type `mode` in the existing map (blank follows the global one, and is not stored). The
  four timings are greyed until Auto is chosen: `requires` now also takes `"<choice key>=<value>"`.
- **The bar** (ADR-038) shows every state: waiting, listening (a dashed outline in core's
  `bar.css`), recording, transcribing, and "No answer"; each tip says which key stops it.

### Consequences
- (+) Hands-free reviewing works on Windows, macOS and Ubuntu with no new dependency; Manual mode
  is untouched, and an older build ignores the new keys.
- (+) One media watcher serves both plugins; a third waits on it by registering two ops.
- (+) The detector is tested on synthetic audio frame by frame, and the controller headless.
- (−) Two readers open the microphone in Auto mode. Every desktop audio stack shares an input
  between clients, but a device opened exclusively by another app fails the listen, and says so.
- (−) An energy VAD hears loud noise as speech: speakers, a noisy room, a keyboard. Headphones and
  the sensitivity are the remedies the guide gives; the maximum bounds the worst case.
- (−) The trailing silence is transcribed with the answer. The local runtime trims it (its
  faster-whisper runs with `vad_filter`); a cloud provider receives it.
- (−) A press on a template's own play button counts as answering another way and stops listening
  on that card; R (Anki's replay) does not.

### Alternatives considered
- **Read Anki's recorder's buffer** (`QtAudioInputRecorder._buffer`): rejected; it is private, and
  the macOS helper on Apple Silicon has none.
- **Record with Qt only, in Auto mode**: rejected; on Apple Silicon Anki avoids Qt's input for its
  recordings, and the transcribed audio would differ from Manual's.
- **A compiled VAD (`webrtcvad`, Silero via onnxruntime)**: rejected; not vendorable (ADR-004).
- **faster-whisper's VAD for live endpointing**: rejected; it runs after the recording and only
  with the local engine.
- **A `QueryOp` for the listener**: rejected; a turn is up to two minutes and the background-op
  count pauses the Browser's table for as long.
- **A bool for the mode**: rejected; the maintainer asked for a choice, and a later mode can join it
  without a new key.

---

## ADR-046: A spoken answer reaches a card through a voice input seam: the owner declares, the voice publishes, pure readers resolve


### Context
Voice Answer could fill a `{{type:}}` box or show a spoken answer on the back, but most quiz cards are drawn by someone else: Memory Stages' answer panel, a sample's template script. Those own their question, its options and its grading; Voice Answer may not import them (ADR-019), and a template is a bridge client (ADR-026). Interpreting "two", "B", "the second one", "câu hai", "zero point two five" or "three, one, two" needs real parsing, in two languages, and it must not drift between consumers.

### Decision
- `core/reviewer/voice_input/` is a seam, `ctx.voice`, owned by the manager like the bottom bar: `install()` registers the page op under the reserved router namespace `voice_input` (added to `RESERVED_IDS`) and follows the reviewer's hooks.
- **The owner declares** an `Expectation(kind, options)` — `choice`, `order`, `number`, `text` — when it draws the question: from Python (`ctx.voice.expect(card_id, …)`) or from the page (`omnia:{"plugin":"voice_input","op":"expect","data":{kind, options}}`), only from the live reviewer, for the card on screen, checked for shape (≤ 50 options of strings; two at least for a choice or order).
- **The voice publishes** what was said, `""` for nothing. The seam resolves it against the declaration with the pure readers and returns the `Resolution` to the publisher; the page gets an `omnia-voice` event whose `detail` holds the words and the resolution (keys append-only).
- **The owner applies it** exactly as a tap or key, and grades as it always does. An understood "I don't know" or nothing said is the owner's own don't-know. Words that place nothing are left to the publisher, which says how to answer and asks again.
- The readers resolve in this order: the option's own text (or the same number), then a position (number, letter, ordinal; EN and VI with or without accents), then a near match that must beat the runner-up clearly. An order must name every line once.
- A card that declares nothing gets the event too (words only); the publisher then answers it its own way (typing box, speaking panel).

### Consequences
- (+) Voice Answer stays ignorant of who draws a question; consumers never parse speech; a fix to a reader reaches every consumer.
- (+) A template opts in with one `pycmd` and one listener; templates on other devices (no `pycmd`) are unaffected.
- (+) With Auto Flip in Auto mode, a review runs by speech alone; Auto Flip needed no change.
- (−) A near match can pick the wrong option when two options share most words; it then picks neither (the margin), and the learner says the number.
- (−) The Interview Speaking Order card changed its look (letters before a beat is tapped).
- (−) Declarations live in memory for the card on screen; a page re-rendered without re-declaring loses voice until the next question.

### Alternatives considered
- **Consumers parse in JS**: rejected; the parsing would be written three times, untested in Python, and drift.
- **Voice Answer reads the page's options from the DOM**: rejected; it would know every consumer's markup.
- **A round trip per utterance (page asks Python to match)**: rejected; the declaration is made once, and the resolution is ready the moment the answer is heard.
- **A Python-only hook, no DOM event**: rejected; templates are JavaScript.


---

## ADR-047: The Omnia Assistant is an Omnia-level pane grounded only in the bundled guides, guarded before, during and after the model call
**Date:** 2026-12-05
**Status:** Accepted

### Context
Learners ask how features combine ("Memory Stages with Auto Flip?"); the answers are spread over about 40 bundled guides. A general chatbot would answer anything and invent Anki facts. The Assistant must answer only about Omnia and Anki, and must not be a plugin: it has no on/off and belongs to Omnia itself.

### Decision
- An `OmniaPane` (`omnia:assistant`), opened from a button on the sidebar's Omnia row beside Sync. No card, no switch, no sidebar item.
- Code lives in `core/assistant/` (pure logic and services) and `gui/assistant/` (the page). `core/assistant` never imports `plugins/*`; plugin facts come from `FEATURE_REGISTRY`, sample guides from a `core.services` capability, guides from `core/guides/` (moved down from `gui/guides`, so the indexer and the reader split sections identically).
- Grounding: the bundled guides plus a generated facts sheet. Output is Markdown with inline markers (`[S1]` a guide section, `[F]` the facts sheet, `[ANKI]` general knowledge, `OUT_OF_SCOPE` / `NO_ANSWER` sentinels).
- Three guard layers: a scope and injection check before the call, the system prompt during it, and an audit after it: a paragraph without a citation is dropped, and a support check verifies each citation.
- Cloud models may add labelled general-Anki paragraphs; a local small model only links the Anki manual.
- The model comes from a chooser: the stored per-feature choice, else the managed omnia-llm endpoint when it is running, else the default text provider, else a "Set up a model" state.

### Rationale
The pane shell already gives a button, a search entry, a title and a frame that survives leaving the pane. Grounding in the guides keeps answers checkable; markers work on every provider and stream cleanly.

### Consequences
- (+) Answers cite the guide tab they come from; a wrong answer is traceable to a guide.
- (+) No new top-level package; reuses the provider hub, the guide renderer and the pane shell.
- (−) The learner cannot chat while a feature's pane is on screen; an in-pane reader softens this.
- (−) The audit may withdraw text that has already streamed.

### Alternatives considered
- **A plugin**: rejected; it has no on/off and is not a feature for note types.
- **A drawer beside every pane**: rejected; a second layout region, a frame owned by no pane, new responsive rules.
- **Bundling the Anki manual**: rejected until its licence is verified; links only.

---

## ADR-048: Non-plugin AI consumers get a per-feature preset (amends ADR-034)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-034 gives each AI-using plugin a Per-feature provider choice. The Assistant uses the LLM layer but is not a plugin, so it has no row in that table.

### Decision
- A static `OMNIA_AI_CONSUMERS` table in `core/ai_presets.py` lists non-plugin consumers; `"assistant"` is added to `RESERVED_IDS`.
- `set_ai_choice` and `feature_preset_cards` accept these consumers like plugin ids.
- `PluginManager.provider_view(id)` returns a view over the one hub cache.
- No declared default: the local-first logic lives in the Assistant's chooser.

### Rationale
One preset mechanism for every consumer; the Assistant's choice syncs like a plugin's.

### Consequences
- (+) The Per-feature table shows the Assistant with the same controls.
- (−) A reserved id can never become a plugin id.

### Alternatives considered
- **A separate Assistant setting**: rejected; a second mechanism for the same choice.

---

## ADR-049: omnia-llm is Omnia's managed local runtime
**Date:** 2026-12-05
**Status:** Accepted

### Context
A local CPU model lets the Assistant (and other AI features) work without a cloud key, on macOS, Windows and Ubuntu. omnia-llm, the maintainer's own server, already serves OpenAI-compatible endpoints; until now it was configured by hand.

### Decision
- omnia-llm is a venv runtime in `NATIVE_RUNTIMES`, shown as "omnia-llm (local)". Install (on the learner's click, off the Qt thread): venv → pinned omnia-llm → `capabilities` → `init --mode cpu` with the recommended model → pinned llama.cpp build and model fetched by omnia-llm → token generated by Omnia and handed over with `token adopt --stdin` (never argv or a log) → serve → register the endpoint (`runtime="omnia_llm"`) through the existing custom-provider path, key in the secrets store.
- A managed home directory inside the venv, so uninstalling frees the builds and models. A fixed loopback port per machine.
- The row shows the address and the key with Copy, plus Restart and Stop.
- Lifecycle: `desired = running | stopped` in `machine.toml [omnia_llm]`. Only the learner's Stop stops the server; opening Settings never starts, stops or restarts it. With `desired = running` and no process, the first request or profile open starts it in the background; with `stopped`, requests fail with a "press Restart" message. Quitting Anki ends the gateway through `--exit-with-stdin` without changing `desired`.
- CPU/GPU is chosen on the endpoint's existing GPU row, with recommended models per mode, both from `GET /capabilities`; an unsupported GPU is disabled with omnia-llm's reason. Changing the mode restarts the server. A remote or older omnia-llm shows the row read-only or as before.
- Logs mask the key.

### Rationale
No compiled code ships in the add-on (ADR-005); omnia-llm fetches pinned prebuilt llama.cpp builds itself. Reusing the custom-endpoint path means every AI feature can use the local model with no new provider code.

### Consequences
- (+) A cloud-free Assistant on every desktop platform.
- (+) The learner copies the address and key for other tools.
- (−) Omnia's behaviour now depends on a second repository's release; pinned versions keep it reproducible.
- (−) Gated on a hands-on Windows test; if it fails, the runtime is dropped and the Assistant keeps configured providers.

### Alternatives considered
- **A separate llama.cpp runtime**: rejected; omnia-llm already does placement, tokens and idle unloading.
- **Asking CPU/GPU at install**: rejected; the mode belongs on the endpoint's GPU row, decided from capabilities.

---

## ADR-050: Streaming is a new provider method
**Date:** 2026-12-05
**Status:** Accepted

### Context
A local CPU model takes 10–20 s per answer; waiting for the whole answer feels broken.

### Decision
- `LLMProvider.stream_text()` is a new method (ADR-016). Its default yields the whole answer as one chunk; `OpenAICompatibleProvider` overrides it with server-sent events.
- Usage is recorded once, when the stream ends. The audit runs when the stream ends and may withdraw text already shown.
- Each answer runs on its own daemon thread, not a `QueryOp`.

### Rationale
Additive: every existing provider keeps working, and one override covers every OpenAI-compatible endpoint, omnia-llm included.

### Consequences
- (+) Visible progress on slow models.
- (−) Withdrawn text can flash on screen before the audit removes it.

### Alternatives considered
- **Changing `generate_text` to stream**: rejected; it would break every caller.

---

## ADR-051: A pinned standalone CPython for native runtimes
**Date:** 2026-12-05
**Status:** Accepted

### Context
Venv runtimes need a host Python; `host_python()` has no fallback. The maintainer's Windows PC has none, and Anki's bundled interpreter cannot create venvs reliably.

### Decision
When `host_python()` finds no suitable interpreter, Omnia downloads a pinned `python-build-standalone` "install_only" archive for the platform through `PinnedDownloader` (size and SHA-256 checked), unpacks it safely into `user_files/native_envs/_python/<version>/`, and uses it. Only on the learner's install click. Every venv runtime benefits.

### Rationale
ADR-005 named this option; it is now needed. A pinned, checked archive is reproducible and needs no installer or admin rights.

### Consequences
- (+) Native runtimes install on machines without Python.
- (−) About 30–60 MB downloaded once; pins must be bumped by hand.

### Alternatives considered
- **Asking the learner to install Python**: rejected; the install must be semi-automatic.
- **Anki's bundled interpreter**: rejected; frozen, without `venv`/`ensurepip` on every platform.

---

## ADR-052: Sync across networks goes through Tailscale, installed from the Sync pane with the publisher's checksum
**Date:** 2026-12-05
**Status:** Accepted

### Context
Sync connects two computers directly (no server, ADR-001); the ID carries the sharing computer's best address (`core/sync/identity/reachability.py`, mesh first). On different networks a LAN address cannot be dialled, so a learner with two computers in two places had no working path. AnyDesk-style tools solve this with a vendor rendezvous server, NAT hole punching and relays, which Omnia does not have.

### Decision
- Cross-network Sync uses a mesh VPN, Tailscale, signed in with the same account on both computers. The ID already prefers its address; nothing in the Sync protocol changes.
- The Sync pane's "This computer" card gets a Tailscale row (`core/sync/tailscale/`, `gui/sync/tailscale/`): detection by file checks plus the existing reachability probe (no subprocess, no registry), and one action per state: Install (Windows/macOS), Open install page (Linux), Open Tailscale, Check again; connected is claimed only when Tailscale is found on disk and a mesh address exists.
- Install downloads the current stable installer listed by `pkgs.tailscale.com/stable/?mode=json`, verified against the `<file>.sha256` the publisher serves beside it and the HEAD size, through `PinnedDownloader`, only on the learner's click; then the OS opens it. Installation and sign-in stay the learner's (UAC, macOS system extension and VPN approval); nothing is silent.
- A relay transport (a public relay server, end-to-end encryption keyed from the access code, optional hole punching) is deferred until a server with a public address exists.

### Rationale
Tailscale already does rendezvous, hole punching and relays; one sign-in per computer is the whole cost. Unlike ADR-015's checked-in pins, the installer changes with every Tailscale release, so the pin is the publisher's per-file digest fetched at click time over HTTPS.

### Consequences
- (+) Two computers anywhere can Sync with no server to run.
- (+) The installer is verified before it is opened; a stale temp copy is re-hashed before reuse.
- (−) Trust in the digest rests on HTTPS to pkgs.tailscale.com (same origin as the file), weaker than a checked-in pin; the OS code-signature check of the installer is the second layer.
- (−) Each computer needs a Tailscale account sign-in; a learner without one cannot Sync across networks.

### Alternatives considered
- **A relay server run by the maintainer**: deferred; needs a public host, bandwidth, and an E2E layer.
- **Checked-in installer pins**: rejected; they would go stale with every Tailscale release.
- **Silent install**: impossible; both OSes require the user's approval.

---

## ADR-053: Omnia's other windows are drawn inside the settings window, each page in a frame of its pane
**Date:** 2026-12-05
**Status:** Accepted

### Context
Maintainer decision: every part of Omnia opens inside the main Omnia window. The windows to fold in were of two kinds: **web pages** (AI settings, Sync, Cultivation, Smart Notes), each with its own sheet, its own script and `window.__sn*` / `window.cultivation` hooks (Smart Notes and AI settings share several hook names), its own `pycmd` ops, and pushes from off-thread work through `eval_js`; and **Qt dialogs** (Sample Library, Memory Stages, Note Maintenance).

### Decision
- Each web page is drawn as it is, in a same-origin `<iframe srcdoc>` inside its pane. `gui/settings/embedded` builds a page when its pane first opens (`EmbeddedPage.html()`) and gives its document a first script.
- That script points `pycmd` at the settings page (Anki injects its bridge into the top frame only). The settings page forwards the untouched envelope as the `embed` op with the pane's id; `EmbeddedFrames.answer` routes it to the page's own ops, exactly as its window did.
- The page's pushes run inside its frame (`omniaEmbed.run`, held until the frame has loaded); answers are copied into the frame's own objects so a cross-document `instanceof Array` cannot fail.
- A page is kept while the window is open and let go (`close()`) when the window closes or the settings page is redrawn.
- The Qt dialogs became web pages (Memory Stages, Note Maintenance, each sample's pane); the Sample Library dialog, its Qt features panel and the Qt note-type map editor were removed. Nothing in the settings opens a window; `TestNoPaneOpensAWindow` pins it.

### Rationale
Each page keeps its document, ops and stored values, so behaviour can be checked page by page and nothing persisted is renamed.

### Consequences
- (+) One window, one sidebar; a page is built only when its pane opens; the seam is pure and tested headless.
- (+) No stored key changed (ADR-010); window-only ops were removed, new ops added (`sample-action`, `save-sample-feature`, `undo-sample-feature`, Sync's `back`).
- (−) Each framed page carries its own copy of the tokens and `i18n.js`.
- (−) A framed page's keyboard shortcuts work only while the focus is inside it.

### Alternatives considered
- **Merging each page into the settings document**: rejected; every sheet and hook would need renaming or scoping (Smart Notes alone has 12 scripts), and the settings page would bake every page's data up front.
- **A Qt stacked area beside the page**: rejected; geometry kept in step from JavaScript, focus moving between two views, overlays drawn over a native widget.

---

## ADR-054: Sample features have a central Features pane; a sample's pane lists every feature on its installed note type
**Date:** 2026-12-05
**Status:** Accepted

### Context
Each sample was its own sidebar item, so the sidebar grew with the library, and a sample feature (ADR-040) could only be edited from the pane of a sample that declared it; there was no place to put a feature on another installed sample's note type.

### Decision
- "Samples & study" shows one **Samples** item (`samples:library`). The open sample is nested under it in the sidebar and the language switch carries it (`set-language` `sample`, `build_settings_html(open_sample=)`).
- A **Features** button on the section heading (not the settings gear) opens `samples:features`: one tab per registered sample feature — shared settings, then its note types with Add/Remove and each note type's own settings.
- "Feature F on note type N" stays `[F].note_types[N]`; no new key. Both panes edit it through `FeatureSettings` and the existing `save-sample-feature` / `undo-sample-feature` ops.
- A sample's pane lists the features it declares plus those `FeatureDeclarations.features_on(<its installed note type>)` returns.
- The Features pane offers only note types the library installed (`SampleLibrary.installed_note_types`).

### Rationale
One stored association, two views: nothing to migrate or keep in sync, and the sidebar length no longer depends on the number of samples.

### Consequences
- (+) No stored key added or renamed; older builds read the same entries (ADR-010).
- (+) A feature added to an installed sample's note type shows in that sample's pane too.
- (−) A note type the sample itself declares the feature for cannot be taken off the list; Remove resets it to the sample's defaults (untick the switch to stop it).
- (−) An older build does not list a feature added to a non-declaring sample in that sample's pane (it still runs there).
- (−) The shared note-type map control now reports session-added removals, so other note-type maps may send a no-op merge.

### Alternatives considered
- **A new `[sample_library] features` map**: rejected; it would duplicate `note_types` and could disagree with it.
- **Every collection note type in the Features picker**: rejected; the maintainer asked for installed samples' note types only.
- **Every sample nested under Samples**: rejected; the sidebar must stay short.

---

## ADR-055: Speech input is a core seam (amends where ADR-045 put the code)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-045 put the energy VAD in Voice Answer's `domain/listening` and `TurnListener` in its services. The Omnia Assistant needs "spoken question → text" with Voice Answer off, and core/gui may not import a plugin (ADR-019).

### Decision
- The listening modules (endpointing, frame levels, turn detector) and `TurnListener` move with `git mv` to `core/speech_input/`. Voice Answer imports them from there; its behaviour is unchanged.
- `SpokenTurn` combines Anki's `MicRecorder`, the listener and the caller's STT provider into one turn: press to start; the turn ends on a pause or a second press; it falls back to press-to-talk when the live input cannot open.
- The Assistant uses its Per feature `stt` choice (ADR-048). Speech to text only, never spoken replies.

### Consequences
- (+) One endpointing for both surfaces; works with Voice Answer off.
- (−) Voice Answer keeps its own controller (it waits for the card's audio, holds Auto Flip, delivers into a card); moving it onto `SpokenTurn` is a follow-up.
- (−) The listener now logs as `speech_input`.

### Alternatives considered
- **A capability published by Voice Answer**: rejected; it only works while Voice Answer is on.
- **A copy in gui**: rejected; two VADs that drift.

---

## ADR-056: An Assistant citation covers its block (amends ADR-047's audit rule)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-047 said a paragraph without a citation is dropped. Small local models (qwen3-1.7b) cite once, at the end of a block, so the strict per-paragraph rule cut correct answers down to a lone `[S3]`.

### Decision
- A citation covers its block: its own paragraph plus the uncited paragraphs just before it. Each paragraph is still support-checked against the sources that citation names. Paragraphs after the last citation are dropped; a citation-only paragraph is not a claim.
- The canary is checked only in what would be shown (not the reasoning scratchpad), and no rule names it.
- A Vietnamese paragraph citing an English-only page is measured only on the words both languages write the same.

### Consequences
- (+) Correct answers from small models survive the audit (local eval: 90% cited, 98% of cited paragraphs pass SupportCheck, 2 of 55 answers cut).
- (−) The cross-language support check is looser; a follow-up applies the required word count to the shared words instead of skipping short paragraphs.

### Alternatives considered
- **Keep per-paragraph citations and re-prompt**: rejected; doubles latency on CPU and small models still drift.

---

## ADR-057: Every model choice is one `model_source` schema control — Builtin or Remote, an explicit model, labelled `builtin::` / `remote::`
**Date:** 2026-12-05
**Status:** Accepted

### Context
Model choices were drawn per feature (bare provider names, ad-hoc size lists, an automatic "the next size up"). The maintainer wants one way to pick a model everywhere: from Omnia's own builtin engines or from a remote source (a cloud API or any endpoint, omnia-infer included), always an explicit model, with the source visible in the label.

### Decision
- A schema kind `model_source` (ADR-042): a field stores the model id, its `provider_key` field stores the provider; kinds `text | image | stt | tts`; `offers_default` adds "Omnia's default", which shows what it resolves to now.
- Providers declare `locality` (`builtin` | `remote`); `ProviderLabels` renders `builtin::<name>` / `remote::<name>`, builtin first. Display only — stored ids never change (ADR-010).
- Host data comes from `ModelSources` / `ModelChoices.read(repo)`; the page control is `gui/web/model-source.js` `omniaModelSource(...)`.
- `FeaturePlugin.form_values(values, providers)` translates old stored values when a form opens; they are written back only on Save.
- AI settings defaults (Text, Image, Sound, Speech recognition) use the control; an endpoint can be the speech default (`[stt].endpoint_model`, per machine).
- No automatic model choices: an old "next size up" (`""`) becomes an explicit model on read.

### Consequences
- (+) One control, one label format, everywhere; features stop growing their own pickers.
- (+) Remote endpoints (omnia-infer) are first-class for every kind.
- (−) A stored model the provider no longer lists is shown as "{model} (saved)" until changed.

### Alternatives considered
- **Per-feature pickers with a shared label helper only**: rejected; the pickers kept diverging (the "next size up" case).

---

## ADR-058: The Assistant reads the learner's collection, and answers the same way on every model (amends ADR-047)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-047 grounded the Assistant in the bundled guides only; it never read notes, decks or review history. Learners ask about their own decks ("when I study my Longman Picture deck with Typing Accuracy and Overdue Guard on, what happens?"), which depends on the features on for that deck, which templates ask to type the answer, and the grading order. ADR-047 also gave a local model a smaller budget and no general-Anki paragraph, so the kind of answer depended on where the model ran.

### Decision
- A pure package `core/assistant/collection/` builds read-only, size-bounded facts per question: the decks and note types the question names (accents folded, small typos allowed; a one-word name counts only beside a deck/card word), else the selected deck; today's counts, cards by state, the options preset's basics, a note type's fields and templates (which ask `{{type:}}`), the card under review; an overview when nothing is named.
- Reads go through a narrow port (`CollectionView`) over `anki_compat`, on Anki's collection thread via `QueryOp`, started from the answer's worker (`query_collection_and_wait`, 15 s). A failed read costs the facts, never the answer.
- How a feature acts on a deck or note type is `FeaturePlugin.describe_target(repo, FeatureTarget) -> str` (pure, config only, English; the base reads any `note_type_map`). Grading order from `PluginManager.grader_order()`. `core` never imports a plugin.
- Facts travel in a `<collection>` data block, cited `[C]` and support-checked; rules mention it only when sent; every name and card text is JSON-quoted and withheld when `InjectionDetector` flags it.
- Privacy: "Use my setup" becomes "Use my collection" (key `share_setup` kept, on by default); card field contents need "Include card contents" (`include_cards`, off by default) and a question about a card's contents; never media, never review logs beyond aggregate counts, never a write; "What is sent" shows exactly the facts sent with the last question.
- One `ContextBudget` and one rule set for every model; labelled `[ANKI]` general knowledge allowed for any model. `ModelPick.local` only drives the pane's start-up message.
- The scope guard counts the learner's deck and note type names as Anki terms, matched locally; thresholds unchanged after re-measuring on 156 items (ADR-018).

### Consequences
- (+) Questions about the learner's own decks, note types and cards are answered from facts with an openable source.
- (+) Same rules whatever model writes the answer.
- (−) Up to 2,000 more characters per question go to the provider; the switch turns it off.
- (−) A local CPU model reads a longer prompt: median answer time 9.5 s → 17.9 s, more answers trimmed by the audit.
- (−) A plugin without `describe_target` is listed by id only.

### Alternatives considered
- **A capability per plugin through `core.services`**: rejected; describing itself is a static, config-only question.
- **Sending raw config sections**: rejected; leaks prompts/keys and reads poorly.
- **Keeping a smaller local budget**: rejected; behaviour must not depend on where the model runs.
- **Reading on the Qt main thread**: rejected; long queries would freeze Anki.

---

## ADR-059: A feature's own model is chosen in its own pane (amends ADR-034, ADR-048)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-034 put every feature's provider/model choice in one AI settings subtab, "Per feature"; ADR-048 added the Assistant to it. A feature's settings then lived in two places. AI settings' job is what every feature shares: providers, keys, Omnia's defaults, local runtimes.

### Decision
- The Per feature subtab is removed. Each AI consumer's own pane shows a **Model** section: one `model_source` control (ADR-057) per declared `AINeed`, "Omnia's default" first, showing what it resolves to now.
- One payload builder (`gui/settings/controls/feature_models.FeatureModels`) and one page widget (`gui/web/feature-models.js`, `omniaFeatureModels`) serve every host: the generic settings form (any plugin with `ai_needs`; `aiModels` + `save-ai-choice`), Smart Notes' page (`save_ai_choice`) and the Assistant's pane (`models` + `save-ai-choice`).
- Storage unchanged (ADR-010): `[ai_presets].<owner>.<kind> = {provider, model}` via `ConfigRepository.set_ai_choice`; a blank pair is Omnia's default; saved as made, read afresh per call.
- A posted provider must be one the kind offers on this computer (`ModelChoices.offers`); a kind the owner does not declare is refused.
- Older per-feature fields stay hidden and translated on read (ADR-024) as the section's starting value.

### Consequences
- (+) A feature's model sits with the rest of the feature; AI settings hold only shared things.
- (+) A new AI feature declares `ai_needs` and gets its Model section with no UI code.
- (−) No single overview of every feature's model; the usage table still lists what was called.

### Alternatives considered
- **Keep the tab and link to it from each pane**: rejected; still two places for one setting.
- **Model fields in each plugin's settings model**: rejected; a second storage would disagree with `[ai_presets]`.

---

## ADR-060: A feature's model sits beside the setting that uses it — no trailing Model section (amends ADR-059)
**Date:** 2026-12-05
**Status:** Accepted

### Context
ADR-059 gave every AI feature's pane a Model section. On the generic settings form it was appended after the form and repeated it: Voice Answer's AI-feedback switch pointed down to it, "Re-check with" was already an inline model row above it, and its boxed Source/Engine/Model selects looked unlike the form's controls.

### Decision
- An `AINeed` declares where its model goes on the feature's form, by the keys of the form's own fields: `requires="<bool key>"` makes it that switch's dependent row, HIDDEN (not greyed) while the switch is off; `after="<key>"` places it after that field, in its group (defaults to `requires`).
- `FeatureModels.place()` inserts one `ai_model` row per need into the form's field payloads; the row saves itself through `save-ai-choice`. The generic form has no Model section. A guard test requires every need on a settings form to name a field it has.
- Pages that draw themselves (Smart Notes, the Assistant) keep `FeatureModels.payload()` + `omniaFeatureModels`.
- Model pickers use the shared control's compact layout: one select — Omnia's default with what it resolves to, then builtin models and remote providers in optgroups — on the row's line (under the label only at ≤760 px). Builtin is not offered for a kind with no builtin engine. One style for every host in `model-source.css`.
- Storage unchanged (ADR-010): `[ai_presets].<owner>.<kind>`.

### Consequences
- (+) Each model is found where the setting that uses it is; nothing is said twice; a model for switched-off work is out of sight.
- (−) A new AI feature with a settings form must declare `after`/`requires` on each need (pinned by test).

### Alternatives considered
- **Placement metadata on the owning Field**: rejected; the choice is not stored in the plugin's section, and Omnia's own consumers have no Field.
- **Grey the dependent row**: rejected by the maintainer; a model for work that is not done is not worth showing.

---

## ADR-061: omnia-infer 0.4 — a model-free runtime, models chosen over HTTP, model lists from endpoints (amends ADR-049)
**Date:** 2026-12-05
**Status:** Accepted

### Context
omnia-llm was renamed omnia-infer (v0.4.1). The server now starts without a model, and an admin-scoped token can change its mode and models over HTTP (`/capabilities`, `PUT`/`GET /setup`, `DELETE /setup/job`). The maintainer wants install to only install and serve, models picked when needed, and model names never typed.

### Decision
1. Rename the package, submodule, labels and page ops, keeping every persisted name working (ADR-010): a read-only `[omnia_llm]` fallback, an endpoint relabel with `former_labels` and `canonical_provider`, wakers under both runtime names, and a one-time move of `native_envs/omnia_llm` guarded by a breadcrumb with rollback (token store snapshotted and restored).
2. Install downloads no model. ADR-049's lifecycle (only Stop stops; Restart; desired state) is unchanged.
3. Mode and models are chosen on the endpoint card in Keys — one path for the local runtime and remote servers; remote cards take an optional admin key (secret store). Only a job started by a pick in this session writes models onto the card, and only the kinds it asked for.
4. Model pickers never take typed names: lists come from the endpoint (omnia-infer's catalog, else `/v1/models`), off the Qt thread, cached per endpoint, kind and credential, shared by every picker on the page.
5. Mode is always visible; an unsupported mode is "not supported — <reason>" with no fallback, no driver install, no try-anyway.
6. Speech recognition through an endpoint uses its `stt_model`, with word data.

### Consequences
- (+) One flow for local and remote servers; nothing large is downloaded until the learner picks it.
- (+) No free-text model fields anywhere.
- (−) An endpoint without a speech model now raises "pick one in Keys" instead of quietly sending `whisper-1` (release-note item).
- (−) Windows/Linux CUDA through Omnia's Keys flow is not yet exercised on real hardware from the UI.

### Alternatives considered
- **Keep the v0.3 install that fetched a model**: rejected by the maintainer; Omnia cannot know the server's catalog before it runs.
- **Free-text model names for remote endpoints**: rejected; names come from the source's own list.

---

## ADR-062: Package layout v2 — a plugin-framework core root, section-shaped plugins, bounded packages and modules, scripts by job
**Date:** 2026-12-06
**Status:** Accepted

### Context
The tree had grown by dropping each new module into the nearest folder. `core/` held loose top-level modules (`anki_compat.py` at ~1.6k lines, `i18n.py`, `labels.py`, `services.py`, `ai_presets.py`); 33 modules ran past 600 lines, several of them god classes (the provider hub, the omnia-infer runtime, the settings window and its controllers); `plugins/` was a flat list that did not follow the sections the settings window shows; and `scripts/` was a flat folder of free functions sharing a `common.py`. The structure no longer explained the code, and the CONVENTIONS "Package structure" rules (≤ ~7 modules per package, one primary class per module) were honoured only where someone remembered them. This was the last structural step before the AnkiWeb release (PRs #250 and #251).

### Decision
1. **The `core` root is the plugin framework only:** `__init__`, `manager`, `plugin`, `registry`. Everything else lives in a subpackage named after its responsibility (`anki_compat/`, `i18n/` (with `labels`), `sections/`, `services/`, `config/` (with `fields`, the settings-form descriptors), `providers/` (with `presets`, formerly `core/ai_presets.py`), `runtime/`, `network/`…). `tests/architecture/test_core_root.py` pins the allowlist; adding to it needs an ADR.
2. **A module that becomes a package keeps its import path:** `foo.py` → `foo/`, whose `__init__` re-exports the module's public names. Private names are not re-exported; code and tests that need one import or patch it in the defining submodule. This is not a shim: the path is the same path, and no old path survives a move. A module that moves elsewhere is `git mv`ed and its importers rewritten (`test_import_paths` resolves every dotted path, lazy imports and `monkeypatch` strings included). Converted this way: `core/i18n`, `core/services`, `core/anki_compat` (host, tasks, cards, collection, media, reviewer, ui), `core/runtime/native_runtime`, `core/providers/usage`, `core/network/http`, `core/providers/hub`, `core/runtime/omnia_infer/service`, and several plugin and GUI modules.
3. **Package size:** at most 7 own modules per package, now with no exceptions — `OVER_LIMIT` in `test_package_size.py` is empty. A package with 5 or more own modules names each of them in its `__init__` docstring.
4. **Module length:** 600 lines (`test_module_length.py`), a shrink-only ratchet. Three recorded exceptions remain, each with its reason in the test: `core/runtime/speech/server/speech_server.py` and `core/providers/tts/local/kokoro_server.py` (venv-side scripts run as `python -I <script>`, which keeps their folder off `sys.path`, so a split could not import its own parts); `plugins/smart_notes/config.py` (on the ADR-039 surface: a module on the list stays a module). Help-content modules are exempt as words, not logic.
5. **`plugins/<section>/<plugin>/`:** `plugins/` mirrors the settings window's sections — `reviewing`, `grading` (with `settings/` for the section's own settings), `editing`, `intelligence`, `progress`, `samples`, `general` — and `test_sections.py` keeps each component under the section its `group` names. `plugins/smart_notes` keeps its path (ADR-039). A plugin's `__init__` holds only its component; its helpers live in `domain/`, `services/`, `integration/`. God classes were split into collaborators the main class wires (`ProviderHub`, `OmniaInferRuntime`, `ConfigRepository`, `SettingsDialog`, `VoiceController`, the Auto Flip, Word Mastery and Smart Notes plugin classes, …).
6. **Tests mirror the source:** every folder under `tests/core`, `tests/plugins` and `tests/gui` is a package at the same path under `src/omnia`; `tests/scripts/` mirrors `scripts/`.
7. **`scripts/` is a package grouped by job, one class per tool:** `packaging/` (`AddonBuilder`, `AddonInstaller` over `AnkiFolders`/`FolderLinks`, `DependencyVendor`), `release/` (`AnkiWebPublisher`, `CoverageBadge`), `dev/` (`CloneSync`, `run_tests.sh`), `evaluation/` (the Assistant eval); `common.py` became `console.Utf8Console`. Every tool runs from the repo root as `python -m scripts.<group>.<tool>`.

### Rationale
- A rule that is only written down drifts; each rule above is an architecture test, so the next feature cannot quietly re-flatten a folder or grow a 1,500-line module.
- Keeping the import path through re-exports makes a split a local change: no importer, no user tool and no `monkeypatch` string elsewhere has to change, and the tests still say where private state lives.
- A `plugins/` tree shaped like the settings window lets a reader go from what they see to where it lives.
- One class per script makes the tools testable like the add-on, and `python -m` from the repo root removes the `sys.path` tricks the free-standing scripts needed.

### Consequences
- (+) The structure explains the code; the 8th module, the 601st line and a stray core-root module each fail a test.
- (+) Behaviour unchanged: persisted config keys, component ids, `pycmd` ops, sample ids, guide folders and the ADR-039 surface are byte-identical (ADR-010); screenshots and smoke runs match the pre-refactor `main`.
- (−) Internal import paths moved with no shims: an unmerged branch written against the old tree must be rebased onto the new paths.
- (−) The built `.ankiaddon` holds more, smaller files (896 → 1,048).
- (−) The `plugins/__init__.py` import block must keep registration order (alphabetical by id) rather than isort's section order, and is fenced off from isort.

### Alternatives considered
- **Compatibility shims at the old paths**: rejected; internal modules have no outside importers, and a shim keeps two addresses for one thing. ADR-039's surface is the only exception, and it did not move.
- **Keep `OVER_LIMIT` and `LONG_MODULES` as standing allowances**: rejected; an exception list that never shrinks is a second rule. Only exemptions with a reason that will not change remain.
- **`plugins/` grouped by kind (features / settings / facilities)**: rejected; the learner and the maintainer find things by section, and the kind is already the class.

---

## ADR-063: Sections own their settings; settings and facilities are components, not plugins
**Date:** 2026-12-06
**Status:** Accepted

### Context
Four "plugins" were not features a learner chooses. Display Interval and Grading Status explain the grading rather than change it and were already drawn as tabs of the Grading settings window (ADR-041, ADR-035); Sample Library hosts the sample features (ADR-040) and Word Lookup serves the clippers over loopback, so a switch for either could only break what depends on it. All four were still `FeaturePlugin` subclasses, so every consumer of the plugin list had to filter them out by special case, and nothing in the code said which section a setting or facility belonged to.

### Decision
1. **`Component`** (`core/plugin.py`) is anything Omnia hosts with a `PluginContext`: one id, one config section (`config_sections()`), one `on_enable`/`on_disable` lifecycle, and `starts_on(config)` (always, by default).
2. **`FeaturePlugin(Component)`** is the feature a learner switches on: a card, a pane, an entry in the `enabled` map; only it carries a tooltip, `enabled_by_default` and `ai_needs`, and only it starts from its stored switch.
3. **`SectionSetting(Component)`** (`core/sections/setting.py`) is always on and drawn as a tab of its section's settings window (Display Interval, Grading Status). **`SectionFacility(Component)`** (`core/sections/facility.py`) is always on with no switch and no tab (Sample Library, Word Lookup).
4. **`Section`** (`core/sections/section.py`) is declared once per `plugins/<section>/__init__.py` with **`@register_section`**: its `group`, its `settings` ids in tab order and its `facilities` ids. Ids are named, never imported, so a section package imports nothing from the components inside it; core holds only the mechanism and never learns which sections exist.
5. **One `COMPONENT_REGISTRY`** (`core/registry.py`, formerly `FEATURE_REGISTRY`) holds every kind: one id namespace (the one config sections and `pycmd` routing share), one activation order, one `@register`.
6. **`PluginManager.plugins()`** returns features only (the cards, sorted for display); **`components()`** returns every kind in registration order and **`component(id)`** looks one up by id.
7. **Nothing persisted changes (ADR-010):** component ids, config section names, `enabled` keys and `pycmd` namespaces are byte-identical. The manager never writes an `enabled` flag for a non-feature; a stale `[plugins.<id>] enabled = false` an older build left is kept and ignored, and `SectionSetting.switch_setting` seeds a former switch's replacement setting from it (ADR-035).

### Rationale
- The kind is a property of the class, not of a list some consumer filters; a new setting or facility is declared once, in its section, and every page follows.
- One registry keeps one id namespace: a setting and a feature cannot collide on a config section or a `pycmd` namespace, and activation order stays a single, pinned sequence.
- Sections declared beside their plugins keep `core` feature-agnostic, as the coupling rule requires.

### Consequences
- (+) The settings window, the Assistant's setup facts and the run-capture log read the kind from the class instead of special-casing ids.
- (+) `test_sections.py` keeps folder, `group` and section declaration in step.
- (−) Code that looks up a setting or facility must use `component(id)` / `components()`; `plugins()` no longer returns them, and an old call site that did would silently find nothing.
- (−) Two registries to know about (components and sections), though a section holds only ids.

### Alternatives considered
- **Keep them as `FeaturePlugin`s with an "always on" flag**: rejected; every card-shaped attribute (tooltip, default switch, AI needs) would stay on classes that have no card, and every consumer would keep filtering.
- **A separate registry per kind**: rejected; it would split the id namespace the config sections and `pycmd` routing depend on, and give activation more than one order.
- **Sections declared in core**: rejected; core would then know which features exist, against the coupling rule.

---

## ADR-064: A plugin may own several bottom-bar buttons; Auto Flip's answer can be held (amends ADR-038, ADR-019)
**Date:** 2026-12-06
**Status:** Accepted

### Context
Voice Answer's Pronunciation check was reachable only through a button inside the card's back. On a back with an image or an `@import` stylesheet Anki swaps `#qa` after `reviewer_did_show_answer`, and the button was wiped; on a long back, a template that draws the spoken result itself, or a quiz card answered through the voice input seam, it was missing or out of sight. The bottom bar keyed every button by plugin id (one per plugin) and could not show a button that exists but cannot act yet. Auto Flip could hold a question but not an answer, so with the check's panel open the timer graded the card while it was being read.

### Decision
- `BottomBar.add_button(plugin_id, button, name="")` / `show(plugin_id, look, name="")`: a plugin's further buttons are named and go by `<plugin id>.<name>`; each sorts by its own order key; a click still sends the owning plugin's `omnia:<plugin>:<op>`; `remove_button(plugin_id)` removes all of them.
- `ButtonLook(enabled=False)` draws a dimmed button (`aria-disabled`), ignores clicks, and its tip says what makes it available.
- Order keys: 10 Voice Answer 🎤, 15 Voice Answer 🗣 (`voice_answer.pron`), 20 Grading Status ⚖.
- `auto_flip.runtime` gains `hold_answer(card_id)` / `release_answer(card_id)`: a held answer is not graded by timer; release re-arms it with its full delay; answering ends the hold. Callers look the calls up with `getattr`, so an older Auto Flip is left alone.
- Reviewer-side drawing that must survive the answer render runs through Anki's `_queueAction` inside a try/catch (`VoiceView.after_render`).

### Consequences
- (+) The check is reachable on every back, by bar button and shortcut, whatever the template.
- (+) A plugin with two controls needs no second plugin id; teardown stays one call.
- (+) Reading the panel never races Auto Flip's grade.
- (−) The 🗣 sits in the bar even when the 🎤 is moved to a corner or hidden.

### Alternatives considered
- **A pseudo plugin id**: rejected; a second router namespace that a disable could leave behind.
- **Hiding the 🗣 instead of dimming it**: rejected; the row would shift ⚖ on every card.
- **Suspending Auto Flip (Ctrl+J)**: rejected; that is the learner's own toggle.

---

## ADR-065: A feature row's model is a cascading menu; model lists load when opened, with no reload buttons (amends ADR-060, ADR-061)
**Date:** 2026-12-06
**Status:** Accepted

### Context
ADR-060 drew a feature's model row as one native select holding Omnia's default, every builtin size and every remote provider's models in optgroups. It could not show where a model runs or what its catalog warns of, asked every endpoint for its list as soon as a pane drew, and kept a ↻ entry. The full layout had three selects, Keys still had free-text model boxes with "↻ Load models", and the server kept its selection across a CPU/GPU switch, so a model unfit for the new mode stayed selected.

### Decision
- The compact model control is ONE button showing the choice (`builtin::<engine> · <model>`, `remote::<endpoint> · <model>`, `Omnia's default — …`) that opens a cascading WAI-ARIA menu: Omnia's default / Builtin ▸ engine ▸ model / Remote ▸ endpoint ▸ model. Each model carries its CPU/GPU badge and the catalog's warning; each endpoint its server's mode once known.
- The full layout is two selects: Provider (one list: Omnia's default where offered, builtin engines, remote providers) and Model.
- A model list loads when its provider is chosen or its submenu opens; loading and failure are entries inside the list, with Retry. No reload button for any model or voice list; no free-text model box.
- Endpoint answers carry each model's facts (`ModelFacts`: runs_on, note, warn) and the server's `mode`.
- Switching an omnia-infer's mode swaps every selected model marked `viable:false` in the new mode for that mode's default (else recommended, else first viable), in the same setup request, after one confirm naming each swap.
- Storage unchanged (ADR-010).

### Consequences
- (+) A row stays one line yet shows where each model runs and what to avoid; endpoints are asked only when looked at.
- (+) One choice model drives both layouts.
- (−) A model served from a hand-written config, or typed before this change, appears as "(saved)" until changed.
- (−) In a narrow pane a submenu opens below its parent.

### Alternatives considered
- **A single select with richer labels**: rejected; no badges/warnings, no lazy groups.
- **A drill-down single-panel menu**: rejected in favour of the cascading menu the maintainer asked for.
- **Keep a ↻**: rejected; a list is asked when opened, and a failure offers Retry where shown.

---

## ADR-066: Every guide follows one learner-first template; screenshots come from a scratch-Anki harness (amends ADR-031, ADR-036)
**Date:** 2026-12-06
**Status:** Accepted

### Context
The in-app guides grew to 100–450 lines with many topic tabs; the maintainer read them and still did not know what a feature was for. Pictures were taken ad hoc and went stale with every UI change.

### Decision
- Every guide (plugins, Omnia surfaces, sample guides; EN and VI with the same section count) has these tabs: **How to use** (what it does in as few words as possible, then one worked study flow as numbered steps with one screenshot per step; settings named inline in bold where the flow touches them — no Settings tab), **Watch out** (verified interactions and what to do), **When something looks wrong** (short table), **Where** (optional, last). No big paragraphs; usage only.
- Screenshots are produced by `python -m scripts.dev.guide_shots` from per-guide JSON shot lists: a scratch Anki base folder with a synthetic collection, Anki's own interpreter, offscreen; canned STT/TTS/LLM; deterministic PNGs named `NN-<step>[.vi][.dark].png`, capped in size, privacy-checked; real Anki base folders refused.

### Consequences
- (+) A learner sees what a feature does and how a study session looks with it in a minute; pictures are re-shot after a UI change with one command.
- (−) Shot lists must be kept in step with the UI; the harness needs Anki's interpreter (not available on CI, where only its schema/size tests run).

### Alternatives considered
- **Keep topic tabs and add a summary at the top**: rejected; length was the problem.
- **Hand-taken screenshots**: rejected; not reproducible, and they risk showing private data.

## ADR-067: Each model runs in a mode of its own — CPU | GPU per model row, Remote ▸ endpoint ▸ mode ▸ model (amends ADR-061, ADR-065)
**Date:** 2026-12-06
**Status:** Accepted

### Context
ADR-061 put one mode (CPU or GPU) on a whole omnia-infer server, chosen in a "Models & mode" section of its Keys card, and ADR-065 badged a whole endpoint with that mode in the cascading menu. A learner could not run speech recognition on the processor and a text model on the GPU of the same server; the GPU row showed for a server with nothing on the GPU; and a model-free install's card read "0 text · 0 image · 0 speech model(s)", as if the server could run nothing. omnia-infer 0.5 runs each model in its own mode (`selection.choices`, `selection.on_gpu`, `PUT /setup` per kind, `POST /stop {"device"}`, per-device idle timeouts).

### Decision
- On an omnia-infer endpoint card each model row (Text, Image, Speech) is the server's catalog for the row's mode beside a CPU | GPU control. A pick — a model, or the other mode — sends that kind's `{model, mode}` (`PUT /setup`; a 0.4 server gets its older form and moves as a whole). An unsupported mode is disabled with its reason; there is no fallback. "Models & mode" is removed.
- A key that may only use the server sees the catalog with only what is served selectable, and is told to paste an admin key; an API key with the admin scope needs no second key. A model-free server says "No model chosen yet — pick one per row".
- The GPU row is usable only while a model of the card computes on the GPU (`on_gpu`); on 0.5 its Stop and Auto-stop act on the GPU's models only.
- Omnia's default cards are Provider | Model | Mode: CPU | GPU for an endpoint with modes, a builtin engine's device read-only, nothing for a cloud API. The feature panes' menu is Remote ▸ endpoint ▸ CPU | GPU ▸ model, with no mode on the endpoint itself; the button reads `remote::<endpoint> · <model> · GPU`.
- A choice names its mode; requests to the endpoint stay OpenAI-compatible (the model id only), the mode being the server's selection. Once a page has SAVED a choice in a mode the server is not serving, Omnia asks the server to load it there when the card's key is an admin key, else says what it runs ("ask its admin or pick CPU"). A pick alone asks nothing (a form's Undo must not leave a download behind).
- Storage is additive (ADR-010): `text_mode` / `image_mode` / `stt_mode` on the endpoint, `[stt].endpoint_mode`, an optional `mode` in `[ai_presets]` choices (written only when said), a `model_source` field's optional `mode_key` (Voice Answer's `recheck_mode`). `ServedSelection` is the one reading of a server's selection, 0.4 and 0.5 alike. The local runtime is pinned to omnia-infer 0.5.0.

### Consequences
- (+) Text on the GPU and speech on the CPU of one server; each list shows what runs in that mode; the GPU controls appear only when there is a GPU to free.
- (+) A model-free or use-only server tells the learner what to do instead of looking empty.
- (−) A choice whose mode the server refused keeps its mode stored; requests then run wherever the server serves the model (the refusal was said at pick time).
- (−) With a 0.4 server a row's mode still moves every model, and a per-model choice in another mode is refused with where to switch.

### Alternatives considered
- **Keep one mode per server**: rejected by the maintainer; it forces unrelated models to move together.
- **Mode as a request parameter**: rejected; requests stay OpenAI-compatible and the server owns where a model runs.
- **Ask the server on every pick**: rejected; a pick in a Save/Undo form is not a commitment, and asking may start a download.

## ADR-068: The local runtime is a server that shows its address; it adds no endpoint (amends ADR-049, ADR-061)
**Date:** 2026-12-06
**Status:** Accepted

### Context
ADR-049 had omnia-infer's install register an endpoint of its own, "omnia-infer (local)", marked
`runtime = "omnia_infer"`, and keep it in step on every start. A learner who had already added an
endpoint for the same server saw it twice in every model picker (`remote::omnia-infer (local)` beside
their own). The maintainer decided the runtime should behave like any server: installing it gives an
address and a key, and the learner adds the endpoint themselves.

### Decision
1. **Install adds nothing to Keys.** Install, start and Restart create or update no endpoint. Once
   installed (running, idle or stopped) the row on Native runtimes shows the address it serves on and its
   key (masked, Show, Copy) and one line, "Add it in 🔑 Keys as an endpoint to use it", with an ⓘ saying how.
   Nothing writes config for the learner.
2. **The key belongs to the runtime.** It is kept in the secrets store as `runtime.omnia_infer.api_key`
   (`RuntimeKey`), never in a TOML or a log. Uninstall keeps it, so a reinstall adopts the same key and
   the learner's endpoint keeps working. Until it is stored, the key on an older build's registered
   endpoint is read.
3. **An endpoint is the runtime's by its address.** A Base URL with a loopback host (`127.0.0.1`,
   `localhost`, `::1`) and the port the runtime was given is this computer's omnia-infer
   (`ServedEndpoints`); so is an endpoint still carrying the old `runtime` mark. Uninstall forgets the
   port, so a server of the learner's own that later takes it is never answered "omnia-infer is not
   installed". The waker registry resolves a waker by name, else by address (`endpoint_waker`,
   `ServingWaker.serves`), so the hub, the model lists, the Assistant's chooser and the Keys card wake
   and recognise it with no mark on the endpoint. ADR-049's lifecycle rule is unchanged.
4. **Endpoints holding the runtime's key are aligned with it.** The key is stored the moment install
   adopts it (before any start), so the key the row shows is always the stored one. After every
   successful start, and on New key, every endpoint whose key (stripped) is the runtime's key — or
   the one New key just replaced — and whose Base URL is a loopback address on another port is pointed
   at the runtime's current address, and one holding the replaced key gets the new key. This is
   idempotent and covers a port taken by another program, a reinstall that landed on another port and
   restarts alike. An address alone proves nothing (another program may hold that port, and the
   learner's endpoint for it stays as they made it). A key lost from the secrets store is made anew and
   shown; nothing holds it yet. No endpoint is ever added.
5. **The endpoint an older build registered is left alone.** It is no longer created or updated, and
   never removed for the learner: it stays an ordinary endpoint, with its `runtime` mark (so the
   Assistant's default chooser and the hub keep finding it), which the learner deletes in Keys if they
   do not use it. At profile open its key is copied to the runtime's own secret when none is stored
   (`RuntimeKey.keep_registered`), so deleting it never loses the runtime's key.
6. The Keys card's "same server as omnia-infer (local)" note (ADR-067) becomes "This is this computer's
   omnia-infer" on a card a registered waker serves (its address, or the old mark while that runtime is
   on this machine); such a card has no admin-key field and no balance note, as the registered one had.

### Rationale
- One way to reach a server: the learner names it and sees exactly one entry per endpoint they made.
- Detection by address needs nothing stored on the endpoint, so a learner-made endpoint, a renamed one
  and an older registered one are recognised the same way, and a remote omnia-infer is never mistaken
  for the local runtime (its host is not loopback).
- Settings live in `providers.toml` and `machine.toml`, shared by every Anki profile on the machine,
  while the places that pin an endpoint (presets, Smart Notes fields) are per collection: no scan of the
  open profile can prove an endpoint unused, so none is removed automatically (a first version of this
  ADR tried; review found it could delete what another profile used).
- Rewriting an endpoint because of its address alone could overwrite the learner's endpoint for another
  server on that port; holding the runtime's key is proof, an address is not.

### Consequences
- (+) No duplicate endpoint after an install; the row is the single place to copy the address and key.
- (+) A reinstall (on any port), a port move, a failed first start and New key keep an endpoint made
  with the runtime's key working.
- (−) A fresh install needs one more step: adding the endpoint in Keys (the row and the guide say how).
- (−) A learner upgrading with the old auto endpoint and an endpoint of their own sees both until they
  delete one in Keys (the guide says so).
- (−) A key lost from the secrets store is made anew and shown on the row; the learner pastes it into
  their endpoint.

### Alternatives considered
- **Keep registering, hide the duplicate**: rejected; two ways to configure one server, which ADR-022
  already removed for the self-hosted slot.
- **An "Add to Keys" button on the row**: rejected by the maintainer; nothing writes config without the
  learner doing it in Keys.
- **Remove the old endpoint once if nothing names it**: rejected after review; the scan sees one profile
  while the deletion is machine-wide.
- **Always remove the old endpoint**: rejected; it may be what a feature or a synced field is pinned to.
- **Follow endpoints by address**: rejected after review; it repointed a learner's endpoint for another
  server that had taken the port.

## ADR-069: The Assistant answers from every named guide, Omnia's code and the learner's templates and notes, and never shows an unchecked draft (amends ADR-047, ADR-056, ADR-058)
**Date:** 2026-12-06
**Status:** Accepted

### Context
A learner asked, in Vietnamese, what happens on Interview Speaking with Typing Accuracy and Overdue Guard on but Memory Stages off. Only one passage reached the model: retrieval picked one passage per section (a long sample guide outranked the three feature guides it mentions), and the prompt budget (3,600 tokens) was estimated entirely at the Vietnamese rate, so the setup and collection facts pushed three of four passages out (log: about 4,000 estimated, 2,650 real). The model's draft streamed, the audit removed all of it, and the pane said "the guides don't say": an answer appeared, vanished, and was blamed on the guides. A second question (the grading order of three graders) kept one passage too, and the only paragraph that survived was the model echoing the collection block's first line, "The learner's own collection. [C]". The maintainer then asked that the Assistant's knowledge be complete: Omnia's own code, its companion repositories, and the learner's card templates and notes.

### Decision
- **What a question names comes first.** `TopicResolver` finds the features (name or id) and samples (title) a question names, with their guide and their code package. `PassagePicker` picks per pool: each named topic's best piece first, then the guides those pieces link to (Grading Status for the order), then a named topic's strong pieces, then the rest; pieces, not sections (a translation never twice); in the answer's language where the page has it.
- **Pools, each with its own index and quota:** guides (7), code (2, or named features + 2 up to 5; searched with a small glossary of the code's words for the learner's, accented words left out), card templates (2, when a note type or template is named or a side is asked about), notes (2, only with "Include card contents", and only for a question about a card's content or naming a note type). Every pool's reserved passages precede any pool's fill, so trimming loses a fill first.
- **Budget sized to omnia-infer 0.5's 8,192-token request:** 6,000 input tokens, 500 out, ≤ 16 sources of ≤ 1,500 characters; each line estimated at its own language's rate.
- **Code is knowledge, indexed apart:** Omnia's `.py/.js/.css` (not tests, not the Assistant's own modules, which talk about every feature) cut by function, class (with its attributes) and method, cited `path:symbol`; omnia-infer and the clippers from `knowledge/subrepos.json.gz`, packed at build time from the `3rdparty/` submodules (about 320 KB). The scope guard keeps measuring against the guides alone. Code is indexed without word pairs.
- **The learner's templates and notes:** `CollectionIndex` holds every note type's template sides and styling and, with card contents allowed, the 3,000 notes changed last, refreshed before each question on the collection thread, reading only notes whose modification time changed. A template or field that reads as an instruction is withheld.
- **Citations say what they are:** a guide section, `path:symbol`, `note type › card › side`, or a note (opens in Browse, only one an answer cited). A non-guide source opens exactly what the model read. The prompt gives each source its `kind`; code is explained in plain words unless the learner asks for code. Every kind is audited: a paragraph is checked against what it cites, nothing uncited survives.
- **No unchecked draft is shown as the answer:** the stream is a dimmed draft under "checked against its sources before it is shown"; when the audit removes everything the reply is `UNMATCHED` ("couldn't be matched to its sources"), distinct from `UNKNOWN` (the model said NO_ANSWER). A paragraph whose words only name its sources is no claim. The audit logs what it dropped, by rule, as counts and support shares. The collection block no longer opens with a sentence a model can copy.

### Consequences
- (+) The two learner questions now reach the model with every named feature's guide, Grading Status and the sample's answering pieces, in Vietnamese for a Vietnamese answer, and with the graders' code and the ease pipeline (pinned by `tests/core/assistant/test_grounding.py` and the eval set).
- (+) An answer that vanishes says why; the log says which rule removed what.
- (−) Prompts are longer (up to about 6,000 tokens): slower on a CPU model.
- (−) The code index costs about two seconds to build when the pane first opens, and some 40 MB while the window is open.
- (−) The release workflows check out the submodules; a build without them ships no bundle.

### Alternatives considered
- **One BM25 index across all kinds:** rejected; code's vocabulary would change the guides' idf and the scope guard's calibrated thresholds (ADR-018), and scores of different kinds do not compare. Pools with quotas give each kind its share instead.
- **Embeddings:** rejected for now; a model download and a native dependency, against ADR-047's offline, pure-Python retrieval.
- **Hiding the stream until the audit ends:** rejected; a CPU model writes for 10-20 s, and a dimmed draft shows progress without passing for the answer.

---

## ADR-070: The Assistant is a tool-calling agent inside its guarded workflow; the agent is a core seam (amends ADR-047, ADR-058, ADR-069)
**Date:** 2026-12-06
**Status:** Accepted

### Context
Through ADR-069 the Assistant was a fixed workflow: scope guard → passages retrieved by BM25 → one model call → answer audit. Retrieval decided what the model could know, so a question whose wording missed the right page got a wrong or empty answer however capable the model was, and questions about the learner's own words ("how is my word *resilient* doing?") could not be answered at all: no index held a note's schedule. The maintainer asked for a standard agent — the model decides what to look up — kept inside the same guards, placed in core so other AI features can reuse it, with the "What is sent" panel removed and the card-contents switch turned into one plain switch, on by default.

### Decision
- **A generic agent seam, `core/agent/`** (no plugins, no `aqt`/`anki`): `Tool` (name, description, JSON-schema arguments, `read_only`, `run(args) -> ToolResult`), `ToolRegistry` (a read-only registry refuses a tool that writes, at registration; every call is checked: unknown tool, unreadable or wrong arguments), `AgentPolicy` (4 model calls, the last offered no tool; 4 calls a round; an observation cut to 4,600 characters and a round's to 4,800; no more tools past 6,000 estimated input tokens or 120 s), `AgentTrace` (each step's tool, argument names, size, time; never an argument's value in the log), `AgentLoop` (ReAct: model → checked calls run in order → screened observations as `tool` messages → repeat). A bad call or a failing tool is an error observation, never an exception; Stop closes the model's stream and raises.
- **Tool calling in the provider layer:** `LLMProvider.supports_tools`, `chat_with_tools(messages, tools) -> ChatTurn` and `stream_chat_with_tools` (text pieces, then the turn) as new methods (ADR-016), over vendor-neutral `ChatMessage`/`ToolSpec`/`ToolCall`/`ChatTurn` (`core/providers/llm/chat.py`). The OpenAI-compatible family (OpenAI, OpenRouter, every endpoint, omnia-infer) streams calls over SSE; Gemini (AI Studio and Vertex) uses function calling, echoing thought signatures. The waking and recording wrappers forward both. `openai_compatible.py` (595 lines) became a package: provider, stream decoder, listed model, tool wire.
- **The Assistant's turn:** the scope and injection guard first, unchanged; then, for a provider that can call tools, `AgentTurn`: a small pack (`ContextBudget.agent()`: 4 guide passages, the facts, the setup when shared, the thread, and, last, "First call the tools this question needs"; no collection facts — shown a deck's counts, qwen3-4b answered a question about one word from them and called no tool), then the loop over read-only tools — `search_guides`, `search_code` (ADR-069's indexes); with "Use my collection", `list_decks`, `deck_stats`, `get_templates`; with "Let the Assistant read my cards" too, `search_notes` (Anki's search syntax) and `get_note` (fields, and each card's due, interval, ease, stability, recall, lapses). Collection reads run on Anki's collection thread through `CollectionContext.read` (the existing `query_collection_and_wait` hop), never on the Qt main thread.
- **Grounding stays:** every tool result is `<source>` blocks entered in one `SourceLedger` per question, beside the pack's sources; the audit checks each paragraph against what it cites, tool results included, and drops anything uncited. Tool results are data: a field, template or title that reads as an instruction is withheld, and the whole observation is screened line by line.
- **Small local servers:** a request the server refuses as over its context (llama.cpp's `exceed_context_size_error`; a running omnia-infer gave 4,096 tokens a request) is asked once more with every observation cut to 900 characters and no tools. An answer that cites nothing at all is sent back once, with no tool, to be rewritten with its sources' markers (qwen3-4b forgot them after reading tool results); the rewrite is audited like any answer.
- **Fallback:** a provider without tools, or one that refused them this session (400, 422, 501 on the first call), answers the ADR-069 way in one call (`WorkflowTurn`); a 404 or 500 before anything is tried that way once, unremembered.
- **The pane:** a dimmed step line ("Searching your notes for resilient…") replaces the draft while a tool runs; the audited answer replaces both. A deck source opens its numbers and offers Browse; a note, Open in Browse. "What is sent" is gone (panel, op, strings, tests, guide). "Include card contents" is "Let the Assistant read my cards", stored under the same key (`include_cards`, ADR-010), now on unless the learner set it off.
- **Language and small talk:** the answer is in the question's language (`core/lang/LanguageGuess`), not the interface's. A greeting, thanks or "ok" is `SMALL_TALK`: a short reply in that language saying what the Assistant can help with, no model call. "My word / thẻ … của tôi" counts as an Anki term for the guard.
- **Package hygiene in the same change:** `core/assistant/service.py` became `service/` (service, the two turns, the draft stream, small talk); `tools/` holds the Assistant's tools in `knowledge/` and `collection/`; the knowledge base's loose helpers moved into its classes.

### Rationale
The model, not a lexical ranker, is best placed to decide what a question needs; a loop of read-only lookups bounded by a policy gives it that without giving it any write. Keeping the guard before and the audit after means the agent changes how evidence is gathered, not what may be shown: an answer is still only what its sources say. A generic seam in core lets Smart Notes or a future feature reuse the loop with its own tools.

### Consequences
- (+) Questions retrieval used to miss are answered from what the model looked up; the learner's own words, decks and templates are answerable with their real numbers.
- (+) One audit and one citation model for every source, pack or tool.
- (−) Up to 4 model calls per answer: slower on a CPU model, though llama.cpp reuses the prompt prefix between rounds.
- (−) A small model may call tools poorly; the policy bounds it, the audit catches unsupported claims, and the fallback keeps providers without tools working.
- (−) llama.cpp needs Jinja templates for tool calls; a server without them falls back to one call.

### Alternatives considered
- **More retrieval heuristics in the workflow:** rejected; each fixed one question and missed the next.
- **Letting the model answer from tool results without the audit:** rejected; it would end ADR-047's grounding guarantee.
- **Tools that write (suspend, edit):** rejected for now; the Assistant tells the learner where to change things (rule 7). A read-only registry enforces it.
- **The agent inside `core/assistant`:** rejected; it is a seam other AI features should reuse, so it knows nothing of the Assistant.

---

## ADR-071: Every model runs in omnia-infer; Omnia only calls providers (supersedes ADR-005 for providers; amends ADR-049, -057, -061, -067, -068)
**Date:** 2026-12-07
**Status:** Accepted

### Context
Through 0.5, three local engines ran inside Omnia's own process or its own venv sidecars (`faster_whisper.py`, `tts/local/` — piper, Kokoro, viet-tts — and the speech sidecar's server), each with its own download, device-detection and process-management code, duplicating what omnia-infer 0.6 now does once, properly, for every engine (ADR-061's own history: 0.3 `omnia-llm`, 0.4 renamed and hardened, 0.5 per-model modes). Keeping both meant two places a model could be "installed", two ways a mode could be chosen, and a steadily growing `tts/local/` package that was never going to stay within the package-size ratchet. omnia-infer 0.6 is the single place models run, period: one typed `/admin` + `/v1` API, engines in their own environments it owns (§2 of the switch-over design).

### Decision
- **Every model Omnia can use runs in omnia-infer**, reached over HTTP like any other endpoint. Omnia keeps no model-running code of its own: no local STT/TTS engine, no device detection, no size ladder, no per-engine sidecar process.
- **ADR-005 (the venv-sidecar mechanism) is superseded for providers**: no feature plugin spins up its own venv runtime anymore. The mechanism itself stays for exactly two tenants that are not AI providers — the managed omnia-infer runtime (ADR-049, ADR-061) and the audio codec (`core/audio/sidecar.py`, PyAV; it cuts cloud voices for cloze audio, never runs a model).
- **ADR-015/ADR-029's data rules move to the server**: what used to be "where Omnia keeps a downloaded local model's weights, and that uninstalling frees them" is now omnia-infer's own `{home}` contract (ADR-029 already pointed there for the managed runtime; this closes the same question for every OTHER model too, since there is no other model left).
- **D2 — no implicit local provider**: Omnia never assumes a local engine exists or is reachable. A picker that offered "the builtin engine" automatically before now offers nothing until the learner sets up a provider — a cloud key or an endpoint (ADR-075 records the speech-recognition instance of this).
- **D3 — engine environments are owned by omnia-infer only**: Omnia never creates, inspects or removes an engine's environment directly; that is `prepare`/`remove`'s job inside omnia-infer (ADR-074), on this computer's own runtime only (D7, ADR-076).
- Amends ADR-049 (the managed runtime is now the ONLY local model runtime, not one of several), ADR-057 (its `builtin`/`remote` locality split is retired by ADR-073), ADR-061 (the model-free-runtime principle now covers every kind, not just the ones 0.4 already reached over HTTP), ADR-067 (per-model modes apply uniformly, with no separate "builtin device, read-only" case) and ADR-068 (unchanged in substance: installing omnia-infer still adds no endpoint by itself).

### Consequences
- (+) One download path, one device/mode story, one failure vocabulary (`setup_error_text`) for every model, cloud or local.
- (+) `tts/local/` (piper, kokoro, kokoro_server, managed_server, voice_models — six modules, at its package-size ceiling) and `stt/faster_whisper.py` are deleted outright; ~3,700 lines of engine-lifecycle code leave Omnia.
- (+) The dev `models/piper/` voice and its Git LFS rule go with it: nothing to package, nothing to keep current with a new build.
- (−) Every local model now needs omnia-infer installed and a key added in 🔑 Keys (two steps instead of "it just works"); ADR-068 and the Native runtimes page's own install card carry that cost.

### Alternatives considered
- **Keep the local engines beside omnia-infer, as a fallback**: rejected; two ways to run the same model is the duplication this ADR removes, and a fallback nobody exercises rots silently.
- **Move the engines into omnia-infer but keep Omnia's own device-detection as a sanity check**: rejected; omnia-infer's own catalog (`/v1/models`, `/admin/models`) already reports what a mode can run and why not — a second opinion in Omnia would drift from it.

---

## ADR-072: The omnia-infer contract is a vendored stdlib client
**Date:** 2026-12-07
**Status:** Accepted

### Context
Every `core/providers/infer/` class needs to build requests and parse responses for omnia-infer's typed `/admin` + `/v1` API — dataclasses, error codes, a codec, a transport. Hand-rolling this a second time in Omnia (after it is already written and tested in the omnia-infer repository itself) would drift the moment either side changed a field name. Omnia vendors third-party deps (CLAUDE.md: pure-Python, cross-platform, no compiled wheels); the omnia-infer project already publishes a `client/` subdirectory built to exactly that constraint for this purpose.

### Decision
- **`omnia_infer_client` is vendored** into `vendor/universal/`, pinned by the tagged source archive's URL **and** its SHA-256 digest (`requirements/requirements-vendor.txt`, `#sha256=…&subdirectory=client` selecting the client distribution out of the omnia-infer monorepo) — pip refuses to install a re-tagged or tampered archive under that name.
- **The pin is one set of constants** (`core/runtime/omnia_infer/spec.py`: `VERSION`, `_ARCHIVE`, `_SHA256`, `PACKAGE`), read by both the vendoring step and the managed runtime's own install, so bumping to the next omnia-infer release is a one-place change (confirmed in practice: 0.6.0 → 0.6.1 → 0.6.2 during this same migration, each a change to these three lines plus a re-vendor that touched only the client's own `__version__` string).
- **The client is stdlib-only** (dataclasses, no pydantic, no `requests`): pydantic v1 is already a vendored, patched dependency for Omnia's OWN config models (ADR-006), and a second, different-major-version pydantic inside the client package would either conflict or silently shadow it. A `Transport` protocol (`request`/`stream`) is injected rather than importing an HTTP library, so `core/providers/infer/transport.py` adapts Omnia's own `HttpClient` to it — one HTTP stack in the add-on, not two.
- **`InferClientFactory`** (`core/providers/infer/client_factory.py`) is the one place that builds `InferClient`/`AdminClient` instances from an endpoint's config dict (`base_url`, `api_key`, `runtime`); every `core/providers/infer/*` class takes the factory, never the vendored package directly, so a test injects a fake one with no network.

### Consequences
- (+) The request/response shapes are the SAME code on both ends of the wire; a 0.6.x contract change that the client package picks up reaches Omnia by re-vendoring, not by hand-editing dataclasses to match a changelog.
- (+) No new runtime dependency conflict: nothing beyond the stdlib ships inside the client.
- (−) A contract change that is NOT yet in a tagged omnia-infer release cannot be vendored early; Omnia's pin always trails the server by at least one release (by design: Omnia vendors tagged releases only, never `main`).

### Alternatives considered
- **Hand-written request/response dataclasses in Omnia**: rejected; exactly the duplication this ADR avoids, and the first thing to drift.
- **A `requests`-based client**: rejected; `requests` is not vendorable under Omnia's pure-Python/no-compiled-wheel rule in every case, and Omnia already owns a retry-aware `HttpClient`.

---

## ADR-073: A provider is shown by its own name; the menu is Provider ▸ (mode) ▸ model (amends ADR-057, ADR-060, ADR-065, ADR-067)
**Date:** 2026-12-07
**Status:** Accepted

### Context
ADR-057 drew every model choice from two sources, "Builtin" (Omnia's own engines) and "Remote" (a cloud API or any endpoint), labelling each `builtin::<name>` / `remote::<name>`. Once no model runs inside Omnia (ADR-071), "builtin" is empty by construction and the whole two-source split, its menu level and its label prefix mean nothing — they only ever existed to tell "runs on this computer" apart from "reached over the network", and every provider is reached over the network now. The maintainer's instruction (D-decisions in the switch-over design): a provider is named by itself; the learner tells "my own omnia-infer" from "a cloud API" by a quiet hint, not a prefix glued onto the label.

### Decision
- **One ordered provider list, no Builtin/Remote level.** `ModelSources.payload()` (`core/providers/views/model_sources.py`) returns `{"kind", "providers": [...], "inherit"?}` — `providers` already ordered (the learner's own endpoints first, this computer's own ahead of any other; then cloud providers by display name) and labelled; no more `{"builtin": [...], "remote": [...]}` split.
- **`ProviderLabels`** (`core/providers/views/provider_labels.py`) names a provider by its own display name (a cloud provider's registered name, or an endpoint's own label) and gives it a quiet kind hint, never a prefix: *"omnia-infer · this computer"* for the learner's own managed runtime, *"omnia-infer"* for another omnia-infer-compatible endpoint, *"OpenAI-compatible"* for any other endpoint. `.ordered()` places endpoints first (this computer's own first among them), then cloud providers alphabetically by label; `.needs_hint()` says when two providers' labels collide, so the closed control's own line carries the hint too, not only the open menu.
- **`EndpointKinds`** (new, `core/providers/views/endpoint_kinds.py` — **a placement deviation from the design's suggested `core/providers/endpoints/`**: that package was already at the 7-module package-size ceiling, and `core/providers/views/` already owns every other label/ordering concern `ModelSources`/`ProviderLabels` need) says what kind of endpoint a `custom:<label>` id is (`EndpointKind.omnia_infer`, `.this_computer`), feeding both the hint and whether the picker opens a CPU | GPU level for it.
- **The shared JS controls drop the level accordingly** (`gui/web/model-source.js`, `gui/web/model-menu.js`, `gui/web/feature-models.js`): a provider is a direct entry of the picker's Provider select / the menu's top level, with its own submenu only when it has models, a CPU | GPU level, or is a live endpoint. A provider with neither is one pick, same as "Omnia's default" always was.
- **The layout is Provider | Model | Mode** (ADR-067's Mode column unchanged in meaning): Mode only for a provider that opens a CPU | GPU level (an omnia-infer endpoint); no more "a builtin engine shows its device, read-only" case, since no provider is builtin anymore.
- **A new architecture test** (`tests/architecture/test_no_locality.py`) fails if `builtin::`, `remote::` or `locality` (the retired source attribute) appears anywhere in `src/omnia` or the in-app guides — guarding against the old design creeping back in, in code or in words a learner would read.

### Consequences
- (+) One ordered list is simpler to reason about and to test than two parallel ones with a merge rule; the shared controls lost a whole menu level.
- (+) A learner no longer has to learn what "Builtin" and "Remote" meant; every provider just has a name, like any provider elsewhere in the window (Keys, the catalog).
- (−) A provider whose label collides with another's (two endpoints both labelled by a generic name) now relies entirely on the hint to tell them apart; `needs_hint()` exists specifically to make that case never silent.
- (−) Every consumer of the old `{"builtin", "remote"}` shape — about a dozen test files across `tests/gui/` and `tests/core/providers/views/` — needed rewriting to the new shape in the same change; done in this PR.

### Alternatives considered
- **Keep the two-source label, drop only the now-always-empty Builtin group**: rejected; a "Remote" label on every provider says nothing once there is no Builtin to distinguish it from — the word becomes noise, not information.
- **A per-provider icon instead of a hint string**: rejected for now; hints are already bilingual `Text` pairs the i18n glossary enforces, and an icon set is a larger, separate piece of work with no behavioural upside yet.

---

## ADR-074: A model's environment is prepared in Native runtimes; its weights download at the pick (amends ADR-061, ADR-067)
**Date:** 2026-12-07
**Status:** Accepted

### Context
omnia-infer 0.6 splits "can this engine run at all" (its environment: the engine's own venv, a GPU runtime like CUDA, a llama.cpp build) from "which model, with its weights" (D4 in the switch-over design). Conflating the two — as implicitly happened when picking a model locally used to mean "download and run it" in one step — means a pick in 🔑 Keys could silently start installing hundreds of megabytes of engine runtime the learner did not expect from a settings-form save.

### Decision
- **Native runtimes → prepare.** Installing an engine's environment (and, for a GPU mode, its GPU runtime) happens on the **Native runtimes** page, on THIS computer, by the learner's own action (`InferAdmin.prepare()`, local-only — D7, enforced by `ServedEndpoints`). It never downloads a model's weights.
- **🔑 Keys and every model picker → pick.** Choosing a model on an endpoint's card or in any feature's model row downloads ONLY that model's weights if missing, then loads it (`InferAdmin.pick()` → one `PUT /admin/selection` on Save). There is no 0.5 fallback: Omnia is experimental with no users, so a server older than 0.6 gets one plain "needs omnia-infer 0.6 or newer" message. A pick never prepares an environment.
- **Inference never downloads.** A request for a model that is not ready answers `model_not_served` (ADR-061/-067's existing contract), never an implicit background fetch mid-request.
- **ADR-067's rule stands**: only a SAVED choice asks the server to serve something; an Undo in the form never leaves a download running on either side of this split.
- **D7, carried forward in ADR-076**: a pick (weights) is the one Omnia action that may touch a REMOTE server too (its operator chose to let keys pick what is already prepared there); prepare (environment) never is.

### Consequences
- (+) A learner changing a model choice in a settings form gets exactly what the form promises: a model switch, at most a weights download — never an unexpected multi-hundred-megabyte environment install.
- (+) **Native runtimes → Models** (`ModelLibraryController`, `04-model-library.js`, `ModelLibraryView`) lists `GET /admin/models` by kind with a CPU/GPU chip per mode this machine allows, greyed reasons, Prepare with size, progress, cancel and retry, and Remove; pickers list only prepared models, marked Ready or "downloads N MB".
- (−) Only 0.6+ servers work; every 0.5 route caller (`ServerControl`, the `/setup` and `/capabilities` readers) is deleted.

### Alternatives considered
- **Keep prepare and pick as one action, always on the card**: rejected; it is exactly the "settings-form save starts a hidden multi-hundred-MB install" problem this ADR exists to end.
- **Keep a 0.5 `PUT /setup` fallback for one release**: rejected; no installed base needs it.

---

## ADR-075: Speech recognition has no default until the learner chooses (D5)
**Date:** 2026-12-07
**Status:** Accepted

### Context
Through 0.5, `STTSettings.provider` defaulted to `"faster_whisper"`, Omnia's own bundled local engine, so a fresh profile already had a working (if middling) speech-recognition default with nothing set up. With `faster_whisper.py` deleted (ADR-071 — the engine now runs in omnia-infer, reachable only once a key or an endpoint exists), defaulting to its old name would point at a provider Omnia no longer knows how to build, silently.

### Decision
- **`STTSettings.provider` now defaults to `""`.** A fresh profile offers no speech-recognition engine until the learner sets one up — the first genuinely "no implicit local provider" case (ADR-071's D2) a learner meets directly, since Speech recognition used to be the one kind that worked out of the box.
- **Cloud options are offered from the first screen**: OpenAI (`whisper-1`, `gpt-4o-mini-transcribe`, `gpt-4o-transcribe`) and Groq (`whisper-large-v3-turbo`, `whisper-large-v3`, `GroqSTTSettings` — new, added in this PR since it was trivial beside the existing OpenAI-compatible STT family) are both listed, each erroring with "a key is needed" until one is set, same as every other provider a learner has not set up yet (`ProviderOffer`'s existing rule, unchanged).
- **No special case for the old local `speech` venv:** a stored `faster_whisper` choice is translated by `LegacyChoiceTranslator` like any other legacy choice; the venv itself is not inspected (no back-compat beyond translating saved settings).
- Amends nothing structurally; it is the STT-specific instance of ADR-071's D2, recorded on its own because it is the one user-visible regression in "it just works" this migration causes, and worth being explicit about.

### Consequences
- (+) No learner is quietly pointed at a provider that no longer exists; the picker is honest about there being nothing configured yet, the same as every other kind already was.
- (+) Groq joins the cloud STT family with almost no new code (it reuses `OpenAICompatibleSTT`), giving a second no-local-setup option beside OpenAI.
- (−) A fresh install's Speech recognition tab, Pronunciation check and Voice Answer's re-check all show "nothing set up" until a key or endpoint exists, where 0.5 worked immediately with the bundled engine. The in-app guides (step 6) are the mitigation: they now lead with "add a key or omnia-infer endpoint" rather than describing a bundled model size ladder that no longer exists.

### Alternatives considered
- **Default to `"openai"` instead of blank**: rejected; defaulting to a SPECIFIC cloud provider the learner has not configured is no better than defaulting to a local engine that does not exist — either way the default is unusable until a key is added, so the honest default is "none", not a guess at which cloud provider they will pick.

---

## ADR-076: omnia-infer chooses the engine; the operator prepares; a server narrows its offer (D6, D7, D8)
**Date:** 2026-12-07
**Status:** Accepted

### Context
0.6's models have engine variants (a text model might run on `llama.cpp` or, on Linux with CUDA, `vLLM`); someone has to pick which engine runs a given model on a given machine, and someone has to decide which models a shared server bothers to carry at all. Neither decision belongs to the learner picking a model in Omnia's UI, nor to Omnia reaching into a server it does not operate.

### Decision
- **D6 — no engine name anywhere a learner reads.** omnia-infer's own `BackendResolver` (reading `[backends]` in its config) picks the engine for a model on a machine; Omnia's UI (Native runtimes, every model picker, the endpoint card) names only the MODEL, never the engine behind it. `InferAdmin.engines()` exists purely for diagnostics and is never rendered to the learner (checked by the no-engine-names tests: a snapshot of every payload's strings).
- **D7 — the operator prepares; Omnia never prepares a remote server's environments.** `InferAdmin.prepare()` raises unless `ServedEndpoints` recognises the config as THIS computer's own managed runtime; a remote server's environments are its own operator's responsibility, prepared however they choose (by hand, by their own tooling) — Omnia only ever PICKS what a remote server already offers (ADR-074's split).
- **D8 — a server narrows its offer with `OMNIA_INFER_MODELS`.** An operator may set this environment variable on their own omnia-infer process to restrict which models it reports through `/admin/models`/`/v1/models` at all; Omnia's pickers only ever show what the server itself reports (`prepared=true` filtering on the card, per ADR-074) — Omnia never widens a server's offer by asking for a model it did not list.
- Together with ADR-071's D1-D3 and ADR-074's D4, this closes the full D1-D8 decision set the switch-over design opened with.

### Consequences
- (+) A shared server's operator keeps full control of both WHICH models they run (D8) and HOW they run (engine choice, D6) without Omnia's UI needing to know or show either; a learner using someone else's server only ever sees "what can I pick", never "how is this built".
- (+) `InferAdmin.prepare()`'s local-only guard is enforced once, centrally, rather than trusted to every call site that might reach for it.
- (−) A learner curious about WHY a model runs the way it does (engine, backend) has no in-app answer; that is deliberate (D6) but is a real loss of visibility for a power user, left to the server's own (admin-only) diagnostics.

### Alternatives considered
- **Let Omnia show the engine as a secondary detail ("llama.cpp", "vLLM")**: rejected; D6 is explicit that engine choice is omnia-infer's own internal concern, and surfacing it invites a learner to form opinions about something they cannot change from Omnia anyway.
- **Let a picker widen a server's offer with a typed model id the operator did not list**: rejected; `OMNIA_INFER_MODELS` exists so an operator can bound what a shared server is asked to run (cost, memory); Omnia honouring only the reported list is what makes that bound meaningful.

## ADR-077: The package layout — six core groups, plugins named by what they do, gui by section (supersedes the layout parts of ADR-062/ADR-063's folder notes)
**Date:** 2026-12-07
**Status:** Accepted

### Context
`src/omnia` had grown by dropping one more module into the nearest folder: `core/` held 19 sibling
packages, every plugin repeated the same `domain/ services/ integration/ ui/` template whatever it
did, Smart Notes sat outside its section for the ADR-039 import surface, `gui/` was organised by
window rather than by feature, and 7 module names shadowed the standard library. The maintainer
asked for fewer, broader folders with more depth where it helps, names that say what code does
once, and one refactor PR.

### Decision
- **core** keeps exactly `__init__`, `plugin`, `manager`, `registry` at its root plus six groups:
  `components/` (sections, services, config, logs), `language/` (i18n, notes, guides), `system/`
  (anki_compat, concurrency, network, native_runtimes), `intelligence/` (providers, assistant with
  its agent, speech with audio), `reviewer/`, `sync/`. Group `__init__` files are docstring-only.
- **plugins/<section>/<plugin>/** holds exactly `__init__.py` + `config.py`; everything else lives in
  subpackages named for that plugin's work (no shared template; `domain`, `integration`, `ui`,
  `utils`, `helpers`, `misc`, `common` are banned). Pure code is marked with a `Pure:` docstring
  line. Smart Notes moves to `plugins/intelligence/smart_notes/` (the import surface moves with it,
  ADR-078).
- **gui/** mirrors the plugin sections (`gui/<section>/<feature>/`, web assets beside their Python),
  plus `gui/shell/` (the settings window, the shared `kit/`, guides, the Assistant, Sync); the AI
  settings are `gui/intelligence/settings/`.
- **Names and shape**, all enforced by `tests/architecture/`: no name ends with a word its package
  path already says; at most 2 siblings share a first or last word; no stdlib shadowing; a module
  under ~40 lines imported by one sibling only is merged into it; ≤7 modules and ≤6 subpackages
  per package (pinned roots excepted); ≤5 package levels; ≤600 lines per module; tests mirror src.
- Persisted config keys, component ids, pycmd routes and sample ids never change with a move.

### Consequences
- (+) core goes from 19 root folders to 6 groups; plugin roots from 7 with extra modules to 0;
  stdlib-shadowing names from 7 to 0; maximum depth from 6 to 5.
- (+) The rules are tests, so the layout cannot drift back one module at a time.
- (−) Every import path changed once; saved user tools are carried by ADR-078's one-time rewrite.
- (−) A large one-time diff; history is kept with `git mv`.

### Alternatives considered
- **Generic groups** (`domain/`, `runtime/`, `ai/`, `content/`, `host/`): rejected by the maintainer
  as names that say nothing.
- **Keeping 14 flat core subpackages** (an earlier draft): rejected as the same flat shape one
  level down.
- **An alias finder keeping the old import paths**: rejected (no back-compat while the project is
  experimental; ADR-078 rewrites saved tools instead).

---

## ADR-078: The user-tool import surface moves once; nothing rewrites a saved tool (amends ADR-039)
**Date:** 2026-12-07
**Status:** Accepted

### Context
ADR-039 froze the module paths a user tool may import, so that a tool saved on a learner's computer, a tool shipped in a sample and a tool carried in a transfer bundle keep loading. The package layout regroup (ADR-077) moves most of those paths: `core/config` into `core/components/`, `core/lang` into `core/language/notes`, `core/audio` into `core/intelligence/speech/audio` with its codec into `core/system/native_runtimes/audio_codec`, and Smart Notes into `plugins/intelligence/smart_notes`. An earlier draft of this ADR added a one-time import rewriter (`LEGACY_PATHS`/`RENAMED_NAMES`, run at profile open) to carry a saved tool across the move automatically. The maintainer rejected it: the project is experimental with few installed tools, and a rewriter that edits a learner's own file unattended is a bigger risk than the small, loud failure it was built to avoid — two review rounds already found it rewriting a working import to one that does not run. Moving the surface once and fixing the few tools that exist, by hand, is cheaper and safer than maintaining a second code-editing mechanism forever.

### Decision
- The surface moves to the new paths, once. `ImportGuard.ALLOWED_MODULES` admits only the new prefixes; `USER_TOOL_SURFACE` in `tests/architecture/test_import_paths.py` pins them. There is no alias finder, no shim, and no rewrite of any kind.
- A tool that imports a path outside the new allowlist — whether it never moved, or it is exactly where ADR-077 moved something from — gets the same refusal every disallowed import gets: `UserToolError` naming the module and listing `ALLOWED_MODULES`. No special wording for an old path and no hint map: a refactor keeps no policy for the layout it replaced.
- The sample tools in `docs/samples/*/sample.md` and the tool author's example are edited by hand to the new paths in the same change that moves the surface, in plain, normal Python formatting — there is nothing left to regenerate them from.
- A transfer bundle's tools are carried verbatim, as any other field of the bundle; one written against an old path fails `ImportGuard` on import, same as a saved tool would, with the same message.
- The maintainer's own saved tools (`user_files/tools/`) are updated by hand after this lands.

### Consequences
- (+) One surface, at paths that match the layout; no shim modules, no import hook, and no code that edits a learner's file unattended.
- (+) One failure mode for every disallowed import, old path or new: load the tool, read the message, fix the import. Nothing is rewritten wrong behind the learner's back.
- (−) A tool written against an old path does not load after the move; the learner (or the maintainer, for their own saved tools) fixes the import by hand, same as fixing any other wrong import.
- (−) A bundle exported by an older Omnia whose tools use old paths needs those tools fixed by hand after import, same as any other saved tool.

### Alternatives considered
- **Keep the old paths through a `sys.meta_path` alias finder**: rejected; a second import mechanism every reader of the code has to know, kept forever for a handful of tools.
- **Shim packages at the old paths**: rejected; ADR-039 already rejected scattered shims, and they would break the layout rules they sit in.
- **A one-time `ImportRewriter` + `ToolImportMigration`, run automatically at profile open** (this ADR's own first draft): rejected by the maintainer after it shipped two more bugs than it fixed — a renamed name reached through a module alias rewritten to an unbound name (`NameError`), and a redirect that pointed a `from … import` at a module the guard itself refuses. A mechanism that edits a learner's saved file without being asked, silently, is the wrong shape for an experimental add-on with few installed tools.
- **A static old→new hint in the refusal message** (wording only, no rewrite): rejected; the maintainer wants no policy for the old layout at all, not even a worded one — the same refusal every disallowed import gets is simpler and cannot drift out of date with the next move.

## ADR-079: A native runtime is a class registered by name; venv runtimes share one base (amends ADR-005, ADR-049)
**Date:** 2026-12-07
**Status:** Accepted

### Context
The registry of native runtimes held `NativeRuntimeSpec` dataclasses, and each runtime's behaviour lived elsewhere: the audio codec in `AudioSidecar(manager)` beside its `SPEC`, omnia-infer in a facade with its own process-wide instance (`default_runtime`). The AI settings page decided which runtime drew its own row from a hard-coded `OWN_ROWS = {"omnia_infer"}`, and installed or uninstalled a generic runtime by calling the venv manager with its spec. Nothing tied a name to the code that answers for it.

### Decision
- `core/system/native_runtimes/base.py`: `NativeRuntime`, an abstract class whose subclass names its `VenvSpec` (was `NativeRuntimeSpec`); `name`, `section`, `label` and `size_hint` are read from that spec, so the registry key and the venv folder cannot disagree. `own_row` says a row of its own draws it. `is_installed()` is the one method every runtime answers.
- `registry.py`: `@register_native_runtime` registers a class under its name (another class under a taken name raises); `native_runtime(name)` returns the process's one instance, made on first use; `native_runtimes_by_section()` keeps today's ordering. Every lookup first imports the runtimes Omnia ships (`SHIPPED`), so asking is enough to find them; the package itself does not import them, because their modules reach the provider and config packages, which import `wakers` from it.
- `managed.py`: `VenvRuntime`, a runtime that is a managed venv and nothing more (install, uninstall, is installed, its venv folder), over an injectable `VenvManager` (was `NativeRuntimeManager`). `AudioCodecRuntime(VenvRuntime)` (was `AudioSidecar`) is the codec.
- `OmniaInferRuntime(NativeRuntime)`, registered, with `own_row = True`; `default_runtime(repo)` binds the registry's instance. It subclasses the base, not `VenvRuntime`: its install also serves and its uninstall stops first, and both return the row's status, so it cannot honour the generic switch's signatures.
- The Native-runtimes page asks the registry: `native_runtimes_payload()` and `set_native_runtime(name, enabled)` look a runtime up, skip one with `own_row`, and call its own `install`/`uninstall`.
- Persisted names do not change: `"audio"`, `"omnia_infer"`, the venv folders under `user_files/native_envs/`, `machine.toml [omnia_infer]`. `tests/architecture/test_native_runtimes.py` pins them and checks every registered class.

### Consequences
- (+) A new runtime is one class and one decorator; the page lists it, and a row of its own is a class attribute, not a list in the GUI.
- (+) One instance per runtime per process, for omnia-infer and the codec alike.
- (−) `ServerRuntime`/`CliRuntime` from the design were not added: no runtime needs a generic server or CLI base today (the codec runs its CLI through the manager it already holds).

### Alternatives considered
- **Keep the spec registry and add behaviour beside it**: rejected; the name-to-code link stays implicit and the GUI keeps its own list.
- **`OmniaInferRuntime(ServerRuntime)`**: rejected for now; it would override the generic install/uninstall with incompatible signatures.

## ADR-080: Installed models — omnia-infer 0.8 drops the selection; the mode rides a header; removing a model falls back every place that used it (amends ADR-061, ADR-067, ADR-074)
**Date:** 2026-12-08
**Status:** Accepted

### Context
omnia-infer 0.7 served exactly the one model per kind that `PUT /admin/selection` named; every other downloaded model answered `model_not_served`, and the selection also carried each kind's CPU/GPU mode. Omnia mirrored it (`ServedSelection`, `SelectionPlan`, `EndpointModeSwitch`, the pickers' `ensure()`), so two features could not use two models of one kind, pickers offered models that failed when called, and a Keys pick swapped the server's model under every other feature.

### Decision
- **omnia-infer 0.8.0:** no selection. Every model whose weights are installed and whose environment is prepared for a mode is usable; a request loads it on demand (requests arriving during the load wait for it), idle models unload, and room is made by unloading the least recently used idle model. Models pack onto at most `max_gpus` GPUs (`OMNIA_INFER_MAX_GPUS`, default 1; replaces `single_device`); bounded CPU offload (`max_offload`, default 0.25; llama.cpp and vLLM only) before waiting; a waiting load drains its victim (no new requests start on it), waits FIFO up to `load_wait_seconds`, and never interrupts a request in flight. `[devices] exclusive` still keeps it off GPUs other users compute on.
- **The mode travels in the `X-Omnia-Mode: cpu|gpu` header** (`MODE_HEADER` in the vendored client), read in one place, stripped before the engine; the body and the model id stay untouched (chosen over `model@mode` and a body field: no string grammar, no multipart re-encoding). No header → the mode it is loaded in, else GPU when usable, else CPU.
- **Admin API:** `POST /admin/models/{id}/fetch {mode}` downloads weights (a job); `DELETE …?part=weights` stops every mode first and reports `freed_mib`; `GET /admin/models` works with a use-only key and then lists installed + supported models only; `can_manage` says whether the key may download/remove. `model_not_installed` (404) replaces `model_not_served`. The selection API is deleted with no alias (no users yet).
- **Omnia:** the 🔑 Keys card is where an endpoint is created and its models discovered: per-kind lists show "⬇ Download · size" or "Installed · size"; Save downloads; each installed row in the opened list carries its own 🗑 hit zone (it never selects the row). Admin key only for Download and 🗑; a use-only key lists installed models only. Every other picker lists installed models only. Native runtimes → Models manages environments only. Sound is Provider → Model → Voice for every provider (`AIChoice.voice`, `[tts] endpoint_model/endpoint_mode`; an old Sound choice is read as a voice, never rewritten).
- **Removal falls back every place that used the model** through `ModelUsages` (core, pure): the endpoint card's kind fields and Omnia's defaults → "(not set)"; `[ai_presets]` → Omnia's default; components through two new `Component` hooks, `model_places(section)` (default: every `model_source` field) and `without_model(section, place)` (default: blank that field's provider/model/mode), which Smart Notes overrides for its per-field pins. Core never imports plugins.
- Learner-visible wording says "Installed", never "served"/"downloaded" (pinned by `tests/i18n/test_installed_wording.py`).

### Consequences
- (+) Any installed model can be used by any feature at once, on its own mode; pickers never offer a model that fails.
- (+) A removal leaves no dangling pin; the confirm names what will change.
- (−) The first request to a cold model waits for its load (503 `model_not_ready` + Retry-After past `load_wait_seconds`).
- (−) CPU RAM is not budgeted for loaded CPU models; macOS reports no available RAM, so the offload RAM check passes there.
- (−) `ModelUsages` scans the open profile only; another profile's pin surfaces later as `model_not_installed`.

### Alternatives considered
- **Keep the selection, allow several per kind**: rejected; it keeps a server-side switch every feature must agree on.
- **`model@mode` / a body field for the mode**: rejected (see Decision).
- **🗑 beside the closed dropdown**: rejected by the maintainer for a row-level 🗑 in the open list, so the learner sees which model it removes.

## ADR-081: The Assistant's answer budget follows the conversation; a thinking-only reply is a failure; code passages ground explanations (amends ADR-070)
**Date:** 2026-12-08
**Status:** Accepted

### Context
Asked how Voice Answer works, the agent searched the guides and the code, then answered "unknown" with 0 characters. A reasoning model served on a self-hosted endpoint spent the whole 500-token answer cap thinking (`finish_reason: "length"`, only `reasoning_content`), so the reply was empty and the audit read it as "unknown". Three things made it worse: a guide search re-sent sections the prompt already held, which cut the code search to one or two pieces; the support check treated a code passage as Vietnamese when one word carried an accent, so a faithful Vietnamese paragraph explaining code was compared word by word with English code and dropped; and the prompt asked for NO_ANSWER whenever the sources did not answer the WHOLE question.

### Decision
- **Answer budget:** `AgentPolicy.answer_tokens(prompt_tokens)`: a call may write what the conversation leaves of an assumed 8192-token window, minus 1000 for tool schemas and estimate error, kept within 500..3000. Used by the agent loop and the uncited-answer rewrite. (A follow-up reads each model's real window instead of assuming 8192.)
- **Thinking-only replies fail loudly:** an OpenAI-compatible stream that stops at its length limit with reasoning only (no text, no tool call) raises `ProviderError`, as the Gemini provider already did; the learner sees that the model failed, not "the guides don't say".
- **Support check:** a cited text counts as Vietnamese only when at least 10% of its words carry accents (`VI_SHARE`).
- **No re-sending:** `SourceLedger.carry()`/`reference()`: a tool result naming a section the prompt already holds returns a short "(in the SOURCES above)" reference under the same marker.
- **Prompt:** NO_ANSWER only when the sources answer no part of the question; otherwise answer what they cover and say what is missing; "how does X work" is explained step by step from what the guides and the code show, every claim cited. `search_code` is described as the tool for how something works.
- Fallback suggestions are de-duplicated.

### Consequences
- (+) "How does X work" questions are answered by reasoning over code and guides, still cited and support-checked.
- (+) An empty reasoning-model reply is reported as a model failure.
- (−) Until the real context window is read per model, the budget assumes 8192 tokens, the smallest window omnia-infer serves.

### Alternatives considered
- **A fixed larger `max_tokens` (e.g. 16K):** rejected; servers that check `prompt + max_tokens <= window` (vLLM, OpenAI, Gemini output limits) refuse it on small windows, and a looping model would run minutes (and cost) before the cap stops it.
- **Writing every "how it works" answer into the guides:** rejected by the maintainer; the Assistant must reason from the code it can search.

## ADR-082: "embeddings" is a kind a feature chooses a model for (amends ADR-034)
**Date:** 2026-12-08
**Status:** Accepted

### Context
ADR-034 listed the AI kinds a feature declares needs for (text, image, stt, tts) and noted there was no embedding kind yet. Voice Answer's meaning check used the global `[embeddings]` choice (or this computer's omnia-infer card) with no way to pick its own model, though the model may change.

### Decision
- `"embeddings"` joins `AI_KINDS`. A feature declares `AINeed("embeddings", …)`; its picker lists installed embedding models on endpoints (with CPU | GPU) and defaults to Omnia's default, `[embeddings]`.
- `ProviderConfigs.embeddings_config(choice)` resolves a feature's choice (its endpoint, model and that model's own mode); `ProviderHub.embedder()` passes the scoped plugin's choice, so `ctx.providers.embedder` sends that model with its `X-Omnia-Mode`.
- Voice Answer declares it under "Also check meaning" (`requires="semantic_check"`). `ModelUsages` already reads every `[ai_presets]` kind, so removing the model falls the choice back to Omnia's default.

### Consequences
- (+) Any feature needing embeddings chooses its model like any other kind.
- (−) An older Omnia ignores the new preset kind (ADR-010: additive) and keeps using `[embeddings]`.

### Alternatives considered
- **A Voice Answer-only field**: rejected; the preset machinery already gives the picker, the fallback and the usage lookup.

## ADR-083: Answer budgets follow each model's real context window (amends ADR-081)
**Date:** 2026-12-08
**Status:** Accepted

### Context
ADR-081 sized the Assistant's answer from an assumed 8192-token window. Real windows differ: omnia-infer serves its llama.cpp text models at 8192 tokens per request (gemma's 16384 is split over two slots), its vLLM model at 4096, and cloud models at 128K–1M. A fixed larger cap is refused by servers that check `prompt + max_tokens` against the window, and a fixed small one starves a reasoning model.

### Decision
- `LLMProvider.context_window(model) -> ContextWindow(context_tokens, max_output_tokens)`, 0 meaning unknown, cached per process per (provider, model) (an unreachable read is retried after 5 minutes): OpenAI-compatible endpoints read `/models` (omnia-infer 0.8.2 `context_tokens`/`max_output_tokens`, vLLM `max_model_len`, OpenRouter `context_length`/`max_completion_tokens`), then llama.cpp `/props`; Gemini AI Studio reads `inputTokenLimit`/`outputTokenLimit`; Vertex and OpenAI use a published-window table.
- `AgentPolicy.answer_tokens(prompt, window)` = `min(window − prompt − 1000, max output, 8192 soft ceiling)`, floor 500; unknown keeps ADR-081's behaviour.
- Prompt-side budgets (`ContextBudget.within`, `AgentPolicy.within`) scale by `(window − 1000)/(8192 − 1000)`, capped at ×2, so a 4096 window shrinks the passages and still leaves the answer its floor.
- omnia-infer 0.8.2 reports the per-request window; Omnia pins it (#303) but reads the raw JSON, so an older server reads as unknown.

### Consequences
- (+) Large-window models answer at length; small windows no longer overflow.
- (−) The one-call path still answers with a fixed 500 tokens; only its passages follow the window.

### Alternatives considered
- **A fixed 16K `max_tokens`**: rejected (refused on small windows; a looping model runs minutes).

## ADR-084: Overdue Guard judges measured grades by a trust mark and caps Hard's interval instead of faking a lapse (supersedes the "measured grade outranks a rule of thumb" skip of ADR-023, ADR-026 and ADR-033)
**Date:** 2026-12-08
**Status:** Partly superseded by ADR-094 (the trust mark gives way to trusted sources; the Hard cap, Force Again for presses only and "a measured grade is never Again" stay)

### Context
ADR-023 made a rule of thumb (`yields_to_measured=True`) step aside for any measured grade, so Overdue Guard left Typing Accuracy's, Voice Answer's and Memory Stages' grades alone. A lenient measured Good (70% typed, 80% of key phrases) on a long-overdue card therefore reached FSRS, whose late-review bonus pushed the card months out. And for unmeasured grades the only remedy for a long Hard was Force Again, which records a lapse the learner may not have had and skews FSRS's optimized parameters for every card.

### Decision
- `MeasuredEase(ease, score)`: a measured grade carries its score (0..1) and stays an `int`. Typing Accuracy passes its accuracy, Voice Answer its key-phrase coverage (0 for an empty take), Memory Stages its correct share. The fold hands the `MeasuredEase` on so later transformers read the score; `EaseStep` records it.
- `yields_to_measured` is removed from the pipeline (no plugin used it any more).
- Overdue Guard, on an overdue card: Again stays; a measured Good/Easy with score ≥ **trust mark** (`trust_measured_from`, default 100%) stands; below it, it becomes Hard; a measured grade never becomes Again. Unmeasured Hard/Good/Easy → Hard, or Again only with Force Again on (`force_again_after_days`, default now 0 = off; on → 7 days).
- **Hard cap:** after an overdue card is answered Hard, if Anki scheduled more than `round_half_up(old interval × hard_cap_factor)` (default 1.2; optional `hard_cap_days`, on → 30; never below old + 1), the card's due date and interval are set to the cap with `set_due_date("N!")`, merged into the answer's undo step. The review log keeps Hard; FSRS memory state is untouched.
- `GraderStatus.intervals` carries the real wait per final ease, so Display Interval shows "1mo → 12d" on Hard and "→ Hard 12d" on Good/Easy without knowing Overdue Guard. A field option `on_value` gives a 0-means-off number its value when switched on.

### Consequences
- (+) Recall proven perfectly after a delay keeps its reward; anything less no longer inflates intervals.
- (+) Overdue reviews are bounded without writing false lapses into FSRS's history.
- (−) `set_due_date` pulls a card out of a filtered deck; `GraderStatus` is no longer hashable (a mapping field).
- (−) A learner who truly recalled an unmeasured overdue card loses the late bonus for one cycle.

### Alternatives considered
- **Force Again for long Hards (the old default)**: rejected; it records lapses that may not have happened.
- **Treating measured grades like presses**: rejected; a perfect typed answer after 60 days would be punished.
- **A fixed N-day cap**: rejected for a dynamic `old × factor`, which scales with how well the card was known.

## ADR-085: An endpoint card holds one API key; the server says what it may do (supersedes the optional admin key of ADR-075/ADR-076)
**Date:** 2026-12-08
**Status:** Accepted

### Context
ADR-075/076 gave a remote endpoint card an optional second field, "Admin key", used for downloads and removals while the API key served requests. An endpoint already knows what each key may do: omnia-infer 0.8 reports `can_manage` for the key it receives, and an admin key also serves `/v1`. The second field only duplicated that.

### Decision
- One key field per card ("API key"); every call (server check, listing, download, removal, requests) sends it. Download and 🗑 appear only when the server reports `can_manage` for that key; the card says "This key can download and remove models." or "This key can use installed models only."
- `admin_token` is no longer written. Synced config read-time fallback: a card with only an `admin_token` reads it as its API key; with both, `api_key` wins (ADR-024 style, never written back).
- This computer's own omnia-infer card keeps the managed key as its API key.

### Consequences
- (+) One concept for the learner; the server, not the card, decides permissions.
- (−) A server owner who wants a card to manage models must paste an admin-scoped key as the card's only key.

## ADR-086: A follow-up leans on its thread; any reply with no visible text is a model failure (amends ADR-070, ADR-081)
**Date:** 2026-12-08
**Status:** Accepted; its follow-up detection superseded by ADR-088

### Context
A follow-up that did not name its feature ("that whole-answer comparison step — what is it for, is it shown?") was retrieved on its own words alone and pulled the wrong guides (Memory Stages, AI settings); the agent searched only the guides, and an empty reasoning-model reply still read as "unknown".

### Decision
- The answer's passages are searched with the question itself. A question that names no new feature and points back at the last turn (pronouns, an opening "and"/"còn", a phrase quoted from the last answer) or shares ≥45% rare words with it keeps the thread's topics (their pieces rank first), leans on the thread's words at half weight, and carries up to 3 passages the last answer cited (code first) through the `SourceLedger`. A new topic is read alone.
- The prompt history drops old markers and keeps the answer lines the follow-up is about. The prompt and `search_code` tell the model to search the code (in English, with the feature's name) before NO_ANSWER.
- ADR-081's "thinking-only is a failure" is widened to every reply: no visible text → OFFLINE ("The model wrote no answer"), never UNKNOWN.

### Consequences
- (+) Follow-ups are answered from the right feature's guides and code; an unrelated short question is no longer pulled back.
- (−) Follow-up detection is lexical and can miss a follow-up that does none of the above; carried passages take pack slots.

## ADR-087: Auto-detect is a voice, never a provider (amends ADR-080's Sound levels)
**Date:** 2026-12-08
**Status:** Accepted

### Context
"Auto-detect (per language)" appeared as an entry in Sound MODEL pickers (as the provider `auto_voices`), although it chooses a voice per language, not a provider or model.

### Decision
- Auto-detect is `AIChoice.voice == AUTO_VOICES` under any provider/model; model pickers list Omnia's default and Provider → Model → Voice only, with Auto-detect offered at the Voice level (Smart Notes' field voice, including "(inherit)" rows; Omnia's default Sound voice).
- Omnia's default Sound keeps it as the flag `[tts].auto_detect_voice`, so no provider is ever sent `auto_voices` as a voice id; the flag changes only when a voice is actually given (a model-removal fallback leaves it).
- Synced config: a stored `provider == "auto_voices"` reads as Omnia's default with the Auto-detect voice (read-time, never written back).

### Consequences
- (+) The Sound picker means one thing; Auto-detect sits where voices are chosen.
- (−) An older build reads a voice of `auto_voices` as an unknown voice id and fails that field loudly.

## ADR-088: The Assistant sends the conversation as chat messages and rewrites a follow-up into a search query; conversations are saved on this computer (supersedes ADR-086's follow-up detection; amends ADR-070, ADR-081, ADR-083)
**Date:** 2026-12-09
**Status:** Accepted

### Context
ADR-086 detected a follow-up lexically (pointer words, an opening "and", a quoted phrase, a rare-word share) and showed the model the thread as a trimmed ~1,000-character digest. It missed follow-ups that did none of those things, spent pack slots on carried passages, and kept one conversation per window that was lost on close. Chat systems send the conversation as messages, rewrite a follow-up into a standalone query before retrieval, and keep many conversations.

### Decision
- Every model call sends the rules, each earlier in-scope turn as a learner message and an Assistant message (verbatim, citation markers removed), then the question with its sources. `ChatHistory` fits the turns into 40% of the model's window after the system prompt and tool schemas (`ContextBudget.history_tokens`), dropping the oldest first; no summary of dropped turns.
- With earlier turns, `QueryRewriter` asks the same model (one short call, temperature 0) for a standalone English search query from the last 3 turns. Retrieval uses that query; the original question is what is answered. A failed or empty rewrite falls back to the question.
- The lexical heuristic (`FollowUp`, `ThreadFocus`, thread-weighted BM25, `KnowledgeBase.rarity`) is removed. ADR-086's carried cited passages stay, gated by what the rewritten query names; "no visible text is OFFLINE" stands.
- `ConversationStore` keeps one JSON file per conversation in the add-on's own `user_files/assistant/conversations/` (never the synced collection; the newest 50; ids validated). The pane has New conversation and a Conversations list (open, continue, delete).

### Consequences
- (+) Follow-ups are understood however they are phrased; history scales with the real window; conversations survive a restart.
- (−) One extra short model call per follow-up; conversations may hold note text, so they stay on this computer and are not synced.


## ADR-089: A plugin offers Smart Notes a tool by publishing it under `smart_notes.tool.<name>`; a settings pane may draw a page of its own under its form
**Date:** 2026-12-10
**Status:** Accepted

### Context
Phrase Check became usable on note types and was asked to appear as a Smart Notes tool. Smart Notes' tools register into its own `TOOL_REGISTRY` with `@register_tool`, which another plugin may not import (ADR-019), and a tool registered that way would outlive the switch of the plugin that offers it. Its pane also needed a test panel and a rules list, which the generic settings form cannot draw, while its other settings stay a form (and another change was moving two of its rows).

### Decision
- `core.components.services` gains `provided(prefix)`: every service published under a name prefix, as one snapshot. Core still knows nothing of who publishes what.
- A plugin publishes a tool for Smart Notes under `smart_notes.tool.<name>` while it wants it offered, and revokes it otherwise. Smart Notes' `engine/tools/contributed.py` reads what is published at the moment it is asked; `get_tool` and `registered_tools` answer for those tools too, so the picker, the graph and the pipeline see the same thing. The object is read by name (`name`, `label`, `description`, `kinds`, `deterministic`, `uses_provider`, `required_params`, `params_model`, `run(fields, params) -> str`, `referenced_fields`, optional `prefill() -> {note type: [{field, params}]}`). A withdrawn tool is simply not installed: a field keeps it in its chain, shows it as not available, and the pipeline skips it as `unknown_tool`.
- The Smart Notes catalog carries each contributed tool's `prefill`; the picker fills a tool's params from it when the tool is added to a field, and the catalog is pushed again when the Smart Notes pane is shown.
- `PanePages.under_forms()` names features whose pane draws the generic form AND a page of its own in a frame below it (Phrase Check). The frame sits in the pane's flow and follows its page's height (`omnia-embed-fit`); opening the pane answers the form's fields and the page; the window's Undo redraws both.

### Consequences
- (+) A plugin can add a Smart Notes tool without either plugin importing the other, and switching it off removes it at once.
- (+) A feature keeps its generic form and gains a page beside it without re-implementing the form.
- (−) The contribution's shape is a by-name contract checked by tests on both sides, not by a shared type.

## ADR-090: A feature's settings may differ per note type: an override map keyed by note type id, resolved per card; Memory Stages keeps its own page
**Date:** 2026-12-10
**Status:** Amended by ADR-098, ADR-115 (a model choice may be per note type, as a stand-in)

### Context
Each feature had one section in the synced collection config (ADR-006), read once as `ctx.settings` at enable. A learner whose note types need different delays, speeds, grade bands or overdue rules had to choose one value for all of them. Some features already keep per-note-type data under their own keys (Voice Answer's name-keyed `note_types`, ADR-043; Memory Stages' `note_types`; sample features' `[F].note_types`), each with its own shape.

### Decision
- **Opt-in field flag.** `Field(..., per_note_type=True)` (a `Field` extra read by `schema.py` into `ConfigField.per_note_type`, as `renders_as` and `unit` are, ADR-042/044) marks a setting a note type may have its own of. A feature gets the **Note types** button exactly when its model flags a field. Flagged today: Auto Flip (`mode`, both delays), Audio Speed (`rate`, `answer_rate`), Voice Answer (`grade_from_coverage` and its three marks), Typing Accuracy (the three cutoffs and four band toggles), Overdue Guard (all six). `tests/architecture/test_per_note_type_fields.py` keeps a bands track flagged whole and refuses shortcuts, model choices, note-type maps and complex fields.
- **Storage.** `note_type_overrides` inside the feature's own section: `{"<note type id>": {"name": …, "values": {…}}}`. Keyed by id (stable across renames); the name is for display, so a deleted note type shows as "not in this collection" and is never auto-pruned. `values` holds only the keys that differed from the feature's value at save time (diff-only), so a key equal to the default follows later default changes. No model declares the key: it rides as an extra (ADR-010), so older builds keep it and their shallow saves leave it intact. Every write merges onto `raw_section()` and keeps unknown entries, entry keys and values (`NoteTypeOverrides`, CONVENTIONS "Config schema").
- **Resolution.** `NoteTypeSettings` (`core/components/config/note_types/`, pure) gives a feature its settings on a card: the raw section with that note type's known override values on top, parsed by the feature's own model (its validators run), cached per note type; with no overrides it returns the enabled settings without reading the card. An override that does not parse is logged once and the note type reads the feature's settings. `derived(card, build)` memoises what a feature builds from them (bands, grader, rule and cap). Core receives the model class from the plugin, so core imports no plugin.
- **Precedence.** Auto Flip: a deck's own `per_deck` row > the note type's > the feature's (a row deferring to the global delays reads the note type's); Mode is per note type. Voice Answer: the name-keyed "Fields per note type" map stays as it is (ADR-043); the new overrides cover grading only. Audio Speed keeps speeds per note type that has rates of its own, and persists a shortcut there into that entry.
- **Editing.** The pane header's **Note types** button (beside Guide) opens a popover of the note types with settings of their own and "Add a note type…". Editing one puts the pane in note-type mode: the feature's form is hidden and untouched, a banner names the note type, and only flagged fields are drawn, each starting from the note type's value or the default, a differing row marked ● with "Reset to default". Note-type mode is outside autosave: **Save for this note type** (Ctrl+S) writes the whole map once through `ConfigOps.write` (reload, card state) with one Undo step (`SettingsUndo.remember_before`); Discard and Back to default; unsaved changes hold the pane.
- **Memory Stages** stays out of this mechanism: `FeaturePlugin.own_note_type_page = True` gives it the button with no badge, wired to `window.omniaOpenNoteTypes()` in its framed page; that page wins over any flagged field.

### Alternatives rejected
- Reusing `note_types`: taken by three features with name keys and other shapes.
- Keying by name: a rename would orphan the entry.
- An opt-out flag: every field read once at enable (hooks, shortcuts, models) would be offered per note type and silently do nothing.
- A separate collection-config blob: sync and ownership would split from the feature's section.

### Consequences
- (+) One mechanism for every feature; a new per-card setting is one flag plus a per-card read; the grading describers show each note type's numbers with no new UI in the reviewer.
- (−) Note type ids differ between separately built collections (ADR-020 Sync pull): such entries show as missing. Unsaved note-type edits are lost on window close or language switch. Voice Answer has two per-note-type places (answer fields by name, grading by id).

## ADR-091: Memory Stages: forms from S/R per card, one in-memory template copy, an unlock chain per template (supersedes ADR-026(a) and the roles/stages design; amends ADR-033)
**Date:** 2026-12-10
**Status:** Accepted

### Context
Memory Stages worked out a stage (meaning/usage/transfer, with hysteresis kept in custom data under `omws`) and a format (choice/cued/produce) per card, gave each card template a role (Core, Truth, Relation) and published both in `window.omniaMastery` for templates to read. Samples carried JavaScript that switched on them; relation cards waited on a "truth" card; a clicked choice typed the pick into `{{type:}}`, so Typing Accuracy graded the pick letter by letter.

### Decision
- The answer form is worked out on every showing from the card's own memory: **choice** when the card is new, (re)learning, lapsed this session or R < `choice_below`; **type** when S ≥ `type_stability_days` and R ≥ `type_retrievability`; otherwise **cue**. Nothing is stored for the form; `omws` is no longer written (`clear_all` still removes it).
- The setup is per note type: shared thresholds (`choice_below`, `type_*`, `unlock_*` = "secure", `audio_mid_*`, `daily_unlock_cap`, `cue_penalties`) and a `templates` table per card template (`answer_field`, `answer_mode`, `choices_field`, `cue_style`, `cue_phrases_field`, `group_field`, `distinct_field`, `swap_*`, `back_audio`, `unlocks_after`). An entry in the old shape is translated on read, one way only.
- The reviewer's card is rendered from an in-memory copy of its template (`card_did_render`, re-rendered through the card-layout renderer): the type form may ask from another field with the answer masked (`omnia_mask`), a typing box is added where the template has none, a self-asking card's back plays its middle or strong audio. The stored template is never written; templates read no Memory Stages state.
- A clicked choice is graded in Python (`omnia:word_mastery:pick`) as a plain `int` (Good or Again), replacing any measurement of the pick; a cue answer's measured score loses its style's penalty through the pipeline's score adjuster (ADR-092). A self-marked cue yields when Voice Answer already measured the answer (amends ADR-033).
- The unlock chain is set by `unlocks_after` per template: a card unlocks when its note's card of the named template is secure; at most `daily_unlock_cap` notes per note type and collection day, strongest first. A note without the prerequisite card leaves the dependent open.
- `window.omniaMastery` is kept with identity keys only until the samples read `window.omniaCard`; it then goes.

### Consequences
- (+) One mechanism serves every note type; a wrong pick is graded wrong; samples need no Memory Stages JavaScript.
- (−) Mobile, AnkiWeb, the Browser, Card Layout and the Previewer show the stored template; button labels do not follow an audio swap; the re-render relies on Anki's card-layout renderer (covered by the scratch-profile check).

## ADR-092: Core reviewer seams: score adjusters, `window.omniaCard`, a typing box read from the rendered card
**Date:** 2026-12-10
**Status:** Partly superseded by ADR-094 (score adjusters replaced by the help penalty; `window.omniaCard` and the typing-box shim stay)

### Context
A feature that changes how much a measured answer counts (a hint shown) had no seam: the measuring graders map a score to a band themselves, and the ease pipeline only sees their result. Card templates needed the card's id and review count without becoming clients of a feature. A typing box added in memory is invisible to a check that reads the template source.

### Decision
- `EasePipeline.add_score_adjuster(plugin_id, fn, priority)` / `remove_score_adjuster` / `adjust_score(card, score)`: a measuring grader (Typing Accuracy, Voice Answer) folds every adjuster, in priority order, before it maps its score to a band, and carries the adjusted score in its `MeasuredEase`. An adjuster returning None leaves the score; one that raises is logged and skipped; the result is clamped to 0..1. The graders never learn who adjusts.
- `CardFacts`, installed with the web injector, publishes `window.omniaCard = {card_id, reps}` on both review sides through `card_will_show`. Its keys are append-only.
- `anki_compat.card_has_typing_box` reads the rendered question (`[[type:`), falling back to the template source; `render_card_with` and `reviewer_shows` are the shims the in-memory template copy needs.

### Consequences
- (+) Penalties and similar weights compose without graders knowing features; templates get neutral facts.
- (−) Each measured answer runs the adjusters once more; a slow adjuster slows grading.

---

## ADR-093: Memory Stages swaps become per-side lists; the middle back-audio tier goes (amends ADR-091)
**Date:** 2026-12-10
**Status:** Accepted

### Context
ADR-091 gave each card template one front swap (`swap_from`/`swap_to`) and three back-audio slots (weak/middle/strong, with `audio_mid_*` thresholds). Learners want several fields to ask from, any audio on the back, and one rule for both.

### Decision
- A template table holds `front_swaps` and `back_audio_swaps`: lists of `{from, to}`. A front `from` is a field its front shows; its `to` is another field of the same kind (`FieldKind`), never the answer field. A back pair is audio → audio, and its `from` is played on the back.
- One rule for both: at the Type level (S ≥ `type_stability_days`, R ≥ `type_retrievability`; self-asking cards by the same test), with probability `swap_share` the side picks one pair at random among those whose target the note fills; seeded by card id + reps + side. Masking (`swap_mask`) and companion fields are unchanged.
- The middle tier is removed (`Strength`, `audio_mid_*`). Old keys are read one way: `swap_from/swap_to` → one front pair; `back_audio` → weak→strong, weak→mid. A stored list wins even when empty; old keys stay stored.
- The settings page offers only valid pairs (`SwapChoices`); the setup check flags a `from` not on its side, a non-audio back pair (blocking), a target equal to the answer field, an empty-everywhere target.

### Consequences
- (+) Any number of pairs per side, any audio, one rule; asking and self-asking cards behave alike.
- (−) Back audio no longer steps up with strength: it swaps from the Type level only. An old `back_audio` naming text fields reads as text pairs, which the check flags until re-picked.

## ADR-094: The ease pipeline folds the first measured grade; Memory Stages grades nothing; answers arrive as core events; a number-only help penalty; Typing Accuracy becomes Answer Grading; Overdue Guard trusts by source (supersedes ADR-033; amends ADR-084, ADR-091, ADR-092; one exception to ADR-010)
**Date:** 2026-12-10
**Status:** Accepted. Amended by ADR-095, ADR-096 and ADR-104 (the fold rule: the last measuring grader wins).

### Context
Four plugins chose a `priority` (Typing Accuracy 100, Voice Answer 105, Memory Stages 110, Overdue Guard 200) and each overwrote the running ease, so a later grader silently replaced an earlier measured grade. Memory Stages graded clicks, self-marks and template quizzes on its own scale and lowered other graders' scores through ADR-092's free-form `add_score_adjuster`. Overdue Guard trusted any measured grade at one score mark, whatever measured it.

### Decision
- **Fold rule** (`core/reviewer/ease_pipeline/fold.py`): plugin priorities stay (Answer Grading 100, Voice Answer 105, Overdue Guard 200). A grader registers with `measures` (a set of `GradeSource`: typed, choice, spoken); a rule with `rule=True`. Folding in order, **the first measured grade wins** and later graders are skipped; rules fold over the running ease at their own position. Every `MeasuredEase` carries its `source`; `EaseDecision` gains `graded`, `source` and `penalty`. A raising entry is logged and skipped.
- **The order is the learner's**: Grading Status owns a `grader_order` map (and one per note type, kept in its `note_type_overrides`) and hands it to `EasePipeline.set_order_overrides`; core never reads that section. Its "Grading order" page (drag, ↑/↓, Reset) warns when a rule is placed before a grader: on an overdue card the measured grade then replaces the capped one.
- **Answers are core events** (`core/reviewer/answer_events.py`, `PluginContext.answers`): a click is `publish(card, CHOICE, …)`; a template quiz sends `omnia:answer:quiz:<right>:<total>:<ms>:<card id>` (or the JSON form). Subscribers may answer the template (`{"ease": …}`). Only the live reviewer's card is accepted; the latest event is forgotten when the next question shows.
- **Help penalty** (`core/reviewer/ease_pipeline/penalties.py`): a feature declares a number for the card on screen (`declare_penalty`/`withdraw_penalty`), combined `1 − Π(1 − p)` and keyed by showing; a typed score pays it. It replaces score adjusters.
- **Memory Stages grades nothing**: no transformer or describer (pinned by `tests/architecture/test_grading_independence.py`). A click publishes a CHOICE event; a cue declares its cue penalty; a choice declares `choice_spoken_penalty` (default 0) for an answer said into the hidden box. The self-mark panel and `omnia:word_mastery:score` go (no alias); `slow_answer_ms` is dropped on load. Its setup check warns when Answer Grading is off.
- **Answer Grading** (was Typing Accuracy): `typed_accuracy` → `answer_grading` (VI "Chấm câu trả lời"). `Component.former_ids` + `SectionRename` + `ConfigRepository.adopt_section` move the config section, its `note_type_overrides` and the enabled flag one way, before components are built; the stats table `typed_answer_log` becomes `answer_grading_typed_log` with its rows. Two sections: **Typing** (unchanged bands, pays the help penalty) and **Choice** (clicks and quizzes: share right → Again below 0.50, Hard, Good from 0.80, never Easy; slower than 10 s a question loses the 25% slow deduction; ignores the help penalty). Choice has its own stats tab.
- **Overdue Guard trusts by source**: `trust_typed`, `trust_spoken` (on) and `trust_choice` (off) replace `trust_measured_from`. A measured Good or Easy from an untrusted source becomes Hard with the Hard cap; a measured grade is never Again.
- Voice Answer only adapts to the API in this change (`measures={SPOKEN}`, no adjuster); its redesign is a follow-up.

### Alternatives rejected
- A core-fixed order: the maintainer wants it learner-editable.
- Cross-plugin answer claims, and a separate "template quizzes" component (a second consumer of the same events).
- A pull-style penalty callback, and keeping the free-form score adjuster.
- An alias for `omnia:word_mastery:score`.

### Consequences
- (+) Each plugin owns its scale; a later grader can no longer overwrite an earlier measurement. Grading Status shows who graded and the help deduction.
- (+) A template quiz is graded with Memory Stages off.
- (−) Overdue Guard now keeps any typed or spoken grade on an overdue card, including a lenient 70% Good (the maintainer's decision).
- (−) A quiz under half right is Again; the quiz slow limit drops from 60 s flat to 10 s per question.
- (−) Spoken cue cards lose their grade unless Voice Answer's coverage grading is on.
- (−) A learner can switch off Overdue Guard's protection by reordering; only the warning stands in the way.
- (−) Upgrade every synced machine together: an older Omnia does not know `[answer_grading]`.

## ADR-095: Voice Answer is set up per card and grades every card shape it heard, from the card's key phrases only (amends ADR-043, ADR-094)
**Date:** 2026-12-10
**Status:** Accepted

### Context
Voice Answer's "Fields per note type" (ADR-043) named one answer and one key phrases field per note type, and it graded only cards without a typing box (ADR-094 left it there). A note type's cards ask different things: on a vocabulary note, *mean2word* is answered by the word itself while *word2mean* is not answered aloud at all. Grading fell back to the answer's words when a note had no key phrases, and every word was stemmed, so *resilient* passed for *resilience*. The maintainer asked for per-card setup, a required key phrases field, a stemming switch, grading on every card shape with the grading order deciding, and a Tier 2 model that is not English only.

### Decision
- **Per card.** A `note_type_map` field may be declared `by_card=True` (a `ConfigField` extra). Its entry keeps `cards: {<card template> | "*": setup}`; `"*"` is "All cards" and stands alone. `core/components/config/note_types.CardSetups` reads it: a card's own setup, else All cards, else none. An entry without `cards` (ADR-043's shape) reads one way as All cards; its top-level keys are kept for older builds and no longer read once `cards` is stored. The settings page draws the entry as a tick list under the note type's name, the ticked cards as chips (select one to edit it, ✕ to untick it, the save's toast names it and Undo brings it back); `required=True` on an entry field marks a ticked card incomplete while it is blank. Writes merge onto `raw_section()` and keep unknown cards and keys.
- **Where it runs.** On a note type with an entry, only its ticked cards are recorded and listened to; a note type with no entry keeps ADR-043's detection on every card.
- **What grades.** Score = covered key phrases ÷ phrases (Tier 1: ≥ `phrase_threshold` of a phrase's content words; Tier 2 rescues missed phrases by meaning when on). The key phrases field is the card's own and required: no fallback to the answer, no whole-answer similarity; a card without it is heard and shown, never graded. A new per-card `stem` (default on) turns stemming off for exact-word answers; the stemmer also joins the `-ence/-ent` pairs of long words. Voice Answer never reads the help penalty (`ctx.ease.penalty`).
- **Every shape.** The `has_typing_box` guard goes from the grader and the describer. On a box card the transcript is still typed into the box (Answer Grading's Typing measures it) and Voice Answer keeps its own check against the box's answer and the card's key phrases; the learner's grading order decides (ADR-094). A template quiz's page answer stores no result. "Grade speaking cards from coverage" is now **Grade spoken answers** (key `grade_from_coverage` kept, ADR-010).
- **Tier 2 model.** `ProviderHub.embedding_model()` names the model the embedder reaches; a multilingual id (`multilingual`, LaBSE, BGE-M3) lifts the English-only rule. omnia-infer serves only the English MiniLM today, so the multilingual option is recognised on the Omnia side only.
- **Samples** preset `voice_answer.cards`: AnkiVocabulary 1.5.0 ticks mean2word (Key phrases Word, stem off); Interview Speaking 1.8.0 ticks All cards.
- **Hands-free wait.** A new Recording setting, **Start listening after** (`listen_after_seconds`, 1–10 s, default 1 s, Auto mode only, not per note type), replaces the fixed 0.4 s between the card's own audio ending (or the card showing) and listening; 0.4 s stays as an internal floor. Since listening starts only after the card's audio, the help no longer asks for headphones.

### Alternatives rejected
- Keying setups by card ordinal: a reordered template would move them; names match how note types are already keyed (ADR-043).
- A separate map beside `note_types`: two places for one note type's Voice Answer setup.
- Deriving key phrases from the answer (the superseded Amendment 4): coarse on one-word answers, and it hid a missing setup.

### Consequences
- (+) Each card says what it is graded on; a vocabulary card can demand the exact word; speech is measured on every shape and the learner chooses whether spelling or speech decides.
- (−) A note type with an entry and no ticked card is silent for Voice Answer. An older build reads a per-card entry as its defaults.
- (−) The multilingual Tier 2 needs an endpoint that serves such a model; omnia-infer does not yet.

## ADR-096: Memory Stages asks in one box; the preview runs in Anki's previewer; each swap pair is rendered on trial before it is saved (amends ADR-091, ADR-093, ADR-094)
**Date:** 2026-12-10
**Status:** Accepted

### Context
A card template with an answer field could be answered by typing or by saying (`answer_mode`), which split one card into two answer paths: a spoken cue hid only the key phrases, a spoken type form drew a "say it" panel, and its own checks (the back must show the answer, Auto Flip in Auto mode) existed for that path alone. The settings page's preview printed sentences instead of the card. A swap pair whose rewritten template broke the card, or left the front blank, was only found at review.

### Decision
- **One answer box.** `answer_mode` and `cue_phrases_field` are gone from the page, the spec and the samples; stored values are read and ignored (ADR-010). With an answer field set, a card asks as choice, cue or type, always in ONE box: the template's own `{{type:}}` box, else the one the renderer adds (ADR-091). Voice Answer fills that box for a spoken answer.
- **The cue's inline box.** A cue draws an input inside its hint (in place of the blank, else at the line's end). The real `#typeans` stays in the DOM, hidden, and receives every keystroke (value plus an input event); Enter submits as the real box does. Anki's comparison, Answer Grading and Voice Answer keep reading the real box. Choice and type are unchanged.
- **Trial render at setup.** The setup check renders each front and back pair on up to 20 sampled notes that fill its target, through `CardRenderer.copy` (the reviewer's in-memory template copy). Anki's template-error page (`errors.html#template-syntax-error`) or a blank front blocks the save; the answer still showing on the front warns. At review, a showing whose swapped render breaks or blanks the front is drawn again without its swaps. A template's own script errors cannot be detected.
- **Preview through Anki's previewer.** The page's preview is one box per note type (card, form, front pair, back pair). It opens a random card of the chosen template in Anki's own previewer (through `anki_compat`), and `PreviewSession` applies a forced plan to that card object only: the renderer (given a `shows` predicate) and the answer panel (`preview: true`: a pick shows right or wrong and is never published). The plan and its hooks end when the previewer closes. Nothing is reviewed, logged or scheduled, and the stored template is never written.

### Consequences
- Interview Speaking 1.9.0 drops the removed keys; its Ask card is answered in the box.
- `PhraseCue`, the spoken checks (`back_without_answer`, `spoken_auto_flip`, `cue_phrases_unmatched`) and the inline HTML preview are removed.
- New finding codes: `render_failed`, `front_empty`, `back_render_failed` (blocking), `front_unmasked` (warning); each is tied to its swap pair on the page.

## ADR-097: A page may cover the settings window with a native widget (`FrameHost.cover`) (amends ADR-096)
**Date:** 2026-12-10
**Status:** Accepted

### Context
Memory Stages' preview must show a card exactly as reviewing does (its CSS, its template's JS, its audio), which an iframe in the settings page cannot.

### Decision
- `FrameHost` gains an optional `cover(widget|None)`, relayed by `EmbeddedFrames` and implemented by `WebDialog.cover`. The page's webview is hidden, not unloaded; None shows it again.
- Memory Stages' journey preview uses it with an AnkiWebView set up like Anki's previewer (`anki_compat.card_webview` / `show_card_side`), and the plugin's `PreviewSession` applies each forced plan to that one card.
- The covering page owns the cleanup of its webview (`EmbeddedPage.close`).

### Consequences
- Anki's previewer window and its shims are gone; guide shots frame the visible cover (35c016ea).

## ADR-098: Note type settings are full copies; a card (template) may have its own under its note type; Voice Answer drops the Note types button (amends ADR-090)
**Date:** 2026-12-13
**Status:** Accepted

### Context
ADR-090 stored, per note type, only the values that differed from the feature's when saved. A key left at the default followed every later edit of the default, so a "saved" note type silently changed; the popover counted stored keys ("3 settings of its own"), which said nothing about what differs now; Save stayed disabled until something changed, so the current defaults could not be pinned. Learners also asked for settings per card of a note type (a "word → meaning" card faster than its "meaning → word" sibling). Voice Answer's per-note-type grade bands duplicated its per-card setup (ADR-095) and confused the pane.

### Decision
- **Full copies.** A stored scope's `values` holds every `per_note_type` key, at what it read when saved. The lower levels (card → note type → feature) only fill a key a newer build added since; a startup completion fills those too.
- **Card scopes.** An entry may hold `cards: {"<template name>": {"values": {...}}}` beside its own `values`, keyed by the card template's **name** (ADR-095's precedent; a renamed template orphans its scope, shown as missing and removable). An entry with only `cards` means the note type itself is not stored. Order at review: a deck's own row (Auto Flip) > card > note type > feature.
- **One resolver.** `NoteTypeSettings.scope_of(card)` reads nothing when no scope is stored, and a template name only for a note type with card scopes; `for_card` / `derived` resolve `{**section, **note type, **card}` and cache per scope (`scope_key`). Every feature on the shared button (Auto Flip, Audio Speed, Answer Grading, Overdue Guard) gets cards with no per-feature opt-in. Grading Status keeps note-type orders only.
- **Startup completion** (`OverrideCompletion`, run by `PluginManager.setup` after `SectionRename`, ADR-094): each stored scope missing a flagged key gets it at the value it reads today (the resolver's parse, validators included). Idempotent: it only adds keys, never changes a stored value, and writes nothing once every scope is full. A failure is logged per plugin.
- **Popover and form.** Note types by name, each with its cards indented (a heading row when only cards are stored); the adder lists "Name › card" for note types with two or more templates. A row says "Same as the default" / "N values differ from the default", counted against the default now. Save stores the full copy, enabled at once for a scope not stored yet ("Save for this card" / "Save for this note type"); a new card opens from its note type's copy. × on a note type removes its cards too (Undo in the toast).
- **Voice Answer** unflags `grade_from_coverage` and its three marks, so its pane draws no Note types button (the badge rule); it grades every card from its own settings. Stored Voice Answer overrides stay in the section, unread (the learner's state is not deleted).

### Alternatives considered
- Keep diffs and add a "pin" toggle: two meanings of a stored value.
- Cards as entries keyed by template ordinal: survives renames but breaks across note type copies and reads worse.
- A per-feature opt-in for cards: every feature would need it; the resolver already serves all.

### Consequences
- (+) What is saved is what applies; default edits never reach a saved item; counts mean something.
- (−) The first start writes the synced config of up to four features (adds keys only, logged).
- (−) Voice Answer's per-note-type grading stops applying (said in its guide).

## ADR-099: Hands-free live reader opens the device format; a dead stream becomes press-to-stop (amends ADR-045/055)
**Date:** 2026-12-13
**Status:** Accepted

### Context
Hands-free mode listens through a second client of the microphone (`LiveMicInput`, Qt's `QAudioSource`) while Anki's own recorder records the take. It asked the device for 16 kHz mono first and ignored the stream's state. A CoreAudio input that cannot serve a requested rate can deliver silent buffers or nothing without an error, and a stream Qt stops (a Bluetooth headset switching profile as the microphone opens) looked exactly like a quiet room: the detector timed out into an empty answer, which "Grade spoken answers" grades Again. Manual mode, which never opens the second client, worked.

### Decision
- **The device's own format.** `LiveMicInput.wanted_format` opens `preferredFormat()`, 16-bit when supported, never a forced rate; `FrameLevels` reads any rate and encoding.
- **A dead stream is said, not guessed.** `LiveMicInput.start(on_chunk, on_stopped)` reports Qt's Stopped-with-error state. `TurnListener` posts `InputLost` when the mic stops, or when the first `DEAD_INPUT_MS` (1 s) of audio are exact digital silence; a real room always carries noise.
- **Press-to-stop fallback.** Voice Answer's hands-free controller (and the Assistant's `SpokenTurn`) falls back instead of failing: on `InputLost`, on no audio by `NO_AUDIO_MS` (1.5 s, by the clock), or at the watchdog with nothing measured, listening stops, Anki's recording goes on, and the learner presses to stop; Esc still cancels and the maximum still stops. A new take number ignores late events of the lost listen.
- **One diagnostic line** per listen (`TurnListener.summary`: format, heard ms, chunks, peak/floor/start dB; never audio) tells which failure fired.

### Consequences
- (+) A take is never lost to the live reader, and never graded Again for a stream Omnia could not hear.
- (−) The exact cause on a given Mac is only known from the log line on that machine; the fix covers every code-level failure mode either way.



## ADR-100: A key the server lets manage models may prepare that server from its endpoint card (amends ADR-074/076/085)
**Date:** 2026-12-15
**Status:** Accepted

### Context
ADR-074 kept preparing in Native runtimes, never in a settings form; ADR-076 D7 said Omnia never prepares a remote server; ADR-085 made one key whose scope the server decides. omnia-infer 1.1 (D40) reports, per mode, whether a model is available with its runtime not prepared, and gives each text model's speed on its machine.

### Decision
- For a key the server lets manage models (`can_manage`), the endpoint card offers such a model as "Prepare + Download · runtime + weights"; its Save prepares the runtime, then downloads the model, with progress and Cancel.
- On a server that is not this computer's, Omnia asks once first, naming the server, the mode and both sizes; Cancel sends nothing. `InferAdmin.prepare` refuses a remote server unless that confirmation was given, and the server still enforces `models.manage`.
- Native runtimes stays where this computer's runtimes are managed and removed.
- Each text model's row shows its speed ("about / measured N tokens/s here"), read tolerantly so older servers still work.

### Rationale
One Save from a remote card goes from nothing to a usable model, without bypassing the server's own permission check.

### Consequences
- A use-only key sees no change; an older server (no speed) still works; preparing works against any 0.8+ server.
- Speeds stay hidden until the vendored client pin moves to omnia-infer 1.1.0.

### Alternatives considered
- Keep preparing only in Native runtimes / on the server: a remote model stays unusable until its operator prepares it.

## ADR-101: The Pronunciation check may hear sounds; a prompt goes only to a model that reads one (amends ADR-075)
**Date:** 2026-12-15
**Status:** Accepted

### Context
The Pronunciation check compares words: a take heard as "stove" for "surf" says a word was missed, not which sound. omnia-infer 1.2 (D46) adds a sounds recogniser (wav2vec2, IPA phonemes) and, on a transcription with `reference_text`, the reference's phonemes word by word; every model row now lists `capabilities` (`prompt`, `word_timestamps`, `phonemes`). PR #405 sends the expected answer as a Whisper `prompt`; Parakeet, Moonshine and a sounds model do not read one.

### Decision
- **Sounds mode.** Voice Answer's `check_listens_to` (`words` | `sounds`, a plain `str`: an unknown value reads as Words) and a `sounds_provider`/`sounds_model`/`sounds_mode` choice (a `model_source` field of the new kind `phonemes`, endpoints only, no Omnia default). In Sounds mode the check also sends the take to the sounds model with the answer as `reference_text`, aligns the heard IPA to the reference by weighted edit distance (`PhonemeAligner`: a swap within a sound class is cheaper than across), and words each difference ("/ɜː/ heard as /oʊ/", "/f/ not heard", "extra /t/"). The voice probe goes through the sounds model too. Words mode is unchanged.
- **How the check listens is a mode** (`core/intelligence/speech/pronunciation/modes/`: `PronunciationMode` ABC, `MODES` registry), so another (stress, timing) is one class.
- **`STTProvider.transcribe_phonemes`** grows the provider (ADR-016): the base refuses with a line naming the setting; the OpenAI-compatible provider sends `verbose_json` + `reference_text` and never a prompt.
- **A prompt only where it is read.** The OpenAI-compatible provider asks `GET /models/{id}` once per server and model; a row that lists `capabilities` without `prompt` gets no prompt. A server that lists no `capabilities` (OpenAI, Groq, omnia-infer before 1.2) keeps getting it, as before. A failed lookup sends it and asks again next time.
- **Listings.** The `phonemes` kind lists only models whose capabilities include `phonemes`; `stt` never lists them. Only omnia-infer's catalog says which they are.

### Rationale
A word-level miss cannot say what to practise; the sound-level difference can, and the probe tells a sounds model's own blind spot from the learner's. Gating the prompt on the server's own capability list keeps one code path for every OpenAI-compatible server.

### Consequences
- New keys (ADR-010): an older build ignores them; an older server answers a sounds request with no phonemes, and the section says to update it.
- Sounds mode needs omnia-infer 1.2's sounds recogniser on an endpoint of the learner's (a Mac's CPU in 1.2).
- The shared panel draws a Sounds section when the payload has one; the AI settings playground still checks words only.

### Alternatives considered
- Phonemise in Omnia (espeak-ng or a dictionary vendored): a binary dependency, against the pure-Python vendoring rule; the server already has it beside the model.
- Always send the prompt and let the server drop it: a model that tokenises it (sherpa hotwords) could be biased silently; the capability list is the server's own statement.

## ADR-102: A field may hold HTML5 `<audio>`; templates play their own audio; `window.omniaReplay`; a sample may retire filename fields behind a backup (amends ADR-092, the installer's "never delete a field")
**Date:** 2026-12-16
**Status:** Accepted

### Context
AnkiVocabulary kept every clip twice: `X (audio)` held `[sound:f.mp3]` (Anki's player, Check Media's reference) and `X (audio filename)` held the bare name for the templates' own `<audio>` players (11 pairs, 11 extra fields, two copies that drift). Measured on Anki 25.09.2 (archive/qa.md): a field holding `<audio src="f.mp3" preload="none"></audio>` is a media reference to Check Media (neither missing nor unused, `.apkg` export carries the file), Anki queues nothing for it (`question_av_tags() == []`), the editor keeps it byte for byte, Anki's R is a QShortcut the page never sees, and `gui_hooks.audio_will_replay` still fires for a side with no av tags.

### Decision
- **One field per clip, HTML5 form.** `core/language/notes/audio_tag.AudioTag` is the one writer/reader: `html5(name)` (HTML-escaped, never percent-encoded), `sources(value)` (`<audio>`/`<source>` `src`, any quoting, entities decoded), `from_sound_tags(value)` (idempotent). `FieldKind.media` and Smart Notes' provenance read it, so Memory Stages counts such a field as audio and a regeneration trashes the old file.
- **Smart Notes row option `audio_tag`** (`""` = `[sound:]`, `"html5"` = `<audio>`), pruned while empty (ADR-010) and carried forward by the dialog.
- **Templates play their own audio.** Every side holds its fields' elements in a hidden `#avAud` box (raw `{{X (audio)}}`, never `{{text:}}`) and plays them through one `#dynPlayer`, so cards play on every client without Omnia. After 5 s of quiet a ~300 ms silent WAV (generated in JS) plays first for Bluetooth headphones; a `NotAllowedError` marks the first ▶ (`.avTap`) and the first tap plays the side; `r`/`R` outside a text box replays.
- **`window.omniaReplay`** is a template contract like `window.omniaCard` (ADR-092): append-only, never renamed. `core/reviewer/template_replay.TemplateReplay` (installed with the web injector) calls it on `audio_will_replay` only for a side with no av tags, so a real `[sound:]` is never replayed twice. A template debounces it (300 ms).
- **A sample may retire a filename field.** A `field_removals` entry may say `"carry": "html5_audio"` with `into` its audio field: before the field is removed, every note's audio field becomes `<audio>` (`[sound:x]` converted, or rebuilt from the filename when empty; already converted or both empty: untouched) — `retired_fields.AudioCarry`. The trigger is "a retired field is still there", not the version, so a second Update is a no-op. Templates are still written last (Anki strips a removed field's references on save). `RetiredFields.successors()` renames the retired names inside a stored Memory Stages entry (`FieldRenameSeed`) before the sample's preset is merged.
- **A backup before any update that removes fields.** `anki_compat.backup_collection(reason)` (shared with Sync's pull) runs after the confirmation; if it fails the dialog asks, default No.

### Rationale
One copy of each clip cannot drift, needs no extraction tool, and is plain HTML every client renders; the templates already chained clips through `<audio>`, so only where they read the name changes. Omnia stays an add-on to the cards (speed, waiting for audio, replay), never a requirement.

### Consequences
- AnkiVocabulary 1.8.0: 49 → 38 fields; the `extract-audio-file-name` tool is gone from the sample.
- Removing a field is a schema change: AnkiWeb needs a full sync (Upload), and Anki clears its undo queue on it (measured), so the way back is the backup, not Edit → Undo. The installer's in-op rollback (`col.undo()` after a failure) cannot undo a schema change either; the backup covers that case too.
- Without Omnia, Anki desktop's R does nothing on these cards (the key never reaches the page); ▶ still works. AnkiMobile/AnkiWeb autoplay and Bluetooth lead-in length were not measured on a device: the ▶ fallback and the lead-in are the mitigation.
- In the editor an audio field looks empty (the element has no controls); the guide says so.

### Alternatives considered
- Keep the pairs: two copies, 11 fields, and a derived row per clip.
- `<audio controls>` in the field: a visible player on every card and in the editor; not needed once card JS runs on every client.
- `_`-prefixed media names so Check Media ignores them: hides real orphans and renames every file.

## ADR-103: Voice Answer scores a spoken answer on a 0–1 scale (correctness × speed × hesitation × self-correction)
**Date:** 2026-12-16
**Status:** Accepted

### Context
Voice Answer graded by key-phrase coverage, so a one-word key phrase scored 0 or 100%: a spoken answer landed on Again or Easy, never Hard or Good, however slow or hesitant it was.

### Decision
A spoken answer's measured score is `correctness × speed × (1 − hesitation) × (1 − self-correction)`, mapped by the shared grade bands (`voice_answer/matching/score/`, one pure class per factor, combined by `ScoreModel`; PR #415):
- **Correctness**, per key phrase then averaged: a word scores its `FuzzyPhoneticScorer` similarity (pairs below the Word match threshold count 0); a phrase scores the sum of its paired words' similarities ÷ its word count (below 0.34 → 0), or 1.0 when "Also check meaning" passes. A curated short-homophone table scores as the same word (0.9).
- **Speed**: 1.0 within a grace (`grace_s` + `grace_per_extra_phrase_s` × extra key phrases), then linear down to `slow_floor` at the "Wait for you to speak" timeout.
- **Hesitation**: fillers (and Whisper's "…" pauses) beyond one per key phrase cost a set step, capped.
- **Self-correction**: the existing penalty, applied per key phrase and averaged.
Settings are global (Voice Answer → Grading → Spoken score); Grading Status shows the breakdown; the guide's worked examples are pinned by `test_guide_examples.py`.

### Rationale
Response latency and fluency are the signals that separate Easy/Good/Hard for recall; partial credit keeps a near-miss from being a fail.

### Consequences
- (+) Spoken grades spread across all four buttons; the learner sees why.
- (−) A stemmed word form now scores 90%, not 100%; long pauses are seen only where Whisper writes "…" (no word timings in the reviewer).

### Alternatives considered
- Per-note-type overrides of the score settings (rejected by the maintainer: global only).
- Folding pronunciation (phoneme error) into the score (rejected: recall and pronunciation stay separate; the Pronunciation check is diagnostic).

## ADR-104: The fold rule: the last measuring grader wins (amends ADR-094)
**Date:** 2026-12-16
**Status:** Accepted

### Context
ADR-094 folded the graders in the learner's Grading order and let the FIRST grader that measured the answer decide, skipping every grader after it. The maintainer reads the order as a pipeline, top to bottom, where a later step refines what came before: with the default order (Answer Grading → Voice Answer → Overdue Guard) a spoken answer typed into the box was decided by its spelling, not by what was said. A note type's order was also too coarse: one note type's card templates (e.g. AnkiVocabulary's mean2word and word2mean) may need different graders to decide.

### Decision
- **Fold rule** (`core/reviewer/ease_pipeline/fold.py`): every grader is called, in order. A grader that measured the answer (a fresh `MeasuredEase`) REPLACES the grade so far; one that returns None leaves it untouched. So the lowest measuring grader in the order wins: 1 → 2 → 3 means 2 overrides 1 and 3 overrides 2. Rules (Overdue Guard) are unchanged: always called at their position, folding over the grade so far, after the graders unless the learner moves them. Default priorities are unchanged, so by default Voice Answer decides an answer both graders measured.
- `EaseDecision.graded` is the LAST measured step; `EaseDecision.replaced_by(step)` names the later measured step that replaced a measurement. Grading Status' "Graded by …" line names the grade that stood, and a replaced grader's score row ends "(replaced by <grader>)".
- **A card template may have its own order**: Grading Status' `template_overrides` (`{note type id: {template name: {plugin id: priority}}}`) beside `grader_order` and the note types' `note_type_overrides`; `EasePipeline.set_order_overrides(default, by_note_type, by_template)` resolves a card's order as template → note type → every note type (layered per entry), reading `card.template()["name"]`. The Grading order page's "Order for" lists every note type, each note type and, indented, its card templates; a scope without its own says "Uses <parent>'s order" with a Customise button, and Reset clears only that scope. The picker is the kit's styled choice menu (`gui/shell/kit/web/choice-menu.*`, drawn with the model menu's classes), not a native `<select>`.

### Rationale
A pipeline reads top to bottom: what runs later sees and may override what ran earlier, as a rule already did. The learner sets which grader is authoritative by putting it last, the same way they place Overdue Guard.

### Consequences
- (+) The order means one thing for graders and rules alike; every grader runs, so a staged answer is always consumed.
- (+) Per-card-type orders fit sample note types with mixed card shapes.
- (−) Learners who relied on Answer Grading deciding typed-and-spoken answers by default now get Voice Answer's grade until they move Answer Grading down (no users yet, no migration).

### Alternatives considered
- Keep "first measured wins" and flip the default priorities (rejected: the order would still read opposite to how rules fold).
- A per-card (card id) order (rejected: ADR-098's card scope is per template; a template is the shape that matters).

## ADR-105: Voice Answer correctness: max(key phrases, answer match); a short answer without key phrases is graded; settings scoped per card (amends ADR-095, ADR-103)
**Date:** 2026-12-17
**Status:** Accepted

### Context
Correctness took the key-phrase mean, lifted by the answer match as `coverage × similarity`, which counted a missing word twice; a card without key phrases was never graded; Voice Answer's settings were partly global, partly a per-note-type map, and listed out of the order an answer is handled.

### Decision
- **Answer match (B):** the answer's words are aligned with the heard words in order (pair ≥ Word match: + similarity; skip a heard word −0.1; skip an answer word −1.0; the best total wins); X = paired ÷ answer words must reach Sentence match; B = the pairs' similarities ÷ answer words (0 when X falls short). Answers of at most 15 words.
- **Correctness:** with key phrases, `max(A, B)` (A = the key phrases' mean); without key phrases, B, so a short-answer card is graded; a long answer without key phrases is not.
- **Choice cards:** voice picks the option (letter, number or its words); Answer Grading grades it; Voice Answer stores no score.
- **Settings:** the whole Voice Answer block is scoped per note type → card through the shared "Note types / cards" editor, ordered as the flow runs (listening → Word match → Answer matching → Key phrase matching → Grading with the folding Spoken score → after answering); five switches (partial credit, least share, count speed, count hesitation, per-phrase self-correction) and the 🎤 Position are removed. PR #419.

### Rationale
One explainable path from what was said to the grade; every number in the guide is computed by the code and pinned by tests.

### Consequences
- (+) Short-answer cards grade without a KeyPhrases field; the guide walks the 7 steps with worked tables.
- (−) The meaning tier still uses embeddings, which cannot tell negation apart (measured 56–62% on paraphrase/negation pairs); an LLM yes/no judge scored 15/16 and is the candidate if it matters.

### Alternatives considered
- Correctness = key phrases only (rejected by the maintainer: keep max(A, B)).
- Voice Answer grading choice cards (proposed, then withdrawn by the maintainer).

## ADR-106: Answer-side "done" moves on; it is a key press, not a grade
**Date:** 2026-12-17
**Status:** Accepted

### Context
Voice Answer listened only on the question side. A learner answering hands-free still had to reach for Enter on the back of every card. A spoken "move on" could have been folded into grading (a second measured take), but the back is where the learner reads the answer, not where they answer it.

### Decision
- **What it is:** on the back of a card whose `done_enabled` is on (scoped per note type → card), a take whose cleaned transcript (case-folded, punctuation dropped) contains the exact word "done" answers the card exactly as Enter / Space: `reviewer._answerCard(reviewer._defaultEase())` (Good), through the ease pipeline, so a measured spoken grade from the question side replaces Good by the Grading order. No aliases, no fuzzy match.
- **Never a grade:** the take is not scored, matched or typed; no `VoiceResult` is stored; it is not kept for the Pronunciation check; the spoken grade of the question side is untouched.
- **Listening:** Auto starts once ALL of the back's own audio has ended (the shared side audio gate, now fed `reviewer_will_play_answer_sounds` and the media watcher on the answer side too) plus `done_listen_after_seconds`; Manual starts on the first press of the record shortcut / 🎤 on the back. Then it keeps listening until "done": a miss shows "Say “done” to go on — heard: “…”" and listens again at once; nothing said in an internal 10 s window re-arms quietly; each take is endpointed (`done_end_silence_seconds`, `done_sensitivity`, an internal 3 s cap) and transcribed on its own, in English, with the hint "done" only while the scope's `bias_recognition` is on.
- **It stops only** when "done" is heard, the card is answered (a key or Auto Flip: first one wins), the card or side changes, the feature or switch is off, or after `done_idle_minutes` (default 5) with no speech at all ("Listening paused: press 🎤 to listen again"). The Pronunciation check's open panel pauses it; closing the panel resumes it. A failure (microphone, transcription) stops it with a message, never a loop.
- **Settings UI:** the Mode row carries a view switch, **On the question | On the answer** (`Views` on the lead field, `view="mode=<view>"` on each row; a way of looking, never stored), drawn with the kit's segmented control. The answer view: `done_enabled` → `done_mode`, `done_listen_after_seconds`, `done_end_silence_seconds`, `done_sensitivity`, `done_idle_minutes`.

### Rationale
"done" is a hands-free Enter: keeping it a key press keeps one path for grades (the ease pipeline and the Grading order) and one measured take per card. Listening until "done" (bounded by an idle limit) matches how a learner reads the back: as long as they need.

### Consequences
- (+) A whole review can run without a key; Auto Flip and a key press keep working, whichever comes first.
- (+) The form kit gains a generic view switch (`Views` / `view`) any feature can use.
- (−) The microphone stays open on the back until "done" or 5 minutes of silence; each take with speech costs one transcription.

### Alternatives considered
- Aliases ("next", "okay") or fuzzy matching (rejected: a misheard word must never answer the card).
- A tries cap (3 takes per back) and a "Wait for you to speak" / "Longest answer" setting (dropped by the maintainer: listening continues until "done"; the timings are internal).
- Grading the "done" take, or storing it as a result (rejected: it is a key press).

## ADR-107: Bundle samples; Study Path is a sample feature of Interview Prep; the card holds seam (amends ADR-040, ADR-091)
**Date:** 2026-12-17
**Status:** Accepted

### Context
The learner studies Learning Quiz lessons and Interview Speaking practice as one course: practice is only worth doing once the lessons behind it are secure, and a timed mock only once the practice is. That gating spans two note types, so it cannot live in either sample alone, and Memory Stages (ADR-091) already suspends and unsuspends cards inside a note, so two owners of "suspended" would fight.

### Decision
- **Bundle samples.** A manifest may list `members` (sample ids). A bundle has no note type of its own; Install / Update run each member's step (a chain of collection ops, one backup, one conflicts dialog) and then record the bundle. Its status aggregates its members': no record + a member installed alone = Update available (the first Update adopts those notes in place, never re-creates them). The Samples list shows the bundle with its members; a member's pane says "part of …" and has no buttons; members keep their folders, versions, guides and tests. Single-note-type samples are unchanged. Interview Prep (1.0.0) bundles Learning Quiz and Interview Speaking.
- **Bundle features.** A bundle's feature declaration names an entry per member (`members: {id: {role, card_roles}}`); it applies to each member's installed note type only once the bundle is recorded, so nothing starts for members installed alone before the bundle's Update.
- **Study Path is an ADR-040 sample feature** of Interview Prep (`features/study_path/`, engine in `study_path/{topics,rules,sweep,report,decks}`, pure where possible). Roles come from the manifest by member and template: Learning Quiz → learn; Interview Speaking → practice, its Mock template → mock. A practice note opens when every topic it is tagged with is learned (a share of the topic's lessons secure: FSRS stability and retrievability, or the interval without FSRS); a mock when every topic is practiced. A topic that holds others (tags as deep as the learner likes, `topic::<track>::<section>::<technique>`) is through only when the share is met across it AND every child with such cards is through: a section Mock waits for every technique, a track Mock for every section. Daily caps per role; teaching order; notes already started are never held back unless asked.
- **Locks.** Study Path marks what it suspends (`cards.data` custom data `omsp`) and unsuspends only what it marked. Locks are released only when Study Path is switched off everywhere (the new `SampleFeature.idle` hook, called by the host when a feature's scope is empty); closing the profile or saving a setting keeps them. Its running state lives in a service published under `study_path.map`, since sample features are rebuilt on every library reload.
- **Card holds seam** (`core/components/services/card_holds.py`): an owner declares the custom-data mark it suspends by (`CardHolds.declare(HoldMark(...))`, withdrawn on disable); Memory Stages never unsuspends a card another owner holds and Study Path never one Memory Stages holds (ADR-091 amended: its sweeper re-checks holds inside its op).
- **Map.** The host's sample pane gains an embedded-frame slot under its header (capped at 85 % of the window); Interview Prep mounts the Study path map there: today strip, next unlock, Decks view (a card per deck group, nested as deep as the decks go, each with its own learn → practice → mock lane) and Topics view (the tag tree at any depth), drawers with steps and why notes wait, and Organise decks (dry run first, a fingerprint-checked move as one undo step, cards placed by role into the stage deck of the section their topic names; a topic naming a whole track sends its Mock to the track's `9 Track Mock`).
- **Mock card** (Interview Speaking 1.10.0): a note that fills `MockCard` makes only the Mock card (a countdown, a rubric to tick, one seeded follow-up); template-only, no pycmd.

### Rationale
A bundle keeps each sample small and independently testable while giving the learner one Install and one place for a course-wide feature. Hosting Study Path as a sample feature keeps the plugin list free of single-sample features (ADR-040). The holds seam lets two features suspend cards without knowing about each other.

### Consequences
- (+) One Install / Update for a course; adoption keeps notes and history.
- (+) Any feature that suspends cards can declare its mark and coexist with Memory Stages.
- (−) Locks are written to `cards.data` and sync; switching Study Path off on one device releases them for all.
- (−) Two devices may each open the day's cap before they sync.

### Alternatives considered
- Study Path as a standalone feature plugin with per-note-type role editing (dropped by the maintainer: it belongs to the sample).
- Merging the two note types into one sample (rejected: they have different templates, graders and histories).
- Releasing locks on profile close (rejected: every restart would re-lock and re-release).

## ADR-108: Samples split into library/ and sample/<name>/
**Date:** 2026-12-18
**Status:** Accepted

### Context
`plugins/samples/sample_library/` mixed three kinds of code at one level: what is generic about managing samples (catalog, install, publishing), what every sample feature shares (`features/{base,registry,scope,declarations,host}.py`), and what belongs to one sample only (`features/thread_view`, `features/study_path` plus its engine in `study_path/`, `interview_merge/`). The maintainer's rule: a folder `A/` holds one subpackage per item (`A/B`, `A/C`) and only the `A/x.py` modules every item shares; shared code and per-item code never sit side by side.

### Decision
- `plugins/samples/library/`: the Sample Library facility (`@register("sample_library")`, unchanged id): `catalog/`, `install/`, `publishing/`, `config.py`.
- `plugins/samples/sample/*.py`: what every sample feature shares (`base`, `registry`, `scope`, `declarations`, `host`); its `__init__` registers every sample feature.
- `plugins/samples/sample/<name>/`: one sample's own Python, only for samples that have some: `interview_prep/study_path/` (the feature, its `config`/`service`, and the engine `topics/rules/sweep/report/decks/` below it), `interview_speaking/conversation_view/` (Thread View renamed Conversation View in code: `ConversationViewSettings`, `ConversationViewNoteType`; `conversation.py` → `turns.py`) and `interview_speaking/merge/` (was `interview_merge/`).
- `gui/samples/` mirrors it: `library/`, `sample/interview_prep/study_path/`, `sample/interview_speaking/conversation_view/`; tests mirror both.
- Persisted identifiers are untouched: the facility id and config section `sample_library`, the sample-feature ids `thread_view` and `study_path` (config sections, card slot `data-omnia="thread_view"`, pycmd namespaces, `legacy_plugin_id`), the `sample_library.guides` capability, the guide slug `thread-view`, custom data and tags.
- The architecture tests follow the design on purpose: R5 allows one more level under `plugins/samples/sample/` (the sample's folder is the one level a plugin does not have); R8 exempts the `sample` package names (read "the sample <name>"); R15 lets a gui package mirror a non-component plugins package all the way down; the layering test counts `plugins/samples/sample` as the Sample Library's code (it hosts the sample features), so the two may import each other.

### Rationale
Each sample's features can be found, read and removed with the sample; a new sample feature lands in its sample's folder without touching the library; what the library and the host do for every sample stays in one place.

### Consequences
- (+) Shared and per-sample code are never mixed at one level; `library/` is generic.
- (−) One package level deeper under `sample/`, and four deliberate exceptions in the architecture tests.
- No behaviour change, no config migration.

### Amendment (2026-12-24)
- A sample never depends on another. A feature two samples declare lives in `sample/shared_features/`: `study_path`, `conversation_view` and `step_through` serve both Interview Prep and IELTS. A test reads the manifests and holds features to this.
- A bundle's members have no folder of their own: `interview_speaking/` is gone, and its `merge` is in `interview_prep/`.
- Which pane draws Study Path's shared map comes from the manifests (`FeatureScope.home`), not from a sample's name in the code. No stored id changed.

### Alternatives considered
- Keeping `sample_library/features/` (rejected: the mixing the maintainer asked to remove).
- Flattening `study_path`'s engine to stay within five levels (rejected: it hides the design to satisfy a rule).

---

## ADR-109: The listening pipeline is stages plus one subpackage per implementation; noise handling Standard | Robust | Neural; microphone and noise per machine (amends ADR-055, ADR-099)
**Date:** 2026-12-18
**Status:** Accepted

### Context
`core/intelligence/speech/listening/` was five flat modules: the energy detector decided voice and owned the noise floor inside `TurnDetector`, and three surfaces (the Assistant's `SpokenTurn`, Voice Answer's hands-free controller and its "done" listener) each repeated the same listen-and-watch code (open the `TurnListener`, route its events by take, the no-audio / start-timeout / maximum clocks). A fan or a hiss that starts during an answer, as loud as a soft voice, kept the listen open until the maximum: the floor was frozen during speech and loudness was the only cue. A Bluetooth headset switched to its call profile whenever the default microphone opened, and the learner could not pick another.

### Decision
- **Stages are siblings, implementations are subpackages.** `listening/` = `endpointing.py` (what a listen is set to, now with `NoiseHandling`) + `features/` (frames, levels, spectrum: voice-band ratio and spectral flatness by a small Hann-windowed DFT, about 0.3 ms per 20 ms frame) + `noise/` (`NoiseFloorTracker`; Standard freezes during speech, Robust keeps learning from non-voice frames) + `activity/` (`VoiceActivity` contract, registry, and `standard/` `EnergyGate`, `robust/` `VoiceScore` + `Strictness`, `neural/` `ModelGate` + `VadClient` + `VadWindows`) + `turn/` (`TurnDetector` state machine and events, taking a `VoiceActivity` and a `NoiseFloorTracker`) + `pipelines/` (`ListenPipeline` contract; `hands_free/` `HandsFreePipeline` + `Rearm`, `dictation/` `DictationPipeline` + `Transcription`, was `SpokenTurn`) + `runtime/` (`TurnListener`). A main class sits in a module named for what it does (`hands_free/listen.py`, `dictation/take.py`): `pipeline.py` would repeat its path (R8).
- **Defaults unchanged.** Standard is today's energy detector with the frozen floor, reading levels only, through the same `FrameLevels` arithmetic; the old detector tests pass unchanged in meaning.
- **Robust** passes a frame as voice only when the energy gate passes, the spectrum averaged over 100 ms is not flat and lies in the voice band, and the level has moved within the strictness's steadiness window (Low 2 s / 3 dB, Medium 1.2 s / 4 dB, High 0.8 s / 5 dB). Speech then hiss ends after the end-of-speech silence; speech then hum after the steadiness window plus that silence.
- **Neural** asks a voice-activity model on the learner's endpoint, through the `model_source` picker (new kind `vad`, endpoints only). omnia-infer serves none yet, so `ModelGate.unavailable()` says so, the setting greys it with that line (`choice_unavailable`), and a listen asking for it listens as Standard; serving one later means giving `VadClient` a transport.
- **One hands-free listen for all surfaces.** `HandsFreePipeline` owns the take filter and the two clocks and routes to `TurnHooks` (speech, end, nothing, lost); Voice Answer's two controllers and `DictationPipeline` use it, and `Rearm` replaces the retry counter and `IdleWatch`.
- **Per-machine keys.** `Field(..., per_machine=True)` on a feature's settings model routes those keys to the same section of `machine.toml` (`ConfigRepository.update_section` / `machine_keys`), merged over the synced section on read; sync never sends or applies them. Voice Answer's Microphone (a dropdown read at draw time, `choices_from`), Noise handling, Voice strictness, voice-activity model and Speech threshold are per machine.
- **The chosen microphone** opens in both capture paths: the live `QAudioSource`, and the recording, which goes through Qt on that device (`MicRecorder._DeviceRecording`, WAV in memory) because neither of Anki's recorders can pick one.
- **R5 amended:** an implementation package (its parent holds a `contract` module) may sit one level below its contract's package (`listening.activity.robust`).

### Consequences
- (+) Constant noise no longer keeps a listen open when the learner picks Robust; nothing changes for anyone who does not.
- (+) The listen-and-watch logic exists once; a new voice activity is one subpackage and a registration.
- (−) Robust's thresholds are tuned on synthetic voice, hiss and hum; a monotonous voice may need Low. A hum that starts before speech can still start a turn (steadiness needs a window of history).
- (−) A chosen microphone records through Qt, not Anki's native macOS helper.

### Alternatives considered
- **A neural VAD only**: rejected; it needs a model omnia-infer does not serve, and a pure Robust mode works offline at no cost.
- **Keeping per-machine settings in a separate section and page**: rejected; the learner finds them beside the listening rows they change, and the repository split keeps every writer (form, undo, sync) right.

### Follow-up (2026-12-18, PR #441)
Noise handling (Standard / Robust / Neural, Voice strictness, Speech threshold) is no longer per machine: it is a normal Voice Answer setting, global and per note type / card, synced, and a machine value was migrated once. The voice-activity model stays one synced choice (ADR-090 bans a model per note type). Only the Microphone stays per machine, because device names differ between computers; it is editable in note-type views with a "this computer, every note type" note.

## ADR-110: Interface modules are named for their concept; Memory Stages gains form ticks and a second answer level (amends ADR-094, ADR-109)
**Date:** 2026-12-18
**Status:** Accepted

### Context
Seventeen packages named their abstract class's module `contract.py`, a word that says nothing about the concept, and the architecture tests found an interface by that file name. Memory Stages asked every card in all three forms with no way to switch one off, and once a card was known it only ever asked its own answer field: a note's synonyms, antonyms or collocations, though written on the note, were never asked.

### Decision
- **Interface modules by concept.** Each `contract.py` is renamed for its concept (`providers/tts/provider.py`, `listening/activity/activity.py`, `matching/strategies/strategy.py`, `config/storage/store.py`, `note_maintenance/tasks/task.py`…); `base.py` only when no name fits (ADR-039's frozen path stays). `tests/architecture/interfaces.py` finds an interface by its abstract class (`ABC`, `ABCMeta`, an `@abstractmethod`, or an inherited abstract method left open); R5's implementation allowance, R17 and R8 read it, and R8 lets an interface module carry its package's concept word.
- **Form ticks.** A card template stores `forms = {choice, cue, type}` (absent: all ticked). The form a showing calls for, when unticked, gives way to the next harder ticked form, else the nearest easier one; a form that cannot be built moves on the same way; none ticked leaves the card to its template.
- **Level 2.** A card template stores `level_two = {entry_stability_days, entry_retrievability, targets[≤5], move_up_after, move_down_after, choice_miss_to_level_one, miss_grade}`. A strong card asks one of its note's non-empty targets (equal chance, seeded per showing); a choice offers other notes' items, never this note's; a cue pins one item; typing accepts any item. Each target climbs its own ladder (Level 1 → choice → cue → type), stored in the card's custom data under `omwv` (three characters per target), staged into the scheduling state the answer saves, so it is written and undone with the answer. Memory Stages is planned as `stages/forms/` (`form.py` the `QuestionForm` interface, `choice/ cue/ type/`), `stages/levels/` (`level.py` the `AnswerLevel` interface, `level_one/ level_two/`), and `extraction/` (items and answer parts: Auto, Regex, Python; sounds).
- **A miss at Level 2 is a rule, not a grade (amends ADR-094).** Memory Stages still grades nothing: an ease-pipeline *rule* (priority 150, registered only when a template has Level 2) turns a Level-2 miss into the template's miss grade (Hard by default) over whatever the graders measured or the learner pressed. `test_grading_independence` allows a rule and still forbids a grader.
- **Accepted answers are a core seam.** `AnswerEvents.accepted` holds the answers the card on screen accepts; core's `reviewer_will_compare_answer` filter replaces the expected text with the closest accepted one, so Answer Grading grades a Level-2 typed answer unchanged, and Voice Answer hints, types and checks against the same list.
- **Learner code is shared core.** The import guard and per-file module runner of Smart Notes' user tools move to `core/system/user_code/` (`CodeGuard`, `UserModule`); Memory Stages' Python rules use them, are checked before they are saved (compile with the line number, exactly one subclass, the exact signature, a timed dry run on up to 20 notes, return types), stored on this computer (`user_files/memory_stages/`, the synced config keeps only their name), and fall back to Auto on a card where they fail, logged once.

### Consequences
- (+) An interface is recognised by what it is, and its module says which concept it serves.
- (+) Stored setups read exactly as before: every new key defaults to today's behaviour; nothing is migrated.
- (+) A note's other answers are practised with the same forms and the same grading.
- (−) The ladder uses card custom data (100 bytes per card); five targets cap it. A Python rule does not travel to another computer.
- (−) A custom rule's time limit is kept from inside its thread (a tracer): time spent inside one C call is only seen when it returns.

### Alternatives considered
- **Storing ladders in Omnia's own files**: rejected; they would not sync and would not follow an Undo.
- **Grading Level-2 answers in Memory Stages**: rejected by ADR-094; the rule only reweighs a miss.
- **A separate note per synonym**: rejected; it multiplies cards the learner did not ask for.

## ADR-111: Conversation View reads conversations through sources and lends a practice run; Study Path organises practice per topic; Memory Stages' template panel is three sections (amends ADR-110)
**Date:** 2026-12-18
**Status:** Accepted

### Context
Conversation View showed one thread's turns, hid everything after the card by default, and knew nothing of a note's FollowUps, of a mock interview, or of Study Path's locks; practising a conversation aloud meant flipping card by card. Organise decks put every Interview note of a section in one `2 Interview` deck, while the lessons sat in one sub-deck per topic. Memory Stages' template panel mixed the answer, the forms of both levels and the swaps in one column, with the swaps tied to the Type threshold and a switch ("A miss at Level 2 Choice goes back to Level 1") nobody would turn off.

### Decision
- **Conversation sources.** `conversation_view/sources/` holds the `ConversationSource` interface (`owns`, `thread`, `conversation`) with one implementation per subpackage: `thread_notes/` (notes tagged `thread::<id>` + `thread-step::NN`, gathered by tag, never by deck; a listed follow-up no note answers is appended as an unanswered step) and `follow_ups/` (one note whose FollowUps lists the questions). `SourcePicker` asks the thread source first. The pure `transcript/` layer turns a conversation into what the panel draws (`PanelView`: full transcript by default, `hide_unreached_answers` off by default), a mock's scenario and rubric (`MockView`), each step's progress (`NoteProgress`) and a practice turn's check (`PracticeTurn`).
- **Capabilities, not imports.** Voice Answer publishes `SpokenPractice` as a service while on (one spoken answer through the `DictationPipeline`, and the key-phrase check of its `AnswerChecker`); Study Path publishes `note_states` and `open_topic` on its existing map service; the entry point publishes the settings window (`open(pane, script)`). Conversation View looks each up by name, so it works, with less, when any is off. The practice run grades nothing and schedules nothing; Auto Flip is held while it listens.
- **Organise per topic.** A single-topic practice card goes to `<section>::2 Interview::<the learn sub-deck its topic's lessons mostly sit in>`; a multi-topic one stays in a section that holds one of its topics, under `2 Interview::99 Cross-topic`; a practice card beside its section's mock stays there (a pushback). Checked on a read-only copy of a real collection: zero moves on the layout it was organised from.
- **Memory Stages template panel (amends ADR-110).** Three peer sections: Answer (the answer field; once set, the Level 1 / Level 2 tabs, each with its own form ticks: `level_two.forms`, stored only while it differs from Level 1's), Swaps (`swap_by_type`, default on, links Swap when to the Type line; off stores `swap_stability_days` / `swap_retrievability`; a Level-2 round never swaps) and Advanced. `choice_miss_to_level_one` is removed: a miss at the Level-2 choice always returns to Level 1, and a stored value is ignored. The setup check warns when an answer field's values look like identifiers.

### Consequences
- (+) A new way to find a conversation is one source subpackage; the panel, practice and mock code do not change.
- (+) Conversation View, Voice Answer and Study Path stay independent: any can be off.
- (+) Stored Memory Stages setups ask exactly as before; Organise leaves an already organised collection untouched.
- (−) The practice run needs Voice Answer to listen; without it the learner reveals the answer and ticks the key phrases said.
- (−) A conversation's progress reads each step's cards on every open (a few dozen notes at most).

### Alternatives considered
- **Conversation View importing Voice Answer and Study Path**: rejected; plugins never import each other (ADR-019).
- **Grading or scheduling the practice run**: rejected; the cards already carry their own reviews.
- **Interview sub-decks named from topic tags**: rejected; matching the lessons' existing sub-deck keeps the learner's own numbering and names.

## ADR-112: Penalties and rewards declared per showing, applied per grader by the ease pipeline (supersedes ADR-094's help penalty; amends ADR-110's Level-2 miss rule)
**Date:** 2026-12-18
**Status:** Accepted

### Context
ADR-094 let a feature declare one number, a help penalty, for the card on screen; each grader read it and wrote `score × (1 − penalty)` itself (Answer Grading's typed score, Voice Answer's spoken score), and the Choice section ignored it. There was no reward, and no way to limit an adjustment to some kinds of answer. To grade a Level-2 miss no lower than Hard, ADR-110 added an ease-pipeline rule in Memory Stages (priority 150) that overrode the button: Memory Stages acted like a grader, and the pipeline could not show how a score had been adjusted.

### Decision
- **Adjustments** (`core/reviewer/ease_pipeline/adjustments/`): an `Adjustment` (value 0..1, the `GradeSource`s it applies to, a label, the declaring owner) is either a `HelpPenalty` (`penalty/`) or a `DifficultyReward` (`reward/`); each adds itself to the total it belongs to (`combine_into`). `AdjustmentDeclarations` keeps them per showing (it replaces `AnswerPenalties`).
- **The formula, per grader** (`AdjustmentCombiner`): over the adjustments declared for the showing that apply to the grader's source, `P = 1 − Π(1 − pᵢ)`, `R = 1 − Π(1 − rⱼ)`, and the grader's own score `s` becomes `s'' = R + (1 − R)(1 − P)·s` (penalty first, then the reward fills part of what is left). No adjustment leaves `s` unchanged; the lowest score is `R`; only a perfect answer with no penalty reaches 1; the higher the score, the less it gains. The grader then grades `s''` by its OWN bands: no band moves, no button is forced.
- **API** (`EasePipeline`): `declare(owner, card, adjustment)`, `withdraw(owner)`, `adjust(card, source, score) -> AdjustedScore`. `declare_penalty` / `withdraw_penalty` / `penalty` and `EaseDecision.penalty` are removed (no shims). A grader's `MeasuredEase` carries its `AdjustedScore`, and every `EaseStep` of the trace records it.
- **Graders**: Answer Grading adjusts a typed score (TYPED) and a choice or quiz score (CHOICE), Voice Answer a spoken score (SPOKEN), then each calls its own `ease_for`. Their own measurement penalties (Voice Answer's speed, hesitation, self-correction; Answer Grading's slow choice) stay inside them. A spoken guess or empty answer scores 0, Again unless a reward lifts it.
- **Memory Stages declares, never grades**: a cue's hint → `HelpPenalty(style value, {TYPED, SPOKEN})`; an answer said at a choice → `HelpPenalty(choice_spoken_penalty, {SPOKEN})`; a Level-2 round → `DifficultyReward(level_two_reward, {TYPED, CHOICE, SPOKEN})`, the new flat setting **Level 2 reward** (default 50 %). The per-template `miss_grade` ("A miss here grades as") and the `miss_rule` transformer are removed; a stored `miss_grade` is ignored. Memory Stages registers no transformer at all (`test_grading_independence`).
- **Grading Status** shows each grader's adjustments grouped by kind before its final score: `penalty (cue hint −10%, looked it up −20%) · reward (Memory Stages Level 2 +50%) → Voice Answer: 71% · Hard`; a grader with none reads `Voice Answer: 86% · Good` (no intermediate score). The separate "Help deduction" line is gone.
- **Package layout**: `fold.py` becomes `fold/{folder, measured, decision}` and `status.py` becomes `status/{description, slot}` with no behaviour change (`trace` would shadow a stdlib module; `grader_status`, `help_penalty`, `difficulty_reward` would repeat their package's word, R8).

### Consequences
- (+) One place applies every penalty and reward, the same way for every grader; adding one is a subclass and a `declare` call, with no grader change.
- (+) With no reward declared, every grade is what it was: a lone help penalty is exactly the old `× (1 − p)`.
- (+) A Level-2 miss is Hard through the score (with the default bands), so Overdue Guard and the grading order act on it as on any measured grade.
- (−) A spoken answer at a choice that only Answer Grading measured (typed into the hidden box, Voice Answer not grading) no longer pays the spoken-answer penalty: it now applies to SPOKEN only (the default is 0 %).
- (−) A learner who chose "Again" for a Level-2 miss now gets the reward's grade; setting **Level 2 reward** to 0 % grades Level 2 like Level 1.
- (−) Guide screenshots of the Grading Status panel still show the old "Help deduction" line until they are reshot.

### Alternatives considered
- **Graders keep applying the help themselves**: rejected; the multiplication was written twice and the pipeline could not explain it.
- **Raising the bands or forcing a button at Level 2**: rejected; everything comes down to the score, and each grader keeps its own bands.
- **A reward that adds a flat amount**: rejected; it can push a near-perfect answer past 100 % (to Easy) and gives a wrong answer and a right one the same lift.

## ADR-113: Voice Answer's Hint strength: five levels, one per listen; the Acoustic check scores on omnia-infer; the Scoring model is one synced choice (supersedes `bias_recognition`; amends ADR-090's model-choice note)
**Date:** 2026-12-18
**Status:** Accepted; amended by ADR-115 (the Scoring model may be a note type's own) and ADR-150 (Word list is a prompt followed by the check)

### Context
Voice Answer had one switch, "Bias recognition toward the expected answer", which sent Whisper the frame `{Language} vocabulary practice. Expected answer: {answer}.`. A word said alone has no context, so the unhinted model guesses a commoner word (a TTS "pounce" came back "Pounds." from whisper-base), while the full hint leans toward the answer even when it was said wrong. Between nothing and everything there was no level, and the frame read oddly for sentences and for note types that are not vocabulary.

### Decision
- **Hint strength replaces the switch**: `[Off | Acoustic check | Light | Sound-alikes | Full]`, by increasing hint, one per listen, never combined (`listening/recognition/strength.py`). Every prompt is plain preceding text, no frame and no labels: Light is the card's Context fields with the answer, its key phrases and their word forms masked as "…"; Sound-alikes is a one-word answer shuffled (seeded by the word) among N neighbours from omnia-infer's `GET /v1/audio/neighbours`; Full is the expected answer as written. Off and the Acoustic check send none. A level a card cannot use (no context, an answer of several words, not English, no omnia-infer) runs as Off and says why in the result.
- **One interface, one subpackage per level** (ADR-109/110): `RecognitionHint` in `hint.py` (template method `transcribe` → `Hearing`, the <15 % retry-without-prompt guard kept for every prompted level), a `HintRegistry` keyed by the stored id (an unknown id reads as Full), and `off/ acoustic/ light/ sound_alikes/ full/`. `HintAids` carries what a level may ask beyond the speech model (sound-alikes, the scorer), built once per enable over the provider hub. The Pronunciation check keeps sending the expected answer while its own hint is ticked (`check_prompt`), whatever the level.
- **Acoustic check**: transcribe untold, then omnia-infer 1.3's `POST /v1/audio/score` (teacher-forced mean log-probability per token, D48) scores the transcript as heard, each accepted answer written in the transcript's own style (first capital, end mark), and, for a long answer with key phrases, each missed key phrase put in place of the stretch most like it. The best whole answer at least `acoustic_ratio` (default 50 %) as likely as what was heard is graded instead, else every such key phrase (non-overlapping). The result, the 🎤's line and the Pronunciation check say "accepted by acoustic check"; `window.omniaVoice.acoustic` carries what was heard and the ratio.
- **Scoring model** is a `model_source` of the new kind `score` (endpoints only; listed only where omnia-infer's catalog row says `score`). It is one synced choice for every note type: ADR-090 bans a model per note type, so it is global like the voice-activity model; the level, the acceptance, the Context fields and the Neighbours count are per note type and card.
- **Availability**: `HintAvailability` greys a level the chosen models cannot use, with the reason, when the form is drawn (`VoiceAnswerPlugin.config_schema`): Light, Sound-alikes and Full need a speech model that reads a prompt (Parakeet, Moonshine, a sounds model and Distil-Whisper medium.en/large-v3 do not); the Acoustic check and Sound-alikes need an endpoint of the learner's own.
- **Migration**: `bias_recognition` on → Full, off → Off, read by a pre-validator before parsing; the former key stays an off-form `per_note_type` field so a note type or card stored with it reads its own level, and the full-copy completion (ADR-098) stores that level once.
- **Form**: `Field(..., segmented=True)` draws a choice of more than three as one segmented control (an ordered scale); a long segmented control wraps.

### Consequences
- (+) The learner chooses how much the model is told; the Acoustic check accepts a near miss without biasing what is written.
- (+) A new level is one subpackage and a registration.
- (−) The Acoustic check and Sound-alikes need omnia-infer 1.3 on one of the learner's endpoints; Sound-alikes is English only.
- (−) The Scoring model row is drawn only while the global level is Acoustic check: a note type using it must have the model chosen while the global form shows the row.
- (−) Scores depend on the transcript's style, so candidates are written as the transcript is; a model's style change can shift a verdict near the threshold.

### Alternatives considered
- **Keeping the frame for every prompt**: rejected; Whisper reads a prompt as the text spoken just before, and the frame suits neither sentences nor non-vocabulary decks.
- **Combining levels** (context plus sound-alikes): rejected; one strategy per listen keeps each result explainable.
- **A per-note-type Scoring model**: rejected by ADR-090.
- **Hand-made sound-alike lists**: rejected; the neighbours come from CMUdict and wordfreq through omnia-infer (D48).

## ADR-114: Step-through: a long answer asked and graded part by part on the front, through three small generic seams (question askers, the Enter chain, voice "until" words)
**Date:** 2026-12-19
**Status:** Accepted

### Context
An interview answer of four points was asked as one block: four whole paragraphs to pick from, one cue for all of it, one score for everything said. The learner could not practise it the way it is spoken (point by point), and nothing said which part was weak. The feature had to stay a sample feature (ADR-040/108) and reuse what exists: Memory Stages' form decision, Voice Answer's scoring, the ease pipeline (ADR-112's `adjust`), and the template had to keep working without Omnia.

### Decision
- **A sample feature, `step_through`** (`plugins/samples/sample/interview_speaking/step_through/`): pure `answer/` (the parts: the Parts field split by `||`, else an Answer over 40 words cut into ~25-word groups of sentences; gap and pick formats stay whole), `scoring/` (a part's score, the card's score weighted by each part's words, the `① 100% · ② 80% → 90% · Good` line), `asking/` (each part's form from Memory Stages' decision; choices drawn from the same part of other notes, else their first sentences; cues; weak parts), `flow/` (one showing's state and the page's reports), and `reviewer/` glue (`StepReviewer`: payload, pycmd handlers, the grader, the Enter handler).
- **The template draws everything** (Interview Speaking 1.13.0's Ask front and back): Omnia hands it `window.omniaStep` / an `omnia-step` event (forms, choices, cues, labels, scores) and receives `omnia:step_through:part|finish`. Without Omnia, → / N and **Next part ›** walk the parts given in Parts and play their clips; nothing is scored.
- **Three small generic seams**, each tested on its own:
  1. `AnswerEvents.askers` (`QuestionAskers`): a feature claims the cards whose question it asks itself; Memory Stages draws no panel and Voice Answer grades nothing on a claimed card.
  2. The reviewer's Enter key is an owner chain (`wrap_reviewer_enter_key(handler, owner)`): each handler gets the next as `original`; Auto Flip's behaviour is unchanged.
  3. A voice-input expectation may name `until` words ("next", "done"): the take ends at that word, the page gets the answer without it, and `Resolution.again` makes Voice Answer listen again (hands-free) for the next part.
- **Public reuse instead of reach-ins**: Memory Stages publishes `FormDecision` (`word_mastery.forms` capability) and Voice Answer's `SpokenPractice.score(...)` scores one part with the note type's Voice Answer formula; Step-through finds both through the services registry. Its grader is a normal ease transformer (priority 110) whose measured ease goes through `ease.adjust`, so Overdue Guard and Grading Status treat it like any measured grade.
- **Per-part audio**: a new Interview Speaking field **Parts audio** holds one `<audio>` clip per part (HTML5, never autoplayed); Smart Notes' TTS rows gain **Clips: One clip per item (split by ||)** (`audio_split = "items"`), so the Parts audio row speaks each part to its own file.
- **Remember weak parts** (off by default): the last score per part lives in the card's custom data (`stp`) and the weakest part is asked one form easier next time.

### Consequences
- (+) A long answer is practised and graded the way it is spoken, with each part's score and clip; short answers are unchanged.
- (+) The seams are generic: another feature can claim a card's question, intercept Enter, or end a spoken take at a word without touching the others.
- (+) The cards keep working on AnkiDroid/AnkiMobile (no scores, same walk).
- (−) The front never holds the Answer: without Omnia, an answer with no Parts is asked whole.
- (−) A part said without the microphone is not scored; with no part scored the learner's button stands.
- (−) Existing notes have an empty Parts audio until Smart Notes generates it.

### Alternatives considered
- **Changing Memory Stages or Voice Answer to know parts**: rejected; the step-through is the sample's concern, and the graders stay whole-card.
- **Separate notes per part** (`thread-part::n`): kept for conversations, rejected here; one note per question is how the sample is written, and the learner would study four cards for one answer.
- **One TTS clip with time offsets per part**: rejected; offsets need alignment and break on re-generation, separate clips do not.

## ADR-115: A note type or card may have its own speech and Scoring models, as stand-in rows whose blank follows the shared choice (supersedes ADR-090's "no model per note type" for these; amends ADR-098, ADR-113)
**Date:** 2026-12-19
**Status:** Accepted

### Context
ADR-090 kept model choices out of the per-note-type mechanism: a model was read once at enable, and copying one into every stored scope would freeze it there. ADR-113 followed it, so the Scoring model was one synced choice and Voice Answer's speech model one AI preset. Learners mix easy and hard note types in a session (short vocabulary words, long interview answers) and want a small, fast model for one and a bigger one for the other. The listen and score paths already build a provider per call, so a model id per card costs nothing there.

### Decision
- **A stand-in row.** A per-scope model choice is a `scoped_only`, `per_note_type` `model_source` field declaring `stands_in_for="<shared row key>"` (`ConfigField.stands_in_for`, new): Voice Answer's `own_speech_model` (+ `_provider`, `_mode`) stands in for its AI preset row `ai_presets.stt`, `own_scoring_model` (+ halves) for `scoring_model`. On the feature's own page the stand-in is not drawn; on a note type's or card's form (`NoteTypePanel.stand_in`) it takes the shared row's place and group, and its blank choice reads "Same as every note type — <what the shared row uses now>".
- **Blank follows the shared choice; no migration.** Being `scoped_only`, a stand-in has no section value, so the startup completion (ADR-098) fills a stored scope with blank, which reads the shared choice; nothing is copied. A scope that picks one stores the model with its provider and mode (`NoteTypePanel` keeps a `model_source`'s halves with it: owned, reset, diffed and saved together). The provider and endpoint lists stay global (`[llm.custom.*]`, `providers.toml`).
- **Runtime.** `VoiceAnswerSettings.speech_choice()` / `scoring_choice()` read a scope's own model, else the shared one. `CardReader.speech_pin(card)` pins `ctx.providers.stt(provider=, model=, mode=)` for the question's take, the answer side's "done" and the Pronunciation check; `CardReader.aids(card)` gives each scope its scorer (`HintAids.scoring_with`, built once per scope) for the Acoustic check and Fit to the answer.
- **The architecture test** (`tests/architecture/test_per_note_type_fields.py`) allows a `model_source` per note type only in that shape: `scoped_only`, `stands_in_for`, `offers_default`, flagged whole with its provider and mode.
- **The Pronunciation check** (TODO 24b–e, same PR): **↺ Re-run on this audio** hears and weighs the kept take again from the start; **Fit to the answer** on the take's card gains a Hint strength picker that hears the same take at each level from the card's current settings (`feedback/fit/levels.FitLevels`, `RecognitionHint.missing` naming what a level lacks in one red line), a warning that prompts and scoring work only with some models, and a "Which models?" link (`ConfigField.guide_label`, also on Hint strength's ⓘ) to the guide's list.

### Consequences
- (+) Easy and hard note types each use a fitting model; a note type that never picks one follows every later change of the shared choice.
- (+) The stand-in shape is generic: another feature's model can become per note type with one field and its two halves.
- (−) On omnia-infer with one model loaded at a time (`max_gpus=1`), two note types with different models make it swap models between their cards: a few seconds per change (said in the field's ⓘ and the guide's Watch out).
- (−) Hint strength's greyed levels on a note type's page still read the shared speech model; the Pronunciation check's red line reads the card's.
- (−) Spoken practice lent to another feature (Step-through, Conversation View) keeps the shared speech model: it has no card scope.

### Alternatives considered
- **Flagging `scoring_model` itself per note type**: rejected; the full-copy completion would freeze today's shared model into every stored scope, a migration in effect, and a later change of the shared model would not reach them.
- **Two rows on a note type's page** (the shared one read-only and the scope's own): rejected; the stand-in shows one row saying what the note type uses.

### Follow-up (2026-12-19, PR #448)
The gaps listed under Consequences are closed: the card's own speech model now also judges the Hint strength levels greyed on its note type's page (`Component.scope_schema`), hears Conversation View practice and is where the Pronunciation check's "Re-check with" starts; Step-through already used it.

## ADR-116: Hint strength gains Lead-in, a sixth level between Light and Sound-alikes (amends ADR-113)
**Date:** 2026-12-19
**Status:** Accepted

### Context
Whisper reads a prompt as the text spoken just before the audio. Measured with whisper-large-v3 on a learner's take of "pounce": no prompt and every level gave "Pounds"; the prompt "The cat was hiding in the bushes, ready to" gave "pounce.". A sentence that ends where the answer starts primes the model without containing the answer, which Light (context with the answer masked) does not do.

### Decision
- **A new level `lead_in`** in `STRENGTHS` (between `light` and `sound_alikes`) and `PROMPTED`, one subpackage like the others (`listening/recognition/lead_in/`: `LeadInHint`, `LeadInFields`, `LeadInCut`). The prompt is the first **Lead-in field** whose text holds the answer (any accepted answer, any word form, case-insensitive, HTML stripped; `AnswerMask.first`), cut right before it, its end kept inside `MAX_PROMPT_CHARS`, no "…". A sentence answer (more than `MAX_WORD_ANSWER_WORDS` words) follows its question, so a candidate without it is the lead-in whole.
- **Lead-in fields** (`lead_in_fields`): `scoped_only`, `per_note_type`, `note_fields`, shown under Hint strength = Lead-in. Blank: fields named Example / Example N / Sentence / Context (whole-name match, note order); for a sentence answer, Prompt / Question.
- **Fallback**: no candidate gives a lead-in → the take is heard as Light (`AS_LIGHT` note); no Light context either → Off. `RecognitionHint.transcribe` now keeps a level's note on a prompted hearing too, so the reason reaches the panel. `missing()` names the Lead-in fields only when the card has none with text (Fit to the answer's red line).
- **No migration**: a new key; an older build reads `lead_in` as Full (ADR-010).

### Consequences
- (+) A one-word answer with an example sentence is primed by its own context, without the answer in the prompt.
- (−) A note with no example sentence holding the answer gets Light's prompt, not a lead-in.


## ADR-117: A silent microphone is said, not fallen back from; listening tolerates noise gates and fans; an empty listen listens again (amends ADR-099, ADR-109)
**Date:** 2026-12-19
**Status:** Accepted
**Amended 2026-12-26:** `listen_again_seconds` is now `listen_again` (on or off): it listens again at once, with no wait to stop. A stored 0 s reads as off.

### Context
A Bluetooth headset held by another device sent only exact zeros: ADR-099 turned that into press-to-stop, so the 🎤 said "Recording…" by itself and seemed to hang. On the same headset, Whisper wrote Light's own prompt back and it was graded; loud speech never started a turn (exact-zero frames between syllables reset the candidate start); a far voice over a fan was refused by Robust High; "…. mat" kept its dots; a listen that heard nothing needed a press to try again.

### Decision
- **Digital silence is a `SilentInput(device)`** (an `InputLost`), raised after `DEAD_INPUT_MS` = 2.5 s of zeros (past a headset's ~1.2 s call-profile switch). Voice Answer stops with "<mic> sends no sound to this computer" and a non-modal notice: **Use <another mic>** (`Microphones.instead_of`: a built-in one first; written per machine) and **How to fix** (guide). Other lost streams keep ADR-099's press-to-stop; the Assistant's dictation still falls back.
- **A generic field button**: `Field(action_label=Text)` draws a button under the control; the page sends `field-action {key, value}`; the settings window asks the open pane's `Component.field_action(key, value, parent)`. Voice Answer's Microphone uses it for **Check level…** (`InputCheck`: silent / quiet / sound).
- **Noise gates**: inside a candidate start, exact-zero frames neither confirm nor drop it, up to `ZERO_GAP_MS` (600 ms) in a row; zeros never teach the floor nor Robust's cues.
- **Loud at the timeout**: no confirmed start, but ≥ `LOUD_TIMEOUT_MS` (600 ms) at the start level and a peak `LOUD_TIMEOUT_DB` (12 dB) over the final start level → `TURN_ENDED(LOUD_AT_TIMEOUT)`, transcribed.
- **SNR-aware Robust**: `VoiceActivity.room(frame)` sees every frame the floor learns from; Robust's `RoomColour` learns the room's flatness and voice-band ratio and unmixes a frame's colour by its SNR (voice share ≥ 0.5); steadiness asks at most `STEADY_SHARE` (½) of the loudest frame's height over the floor.
- **Live meter**: `TurnListener` posts a `MeterReading` every `METER_MS` (200 ms) to `TurnHooks.on_meter` (optional; a listener is started with it only when asked), drawn as the chip's five dots and a why-line (`MeterChip`).
- **Prompt echo**: a prompted transcript holding 6 prompt words in a row, or 60 % in order (answer words excluded; prompts under 6 such words never judged), is discarded and heard again without the prompt.
- **Leading dots** ("…", "....") are dropped by `TranscriptCleaner`, never a number's point.
- **Listen again**: `listen_again_seconds` (per note type, default 3, 0 = Stop): an empty hands-free answer waits, then listens again, at most `MAX_SILENT_RETRIES` (3) per card; any key or click in the card (`window.__omniaVoiceRetry`), Esc or showing the answer cancels; then "When still nothing is heard" (`on_silence`, retitled) applies.

### Consequences
- (+) A dead headset is named with a one-click way out; the take is never a silent "Recording…".
- (+) A noise-gated headset, a fan and a far voice start a turn; loud speech is never lost as "Nothing was heard".
- (−) Auto mode's default changes: a silent card listens up to 3 more times before its empty answer.
- (−) RoomColour's linear unmixing is an approximation tuned on synthetic voice and fan noise.



## ADR-118: A Scoring method (By words | By sounds) under one ratio rule (default 85%); sounds first for one word; one score line in Grading Status; hesitation on one row; stricter self-correction (amends ADR-104, ADR-112, ADR-113, ADR-115)
**Date:** 2026-12-19
**Status:** Accepted

### Context
A learner's "pounce" was written "Pounds" by every Whisper model (large-v3, turbo, distil, medium.en, small.en), with or without a prompt. Whisper's teacher-forced score gave "pounce" 15 %, because it inherits the same language prior. The wav2vec2 phoneme model heard the take as /p aʊ n s/, the dictionary pronunciation. Voice Answer could not use that model to fix the transcript. In the same PR the maintainer asked for three fixes: Grading Status' popover repeated each grader's verdict in summary lines; hesitation had no long-pause knob and sat apart from self-correction; self-correction counted any earlier first word, any inserted word and any cue as a correction.

### Decision
- **omnia-infer 1.4 (D49).** `POST /v1/audio/score` also runs on the phoneme model (capability `score`). Each candidate goes through the worker's G2P (espeak-ng, else CMUdict) and is mapped to the model's vocabulary. The score is the CTC forward log-likelihood over the clip, with no language model, divided by the number of phonemes. The reply adds `heard` (the greedy phonemes) and each row's `phonemes`. This is one endpoint rather than a new one, and the reply only grows.
- **Scoring method** (`scoring_method`: `words` | `sounds`, default `words`, per note type) is an explicit layered picker. It is never inferred from the chosen model. Under it sits the method's **Scoring model**: `scoring_model` (kind `score`, which now lists word models only) under By words, and `sounds_scoring_model` (kind `phonemes`, new) under By sounds. Each has its ADR-115 stand-in (`own_scoring_model`, `own_sounds_scoring_model`). `VoiceAnswerSettings.scoring_choice()` returns the method's model (`words_choice()` / `sounds_choice()`). Omnia's `InferScorer.weigh` returns a `ScoreSheet` (the scores, plus a phoneme model's `heard`, `phonemes` and `inventory`), and `HintAids` carries both `scorer` and `sheet`. Hint strength's ⓘ (`cards/scoring_form.ScoringFormNotes`) and Fit to the answer's title (`FitReport(method)`) name the method in use.
- **The Acoustic check is a recognition step under both methods.** It scores the transcript as heard and the candidates (`HintCard.by_sounds` picks the phoneme model's per-phoneme scores, else Whisper's teacher-forced ones). The answer replaces the heard text when P(answer)/P(heard) = e^(score(answer) − score(heard)) ≥ **Accept when the answer is at least**, whose default is now 85%: the heard text wins only when it is more than 1.18× as likely. The graders then grade the result as usual (answer matching, key phrases, hesitation, self-correction). By sounds the replacement is said and logged: "Heard “Pounds.” → “Pounce.” by sounds". The Pronunciation check's Fit to the answer may still show the relative likelihoods with its 80/50 bands, but only as a display.
- **Pronunciation check.** For a one-word answer the take's card draws its Sounds section before the words heard (`sounds_first`).
- **Grading Status (amends ADR-104/112's panel).** Every grader's row stays as it is. The header line under the title (the answer side's verdict) and the trailing summary lines ("Graded by …", each grader's score line) are dropped. One line follows the last row: "→ <Ease> by <who decided>: N%" (`score_line`), after the showing's adjustments when there are any ("penalty (…) · reward (…) → Hard by Voice Answer: 71%"). A rule shows no score ("→ Hard by Overdue Guard"). The bottom-bar button is unchanged.
- **Hesitation** is one row in Grading beside the Self-correction penalty: "Hesitation: [5]% per hesitation, at most [15]%, a pause over [1.2] s counts" (`hesitation_long_pause_seconds` is new, per note type). The formula stays min(cap, max(0, n − key phrases) × cost). A generic form change supports this: `inline_with` chains, so one row can hold several numbers.
- **Self-correction (phrase strategy, TODO 36).** A restart is a run right before the alignment that opens the target: at least two target words in order, or the words up to its first content word, possibly trailing off in near misses. Runs count back to back. A word put inside the alignment counts only as a near miss of the next target word (≥ 0.6) or as an earlier target word said again. A repair cue, including a bare "no"/"not"/"nope" right before a target word, counts only between a try and the alignment: the cleaner keeps each cue's position (`CleanedTranscript.cues`, `MatchRequest.cues`). For a target of several words, a comma or ellipsis keeps a repeat as a restart. The Self-correction ⓘ now says the correction is found once on the whole short answer (≤ 15 words), and that dividing by key phrases only spreads its cost.

### Consequences
- (+) A rare word Whisper keeps mishearing is fixed by its sounds before grading, and the learner sees which sounds were heard.
- (+) The Scoring model rows are drawn under their method, not only under Acoustic check (ADR-113's minus is gone).
- (−) The phoneme score is only as right as the G2P's pronunciation (the first CMUdict entry, General American).
- (−) "I go, I went" is no longer a self-correction: a lone stopword opens no restart.
- (−) Guide screenshots of Grading Status' panel still show the former summary lines until they are retaken.

### Alternatives considered
- **A new `/v1/audio/phonemes/score` endpoint**: rejected; the request and the reply are the score's, and the Scoring method already decides which scorer runs.
- **Inferring the method from the chosen model**: rejected by the maintainer; the method is a picker of its own, and the model list follows it.
- **"Accept by sounds", a threshold on the phoneme match share that accepted an answer**: built, then dropped by the maintainer. Phoneme scoring fixes the transcript; grading stays the graders' job.
- **A plain argmax by sounds**: replaced by the maintainer with the ratio rule both methods share.
- **A separate free-hesitations-per-key-phrase setting**: rejected by the maintainer; one free per key phrase stays.

## ADR-119: Acoustic-check candidates come from CandidateSources; a long answer without key phrases is weighed by its aligned stretches (amends ADR-118)
**Date:** 2026-12-19
**Status:** Accepted

### Context
A long answer without key phrases had one candidate, the whole answer, and it almost always lost: it also put in the words the learner never said (answer "X Y Z T", said "X Y T", heard "X' Y T").

### Decision
- `listening/candidate_sources/` holds the `CandidateSource` interface (`source.py`, with `MIN_LIKENESS`), what its sources share (`weighed.Candidate`, `take.HeardTake`) and one subpackage per source: `whole/` (`WholeAnswerSource`), `key_phrase/` (`KeyPhraseSource`), `aligned_stretch/` (`AlignedStretchSource`). `recognition/acoustic/candidates.AcousticCandidates` composes them and keeps its public API (`texts`, `candidates`, `needed`, `says`, `rated`, `judge`, `long`). The sources sit beside `recognition/` because `acoustic/` is already at the deepest level allowed (R5) and `recognition/` already holds six subpackages (R4).
- On a long answer the key phrases are scored when the card has any. Only a card without key phrases has its aligned stretches scored.
- `AlignedStretchSource` aligns each answer with the transcript using the matcher's own aligner. `PhraseAlignment.pairs` (new, public) returns the alignment's `AlignedPair`s, with words paired at ≥ `MIN_LIKENESS` by the card language's `FuzzyPhoneticScorer`. Each back-to-back run of pairs heard otherwise becomes one candidate, at most `MAX_STRETCH` = 4 answer words, with the answer's words put in place. An answer word left out of the alignment is never inserted, and words said beyond the answer are kept. A stretch that rebuilds a whole answer is left to the whole answer. The stretches are ordered by likeness, and `MAX_CANDIDATES` caps the list.
- The verdict is the same as for key phrases (`ACCEPT_RATIO`, non-overlapping spans, the likeliest first), under both Scoring methods. Fit to the answer draws one more meter per aligned stretch (`Candidate.aligned`).

### Consequences
- (+) One misheard word in a long answer without key phrases can be accepted without the words the learner left out.
- (−) A run longer than four misheard words is split into separate candidates.

## ADR-120: The Assistant's microphone transcribes live (a StreamingSTTProvider and a StreamingDictationPipeline) where its speech model streams; omnia-infer 1.5 decides the engines by measurement (amends ADR-045, ADR-048)
**Date:** 2026-12-20
**Status:** Accepted

### Context
The Assistant's composer recorded a whole spoken question and transcribed it once it ended, so the learner waited with an empty box. omnia-infer 1.5 adds `WebSocket /v1/audio/stream`: a live transcription with tentative partials and a final pass over the whole utterance, decoded by the fastest engine its bench measured at the same quality (Parakeet TDT v2 re-decoded every 320 ms on a Mac, 134 ms a feed at 2.7 % WER; Nemotron Speech Streaming cache-aware on CUDA, 35 ms a 160 ms chunk at 0.9 %). Voice Answer stays offline: a card's answer is graded on the whole take.

### Decision
- **A second speech shape beside `STTProvider`:** `providers/stt/streaming.py` holds `StreamingSTTProvider` (`start(sample_rate, language, StreamListener)`, `feed(pcm16)`, `finish()`, `cancel()`, `languages()`, `known_languages()`) and `StreamListener` (`on_partial`, `on_final`, `on_error`, `on_endpoint`, `on_ready`). None of the calls blocks but `languages()`; every callback comes from a provider thread.
- **omnia-infer's implementation** is `providers/infer/streaming/`: `InferStreamingSTT` (built by `ProviderHub.streaming_stt()` from the same choice as `stt()`, for an `openai_compatible` server of the learner's own; none for a cloud service), `LiveUtterance` (a sender thread that wakes the runtime and opens the stream, keeping audio fed before it opened; a reader thread turning events into callbacks; one error, in the learner's words) and `StreamSupport` (the model's `stream` capability and `stream_languages`, asked once per endpoint and model). The vendored client gains `InferClient.stream_transcription` over a stdlib WebSocket (omnia-infer 1.5).
- **`listening/pipelines/streaming_dictation/`** holds `StreamingDictationPipeline`, the sibling of `DictationPipeline` on the same seams (the hands-free listen, `Endpointing`, `TurnUpdate`, `Transcription`): the live listener hands each chunk (`TurnListener.start(on_audio=…)`, on its worker thread) to `LiveCapture`, which downmixes it to 16-bit mono at the device's rate (`speech/audio/downmix.Downmix`), keeps it and feeds the provider; partials are reported as tentative `TurnUpdate`s; the turn ends on the pause, a second press, Esc, the maximum or the server's endpoint, then the final pass. A live utterance that fails is transcribed whole from the kept audio with the offline provider when the turn ends (a final that never comes too, after `FINAL_WATCHDOG_MS`); a live input unusable before speech ends the turn with `live_lost`, and the composer takes the next questions whole.
- **The composer** (`gui/shell/assistant/voice/`): `LiveTranscription` decides at each press, never blocking: live only with `[assistant] live_transcription` on (new key, default on), an endpoint's model whose `stream_languages` hold the spoken language — the interface language — and that answer already known (asked off the Qt thread when the pane opens and after a speech choice). `ComposerMic` takes a live or a whole turn, its label saying which and why not; Esc ends a live turn keeping its words and still drops a whole one. The Model section gains the "Live transcription" switch with what it decides now; every speech model picker marks a live model "live in the Assistant".
- **Vietnamese** is transcribed whole: no live model follows it (omnia-infer 1.5's bench: Parakeet v2 101 %, v3 99 % WER; whisper-large-v3 1.2 %).

### Consequences
- (+) The first words appear about 0.4 s after the learner starts speaking on a Mac; the corrected text about 0.15 s after the turn ends.
- (+) No question is lost when live fails: the turn falls back to the whole recording.
- (−) The spoken language is guessed from the interface language: an English question asked with Omnia in Vietnamese is taken whole.
- (−) The live stream bypasses Omnia's HTTP client (its own socket), so its proxies and retries do not apply to it.

## ADR-121: Every setting's ⓘ reads in titled sections (`Help`); setting titles say what they set; a spoken verdict is prepended to the answer side's sounds (amends ADR-118)
**Date:** 2026-12-20
**Status:** Accepted

### Context
A setting's explanation was a sentence, then a few loose bullets, written differently by every plugin; a learner had to read the whole of it to find the example or the catch. Titles of one or two words ("Grace", "Slow score", "Position") said nothing without the ⓘ. The Pronunciation check's level picker left the Acoustic check's meters on screen under another level. A learner reviewing with a headset had to look at the screen to know whether an answer counted.

### Decision
- **`core/language/i18n/help.Help`** is a `Text` built from bullet pairs: `what` and `why` (required), `formula`, `example`, `details`, `watch_out`. Both halves get the same sections, titled What it is / What it's for / Formula / Example / Details / Watch out (Là gì / Để làm gì / Công thức / Ví dụ / Chi tiết / Lưu ý), one line each, each bullet `• …`. `Help.sections` reads such a text back; `Help.written` builds one at run time from bullets already in the interface language (Overdue Guard's worked estimate). `LEGACY_FIELD_NOTE` moved beside it.
- **One renderer:** `gui/shell/kit/web/info-marker.js` draws a sectioned explanation as bold titles, slightly larger than their bullets and never uppercase, over a bullet list (`info-marker.css`, both themes); any other text stays paragraphs. A row's line is the first bullet's first sentence (`HelpText`). Smart Notes' tool params now show their explanation behind the same ⓘ, not a `title`.
- **Enforced:** `tests/architecture/test_field_help.py` fails on any interface Field description (or group ⓘ) of every persisted model that is not sectioned, opens other than What it is / What it's for, or whose Vietnamese has other sections or bullets. `tests/architecture/test_field_titles.py` fails on a shown title under three words, except an allow-list with reasons (Microphone; a note type's own Speech model, which keeps its row's name); group headings, grade-band handles and legacy fields are not titles.
- **Inline number rows** (`inline_with`) wrap: each "joiner + input + unit" is one `omnia-inline-group`, the groups flex-wrap within the room the title leaves (`minmax(45%, 1fr)` for the title).
- **Voice Answer's Spoken score** group stands on its own right before Grading (no longer `within` it).
- **Pronunciation check levels:** only the Acoustic check is weighed (`FitLevels.weighs`); Off shows its transcript, a prompting level its words as chips (the answer's marked), a level being heard a spinner, a level that lacks a setting only its red line.
- **Spoken verdict:** `say_verdict`, `verdict_pause_seconds` (1.0 s, 0.3–3) and `verdict_when_correct` (per note type and card, new keys). `feedback/verdict/`: `VerdictJudge` (correct: every key phrase reached; a short answer said word for word after the acoustic correction, no word forms; no answer: a take that heard nothing), `VerdictClips` (bundled EN clips in `gui/reviewing/voice_answer/web/verdict/`, made once with Omnia's Edge TTS, picked at random never twice in a row; the pause a silent WAV written once under `user_files`), `VerdictAnnouncer` subscribed to `reviewer_will_play_answer_sounds` before the audio gate, prepending the clip and the pause to the list Anki plays (it is handed even when the deck does not autoplay). No card template changes.

### Consequences
- (+) Every ⓘ in the forms reads the same way, in both languages, and a new one cannot land unsectioned.
- (+) The verdict is heard on every note type, eyes-free, without touching a template.
- (−) Explanations are longer to write: `what` and `why` are required even where the why is short.
- (−) The AI settings' model rows and the Keys card's field labels keep their short names ("Text model", "Base url"): they name model kinds shared across the AI settings, and are not Fields of a form.

## ADR-122: The minimum speech length is owned per noise-handling mode, not one number for every listen (amends ADR-117)

**Date:** 2026-12-21
**Status:** Accepted

### Context
Short one-syllable answers ("chick", "crib") never started a recording: a start needed `MIN_SPEECH_MS` = 300 ms of speech, but a short word has only about 150-250 ms of loud voiced sound. The listen stayed on "Listening" for the full 6 s start timeout and ended "Nothing was heard", logged with Robust + strictness Low over a Bluetooth headset at 16 kHz, where four listens peaked at -20...-24 dB (start level -52) and hit the cap. Lengthening the minimum for everyone would make real blips (clicks, coughs) pass as speech; shortening it only for Robust/Neural would still miss Standard's short words. The maintainer rejected scaling it by whether the card's answer is itself short ("why bias by the answer, why not just lower it"): the detector has no business reading the card.

### Decision
- `VoiceActivity.min_speech_ms` (`core/intelligence/speech/listening/activity/activity.py`) replaces the single `MIN_SPEECH_MS` constant and the `Endpointing.min_speech_ms` field: each activity declares its own, next to the cues that justify it, not an `if mode == ...` chain in the turn detector.
  - **Standard** (`EnergyGate`, loudness only): 180 ms — still has nothing but the level to go on, so it keeps the widest margin above a click.
  - **Robust** (`VoiceScore`) and **Neural** (`ModelGate`): 120 ms — both already judge a sound's colour, steadiness or a voice-activity model before calling it voice, so a shorter loud stretch can be trusted.
- `TurnDetector._confirm` reads `self.activity.min_speech_ms` instead of a config field. The ADR-117 loud-timeout rescue (`_heard_loud`) scales the same way — twice the activity's own minimum, as it always was 2x the single constant — so a short word's one continuous loud stretch still clears it while a handful of clicks scattered across a listen still do not add up to it.
- No answer-based scaling anywhere: the same thresholds apply to every card, by noise-handling mode alone.

### Consequences
- (+) A short one-syllable word starts a turn under every mode without widening what counts as a blip for everyone.
- (+) The per-mode number lives beside the cues that justify it (`standard/energy_gate.py`, `robust/voice_score.py`, `neural/model_gate.py`), not as a branch in the detector.
- (−) `Endpointing.min_speech_ms` is gone: a caller that built one with an explicit `min_speech_ms=` no longer compiles (there were none outside tests).

## ADR-123: Moving on from the answer side by voice after the spoken verdict; Auto Flip's third mode; Voice Answer's settings in five sections; the template's own audio waits for the verdict (amends ADR-106, ADR-121)

**Date:** 2026-12-21
**Status:** Accepted

### Context
On the back of a card the learner could only say "done" to move on (ADR-106), even when the spoken verdict already knew the answer was right, and a wrong answer left nothing to practise. Auto Flip offered *Auto* and *Semi-auto* (the learner flips, the timer moves on), but not the reverse, which is what a learner who moves on by voice needs. Voice Answer's form had eight groups ("Listening & recognition", "Word match", "Answer matching", "Key phrase matching", "Spoken score", "Grading", "After answering", "Advanced") in the order fields happened to be declared, and every key-phrase row showed on a note type that has no key phrases. A template that plays its own HTML5 audio (AnkiVocabulary's `#dynPlayer`) talked over the verdict, which goes through `av_player`.

### Decision
- **Three per-card switches** under After answering (new keys): `move_on_when_right`, `say_again_when_wrong`, `say_again_tries` (3; 0 = no limit). The first answer's verdict is today's `VerdictJudge`, unchanged; "no answer" counts as wrong. `listening/answer_side/plan.BackPlan` decides the back: MOVE_ON (right + its switch), SAY_AGAIN (wrong + its switch), DONE ("Say “done” to move on" on), else WAIT. A verdict whose switch is on never accepts "done".
- **One listener for the back:** `listening/done/` became `listening/answer_side/`; `DoneListener` became `BackListener`, which runs takes for a `Cue` (a Protocol: `DoneSetup` for "done", `SayAgain` for the answer again) and acts on each take's `Outcome` (move on, a clip, a line, stop). Moving on is the reviewer's default answer, as Enter: the first answer's measured grade stands; a retry never changes it. Between tries only the verdict clip is said (`VerdictClips`, shared with the announcer, played through `ReviewerBridge.play_file`), and the side audio gate says when it has ended. MOVE_ON waits for all of the back's audio plus `MEDIA_GRACE_MS` (400 ms, for template audio to report). Auto Flip is not paused: whichever answers first wins; the other stands down (`reviewer_did_answer_card` / `reviewer_will_answer_card`).
- **Auto Flip's `mode`** gains `semi_auto_flip` ("Semi-auto: flip only": the question flips on its timer, the learner moves on); labels "Auto", "Semi-auto: move on only" (`semi_auto`, kept), "Semi-auto: flip only", one row of three cards. `AutoFlipSettings.grades_answer`; the runtime's `grades(card)` is false in that mode.
- **Five sections** (sentence case): Listening, Recognition, The card's answer, Grading (sub-groups Answer match, Key phrases, Spoken score, Grade bands, `within` Grading), After answering; "Advanced" is gone. The settings form now nests successive `within` groups in one section, and `AINeed.before` places the Speech model first in Recognition (a model row that opens its group carries the group's words, here and as a note type's stand-in).
- **Key phrases field "None"** (`NO_KEY_PHRASES = "{none}"`, braces never in a field name): a field picker's `choice_labels` are fixed entries (`FieldChoices(named=)`) and a `requires` may name one. Rows that only act on key phrases (`requires="key_phrases_field!={none}"`) hide on a note type's page while it is None, a sub-group whose rows are all hidden goes with them, and a joined number on a row (`inline_with`) follows its own `requires`. On the feature's own page a row under a scoped-only switch is shown with its `ConfigField.shared_note` ("Only for note types with key phrases").
- **The template's own audio waits for the verdict:** the shared media watcher can hold `HTMLMediaElement.play` (`MediaWatch.hold_script` / `release_script`, `window.__omniaHoldMedia`); `VerdictAnnouncer.answer_js` holds while the verdict and its pause are queued and `clip_ended` releases them in order once both have ended (also on a new side; the hold lets go by itself after `CLIP_MAX_S` + pause + `HOLD_SPARE_S`). A held play reaches the watcher's tracker only when it starts, so `media_busy` / `media_idle` stay true. `[sound:]` cards are unchanged.

### Consequences
- (+) Eyes-free review: a right answer moves on by itself, a wrong one is practised until right, without touching the keyboard, and the grade still comes from the first answer.
- (+) Auto Flip and voice moving on never fight: no pause logic, the first answer wins.
- (+) The form reads in the order an answer flows, and a note type without key phrases does not show settings that cannot act on it.
- (−) Stored keys unchanged and no migration, but the Key phrases field gains a stored value (`{none}`) an older build reads as "no such field" (no key phrases), which is the same outcome.
- (−) A template that autoplays through the `autoplay` attribute (not `play()`) is not held.

## ADR-124: One spoken answer is lent through a core seam (`SpokenAnswers`); a card another component asks itself is taken from a feature's settings; a toggle's children disappear and nest by depth (amends ADR-019, ADR-040)

**Date:** 2026-12-21
**Status:** Accepted

### Context
AnkiVocabulary's wordweb card should be answered by voice, a blank at a time (TODO 51). Everything that hears one spoken answer — the chosen microphone, the endpointing, the card's speech model and Bias recognition, the answer check, the spoken score, the verdict clips and the card's own Voice Answer settings — lives in Voice Answer, a plugin; a sample feature may not import a plugin (ADR-019), and an architecture-test exemption was ruled out. Two features listening on one card would fight over the microphone. The settings form also greyed some child rows and indented only one level (TODO 52).

### Decision
- **`core/reviewer/spoken_answer`** declares `SpokenAnswers` (ABC: `ask(card, expected, done)`, `cancel()`, `ease_for(card, score)`, `bands(card)`, `answers_card(note_type, card)`), `ExpectedAnswer` (the one word that counts, the prompt clips said first) and `SpokenOutcome` (heard, score 0..1, verdict, error). A provider publishes itself under the service `spoken_answers` (`publish` / `withdraw` / `lookup`, through `core/components/services`); `lookup()` returning None means nothing hears spoken answers now.
- **Voice Answer provides it** while on (`listening/lent/`): each ask is one `LentTurn` — the prompt said through Anki's player (`ClipQueue`, `anki_compat.play_audio_files`, ended by `av_player_did_end_playing` or a 20 s timeout), one hands-free listen with the card's endpointing, the hint built for the ONE expected word (`CardReader.hint(expected=…)`), the check's first tier against `ModelAnswer(word, stem=False)`, the spoken score's formula, the verdict by `VerdictJudge` and said when the card's `say_verdict` asks, then `done` once. One turn at a time; Voice Answer's own question and back takes are dropped first.
- **The sample consumes it** (`plugins/samples/sample/ankivocabulary/wordweb_voice`): it claims the wordweb card (`answers.askers`), holds Auto Flip's question timer, hands the page `omnia-wordweb`; the page waits for the definition, reports its rotated blanks; each blank is asked in order, a wrong one moves on at once, a missing one is skipped. Its own grader on the ease pipeline (priority 110, SPOKEN) grades the mean of the blanks' scores, adjusted by the pipeline, by the provider's bands for the card; turned over early, a blank not said scores 0; a turn that fails stops the walk and grades nothing. It flips the card 0.9 s after the last blank. Its settings are one toggle per note type with its children (say the prompts, the word family sentence audio field, grade from the blanks); listening, bias, verdict and bands stay Voice Answer's, read per card, so nothing is set twice.
- **Mutual exclusion, both ways:** `core/components/services/taken_cards` (`TakenCards`, `TakenCard(owner, feature, note_type, card, reason)`, published under `taken_cards.<owner>`) — the sample declares AnkiVocabulary › wordweb taken from `voice_answer` while it runs, and the Note types / cards op refuses to open, render or save that card with the reason. `SampleFeature.refusal(note_type)` (default none) is asked before a note type is switched on; the wordweb feature refuses only while `SpokenAnswers.answers_card(note_type, "wordweb")` (Voice Answer's resolved "Answer by voice" for that card). A refused save writes nothing and answers the pane as stored, which the page redraws (the switch stays off) with the reason.
- **The settings rule:** a `requires` child row is always hidden while its switch is off (no `dim_when_off`, no greyed row, no "Turn on …" reason); its depth is its chain's length (`requires`, else the view switch it is a tab of) and it is indented 18 px per level. A choice row that greys one option with a stated reason is unchanged.

### Consequences
- (+) No duplication and no plugin→plugin import: a future feature that asks a card part by part reuses Voice Answer's hearing through the seam; core names neither side.
- (+) Two listeners can never be set up on one card, and the learner is told why.
- (+) Every settings page follows one rule: a toggle shows its children only while on, nested by depth.
- (−) The wordweb card's listening is tuned at the AnkiVocabulary note type in Voice Answer (its card scope is taken while the feature is on).
- (−) The word family's sentence audio needs one Smart Notes run over existing notes (the field is added empty by the sample's Update).

## ADR-125: A field's items are a core note-text seam; custom item rules import only frozen core paths; "move on" on the back may be any item of chosen fields

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-019's Memory Stages ownership of item extraction)

### Context
Voice Answer needed to move on from a card's back when the learner says any item of chosen fields (e.g. a synonym), read by the same Auto / Regex / Python rules Memory Stages' Level 2 uses. Item extraction lived inside the Memory Stages plugin, so a second feature could only reuse it through a plugin→plugin import, and learner rules imported a plugin path.

### Decision
- Item extraction moves to `core/language/notes/items/` (rule, reader, source, splitting, answer_part, custom_rules). Both features use it; core names neither.
- Learner Python rules may import only `omnia.core.language.notes.items.splitting`, `.items.answer_part` and `omnia.core.language.notes.text`; these paths are frozen from now on. Rules importing the old plugin path are refused with a message naming the new path (no shim: experimental phase).
- A settings field kind `item_sources` (stored `{field, items, answer_part}` like a Level-2 target), with `rules_folder` naming where its Python rules live; the note-type ops `item-rule` / `item-preview` serve every feature that declares one.
- Voice Answer's back accepts any item of `done_items` (loose matching, `AnswerChecker.said_any`), "done" too while `done_word_too` is on, "next" always after Say it again runs out.

### Rationale
One implementation of a field's items, one rule editor, one guard; the seam is pure and headless-testable.

### Consequences
- (+) A future feature listing a field's items reuses the kind, the ops and the editor with no new code path.
- (−) Rules saved before this change must be re-saved with the new import line.

### Alternatives considered
- Keep extraction in Memory Stages and let Voice Answer import it: breaks ADR-019.
- A shim that rewrites the old import: kept the old path alive for no current users.

## ADR-126: A scope (note type or card) may be switched off; the switch replaces Voice Answer's `answer_by_voice`

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-090, ADR-098, ADR-124)

### Context
A feature could not be paused for one note type or card while keeping its settings there. Voice Answer worked around it with its own per-scope bool `answer_by_voice`, which ADR-124's wordweb rule read.

### Decision
- A stored scope holds `enabled` beside `values` (note type: only `false` counts; card: a bool, stored only where it differs from its note type). A card's own bool wins, else its note type's, else on. Copy to does not copy it.
- `NoteTypeSettings.enabled_on(card)` / `enabled_for(...)` is the one question every plugin asks at its decision points (O(1) when nothing is stored); graders answer `GraderStatus.off_here`.
- A retired per-scope bool setting is adopted once at startup through `Component.former_scope_switch` (`ScopeSwitchAdoption`), before completion; a card bool is adopted only when its note type had no switch yet, so an older build's re-filled default never turns a card back on.
- The popover's `enable` op, `remove` and Undo refuse any change that would switch a feature back on for a card another component has taken (ADR-124).

### Rationale
One seam instead of per-feature flags; the learner's settings survive pausing.

### Consequences
- (+) Every per-note-type feature gets the switch with no feature code beyond one check.
- (−) Older builds read a switched-off scope as on: upgrade every machine together. A feature-wide `answer_by_voice=false` is not translated.

### Alternatives considered
- A read-time translation of `answer_by_voice`: copies carrying the key would re-trigger it.
- A switch on the feature page per note type: duplicated the popover.

## ADR-127: A feature may run only on the note types it lists (`run_unlisted`)

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-126)

### Context
ADR-126 made an unlisted note type always on. A retired feature-wide default of `false` (Voice Answer's `answer_by_voice` used as an allow-list) could not be expressed, so upgrading turned the feature on for every unlisted note type.

### Decision
- A per-feature key `run_unlisted` (default true) beside `note_type_overrides`: off ⇒ a note type with no stored scope, and its unscoped cards, are off. Stored scopes follow their own switch; a card stored under an unstored note type counts as listed.
- Core reads it in `NoteTypeOverrides.enabled` / `NoteTypeSettings`, so every per-note-type feature gets it with no feature code; the O(1) path holds while it is on and nothing is stored.
- `ScopeSwitchAdoption.feature_wide`: a retired feature-wide `false` becomes `run_unlisted = false` and the key is dropped (a stored `run_unlisted` wins).
- The popover's `unlisted` op and Undo refuse turning it on when that frees a taken card (ADR-124); switching a taken card off is allowed.

### Rationale
Keeps the learner's allow-list through the upgrade with one generic setting rather than a Voice Answer special case.

### Consequences
- (+) Every feature can be limited to the note types it lists.
- (−) One more setting in the popover.

### Alternatives considered
- Writing an off scope for every other note type: floods the list and misses note types added later.

## ADR-128: A bundle may run a sample feature with settings of its own; Study Path runs one path per bundle, learn → mock when nothing practices (amends ADR-040, ADR-107)

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-040, ADR-107)

### Context
Study Path was wired to one settings section, one three-stage path (learn → practice → mock) and one map, under Interview Prep's pane. A second course (IELTS) needs its own thresholds, daily caps and stage deck names, and has no practice note type: its Exam cards must wait on the lessons themselves. Interview Prep must keep behaving exactly as before.

### Decision
- **A bundle's own settings (generic seam).** A bundle's feature declaration may carry `defaults`, its own feature-wide defaults (`features.<id>.defaults`, any object; unknown keys ride along, ADR-010); a sample that is no bundle may not (`ManifestError`). Once the bundle is installed (recorded), its members' note types run with those defaults under the learner's block `[<feature>].bundles.<bundle id>` (`FeatureDeclarations.bundle_defaults` / `own_defaults`, `FeatureScope.bundles` / `bundle_of`); every other note type keeps the section's own settings. `FeatureDeclarations.settings_owner(feature, sample)` is the one place that says which bundle a pane's form edits and whose map it draws. A note type two samples declare keeps the first one's, except that an installed bundle's claim on its member's note type wins over what that member declares for itself. The block holds only what the learner changed: a key they never set follows the bundle's declared default, so a sample Update that changes a default moves it too (no full copy is stored). A stored block that does not parse reads as the bundle's declared defaults (logged, kept); declared defaults that do not parse read as none (logged, `FeatureScopeResolver.readable_defaults`), so that bundle's note types run on the feature's defaults under its stored block and the feature stays on everywhere else; a `bundles` map that is not a table is ignored. Any sample feature gets this with no feature code; Study Path is the only user.
- **Study Path per bundle.** `StudyPaths.of(scope)` makes one path per settings group: the default path (`""`, the section's settings, the flat `unlock_counter`, Interview Prep's pane) and one per bundle with settings of its own (its settings, its day's count under `unlock_counters.<bundle id>` — apart from its settings block, so Undo of a save on its form never rewinds a count a sweep kept since — and its map under `sample:<bundle id>`). A bundle path exists while its bundle is installed even with none of its note types on, so its pane says so.
- **Two stages.** A path is three-stage when any of its note types or card templates plays practice; otherwise its Mock cards wait on the lessons (`PathGate(mock_waits_on=Role.LEARN)`: verdicts, deficits, statuses, the next unlock and the flow read the lessons). Practice roles added later make it three-stage again; on a bundle's path a topic no practice card reaches still gates its Mock cards on its lessons (`PathGate(mock_falls_back_to_lessons=True)`, resolved topic by topic), so one practice card cannot let every other topic's Exams through with no lesson secure. The default path's verdicts are unchanged (pinned by a regression table). The map says per topic what a Mock waits on (`waitsOn`), and the explanation's learn and practice blocks read their own cards.
- **One sweep, one undo step.** `SweepRound` reads and plans every path (`SweepJob` per path, split into read / decide / conclude), joins their plans into one write, and trims each path's plan to what was written. A marked card is a stray of the round only when no path plays it; only the first path looks for strays and clears them.
- **Panes.** A bundle's form edits its own block (merge; Undo takes it back) and opens on what it declares even before install; `StudyPathPage(path=…)` asks for its own path's map and organise, and draws only pushes naming its path (a push naming none — switched off — is for every map). The map's payload carries `stages` (2 | 3); a two-stage map leaves practice out of the strip, the stages and the rings.

### Rationale
Settings per bundle are declared data, so a course comes with sensible thresholds and deck names and no Python of its own; the scope seam keeps "which settings does this note type run with" in one pure place that the reviewer and the editor share. Deriving two stages from the roles avoids a setting the learner could get wrong.

### Consequences
- (+) A new course bundle brings its own Study Path by declaring `defaults` and roles; Interview Prep is untouched.
- (+) A shipped bundle's defaults are checked against the feature's model in the test suite; one that slips through costs that course its defaults, never the feature.
- (+) One undo step and one toast cover every path a sweep changed.
- (−) The Features pane's Study Path tab still shows only the shared settings; a bundle's are edited on its own pane.
- (−) A bundle's form still lists the practice settings, which a two-stage path ignores.

### Alternatives considered
- A `stages` setting per path (rejected: the roles already say it, and a mismatch would hold cards forever).
- A separate Study Path feature id per bundle (rejected: one config section, one card hold owner and one `omsp` mark keep locks honest across courses).

## ADR-129: A sample presets any per-note-type feature setting through one `settings` manifest key (amends ADR-027, ADR-095, ADR-126)

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-027, ADR-095, ADR-126)

### Context
A sample could preset only Voice Answer's per-note-type settings (the manifest's `voice_answer` key, ADR-095), with its own rule that naming cards switched the note type off, and Memory Stages' template tables. The IELTS samples need per-card Answer Grading marks and times, Audio Speed off on an Exam card, Voice Answer and Auto Flip off for a whole note type, and Memory Stages' unlock thresholds per note type. A key per feature would repeat the same parse, check and write four times, and the library may not import the features it presets (ADR-019).

### Decision
- **One key.** `"settings": {"<feature section>": {"cards": {"<card template>" | "*": {<key>: value}}, "off": ["" | "<card template>"]}}` replaces `voice_answer` (no alias: experimental phase). `"*"` is the note type's own settings and stands alone in `cards`; `""` in `off` is the note type. Parsed by `catalog/presets` (`FeaturePresets`, one `ScopedPreset` per feature, Pure); an unknown feature, key, card template or field is a `ManifestError` naming it.
- **Restated keys.** `PRESET_KEYS` lists, for `answer_grading`, `audio_speed`, `auto_flip` and `voice_answer`, the model's `per_note_type` fields, and `FIELD_KEYS` the ones that name fields (`renders_as` `note_field` / `note_fields` / `item_sources`); both are pinned against the real models (`test_preset_keys_pinned`), so a new per-note-type field fails until restated. A value is a single JSON value or names fields; whether it fits is the feature's model's to say.
- **Checked on install.** `NoteTypeScopeLink` parses every scope's preset with the feature's own model, read through the core component registry (no plugin import); a preset that does not parse writes nothing for that feature and is logged. A feature this build lacks is written as declared. The shipped samples' presets are also pinned in the test suite by reading each scope back with the feature's model.
- **Same write rules as before.** Only what a scope lacks is filled in; a switch is set only on a scope the write creates (ADR-098, ADR-126). `off` creates its scopes empty and switches them off; with the note type off, each card `cards` names is switched on (AnkiVocabulary's Voice Answer preset, unchanged); otherwise naming a card switches nothing. `SampleLibrary` holds one link per preset section; `InstallReport.presets_written` names the features written.
- **Memory Stages' entry thresholds.** The `word_mastery` block may also set `unlock_stability_days` (0..36500), `unlock_retrievability` (0..1) and `daily_unlock_cap` (whole, 0..10000), restated as `ENTRY_KEYS` and pinned by reading them back with Memory Stages; filled only where the stored entry lacks them.

### Rationale
Every per-note-type feature already shares one scope map and one resolver (ADR-090, ADR-098); the preset follows that seam, so a sample presets a fifth feature by adding one restated key list and its pin test, with no new parse or write path.

### Consequences
- (+) A course sample presets the cards it ships for every feature that reads settings per card, and switches features off where they do not belong, in data.
- (+) A shipped preset that would not parse is caught by the tests, and on install costs only that feature's preset.
- (−) `PRESET_KEYS` must follow each feature's per-note-type fields (the pin test says when).
- (−) An update never changes a scope the learner (or an earlier install) already filled: a sample that changes a preset value reaches new installs and new scopes only.

### Alternatives considered
- One manifest key per feature (rejected: four copies of the same parse and write).
- Importing each feature's model in the library (rejected: ADR-019; the registry gives the model at install, the tests pin the keys).
- Keeping "naming cards switches the note type off" for every feature (rejected: per-card Answer Grading marks would switch Answer Grading off on every other card; the switch is said with `off`).

## ADR-130: A course bundle's guide has one tab per member; a member with no guide shows it (amends ADR-066, ADR-107)

**Date:** 2026-12-22
**Status:** Accepted (amends ADR-066, ADR-107)

### Context
ADR-066 gives every guide the same four tabs (How to use, Watch out, When something looks wrong, Where), and under ADR-107 each member of a bundle keeps its own guide (Interview Prep's members do). The IELTS bundle's four members are the four skills of one course: four separate guides would repeat the same setup, Study Path and deck tree four times, while one guide in ADR-066's shape would bury each skill's method and cards in one long How to use tab.

### Decision
- **One tab per member.** A bundle whose members ship no guide of their own has one top-level tab per member, in the members' order, each named as the bundle's pane names that member (its `member_roles` title, EN and VI: Listening / Nghe, …). The first tab opens with the first step (install the bundle; switch on every grader) and anything the bundle must say first (IELTS: not affiliated with or endorsed by the IELTS partners). Every other ADR-066 rule holds: usage only, EN and VI with the same shape, steps in bold. Which sections a tab holds is the bundle guide's own (IELTS: how to learn the skill, then the cards in Anki).
- **A member with no guide shows its bundle's.** `SamplePanes` (`_guide_of`) gives a member that ships no guide its bundle's guide, opened on the member's own tab (its index among the members), under the member's pane id and the bundle's title; its pane has a Guide button. A member with a guide of its own (Interview Prep's) is unchanged.
- **Pinned by tests.** `test_bundled_samples._tabs` expects ADR-066's four tabs, or, for such a bundle, its members' role titles in order; the pane test checks each member opens on its tab.

### Rationale
The tab order is already the members' order and the tab names are already the pane's words for each member, so the guide, the pane and the member panes say the same thing in one place, with no new manifest key.

### Consequences
- (+) One course guide: the shared setup is written once and each skill gets a tab of its own.
- (+) A learner who finds a member by search reads the right tab straight away.
- (−) A bundle that mixes members with and without guides gets ADR-066's tabs: the one-tab-per-member shape applies only when no member ships a guide.

### Alternatives considered
- A guide per member (rejected: the install step, graders, Study Path and deck tree four times over).
- A manifest key naming each member's tab (rejected: the members' order and role titles already say it).

## ADR-131: Rename `word_mastery` → `memory_stage` (supersedes ADR-010's never-rename rule for this rename only)

**Date:** 2026-12-23
**Status:** Accepted (an exception to ADR-010 for this one rename)

### Context
Memory Stages was built as "Word Mastery", and its id `word_mastery` is persisted: the plugin id and its entry in the `enabled` map, its config section (`note_types` with each note type's setup and `running` switch, the unlock counters), its `pycmd` namespace (`omnia:word_mastery:<op>`), the samples' manifest key, and every place another component names it by id (the Sample Library's `note_types` link, the interface language's first guess, the guides' setting markers, the card-hold owner, the `.forms` capability). CONVENTIONS, after ADR-010, forbids renaming a persisted name. Learners have seen "Memory Stages" since 2026-12-03, while the code kept saying `word_mastery` in about 230 files, so every reader translated between the two. Omnia is still experimental: its one user's data can be moved by hand.

### Decision
- **One name.** The id is `memory_stage`: `@register("memory_stage")`, its config section and `[plugins]` entry, `omnia:memory_stage:<op>`, the `memory_stage.forms` capability, the card-hold owner, the samples' `memory_stage` manifest key (each sample that had one is bumped a patch version (and so is the bundle that holds it, so its pane shows the note) with a changes note) and the guides' setting markers. The packages move to `plugins/reviewing/memory_stage/` and `gui/reviewing/memory_stage/` (tests mirror them); the classes are `MemoryStagePlugin`, `MemoryStageSettings`, `MemoryStageDialog` and `MemoryStageEntry`. Under the new name `stages/` and `stages/memory.py` repeat a word of their own path (`test_names` R8), so the package that works out how a card is asked is `asking/` (`recall.py`, `forms/asker.py`).
- **No back-compat.** No `former_ids` entry, no `SectionRename`, no alias, no notice: Omnia ships no migration for this rename, and core still names no plugin.
- **The data is moved once, by hand.** A private one-off script, run with Anki closed on each machine, backs up the collection and renames the key in Omnia's collection config (the `enabled` map, the feature section, any other `omnia:*` entry that keys by id) and anything under the add-on's `user_files/` named after the plugin.
- **Unchanged:** the interface name "Memory Stages" and the guide folder `docs/guidance/memory-stages`; the card custom-data keys `omwl`/`omws` (stored in cards, and not the id); the overlay's `omw-` CSS classes and `#omnia-mastery-overlay`; the rules folder `user_files/memory_stages`.
- ADR-010's rule still holds for every other persisted name.

### Rationale
A rename that ADR-094's machinery could carry forever buys nothing when the only stored copy belongs to the maintainer: one script run per machine costs less than a shim that every later reader must understand, and the code then reads as the learner speaks.

### Consequences
- (+) The id, the code, the config and the docs say the feature's name.
- (−) A machine that runs this Omnia before its data is moved shows Memory Stages off and not set up; an older Omnia on a synced machine does not know `[memory_stage]`. Move the data and update every machine together.
- (−) Installed samples are offered an update that changes nothing on their cards.

### Alternatives considered
- ADR-094's one-way move at startup (`former_ids` + `SectionRename`): rejected — a compatibility path kept in core for one user's one-time move.
- Keeping `word_mastery`: rejected — the name mismatch is paid by every reader of the code.
- Renaming `omwl`/`omws` too: rejected — every locked card's custom data would have to be rewritten.

## ADR-132: One wrap of Anki's audio player lets core hold every clip after the microphone closes

**Date:** 2026-12-23
**Status:** Accepted

### Context
A Bluetooth headset that is both the microphone and the speakers switches from its music profile to its call profile when an input stream opens, and switches back when the stream closes. Each switch takes 0.5–1 s and drops whatever audio plays during it, so the first part of the clip right after a take is lost ("Correct", the back's own audio, an item's sound). Those clips come from several owners: Voice Answer's verdict announcer, the card's `[sound:]` tags when the side is shown, items-aloud, lent turns, and the template's HTML5 audio. Patching each caller to wait would spread one machine-level concern over every feature that plays sound.

### Decision
- `core/intelligence/speech/audio/headset/` owns the concern.
  - `SharedHeadset` (pure) decides whether the chosen microphone and the current output are the same Bluetooth headset, from CoreAudio transport and UID on macOS, `bluez_*` ids on Linux and Hands-Free/Stereo endpoint names on Windows.
  - `HeadsetProbe` lists the devices through Qt.
  - `AudioSettle` remembers when the microphone last closed and how long the headset needs to settle.
- The recorders (`MicRecorder`, `LiveMicInput`) take an `on_close` callback. A feature hands them its session's `mic_closed`, so every take closing starts the settle.
- `anki_compat.wrap_audio_play(transform, owner)` wraps the player's `play_tags` **once**, with owners chained the way the Enter-key wrap chains them. While a settle runs, the transform puts a silence lasting what is left of it in front of the list played. The result is a new list, so the card's tags are untouched. A transform that fails is logged and the clips play as they were.
- HTML5 audio in the template is held through the media watcher's provider hold. A hold never shortens one already running.
- The feature decides the policy. Voice Answer's per-machine `bluetooth_headset` setting is Off (no hooks and no wrap), Wait (the settle above) or Keep the mic open (one input stream per review session that drops its frames, so the headset never switches).

### Rationale
The switch is a property of the machine, not of any feature. Holding at the one place every `[sound:]` clip passes through covers present and future players without them knowing, and anything that waits on the card's audio (the hands-free gate, Auto Flip's wait-for-audio) waits for the silence too, with no change.

### Consequences
- (+) One seam covers every clip owner; Auto Flip and the audio gate need no change.
- (+) Off adds nothing to the play path.
- (−) A second wrap of Anki's player exists beside the Enter-key wrap; another add-on that replaces `play_tags` without chaining would bypass the hold.
- (−) Detection runs once per review session; a headset connected mid-session counts from the next session.

### Alternatives considered
- Each player waits on its own: rejected — five owners today, more later, each easy to forget.
- A fixed `apad`/silence in mpv's config: rejected — it pads every clip all the time, including when no microphone was open, and does not reach HTML5 audio.
- Only "Keep the mic open": rejected as the only choice — it trades the whole session's sound quality, which the learner did not want by default.

## ADR-133: The headset settle ends when the output is back in its music profile (amends ADR-132)

**Date:** 2026-12-23
**Status:** Accepted (amends ADR-132)

### Context
ADR-132 held the clips after a take for a fixed, learner-set time ("Wait after each take", 0.8 s). Measured on a Bluetooth headset that is mic and speakers, the output returns to its music profile 2.3–2.4 s after the mic closes, so the fixed 0.8 s ended about 1.5 s too early; and a value the learner must tune by ear is a setting nobody can set right. The learner asked for no setting, and for "Off" to go once waiting costs nothing when nothing switches.

### Decision
- The hold ends when the output is observed back in its music profile, plus a 0.3 s margin, with a 5-minute hard cap. macOS reads CoreAudio's nominal sample rate (44.1/48 kHz music, 8/16/24 kHz call); Windows and Linux read Qt's default output (Stereo vs Hands-Free endpoint; `bluez` `a2dp_sink` vs `headset_head_unit`). A 25 ms one-shot Qt timer polls; a read costs ~0.07 ms.
- No switch seen: no hold. Output unreadable: a fixed 0.8 s, logged once. Output becomes another device: the hold ends at once.
- Anki's player is handed one capped silence in front of its clips, cut when the hold ends (`anki_compat.drop_audio`). The media watcher holds per named holder and releases only when every holder has let go.
- "Wait after each take" and the Off choice are removed; Wait is the default and a stored `off` reads as Wait. Without a shared headset there is no wrap, no `av_player_*` hook and no page script.

### Rationale
The switch is observable, so waiting exactly as long as it lasts beats guessing a constant, and removing the guess removes the setting.

### Consequences
- (+) Clips start as soon as the headset is back; no tuning.
- (−) Windows and Linux detection is unit-tested on endpoint timelines only, not yet on a real machine.
- (−) Whether the headset's own buffer clips the first instant after the rate returns is covered only by the 0.3 s margin.

### Alternatives considered
- Keep the fixed wait as a setting: rejected — measured wrong by 1.5 s on the learner's headset, and not something a learner can tune.

## ADR-134: A switch may carry one inline tick box (`companion`); listening over the card's audio is gated on headphones, decided up front

**Date:** 2026-12-23
**Status:** Accepted

### Context
TODO 77: on the back of a card, "Say it again when it was wrong" should listen while the back's own audio plays, so a learner who knows the answer need not wait. Two things were missing. (1) A place for the choice: the learner wanted no new settings row, but a tick box on the existing toggle's row, shown only while the toggle is on, with its own ⓘ, on the feature's page and the per-note-type form alike. The form could put a *number* on another row (`inline_with`), not a bool. (2) Safety: a microphone that hears the speakers would take the card's own audio for an answer; filtering transcripts against the card's text is fragile and fails on a near-match.

### Decision
- **Form:** `Field(..., companion="<bool key>")` on a switch. The payload folds the bool into its switch's row (`companion`, control `tick`, `requires` = the switch whatever it declares); the page draws it just before the switch with its own words and ⓘ (outside the label, so opening the ⓘ ticks nothing), hidden while the switch is off (the same `linkRequires` path as inline numbers), saved under its own key through the row's `extra`. Its `status_from` line greys it (`unavailable`) and shows the reason under the row; it stays tickable, because the value is per note type and synced while the gate is per machine. A note type's row owns its companion (reset, the changed mark). A declaration that does not resolve keeps both rows, as `inline_with` does.
- **Gate:** listening over the audio runs only when the microphone cannot hear what plays and opening it switches nothing, read from the devices as each back is shown: `core/intelligence/speech/audio/headset/headphones.Headphones` (pure) decides the output's kind (the Mac's data source `hdpn`/`ispk`, worn or speaker names, Bluetooth transport or `bluez_` id, built-in/HDMI/DisplayPort transport) and the blocker (headphones AND (another microphone OR the microphone kept open)); `HeadsetProbe.listen_over` reads it; the feature asks through `HeadsetSession.private_output`. Speakers, an unknown output, unreadable devices, or one Bluetooth headset opened per take: no overlap, the side waits for its audio as before. Never transcript filtering.
- **Behaviour:** while the audio plays nothing of the feature's is said; a take that ends the listen defers what follows to the audio's end; a listen that heard nothing stands down at the audio's end so the back continues exactly as without the overlap.

### Rationale
The tick box keeps a sub-choice beside the switch it qualifies, the way the learner reads it, and the capability is generic so other rows can reuse it. Deciding from the devices is predictable and testable; a wrong "headphones" costs a listen that hears the card, so anything not known to be headphones is treated as speakers.

### Consequences
- (+) One declaration draws the same tick box on the feature's page and every note type's form; view mode, hiding with the parent and Save need nothing new.
- (+) No transcript heuristics; the card's audio is never touched.
- (−) Windows and Linux tell headphones by device names only; a Bluetooth speaker not named a speaker reads as headphones.
- (−) A greyed box still ticks, which can look odd; the reason line says why it does not act here.

### Alternatives considered
- A new row under the switch: rejected by the learner (one more row for a qualifier of the one above).
- Reusing `inline_with` for a bool: rejected — it draws typed numbers with a joiner and chains; a tick box has its own words and ⓘ.
- Filtering what was heard against the card's text: rejected — fragile, and wrong exactly when the learner says the answer the card is saying.


## ADR-135: Early accept: a short answer may end its take at a short pause

**Date:** 2026-12-23
**Status:** Accepted

### Context
A take ended only after "End after a pause of" (1.0 s on the question side, 0.8 s on the answer side). For a one-word answer the wait after the word is most of the take. The maintainer asked for an earlier end that never cuts a word and never applies to sentences.

### Decision
- The turn detector may report `PAUSED` once per pause of `Endpointing.pause_ms` after speech (opt-in, default 0, never a setting). `HandsFreePipeline.listen(interim=…)` arms an `InterimPass` (`core/.../pipelines/hands_free/interim.py`): at each pause it transcribes the **whole take from its start**, off the main thread; closing the listen disarms it and drops late results.
- Only short answers (the checker's short-answer path: no key phrases, one line of at most `MAX_TARGET_TOKENS` words) and only when the partial is **accepted** — the question side's verdict must be CORRECT; on the back, the cue's side-effect-free `accepts(text)`. A partial that is not accepted changes nothing; a wrong answer never ends a take early.
- Cost guard: one interim at a time; only for a speech model whose last measured transcription took ≤ 0.5 s (`TranscriptionSpeed`), so a slow or remote model is never asked and the first take after start waits the full pause.

### Rationale
Transcribing the whole take at a pause, rather than fixed windows, never splits a word; requiring acceptance keeps the one-graded-take rule intact.

### Consequences
- (+) A right short answer ends ~0.5–0.8 s sooner per take.
- (−) Extra transcriptions on fast local models; the first take after Anki starts gets no early accept.

### Alternatives considered
- Fixed 0.3 s windows: rejected — cuts words, and fails for multi-word answers.


## ADR-136: A view may split into sub-tabs; a switch's `status_from` line greys it; the question side may listen over its audio (amends ADR-134)

**Date:** 2026-12-23
**Status:** Accepted (amends ADR-134)

### Context
Three form and listening changes landed together on one branch (TODO 79, 82, 83).
(a) Voice Answer's "On the answer" view had grown to about 25 rows in one column: the spoken verdict, moving on after it, saying it again, "Say a word to move on" with its listening rows, Speak aloud, and the items' sounds. The learner asked for three sub-tabs inside that view, drawn generically so other forms can reuse them.
(b) ADR-134 greyed a `companion` tick box by its `status_from` line, but a plain switch with such a line (the question's new "Listen while the card's audio plays") showed the line and looked as usable as any other switch.
(c) ADR-134 limited listening over the card's audio to the back. With headphones, a learner who knows the answer also had to wait out the question's audio.

### Decision
- **(a) Sub-tabs.** `Views(options, subtabs={view: {name: SubTab(label, switch="<bool key>")}})` (`core/components/config/fields.py`) splits a view into named tabs (at least two); a field of that view names its tab with `Field(..., subtab="<name>")`, and one that names none, or a name the view lacks, is on the first. The payload carries `views.subtabs` on the lead, with each tab's `switch` kept only when it is a `bool` row of the form, and `subtab` on each row of the view; a model row placed by `FeatureModels.place` takes its anchor row's `subtab`. The page (`gui/shell/settings/web/05-views.js`, which also took `linkViews` out of 05-form.js) draws the tabs as a segmented control right under the switch's row while that view shows. The other tabs' rows are set aside (`data-subtab-off`) as another view's rows are, so `requires` still owns `hidden` and children keep hiding and indenting inside a tab. A tab whose switch is off, or not freed by its own chain, is dimmed (`data-dimmed`) and still opens. The tab picked is remembered per viewer under `localStorage["omnia.settings.subtab"]["<lead>=<view>"]` (try/except, as the collapsible groups are); the view itself still opens on the first, except that a note type's Reset draws the form again on the view it was on (`shownViews` / `showViews`). A row whose `requires` switch is on another tab of the same view is not hidden: it is greyed (`data-across-off`) with a line naming the top-most switch that is off and its tab, it sits one level under the view switch, and it stays editable and saved. Search reveals a row on a hidden view or tab before scrolling to it (`row._reveal`). Voice Answer: "Your answer" (verdict, Move on when it was right, Say it again), "Move on by voice" (`done_enabled` with every row under it, and Speak aloud, dimmed by `done_enabled`) and "Sounds" (`done_aloud_make_sounds` and the Sound model row, dimmed by `done_aloud`). No stored key or value changes.
- **(b) A switch's `status_from` line greys it.** A `bool` row whose `status_from` returns a line is drawn with `data-unavailable` (the switch dimmed) and the line under it; it can still be switched, because the value is per note type and synced while the reason is this computer's.
- **(c) The question side may listen over its audio.** `question_overlap` ("Listen while the card's audio plays", per note type and card, under Auto) uses ADR-134's gate (`HeadsetSession.private_output`): the first take with words is the answer, judged silently, and delivered when the audio ends; a take without words listens on; a listen that heard nothing stands down at the audio's end and the usual flow runs. This replaces ADR-134's "back only" scope; everything else in ADR-134 stands.

### Rationale
Sub-tabs keep one view to one screen of related rows without new settings or new keys, and declaring them on `Views` keeps the form generic: a field says where it is drawn, the page decides how. Greying a cross-tab child rather than hiding it keeps a row reachable on its own tab with a reason, where hiding would leave an empty-looking tab. The same headphone gate on both sides keeps one rule for when Omnia may listen over audio.

### Consequences
- (+) Any form can split a view with one declaration; search, note-type forms, view mode, Save, Reset and the changed mark need nothing per plugin.
- (+) A row's place on a tab is declared next to the row (`subtab=`), next to its `view=`.
- (−) A greyed cross-tab row can still be changed, which can look odd; the line under it says what to turn on.
- (−) The guide's screenshots of "On the answer" predate the tabs until they are retaken.

### Alternatives considered
- A separate view per tab ("On the answer: moving on", …): rejected — the view switch would grow to five options, and the tabs belong to one side of the card.
- Inheriting a row's tab from its `requires` parent: rejected — implicit, and wrong for "Make missing sounds with TTS", whose parent lives on another tab.
- Hiding a row whose switch is on another tab: rejected — the Sounds tab would read empty with no hint why.

## ADR-137: A follow-up directive re-answers the previous question; the answer's language follows the current message (amends ADR-070, ADR-088)

**Date:** 2026-12-23
**Status:** Accepted

### Context
"Answer in Vietnamese" after an answered question was treated as a question of its own: the rewrite and retrieval found the Assistant's own guide, and the model greeted the learner instead of answering the earlier question in Vietnamese.

### Decision
- `DirectiveReader` (`answering/directives/`) reads common EN/VI directive phrasings deterministically: after removing a named language and the directive phrases, only courtesy words may remain. It runs before the small-talk and out-of-scope replies, never over an injection.
- The query rewrite's single call may answer `REDO [SHORTER|LONGER|SIMPLER|EXAMPLE]` (a closed set), catching other phrasings without a new call.
- A directive re-answers the previous in-scope question in one call, retrieved with that question, carrying every passage its answer cited, under the guard's verdict on that question (borderline prompt if it would not call the model), with a fixed English instruction before the language line. No earlier question: a short local note.
- The answer language is the one the current message asks for (`LanguageRequest`: a verb of answering before it, or a directive-only message), else the current message's own language. Nothing carries over between messages.
- `AssistantReply.redo_of` makes a redone turn read as the question it answered.

### Rationale
The learner's message is an instruction about the last answer; re-answering from the same sources keeps grounding intact while doing what was asked.

### Consequences
- (+) Redo, translate, shorter and example requests work from the same sources; the reader costs no model call.
- (−) A redo does not use the agent's tools beyond what the question retrieves; phrasings outside the list depend on the rewrite model.

### Alternatives considered
- A sticky conversation language: rejected by the maintainer — the language follows each message.

## ADR-138: One judgement for the spoken verdict and the grade (amends ADR-095)

**Date:** 2026-12-24
**Status:** Accepted

### Context
The spoken verdict and the grade were computed differently. A key phrase was "covered" (verdict) by exact stem overlap in any order, but scored (grade) by an in-order line-up with Word match and a hidden 0.34 floor, so the two could disagree. A long answer without key phrases got neither a verdict nor a grade, even when said word for word. The items on the back used a third path (strategy only), so "mention" was accepted for "mansion".

### Decision
- Every reader of a spoken answer (the verdict clip, Say it again, the early accept, the items on the back and the grade) reads one `Judgement` of the answer check's report (`matching/judging`).
- **Shortcut:** the answer said word for word (fillers, case and punctuation aside; stemmed while Stem is on; compounds joined or split) → Correct, correctness 1.0.
- **Answer match**, for one line of at most 15 words: right only when it found the answer itself. Its score is the strategy score when found, else 0.
- **Key phrases**, over the key phrases, or the whole answer when a long answer has none:
  - each unit is lined up in order, with pairs counted at or above Word match;
  - a unit below Share of a key phrase to say (Share of a sentence to say for a whole answer) scores 0 and is not covered;
  - a unit accepted by meaning scores 1.0;
  - right when every unit is covered; the score is the mean.
- A guess → Incorrect, correctness 0. Otherwise the verdict is the OR of the matchers and the correctness is their MAX.
- Grade = correctness × speed × (1 − hesitation) × (1 − self-correction), then the bands.
- Items: the best item by Answer-match score, then the acoustic check against it (when on), then the same judgement.

### Rationale
One threshold and one line-up mean the verdict and the grade can never contradict each other, and the learner can reason about one flow (documented as a numbered workflow in the Voice Answer guide).

### Consequences
- (+) Consistent verdicts and grades; long answers without key phrases are judged; items follow the card's own matching and the acoustic check.
- (−) Key phrases now need their words in order ("staff who are skilled" no longer covers "skilled staff"); a misspelt typed item no longer moves on.

### Alternatives considered
- Forcing exact matching for items only: rejected by the maintainer in favour of the shared pipeline.
- Separate verdict and grade thresholds: rejected, since that is the source of the disagreement.

## ADR-139: Speech may begin before the room is measured; a held play is a busy page; the back asks for one thing at a time (amends ADR-122, ADR-134, ADR-136)

**Date:** 2026-12-24
**Status:** Accepted; (a) superseded by ADR-141

### Context
Four faults showed up while studying with headphones and "Listen while the card's audio plays" on.
(a) On the question, the first answer was often missed and only a second one was caught. Every listen measures the room on its first 300 ms; a learner who speaks as the microphone opens became the room, so the voice never rose above it.
(b) A listen over the audio was dropped when the audio ended, or in a gap between two clips of the template, taking the word begun just then with it; and it opened late, because a template starts its audio a moment after the side shows.
(c) On the back, the prompt asking for an item talked over the card. A template play held back by the media watcher (behind the spoken verdict) was not reported, so the page read as quiet; and nothing held the page while a clip of Omnia's played.
(d) After saying the answer again, "Keep practising" asked for it once more although it had been right, and the 🎤's hover named the items and "done" while only the answer was listened for.

### Decision
- **(a) The calibration is heard too.** `TurnDetector` keeps the calibration's frames and, when any of them reaches the start level once the floor is known, goes through them again, so the turn starts where the word did. A calibration that varies by `TALKED_OVER_DB` (12 dB) or more was talked over: its floor is its quietest frame, not its lower quartile. An activity states its own lateness (`VoiceActivity.lag_ms`): loud frames that long before its first voiced one belong to the same sound. Robust's minimum speech is 100 ms (was 120).
- **(b) A listen over the audio is never closed by the audio.** With the switch on and usable, the question listens as it shows and goes on past the audio's end. Silence is counted only for one whole listen after the audio. Latency runs from where listening would have started without the switch.
- **(c) A held play is a busy page.** `media_watch.js` reports deferred plays as busy until they have played or are cancelled. `BackSpeaker` holds the page's media while a clip of its own plays (its own holder, 15 s at most). The prompt waits 900 ms after the audio, which with the watcher's 350 ms outlasts a template's one-second gaps.
- **(d) One step at a time.** Only a wrong answer is asked for again; nothing said goes to the next step. While it runs, the 🎤 says "Say it again…" and its hover only "Try 2 of 3". Said right, the answer is never asked for again: `say_again_practise`, now "Stay on the card after saying it right" (same key), decides only whether the card moves on or stays for "Say a word to move on". Out of tries, that step follows too.

### Rationale
Each fix is in the seam that had the wrong idea of the world (the room, the page, the step), so every listener and every prompt gets it. Replaying the calibration costs 15 frames once per listen and changes nothing when the room is quiet.

### Consequences
- (+) The first word is caught in both noise modes, wherever it falls; prompts and the card's audio no longer overlap.
- (+) Whoever waits for the card's audio waits for a held play too.
- (−) The prompt comes about 0.4 s later than before.
- (−) A steady loud room that varies by 12 dB within 300 ms gets a lower floor for its first moments, until the floor rises to it.
- (−) A 100 ms word is now heard, but a speech model may still write it down wrongly; that is judged as said.

### Alternatives considered
- A pre-roll before the listen opens: rejected, since the microphone would have to be open while the card is not asking.
- A fixed or remembered room level instead of measuring each time: rejected, since the microphone, its gain and the room change between listens.
- Removing the "stay" switch and always moving on: rejected, since then "Say a word to move on" could never follow a retry.

## ADR-140: The back listens over the card's audio, never over the spoken verdict (amends ADR-139)

**Date:** 2026-12-24
**Status:** Accepted (amended by ADR-156: only saying it again listens over the card's audio)

### Context
With "while the audio plays" ticked, saying the answer again opened the microphone as the back showed. The verdict's clip belongs to `VerdictAnnouncer`, not to the back's own speaker, so nothing told the listener that *Correct* or *Not quite* was still being said.

### Decision
The order on the back is: the verdict to its end, its pause, the card's own audio, and the microphone opens with that audio. `VerdictAnnouncer` says while its clip and pause last (`saying`) and tells once when they end (`on_said`); `BackListener.verdict_said` starts the listen. Whether a listen may run over the audio, and may start now, is one class, `moving_on/overlap.py` (`AudioOverlap`). The typing bar, which hears nothing, does not wait.

### Consequences
- (+) Nothing is recorded while Omnia itself speaks, and the 🎤 shows it is listening only when it is the learner's turn.
- (−) The retry can start only after the verdict and its pause (about two seconds).

### Alternatives considered
- Playing the verdict through the back's own speaker: rejected, since the first verdict must sit in Anki's own queue in front of the card's `[sound:]` clips.

## ADR-141: The 🎤 says it listens only once a word would be heard (supersedes ADR-139 (a))

**Date:** 2026-12-24
**Status:** Accepted

### Context
A listen is deaf at first. A Bluetooth headset sends exact zeros for up to about a second while it switches to its microphone, then 300 ms of sound measure the room. The 🎤 said *Listening…* as soon as the microphone was opened, so a learner who spoke on that cue often had to say the answer twice. ADR-139 (a) searched the measuring time for speech and shortened Robust's minimum sound. In use that made the microphone jumpy: a knock or a chair as it opened became a take with no words in it. On recordings, an opening knock started a turn 9 times in 9 (0 before) and office noise 23 times in 30 (18 before).

### Decision
- ADR-139 (a) is taken back: the calibration is only measured, its floor is the lower quartile, Robust's minimum speech is 120 ms, and `VoiceActivity.lag_ms` is gone.
- Zeros are not the room: the calibration counts only frames that carry sound.
- `TurnListener` posts one `READY` event when sound arrives and the room is measured, and no meter reading before it. `TurnHooks.on_ready` hands it to whoever asks.
- On the question the 🎤 says *Waiting…* until then, *Listening…* after, and the answer's latency starts there. On the back it keeps what it showed (✓ or ✗ and the word) until it can ask *Say it again…* or for an item.

### Consequences
- (+) The label can be trusted: said on the cue, once is enough.
- (+) A headset's switch no longer uses up the measuring, so its floor is the room's.
- (−) A word said before the cue may be missed.
- (−) A microphone whose gate sends zeros in a quiet room is measured on its first sound, so its first word may be missed.

### Alternatives considered
- Keeping the replay but raising the level it needs: rejected, since a knock near the microphone is as loud as a word.
- A pre-roll before the listen: rejected in ADR-139 for the same reason as now, the microphone would be open while nothing is asked.

## ADR-142: One sound per word, asked for by the card; Hide works from marks in the template

**Date:** 2026-12-24
**Status:** Accepted

### Context
A word's spoken clip was kept under two names: AnkiVocabulary's tool wrote `_ow-<slug>.mp3`, Voice Answer `_omnia_tts_<text>.mp3`, so the same word was made twice. Learners also wanted a speaker beside each word of a card's lists, whose words have no audio field. And "Hide" folded only boxes the template marks, which a learner with another note type had no way to find out, while a line that gives the same words away (the ≈ / ≠ row) stayed on show.

### Decision
- **One name.** `core/intelligence/speech/word_sound/` owns a word's sound: `WordSoundName` (`_omnia_tts_<text>.mp3`) and `WordSounds` (find the file, else make it with the default voice). Voice Answer, the AnkiVocabulary tool and the cards use it; a user tool may import it.
- **The card asks, Omnia answers.** `word_sound` is a `SectionFacility` (no switch, no setting) with one op, `say`: `{text, lang}` in, `{file, making}` out, and the page event `omnia:word-sound` with `{text, file}` once a missing sound is made. The template draws the speaker and plays the file. Without Omnia the template plays the file by its name.
- **Hide works from marks Omnia writes.** `data-omnia-field="<field>"` marks the block that folds into a button; `data-omnia-field-also="<field>:<field>"` marks what goes and comes back with it, with no button: the field's other places, and the blocks chosen in "Hide with it" (`hide_with`, in the field's own table). `TemplateMarks` computes the marked back from the settings alone, so writing it twice changes nothing, and a mark of a field Omnia cannot reach is the author's and stays.
- **The learner is never asked, and never sees the marks.** `ItemMarkKeeper` compares the templates with the settings when it starts, after a sync and after any operation that changed a note type (a sample update), and writes what differs: after a backup, joined to the learner's last undo step, and not while something can be redone. The marks do not wait for Hide to be ticked, since they show nothing by themselves.
- **One line when it cannot.** A field only a script or `{{FrontSide}}` shows is named on the settings page; nothing else is said.
- **A sample declares, it does not mark.** AnkiVocabulary presets `hide_with` for its ≈ / ≠ lines; its templates hold no mark.

### Rationale
A plugin serves every note type; what a card looks like belongs to its template. So Omnia offers an op, finds a field's block from the template's own source, and lets the learner pick the rest by what it says on the card; it knows no note type's layout.

### Consequences
- (+) A word is made once, whoever asks first; the file syncs with the media.
- (+) Any template gets a speaker with one `pycmd`, and any note type can use Hide without editing HTML by hand.
- (−) Files under the old `_ow-` name are not found any more: a collection that has them needs them renamed once, or its rule run again.
- (−) Omnia changes card templates without asking. Only attributes are added, or a `display:contents` span around a field that no element holds alone; a CSS rule that counts children or siblings (`>`, `+`, `:first-child`) can still see that span.
- (−) A chosen block is stored by its id or classes, told apart by its text: a template that renames it loses the choice, which the settings page then shows as gone.
- (−) The name rule exists twice, in Python and in the template's JavaScript; a test compares them.

### Alternatives considered
- Omnia adding speakers to every list it recognises: rejected, since it would have to know each note type's layout.
- Looking up both names for ever: rejected, since two files for one word was the fault.
- A button that marks a field after a confirmation: tried first, rejected, since it asks a learner to know what a template mark is, and a template update silently lost the marks.
- Marking the page as it is shown, not the template: rejected, since the page no longer says which text came from which field.
- Finding the box of an unmarked field by its text: rejected, since a wrong guess hides the wrong part of a card.

## ADR-143: A back may ask for items twice: round 2 is a second `DoneSetup`, asked for where the card would move on

**Date:** 2026-12-24
**Status:** Accepted

### Context
"Say a word to move on" ends a card with one item said. Learners wanted a second one from other fields (a synonym, then an antonym) before the next card.

### Decision
- **A round is a `DoneSetup`.** `BackPlan.second` (`cards/second_round/`) is round 1's setup with round 2's own tries, "Hide" and "“done” moves on too". Everything else (mode, timings, voice or keyboard, speaking aloud) stays one setting for both, so it cannot differ between them.
- **One question in the flow.** Where a take would move the card on, `BackListener` asks `BackReader.next_round(outcome)`. It says no after "done", with round 2 off or empty, or when the tries ran out and `done2_when` is `right`; then the card moves on as before.
- **An empty round does not exist.** The reader drops it while the back is read, so a note with only round 2's items starts there.
- **Hide is per round.** A round folds only its own fields, when it asks, and shows them again after its seconds or when it is over. Hiding round 2's fields from round 1 on was tried first and taken back: the learner's tick says which round hides what.
- **Settings.** `done2_*` keys on a sub-tab of their own; a row that means the same in both rounds is round 1's field copied with another key, tab and switch.

### Rationale
The flow (audio, prompt, listen, judge, say) is the same for both rounds, so only what is asked for changes.

### Consequences
- (+) Off, nothing changes: `next_round` always answers no.
- (−) Two rounds, not N: a third would need a list of plans and a repeated set of keys.

### Alternatives considered
- A list of rounds in one setting: rejected, since the form has no list of groups, and two is what was asked for.
- "done" in round 1 going on to round 2: rejected, since "done" would then stop meaning the next card.

## ADR-144: One key submits a typed answer everywhere: a page listener turns it into the Enter each box knows

**Date:** 2026-12-24
**Status:** Accepted

### Context
An answer is typed in three boxes (Anki's `#typeans`, Memory Stages' hint, Voice Answer's typing bar), each with its own Enter handler. A learner wanted another key, such as Tab, for all of them.

### Decision
- `answer_key` is a `SectionSetting` of Reviewing (its first; tab "Typed Answers") with one setting, `submit_key`: `enter`, `tab` or `ctrl_enter`.
- Its script listens on the window in the capture phase. In an answer box the chosen key is replaced by a synthetic Enter, and a real Enter goes nowhere. With `enter` it leaves every key alone.
- Omnia's own boxes carry `data-omnia-answer-box`; the script knows no feature.

### Rationale
Each box already does the right thing on Enter, so translating the key once is smaller than teaching three handlers a setting, and a new box joins with one attribute.

### Consequences
- (+) No plugin depends on the setting, and its default changes nothing.
- (−) Only reviewer pages are covered, not Anki's card previews; a template's own input is left alone.

### Alternatives considered
- A free shortcut recorder: rejected, since a letter or a digit could not be typed any more.
- A setting in each feature: rejected, since the learner would have to keep them the same.

## ADR-145: An AI band is an estimate beside the learner's own bands, and never grades

**Date:** 2026-12-24
**Status:** Accepted

### Context
The IELTS Writing and Speaking Exam cards were rated by the learner alone. A second opinion helps, but a model sees only text, its bands vary, and ADR-023 keeps a model's opinion out of the grade. A Speaking test also kept no record of what was said: Voice Answer's `listen` ends at a pause of about a second and drops a turn still being transcribed.

### Decision
- One sample feature, `band_estimate`, serves both skills. The Writing and Speaking samples declare it, not their bundle, which would switch it on for Listening and Reading too.
- It draws in the card's `data-omnia="band_estimate"` slot. It registers no ease transformer and reports no answer, and there is no setting that makes it grade.
- The model is asked at the learner's press; running as the back shows is a setting. Results live in memory until the card changes.
- The reply is checked in code: every judged criterion needs a whole band from 0 to 9 (a half is rounded down), a fault must quote the learner's own words, and the overall is computed, not asked for. An incomplete reply is an error, never a guess.
- What text cannot show is said and left out: Pronunciation always, and Task Achievement when the note has no model answer.
- The Speaking front says when an answer starts and ends with an `ielts:answer` page event. Voice Answer's practice service gains `hold(report) -> release`, a turn that only its release ends, each on a pipeline of its own, so one answer is still written down while the next is recorded.

### Consequences
- (+) The same bands always give the same overall, and a fault can be found in the answer it is about.
- (+) The cards still work without Omnia: the event has no listener and the slot stays empty.
- (−) With Voice Answer on, the microphone opens during the Speaking Exam and the speech model hears every answer even if no estimate is asked for. The chip, the setting and the guide say so.
- (−) An estimate is lost when the learner leaves the card, and two models can disagree by half a band or more.

### Alternatives considered
- Grading the card from the estimate: rejected (ADR-023).
- Showing a Pronunciation band from the transcript: rejected, since a transcript has no sound and the number would be invented.
- Reusing `listen` for the test: rejected, since it ends at a pause and drops the answer before.
- Estimating by itself as the back shows, as the default: rejected, since each estimate can cost money and the learner should rate first.

## ADR-146: The Assistant answers about a language and the card on screen from the model's own knowledge, and says so once (amends ADR-047, ADR-058, ADR-070)

**Date:** 2026-12-24
**Status:** Accepted

### Context
The Assistant answered only from Omnia's guides, its code and the learner's collection, and refused everything else. Learners ask it about what they are studying: a synonym, a tense, why the word on the card in front of them is used. No guide holds that, so the model has to answer from what it knows, which the audit was built to drop.

### Decision
- **Still one Assistant, with one wider scope.** There is no second mode to pick. Questions about Omnia, Anki and the learner's collection are grounded and cited as before, with the same prompt word for word; coding help, news and the like are still refused.
- **The local guard decides.** `ScopeLexicon.language` reads phrases that ask about a language, in two strengths: clear ones ("a synonym of", "đặt câu với") always count; loose ones ("what does X mean", "the difference between A and B") count only when nothing points at Omnia or Anki. `ScopeVerdict.allows_own_knowledge` says own knowledge may be used, `own_knowledge_only` that it is the whole answer.
- **With a card on the screen, any question about it is in scope.** Only an empty, too long or injected question, or small talk, is stopped. One about the learner's own history with it (when it is due, how often it was failed), or that the guides answer well (`ScopeGuard.CARD_TOP`), still needs sources. `CardQuestion` keeps `asked` (what the guard reads) apart from `text` (what the model reads, with the fields filled in). The card is source `S1`, sent because the learner asked about it, whether or not they share their collection. Nothing hides a card's answer.
- **The learner's own record is never the model's to state.** An uncited or `[OWN]` paragraph that says how often they reviewed a card, when it is due or what state it is in is dropped (`SupportCheck.of_the_learner`).
- **Own knowledge alone is one light call:** no guide, code, facts, setup, query rewrite or agent, and a longer answer. If the model says the question is about Omnia or Anki after all (`NO_ANSWER`), it is asked again the grounded way before anything is shown.
- **Beside sources it is marked `[OWN]`,** and the audit drops an uncited paragraph without that mark. It is said once per reply ("Parts without a source number are the AI's own knowledge and can be wrong."), never per paragraph: a label breaks lists and tables. It is never cited.
- **While the learner reads over the card, nothing on it moves by itself.** `ReadingPause` (`core/reviewer/reading_pause.py`, one per `PluginManager`, `PluginContext.reading`) holds one card per owner. Anki's own Auto Advance is stopped and started again with it. Auto Flip stops the side on screen and times it again whole; Voice Answer drops a take not yet heard and listens again, pauses the back, and asks a lent answer again. Each keeps its own other holds (Memory Stages' question, an Enter cancel, the Pronunciation check). A running IELTS Speaking test is not paused.
- **Quick asks** are the learner's saved questions (`[assistant] quick_asks`, synced), with `{{Field}}` and `{{Selection}}` in them. A sample may ship some (`quick_asks` in its manifest); `quick_asks_shipped` records each id once added, so one the learner rewrote or deleted is never brought back by an update; when the note type is deleted and installed again, its asks move to the new id. The editor names what it deletes, so an older list never deletes what was added meanwhile. An empty field reads "(empty)", and one that reads as an instruction is withheld.
- **A follow-up reads the question as the model was asked it**, its fields filled in, never the saved prompt (`SavedTurn.sent`).
- **The panel is a facility** (`assistant_panel`, no switch of its own): the 💬 right after Edit (bar order 5) or `Ctrl+Shift+E` opens it on either side. It borrows the Assistant's session, with a store that keeps nothing, and answers in the interface language. Turning the card over leaves it open; another card closes it and drops the conversation.
- **An answer is kept on this computer** (`user_files/assistant/card_answers.json`, 300 at most), found by everything it was made from, so the same question about an unchanged card costs nothing days later. A quick ask is looked up wherever it is pressed, typed words only as a first question; an ask can be set not to remember (a quiz). Kept is only the answer to a question no earlier answer is read with, and only an answer from the model's own knowledge and that card's note, with no tool used: one about a setting or the learner's reviews would be out of date. "Ask again" drops the kept one and asks the model.
- **Saved into a field as plain structure**: no class, link or source number, and never a cloze, in one step of Anki's undo, and only into the note it was asked about.
- **A citation still means something.** In an own-knowledge answer, a marker its source does not support is taken off, and a count the source does not hold is still dropped.

### Consequences
- (+) Measured on the grown eval set: every language question may be answered (26/26), nothing about Omnia, Anki or the collection is left to own knowledge (0 of 112; asked with a card on the screen it was 9 of 112 at first, now 0, held as a gate), and 91% of out-of-scope questions are refused without a call (92% before).
- (−) What the model says about a language is not checked. The learner is told so.
- (−) A few subjects phrased like a word question ("the difference between Python and Java") now reach the model, whose rules refuse them.
- (−) A question about Omnia that uses only language words costs one extra short call before it is looked up.

### Alternatives considered
- Asking a model to classify the question: rejected, since it costs a call and a wait for every question, the refused ones too.
- Letting the audit keep any uncited paragraph: rejected, since an invented Omnia setting would then pass.
- Holding Auto Flip and Voice Answer through the services they publish: rejected, since each has another shape (Auto Flip's question hold has no release and is one flag shared with Memory Stages), and every new listener would need its own call.
- A label over each own paragraph, as `[ANKI]` has: rejected, since it breaks on lists and tables.

## ADR-147: Word match is a real score: spelling and sound weighed together, the sound by IPA or by Double Metaphone

**Date:** 2026-12-25
**Status:** Accepted

### Context
Voice Answer accepted "in so" for *ensue* at any Word match. Two words sharing a Double Metaphone code had their score lifted to the learner's own threshold, and the better of spelling and sound was taken, so a sound-alike passed whatever the threshold.

### Decision
- **The sound is a likeness, 0 to 1, never lifted.** `matching/sounds/` holds the interface `SoundLikeness` and one subpackage per algorithm: `ipa` (the default), 1 − changed sounds ÷ the longer side's sounds; `metaphone`, the same on the two Double Metaphone codes.
- **A pair's score is `share × sound + (1 − share) × spelling`**, below Word match 0. The share of sound is a setting for IPA (`word_sound_share`, 60%) and half for Double Metaphone. `SoundRule` carries both settings to every place that scores words.
- **IPA comes from a dictionary, not from a model.** The CMU Pronouncing Dictionary (BSD 2-Clause), in broad IPA with one character per sound and no stress, ships packed in `core/intelligence/speech/pronunciation/dictionary/` (0.76 MB, 2.3 MB in memory). It is unpacked at the first lookup (about 3 ms) and searched by halves; `python -m scripts.dev.pronunciations` packs it.
- **A run of words is its words' sounds one after the other**, so "in so" is looked up as *in* and *so*. Of several pronunciations, the pair most alike counts.
- **A pair with a word the dictionary does not list** is scored by Double Metaphone, half and half. A language other than English compares spelling only.
- **Three rules about one word are still raised to the threshold:** a word form (when forms count), a listed homophone, and one word's British and American spellings (`matching/tokens/spellings.py`: patterns where they are safe, lists where a pattern would also join *timbre* / *timber*; checked over every word of the dictionary). They say "the same word", not "a close one".
- The settings kit draws a `segmented` choice with `choice_help` as tabs, the picked one's line under them.
- **The Acoustic check by sounds compares near vowels as near.** Its `SoundGate` counted any vowel change as a whole edit, a quarter of a four-sound word, so a British *ensue* /ɪ n s iː/ was refused before its 91% ratio was read. A vowel for a vowel now costs 0.4 to 0.9 of an edit (`PhoneFeatures.swap`, which `PhonemeAligner` uses too); a consonant still costs 1, and one sound written two ways (ɾ / t, i / iː) nothing. When the gate refuses, the panel shows both sides' sounds instead of "0%", and the log keeps the ratio, the similarity and both strings.

### Consequences
- (+) A stricter Word match is stricter for every pair, and the number shown can be worked out by hand.
- (−) Words that sound alike but are spelled further apart now fail at 0.90 unless they are listed homophones or the Acoustic check accepts them.
- (−) Double Metaphone has no vowels and one code for some voiced and unvoiced pairs: *bounce* for *pounce* scores 0.92 with it.
- (−) The package grows by 0.76 MB, and the dictionary is American English.
- (+) On 384 synthetic takes (24 minimal pairs, 8 voices, ratio 85%), the gate's change takes right answers refused from 178 to 138 and wrong ones accepted from 43 to 59; against 15 unrelated words per take, 11 wrong of 2880, from 9.
- (−) Those 16 are minimal pairs whose sounds the model itself blurred (*the effect* for *defect*, "ship" heard /ʃ i/ for *sheep*): the ratio, not the gate, has to tell them apart.
- (−) A phrase's near miss (a try cut off, "sa" for "sat") is still told by spelling alone too, since a fragment has no sound to look up.

### Alternatives considered
- The better of the two scores: rejected, since one of them being high was the fault.
- The phoneme model's sounds: rejected here, since Word match compares two texts; the model listens to the audio, which is the Acoustic check's job.
- A weight for Double Metaphone too: rejected, since its codes are the weaker witness and one setting is enough.
- Near costs for consonants too in the gate: rejected, since on the same takes unrelated words accepted went from 9 to 16, and voicing is often all that tells two answers apart.
- A Python dict of the pronunciations: rejected, at ten times the memory and 200 ms to build.

## ADR-148: Text in pictures is a model kind of the endpoint card, with no feature on it yet

**Date:** 2026-12-25
**Status:** Accepted

### Context
omnia-infer 1.6 reads the text off a picture or a PDF page (`POST /v1/ocr`, model kind `ocr`). Omnia had no client for it, and its Models screen dropped the kind.

### Decision
- **A kind like Sentence embedding.** `ocr` joins the kinds of the endpoint card (`ocr_model`, `ocr_mode`), of Local models and of the pickers, so Download, Remove, the mode and "what uses this model" are the code every kind shares.
- **`ProviderHub.page_reader()` returns `InferPageReader`** (`providers/infer/ocr/`): blocking, the refusals in Omnia's words, the page as the vendored client's typed `OcrPage`. It asks this computer's omnia-infer first, else the first endpoint whose card names a model.
- **No `[ocr]` default and no AI need.** Nothing consumes it, so there is nothing to choose for; a feature that does will declare its need (ADR-034) then.
- **The test sits on the card's row** ("Try it on a picture…"), since the kind has no default and so no tab with a playground. The result is shown and kept nowhere.
- **What reads is said where the model is installed.** On a Mac macOS's Vision reads (English, Vietnamese), elsewhere PP-OCRv6 (English). The server still requires the one model installed on a Mac, as its fallback, so Omnia does not say "no download".

### Consequences
- (+) A feature needs one call, off the Qt thread: `ctx.providers.page_reader().read(data, language=…)`.
- (−) A learner can install a model no feature uses; its ⓘ and the guide say so.
- (−) The server's 400 has one code for every refused form, so a refused language is told by the start of its sentence.

### Alternatives considered
- An LLM that takes pictures: rejected here, since it is a paid or a large model and gives no word boxes.
- Reading with Vision inside the add-on: rejected, since Omnia runs no model itself (ADR-071).
- A sixth tab with its own default: rejected until a feature needs a default.

## ADR-149: AI noise handling: a voice-activity model followed live, Robust whenever it cannot be asked

**Date:** 2026-12-25
**Status:** Accepted (completes ADR-109's Neural mode; narrows ADR-141 for this mode)

### Context
Standard and Robust judge a sound by its level, colour and movement. A breath, a rub of the microphone or chewing passes both: of 60 kept takes in which nobody spoke, Robust started a turn on 48. The Neural mode was a place kept for a model since ADR-109, greyed because no server had one, and its contract (a batch of windows per HTTP request, made on the listening thread) would have held the audio up and kept no state between batches. omnia-infer 1.7 serves Silero VAD over `WebSocket /v1/audio/activity`.

### Decision
- **One mode, the same stored id** (`neural`), shown as **AI**. How noise is handled becomes tabs with a line under them; each tab shows its own rows, Sensitivity is shared.
- **The contract is a stream.** `SpeechDetector.listen(rate)` returns a `SpeechTrack`: fed the audio, it says each 32 ms window's probability, or why it gave up. `providers/infer/voice_activity` implements it with a sender and a reader thread per listen, on the vendored client's `ActivityStream` (omnia-infer 1.7.0). Each batch of windows is placed by its own number; one that skips windows ends the track, so Robust takes over. `ProviderHub.speech_detector` picks the endpoint: the setting's, else a card's `vad_model`, this computer's omnia-infer first.
- **A frame waits for its verdict.** `VoiceActivity.judged(frame)` hands the detector the frames whose verdict is known, in order and each once, so the detector's time stays the audio's and a late answer moves nothing. A frame is voice when the model is sure enough and it is as loud as the Sensitivity asks.
- **Robust takes over for the rest of the listen**, the waiting frames first, when there is no model, it fails, its first answer is over 3 s of audio away (a cold start takes about 2 s) or, once it has caught up, it falls 600 ms behind. Robust follows every frame meanwhile. The panel and the log say why, once a listen.
- **A word before the room is measured starts the turn** (`VoiceActivity.knows_speech`), with twice the usual minimum: ADR-141 keeps the measuring time deaf because level and colour cannot tell a knock from a word, and a model can.
- **Loud sound at the timeout is not rescued** (`LOUD_AT_TIMEOUT`) when a model heard it and called it no speech.
- `VoiceActivity.unavailable` is gone: every mode always listens.

### Consequences
- (+) Replayed in real time through the client and a server on the same computer: 2 of the 60 wordless takes started (Robust 48). Of 41 takes with a transcript 37 started; of the other four, one was spoken after the wait for speech was over, and three hold only quiet sounds the model rates 0.66 at most (written down as "Thank you." and "Okay.").
- (+) A frame is judged 40 ms after it was captured (median; 160 ms at worst, twelve listens at once).
- (−) It needs omnia-infer 1.7: until the runtime is that version, the mode listens as Robust and says so.
- (−) The first listen after the model was unloaded shows Waiting… for about 2 s.
- (−) On a server elsewhere every verdict costs a round trip, and the audio of each listen is sent there.

### Alternatives considered
- Keeping the batch requests: rejected; one blocks the listening thread and each starts the model from nothing.
- A fourth mode beside Neural: rejected; two modes would do the same thing.
- ONNX Runtime in the add-on: rejected; it is a compiled wheel (CLAUDE.md), and Omnia runs no model itself (ADR-071).
- Robust and the model both having to agree: rejected; Robust then still loses the words it loses today.

## ADR-150: Bias recognition gains Word list: a prompt that hides the answer, then the Acoustic check (amends ADR-113's "never combined")

**Date:** 2026-12-26
**Status:** Accepted (amends ADR-113, ADR-117)

### Context
ADR-113 made the levels exclusive: one strategy per listen, so each result can be explained. Measured on 27 real takes of single words with whisper-large-v3, the Acoustic check alone got 20 right, the prompt `done, <answer>, <word>, <word>, <word>.` alone 24, and the two together 25. Near-miss words accepted: 5, 8 and 9 of 72. The gain comes from the answer being in the list (a list without it gained nothing), and so does the danger: over silence the model can write the answer back.

### Decision
- **A seventh level, `word_list`**, between Sound-alikes and Full; the other ids and the default stay. The learner still picks one level: this one is a prompt followed by the check, by inheritance (`WordListHint` ← `GuardedCheck` ← `AcousticCheck`, whose `transcribe` is now "hear, then `weighed`"). `strength.WEIGHED` names the levels that end with the check, for the greyed reasons and Fit to the answer.
- **The other words are a small list in the package** (`among_words/distractors.py`, 40 everyday nouns), not the deck's: a deck's words may be the answer's synonyms, forms or another accepted answer, and need the collection on every take. Words scoring 0.5 or more against an accepted answer by Word match's own scorer are left out; the draw is seeded by the answers, so a card is always heard alike. The answer stands second, as measured.
- **What it cannot list is the plain Acoustic check**, with a line: an answer of several words, another language, a list over `MAX_PROMPT_CHARS`. A model that reads no prompt behaves so too, and the setting is greyed with that reason.
- **Silence is never an answer.** (1) `ListEcho`: any word of the list besides the answer's in the transcript is the list written back; the take is heard again untold (ADR-117's rule never judges fewer than six words). (2) `SpokenProof`: a transcript that names an answer is kept only if the phoneme model recognised sounds, close to it, or else if the take heard untold holds words that are no sign-off. Otherwise the take has no words.
- **The back** keeps its list (the word and the items). `RecognitionHint.for_items` lets a level hear it its own way: `ItemsHint` adds the proof, also to a take so far, and `ItemMatch` the check.
- **`requires="key=a|b"`**: a row may act under several values of a choice, for the check's rows.
- `sound_alikes/` became `among_words/`, holding both levels that hide the answer among others (a package has at most six subpackages).

### Consequences
- (+) Replayed over the same cached transcripts and scores, the code loses none of the measured one-word takes (24 of 24; the 25th is a two-word answer, now heard as the Acoustic check). None of 48 simulated echoes over the wordless takes is right by sounds.
- (−) More near misses pass: 9 of 72 against 5.
- (−) By words there is no phoneme model, so every right answer is heard twice, and a noise the model writes a word for even untold can still pass (2 of the same 48).
- (−) The replay used the measured prompts' words, not this list's: no server was asked again.

### Alternatives considered
- **A check box "then the Acoustic check" on every prompted level**: rejected; only this pair was measured, and each result would need two settings to explain.
- **The deck's own words**: rejected, above.
- **Refusing every told answer whose sounds are not close** (a sound veto): rejected; it lost right answers (23 of 27).

## ADR-151: A film becomes a deck: clips Anki's engine plays, the audio codec cuts them, a model may write the lines, and each clip is checked before it is added

**Date:** 2026-12-26
**Status:** Accepted (the `shadowing` feature and the DOM events are superseded by ADR-155)

### Context
The Movie Listening sample needs clips in cards, on every platform and on phones, from a video the learner has, with or without a subtitle. Measured in a scratch Anki 25.09.2 (PyQt6-WebEngine 6.8.2, Chromium 122): a card's `<video>` plays neither H.264 nor AAC; VP9 or VP8 with Opus or Vorbis, MP3 and Opus play and seek. A `<video src>` in a field is a media reference to Check Media and queues nothing. Subtitles often match in every word and are wrong by the same seconds everywhere. A speech model asked to write down music or silence invents lines.

### Decision
- **Clips are WebM (VP9, Opus), or MP3 for the sound alone.** 480 px wide at CRF 40 by default: 1.1 to 2.0 MB a minute on three films; MP3 at 40 kbps: 0.3.
- **The `audio` native runtime cuts them** (`audio_codec/film/`): PyAV's wheels carry FFmpeg with libvpx, libopus and LAME on the three platforms. `FilmTool` runs one script with a JSON job through `run_tool`, so it streams progress and stops on Cancel. No second runtime, no `ffmpeg` looked for on the machine.
- **The card is whole without Omnia.** The note holds the clip and its lines as text the learner edits (`Lines`), the words' times apart (`Words`, keyed by the line's start, dropped by the card when the word count changed) and what to look at (`Check`). The template does everything but hear the learner; Omnia talks to it through DOM events (`movie:line`, `movie:turn`, `movie:hello`, `movie:pause`, `movie:language`), a template contract like `window.omniaReplay`: append-only.
- **A subtitle is optional.** The film's sound is cut at pauses and heard through `ctx.providers.stt` (`transcribe_detailed`). A model with no word times has the sound cut again into pieces as short as a line, whose times are the line's. The Vietnamese comes from a subtitle or `ctx.providers.llm`, answered by line number (ADR-017).
- **The sound check runs on the finished clip.** No sound, or silence under most lines, fails. A subtitle is compared with what a speech model hears: under 40% of its words fails, a time off by 0.8 s fails, and the words heard give the subtitle its word times. Before cutting, four stretches tell whether the subtitle is shifted or at another speed, and it is put right. A model's own lines are never compared with themselves: stock phrases said by nobody, repeats, impossible speed and low confidence are flagged. A failed scene is shown, unticked.
- **Nothing is written before the learner says so**; then one collection operation, one undo step. A scene's ID is its film and its second, so adding again adds only what is new.
- **Two sample features** (ADR-040): `add_film` and `shadowing`. Shadowing hears through Voice Answer's published practice (ADR-019) and compares with core's `WordAligner`; it records nothing itself and never grades.
- **A sample feature may bring one button to its sample's pane** (`SampleFeature.button`, `press`), drawn once the sample is installed.

### Consequences
- (+) A video alone becomes a deck; no binary is bundled or searched for; phones play the deck without Omnia (video on iPhone is not tried on a device; sound only is the sure choice).
- (−) Everything is encoded again: 5 to 9 s a minute of film on a 10-core Mac.
- (−) A film is 70 to 180 MB of media as small video.
- (−) The check hears level, not speech: a line invented over loud music is caught only by the other rules.
- (−) A comparison needs a speech model; without one only the sound is checked, and the learner is told.

### Alternatives considered
- Copying the film's own H.264: rejected, Anki on a computer cannot play it.
- VP9 in MP4: plays in Anki too; WebM kept as the form its engine is built for.
- One note per line: rejected, since the tabs work on a scene, and a film would be over a thousand notes.
- Whole-film transcription in one request: rejected, services cap an upload and a model drifts over silence.
- Removing doubtful lines: rejected, "Thank you." is also said.
- A recorder and scorer of its own for Shadowing: rejected, Voice Answer lends both.

The pictures of the guides show *Tears of Steel*, (CC) Blender Foundation | mango.blender.org, CC BY 3.0. No film, frame or line of any other film is in the repository.

---

## ADR-152: A card may be asked in steps: turning a step is the one thing that differs (extends ADR-124)

**Date:** 2026-12-26
**Status:** Accepted (extended by ADR-155: several exercises, a grade left to the learner)

### Context
An IELTS lesson is one card with several answers. The learner wants Auto Flip and Voice Answer to do on each idea exactly what they do on a card: the same countdown, microphone, verdict and settings, going on to the next idea where they would have turned the card. Building that into the two plugins would teach base plugins about one deck; building a timer and a listener into the sample would be a second, drifting copy of both.

### Decision
- **`CardSteps` (`core/reviewer/side.py`)** is the seam: the feature that asks a card in steps publishes it, and whoever turns cards by itself asks `CardSteps.of(card)` first. None: an ordinary card. Else the step's `side` is what is timed or heard, and `go_on()` is what turning means. Followers hear of each change of side.
- **Auto Flip and Voice Answer follow it with their own code and their own settings.** Both on: whichever finishes first goes on, the other is dropped for that step.
- **`CardSwitch`** lets a card's page turn a feature on or off for its template: the stored per-card setting, not a second one.
- **`AnswerMarks`** (Answer Grading) grades one given answer by the card's own bands. The lesson's grade is its lowest idea.
- **`lesson_walk` ("Idea by Idea")** is the sample's own feature: it parses what the page sends, keeps the walk of a showing, and speaks the page's messages. It has one switch per note type and nothing else. A returning card starts at its first idea.
- An architecture test refuses a base plugin that names a sample or a lesson.

### Consequences
- (+) Any later card with parts (a film's lines, an interview's follow-ups) uses the seam with no change to the plugins.
- (−) Not applied to a step: Also check meaning, AI feedback, and listening while the audio plays.
- (−) A card's page must report when an idea's audio ends and when its answer shows; the messages are a template contract, append-only.

### Alternatives considered
- One Anki card per idea: rejected, the learner loses the lesson and its title.
- A timer and a microphone of the page's own: rejected with Omnia on; kept only as the page's own Auto on a phone.
- Settings of the walk (order, what is asked again): rejected by the maintainer, the plugins' settings are the settings.

---

## ADR-153: An IELTS lesson is one note with one `Ideas` field; shared card blocks have one source

**Date:** 2026-12-26
**Status:** Accepted

### Context
A clip or a paragraph was a note, so a card opened on a fragment with no title. A lesson has several answers, each with its own lines, audio and explanation. The sample format has no includes, and a script Omnia injects is missing on a phone.

### Decision
- **Kind `lesson`** joins the same note types, with new fields at the end. `Ideas` holds one block per idea; `[[ ]]` marks the words that say an answer.
- **Audio** is one clip per line, one per idea, or one recording timed by `Cues`.
- **Each exercise is a card of its own** in its own sub-deck, opened in turn by Memory Stages. The back is the front with a marker before `{{FrontSide}}`.
- **The cards run by themselves.** With Omnia they follow ADR-152's messages.
- **Script, style and the 12 scenes are written once** in `docs/samples/shared` and copied into the samples by `scripts/dev/sample_blocks.py`. A test refuses a stale copy, and the add-on build leaves the folder out.

### Consequences
- (+) An idea is edited in one place, and one script serves five cards, on a phone too.
- (−) Samples carry copies, about 70 KB a card side.
- (−) Updating means a full sync. Cards of earlier versions stay on installed copies and keep their Study Path role.

### Alternatives considered
- Parallel `||` lists: adding an idea means editing nine fields.
- Media files: no shipped sample installs any.
- Injected scripts: they break phones.

---

## ADR-154: A Listening lesson is heard whole, and the card makes the sound of its place (extends ADR-153)

**Date:** 2026-12-26
**Status:** Accepted

### Context
The lines between two ideas had no sound and nobody set the scene, so a lesson opened in its middle and the learner had to guess who was speaking to whom about what. The real test has a narrator, a short silence and the whole recording, and a phone call that sounds like one.

### Decision
- **A lesson's audio runs from the narrator to the last line.** An idea is heard from where the last one ended: a linking line belongs to the idea it leads into, the closing lines to the last. A learner who comes back to an idea hears that stretch.
- **The narrator and the silence are part of the first idea's audio,** once a showing, skipped by the play control or Enter. ADR-152 is unchanged: nothing listens or counts until the idea has been heard.
- **The narrator is text of the note, not a field:** `narrator:` lines above the first idea (else the Context and the Task), and `N(f):` lines at the start of an exam's Script.
- **An audio field holds one clip per line, or one recording with a cue per line** (`n1`, `0.1`, `1.2`, `1s`). Older forms are told apart by their count and still play.
- **Where people are is a tag,** `scene::phone`, `scene::lecture` and so on, else read from the note's words. The card renders the line or the room from the clip (`OfflineAudioContext`), as loud as it was, and plays the plain clip whenever that fails. A recording carries its own sound.
- **A clip that cannot be played is passed over** by the shared player, and said once.

### Consequences
- (+) No new field and so no full sync; the names of clips that exist do not change; any text-to-speech voice works.
- (−) The sound of the place is made in Anki on a computer only: a phone plays the plain clips.
- (−) Lessons that exist need their audio made again to have the narrator and the linking lines.

### Alternatives considered
- Fields for the narrator and the scene: rejected, they cost every learner a full sync.
- Effects in the audio tool: rejected, they need a decoder (compiled code) and would rename every clip.
- Routing the player through a live audio context: rejected, a context the app holds back would silence the card.

---

## ADR-155: A film's line is a step, and the learner grades the scene (extends ADR-152, amends ADR-151)

**Date:** 2026-12-26
**Status:** Accepted

### Context
A film scene is one card with dozens of lines and five modes, three of which ask for an answer. Shadowing had a microphone, settings and page events of its own beside Voice Answer's. Graded at its lowest line, nearly every scene would be Again. A scene that opens on "3 / 24" does not say where the learner is.

### Decision
- **`lesson_walk` serves two samples**, so it lives in `shared_features/` (ADR-108), with the same id and stored settings.
- **One card may hold several exercises.** The page's `begin` names the one on screen (`exercise`) and may ask nothing (`ideas: []`, a mode to watch or listen in). Marks are kept per exercise and name it: two exercises may ask the very same lines.
- **`grade: "learner"`** in `begin`: the ideas are judged and never grade the card. The page's back shows the share right and suggests a button, from the weakest exercise finished (Shadowing, whose text is on screen, only when it is alone); with none finished, a line not answered counts as missed.
- **Auto Flip learns one general thing**, `leave_grade(card_id)` on its runtime service: a card its learner grades is timed, its back never, and Grading Status says so. A step's own answer is still timed.
- **`CardSteps.timed_only`**: a step that asks for no answer (a scene played to its end) is timed and not listened to. The page reports it as `ask` with no index.
- **The `shadowing` feature is folded into this**, with its guide and the `movie:*` DOM events of ADR-151. Voice on the card hears a line said after the actor by Voice Answer's settings.
- **`Scene` may hold `3 / 24 | title | what is going on`**, written by the text model that translates, unless switched off. No field was added.

### Consequences
- (+) One place says how a voice listens, waits and moves on. Notes made before work unchanged, and updating forces no full sync.
- (−) Auto stops at the back of a film card.
- (−) Naming the scenes sends the film's lines to the chosen text model.
- (−) The film card speaks the page contract with a script of its own, beside `lesson.js`.

### Alternatives considered
- A second walker for films: rejected, only the grade and the number of exercises differ.
- Auto Flip's `hold_answer`: rejected, it holds a step's answer too, and the status kept saying "will grade Good".
- A field for the situation: rejected, it would force a full sync.
- A tab per line: rejected by the maintainer.

---

## ADR-156: The microphone opens with the mark, under what Omnia still says; only the card's own audio shuts it (amends ADR-140)

**Date:** 2026-12-26
**Status:** Accepted

### Context
After a try on the back the microphone stayed shut while Omnia said *Correct*, read the word back and paused: about four seconds after a right item, up to two after a wrong one. The learner sees the ✓ or ✗ at once, speaks, is not heard, and says it again. The listener could not do better, because the audio gate knew one thing only, that something plays: the card's audio and Omnia's own clips looked alike. ADR-140 also let "Say a word to move on" listen over the card's audio with a tick box, where the learner speaks over the very words the card is reading.

### Decision
- **Whose audio.** `QuestionAudioGate` says `quiet` (nothing plays) and `card_quiet` (nothing of the card's does). Omnia's side is the declared one: `BackSpeaker` names each file to the gate just before playing it, and the clip that starts under that name is Omnia's, that once. All else is the card's: a `[sound:]` tag, R, a replay button, the template's own HTML5 audio, another feature's clip.
- **With the mark.** After a try at saying the answer again, or at a word to move on, the next listen opens as the mark shows. What is left to say (a tone or a clip, the word read back, "The answer is", round 2's prompt) runs under it in `moving_on/reading.py` (`ReadingAloud`). Confirmed speech (`SPEECH_STARTED`), a take with words, a press or a pause stops it; a noise does not. A clip ending is no event for the listen, so it cannot drop a take.
- **After the last round** nothing is listened for: the word is read, then the card moves on.
- **The card's audio** starting drops a take at a word to move on, hands what was not said yet back to the flow, and both go on once it ends. Only saying the answer again may listen over it. `done_overlap` is gone; a stored value is ignored.
- **Two settings**, per note type and card, on an Advanced sub-tab: `retry_told_by` (voice, or a short tone made by `scripts/dev/tones.py`) and `speak_at_once` (on). The question's answer and its spoken verdict read neither.
- **Headphones only.** `speak_at_once` acts when the sound goes where the microphone cannot hear it. On speakers every listen waits as before.

### Consequences
- (+) The learner can answer on the mark. Nothing Omnia plays can be taken for them, since it never reaches the microphone.
- (+) A way of playing sound nobody thought of shuts the microphone rather than leaving it open.
- (−) A new listen still needs the microphone to open and the room to be measured, a few tenths of a second (ADR-141): the 🎤 looks as if it listens only then, with the mark kept on it.
- (−) Without AI noise handling, a loud noise long enough to pass for speech cuts the reading. It is still no try unless words were written for it.

### Alternatives considered
- Declaring the card's audio instead of Omnia's: rejected, a template can play in ways Omnia does not see coming, and a miss there would record the card.
- Echo cancellation, so it works on speakers: rejected, what was heard is never filtered (the rule of `AudioOverlap`).
- Stopping the reading on loudness: rejected, a breath would cut every word read back.
- Opening the items' typing bar with the mark too: rejected, it hears nothing, and the comparison of the item just typed would be wiped at once.

---

## ADR-157: A note type's own voice has sounds of its own beside the shared ones (extends ADR-087, ADR-098)

**Date:** 2026-12-26
**Status:** Accepted

### Context
Every model of Voice Answer can be a note type's or card's own, except the one that speaks. A word's sound is one media file for all of Omnia, named after the word alone (`_omnia_tts_<text>.mp3`), so a second voice would have played whichever file came first. The shared model menu has a Voice level (ADR-087), but a settings field drawn with it could not store one, and it offered two English voices of Edge, both American.

### Decision
- A `model_source` field may name a `voice_key`; the voice is drawn, saved, reset and removed with its model (`ConfigField.halves`).
- `own_sound_model`, `_provider`, `_mode` and `_voice` stand in for the shared Sound model on a note type's or card's page.
- With a choice of its own, a word's file is `_omnia_tts_<text>@<voice>-<code>.mp3`: the voice's name (else the model's, else the provider's) and six characters of a hash over provider, model and voice, so an unnamed voice of one provider never takes another's file or the shared one. Without one, and with Auto-detect, it is the shared file, so nothing already made is made again.
- Edge's other English voices are `MORE_VOICES`, offered by the pickers only. A random voice still picks among `CURATED_VOICES` alone, which ADR-025 made part of its contract.

### Consequences
- (+) Two note types with the same word each say it in their own voice, and both files sync.
- (−) A word used by both is stored twice.
- (−) Edge serves some voices only in some regions; one that is refused leaves the item without a sound, as any failed voice does.

### Alternatives considered
- Making the shared file again in the new voice: rejected, two note types would overwrite each other's sound.
- Adding the voices to the curated list: rejected, random voices would move on notes already made.
- Fetching Edge's list each time the menu opens: rejected, the menu must work offline.

---

## ADR-158: Each sample feature is drawn in one place, with whoever owns it (amends ADR-054, ADR-128)

**Date:** 2026-12-26
**Status:** Accepted

### Context
ADR-108 put a sample's own features in that sample's package and the shared ones in `shared_features/`. The settings window did not follow: the Features pane had a tab for every sample feature (ADR-054), and each sample's page drew a second form of the same stored values. A learner could not tell which place was the feature's, and Add a Film, which only Movie Listening uses, stood beside Step-through as its equal.

### Decision
- **One place, read from the manifests.** `FeaturePlaces` (`gui/samples/library/places.py`, pure) says where a feature is drawn: one sample declares it, that sample's page; only members of one bundle declare it, the bundle's page; otherwise the Features pane. No list to keep: a second sample declaring a feature moves it.
- **An instance per course.** A bundle that declares `defaults` runs the feature on settings of its own (ADR-128): its page draws that instance, its members' pages point there, and it does not count as sharing. A feature every sample using it runs that way, or all but one, has no common place. Study Path is the case: IELTS edits `[study_path].bundles.ielts`, and Interview Prep, the only one left on the feature's own settings, edits `[study_path]` as before.
- **The keeper.** The page that draws the feature's own settings (`FeaturePlaces.keeper`) also lists the entries that no bundle's page speaks for: for Study Path, Interview Prep's lists any other note type it was added to. A bundle's member whose stored entry says more than on or off (a role chosen earlier) is listed there with its whole entry instead of as a switch, so no value acts unseen.
- **Elsewhere, a row.** A page that uses a feature drawn in another place shows its name, one line, and a button that opens that place on the feature (`link` in the page's payload). `SampleModel.features` gives search the features each page draws.
- **The bundle's form of its members' feature** is their note type entries as a fixed list: nothing to add, nothing to remove (`FeatureSettings.payload`, a `note_type_map` with `fixed` and several rows).
- **Nothing stored moves.** Config sections, `note_types` entries and ops are the same. A note type the learner gave a feature to earlier is listed after the sample's own at the new place, since no other page shows it.
- **Members inside their bundle:** set in on its page, under it in the sidebar while one is open, its name in their breadcrumb.

### Rationale
Ownership is already declared data, so the interface can be derived from it and cannot drift from the packages.

### Consequences
- (+) Three tabs on the Features pane instead of seven; each setting is found, by eye or by search, in one place.
- (−) A feature of one sample, and Study Path, can no longer be added to another note type from the window. Entries made before keep working and stay editable.
- (−) Conversation View and Step-through are one click further from Interview Speaking's page.
- (−) Interview Prep's page shows Study Path entries that are not Interview Prep's (AnkiVocabulary, say), and its settings act on them.

### Alternatives considered
- Every feature on the Features pane only, pages with links: rejected, a sample's own feature would stay among the shared ones.
- An `owner` key in each feature's class: rejected, the manifests already say it and the two could disagree.
- Study Path on the Features pane too, for other note types: rejected, that tab and Interview Prep's page edit the same settings.
- Giving Interview Prep `defaults` so that it has a block of its own: rejected, the settings stored for it would have to move.

---

## ADR-159: A free answer has checks instead of a key; a teacher's note is a feature of its own (extends ADR-152, ADR-153)

**Date:** 2026-12-26
**Status:** Accepted

### Context
IELTS Speaking becomes lessons too: one topic, or one cue card with its discussion, asked question by question. An answer there is the learner's own words, so nothing `lesson_walk` knew (a key, options, a form accepted) can mark it. The lesson also needs answers said again word for word (Shadow), a two-minute talk with pauses in it, and all notes kept for the end (Talk). Writing and Interview Prep need the same next. A small model is good at saying what an answer does and bad at giving a score, and a learner may have no model at all.

### Decision
- **Checks, ticked.** A free idea carries up to eight checks ("Adds a reason or a detail"). The share of ticks grades it through the card's own Multiple choice bands (`AnswerMarks.share`, a new concrete method of the core seam that logs nothing). The learner may change every tick; their ticks stand. While an answer has no ticks and none is Again, the lesson has no grade: the learner's press stands, Auto Flip waits (`hold_answer` while a note is on its way, else `leave_grade`), and so does Voice Answer's "done" (`CardSteps.unmarked`). Time running out with nobody listening asks for ticks too: the answer may have been said aloud.
- **Who ticks.** `lesson_walk` asks whoever is published as `teacher_note.writer`; nobody there, or an error, leaves the ticks to the learner. The first writer is the new sample feature `teacher_note`. A tick counts only with a quote that is in the answer, the better version only when it keeps some of the learner's words, and no band or score is ever asked for.
- **A note may come late.** The strong answer shows at once. A note amends the mark whenever it arrives, also on the back; the end of the lesson waits at most five seconds for it.
- **Said again** is graded by the share of words, order kept, counted alike in Python and on the page.
- **A long talk** is held open through Voice Answer's published `practice` service and never by its own turn-taking. Something read over the card (the (i) panel) lets the microphone go and holds Auto (`ReadingPause`).
- **A model for each note type and card.** A settings field can be drawn as `card_map`, a map of card templates inside a note type's entry; a model's provider and mode are stored with it there.
- **Nine templates, thirteen new fields at the end.** One card for each exercise and part, because Voice Answer, Auto Flip, grading and decks are set per card. The new cards read fields of their own: installed collections keep the old templates, and a lesson that filled `Prompt`, `Answer audio` or `Bullets` would make the old cards as well.
- The fence around a learner's words and the reading of a JSON reply, written for Band Estimate, move to `core/intelligence/providers/llm/judging.py`.

### Consequences
- (+) Without a model, without Omnia or on a phone the card works the same; the learner ticks.
- (+) Writing and Interview Prep reuse `free/`, `study/`, `teacher_note` and `card_map` as they are.
- (−) `teacher_note` stands in `shared_features/` while only IELTS declares it (named in `test_independence`, until Interview Prep does).
- (−) The sample is about 1.1 MB: each template is whole, and there are ten.
- (+) Voice Answer tells the card when speech begins and when it is written down (`CardSteps.speaking()`, `checking()`), so the length of an answer runs from its first word.

### Alternatives considered
- A score from the model: rejected; two runs differ, and a number teaches nothing.
- Marking by the key phrases used: rejected; it rewards reciting, which examiners mark down.
- One template per exercise with the part read from the note: rejected; the pause that ends an answer, the time to think and the deck differ by part, and all are set per card.
- Judging inside Voice Answer: rejected; a base plugin knows no sample.

## ADR-161: A quiz note is a round of a lesson, and an answer may be a value, an order or facts (extends ADR-153, ADR-159)

**Date:** 2026-12-26
**Status:** Accepted

### Context
Learning Quiz asked one question a note, in 13 formats. A question arrived with no lesson around it, and the card carried codes and counters instead of a situation. The IELTS lessons show how a lesson is asked idea by idea, but their engine knew only words, picks and free answers in English. A technical lesson also asks for one value (0.84, 42/50 and 84 % are the same), for lines in order, and for an explanation whose facts matter and whose English does not. Lessons run from one question to 28.

### Decision
- **A note is a round of at most six questions of one lesson,** on one card, *Lesson*. A longer lesson is several notes; `Round` says which, and `before:` lines bring what the earlier rounds taught. One wrong answer brings the whole round back: the lowest question grades the card, as in every lesson.
- **One field, `Ideas`, holds every kind of question.** The kind is read from what stands under the question: options, `answer:`, numbered lines, or `say:` with `check:`. Code stands between two lines of three backticks, pictures in a field of their own (`Figures`), so Anki still sees that they are used.
- **`lesson_walk` ideas have a `kind`.** `number` (with `near`) and `order` are read from speech by core's own readers (`voice_input.Expectation`) and are right or wrong, however close, through `AnswerMarks.choice`. Typed letters close to a key earn part of a grade elsewhere; 0.83 for 0.84 must not.
- **Checks may be `facts`.** The page says so for each idea, and Teacher's Note then asks another prompt: judge what is meant, never the English, and take what it adds from the note's full answer. The rule that a tick needs a quote stays.
- **The card says only what is so.** "Each built on the last" needs a `linked: yes` in the note. An empty box is no answer: "I don't know" and "I said it aloud" are buttons of their own (`boxed`, `lesson.aloud()`).
- **Voice and Auto are set up and off** until their switch on the card is pressed: a quiz is read and thought about.
- **The note type ships only what the new card reads.** An update removes nothing, so installed copies keep the old fields and the Quiz and Self cards; their styling stays in the sample for them.
- **The IELTS audio player becomes a source under `shared/lesson/playing/`,** the name of its block unchanged, so a sample outside IELTS carries the same copy. What opens large over a card (`shared/lesson/figure/`) leaves Writing's folder the same way, and opens code too.

### Consequences
- (+) Interview Speaking can use `facts` and the open question as they are.
- (+) `teacher_note` has its second sample; the named exception in `test_independence` is gone and its settings are on the Features pane.
- (−) A round of six at 90 % right comes back about every second time. The maintainer chose that.
- (−) The hiring bar chip of 1.4.0 is not on the new card.

### Alternatives considered
- All rounds of a lesson in one note, a card and fields for each: rejected; five sets of fields for the few long lessons, and 28 questions in one field to edit.
- A field for each kind of content (Options, Answer, Code…), as before: rejected; six questions would need six of each.
- Grading a round by its share right: rejected by the maintainer; one rule for every lesson.

---

## ADR-162: An interview note is a conversation with a card per question, and a card may wait for a series (extends ADR-091, ADR-159, ADR-161)

**Date:** 2026-12-27
**Status:** Accepted

### Context
Interview Speaking asked one question a note, on up to four cards (Ask, Order, Shadow, Run). A question arrived with no interviewer, no situation and nothing of what was said before it, although interview questions come in conversations of 4 to 14, six as a rule. The other lessons put the whole of such a unit on one card and grade it by its lowest idea; an interview conversation takes six minutes and more, and one weak answer would bring all of it back.

### Decision
- **A note is a conversation; each question is a card of its own.** Templates *Question 1* to *Question 12*, each made by the field of the same name. An answer is asked in its parts (the ideas of the card), and the lowest part grades it, so a miss brings back that question alone. The card always shows who asks, the situation, and the questions before it with a strong answer, called so: what the learner said stands on that question's card.
- **One last card, *Full conversation*,** asks every question in one go: heard, not written, the notes at the end. Made from two questions on.
- **A card may open after a series.** *Full conversation* waits for as many question cards as its note has. `unlocks_after` therefore takes `"Question *"`, every card template that differs only in its number: the card opens on the last of them to be secure, and one shaky card holds it back for the day. It is Memory Stages' own rule, offered in its settings for every note type with such templates, not Interview's.
- **Twelve question cards.** They hold all but a few conversations whole; a longer one is two notes, the second opening with what was agreed. Every template is one more copy of the shared blocks, about 125 KB.
- **The interviewer has a name, a role and *he* or *she*** (`With`), which choose the portrait and the voice. The strong answers have a voice of their own.
- **A clip is played only when there is one for each thing said.** The audio fields hold clips in order; when a count differs the card says so and plays none of that field, never the wrong one.
- **The note type ships what its cards read,** as ADR-161 has it: Ask, Order, Shadow and Run stay in installed collections. An update tells the learner that such cards make nothing for old notes (`NoteTypeDiff.templates_waiting`).

### Consequences
- (+) The questions of a conversation come on one day in order, with siblings not buried and new cards gathered by deck; the guide gives the deck options.
- (−) Those options are the learner's to set: a sample does not write deck options.
- (−) An update adds 13 card types and 21 fields, and the sample's document grows to 1.7 MB.
- (−) No shipped card uses Step-through any more. It stays, declared with its own defaults, for the Ask cards collections keep.

### Alternatives considered
- One card for the conversation, as the other lessons: rejected by the maintainer; too long, and one miss repeats everything.
- Two cards, short answers and full answers: rejected by the maintainer for the same reason.
- A field that lists the questions, with marker fields to make the cards: rejected; a script would have to fill the markers, and a question is edited more easily in a field of its own.
- A sample feature that opens *Full conversation*: rejected; it would hold and release cards beside Memory Stages, which already does that.

## ADR-163: A sample feature declares the settings elsewhere it leans on, and pages show and lead to them (extends ADR-040, ADR-107, ADR-159)

**Date:** 2026-12-27
**Status:** Accepted

### Context
Idea by Idea runs on Auto Flip's times, Voice Answer's microphone and Answer Grading's bands. Its page said none of it, so a learner looking for "how long does a question wait" did not find it where they looked. A sample's page listed only some of the features the sample uses. And the numbers that decide what a learner is told (too short, copied, which button is suggested) were fixed in the card's code.

### Decision
- **A setting has one place.** What another feature owns is never set twice. A sample feature declares it as data: `SettingElsewhere(owner, key, here)`, `here` being what it does for this feature in a few words. The form shows it folded under the note type: the setting, whose it is, its value now for that note type and its cards, and **Open**, which puts that very setting on screen, ready to be changed. The row has no control and does not look as if it had one.
- **What does nothing is not offered.** A sample's manifest names, per feature, the settings and rows its cards never use (`"unused"`). A setting only some cards count by (`where_declared`) is drawn where the sample's declaration gives it a value.
- **A sample's page lists every feature it uses,** its own, its bundle's and those the learner added, worked out from the declarations; Omnia's features the sample presets follow, folded.
- **The card's grade is the learner's choice, the lowest idea its default.** Average: Again to Easy as 1 to 4, half way goes down. Share: the ideas right, by the card's own bands. An answer nobody ticked leaves either to the learner. A film scene is still graded by the learner.
- **The page asks before it speaks.** The settings reach the card in the reply to `begin`, so the opening waits for that reply, a second at most; without Omnia the card runs as before. The page and Python read the same numbers.
- **One family, a face each.** Layout, words and controls are the same everywhere; a sample or a sample feature has a hue, an icon and a small drawing in the settings' own colours (`face.svg` in a sample's folder). The drawings of features, plugins' too, are in `gui/shell/settings/faces/<feature id>.svg`. A drawing may follow the settings of its page as they are changed: shown for a value (`data-when`), a number written out (`data-text`), a length or an angle between two (`data-bind`); the file itself shows the defaults, and tests hold it to them. It is decoration, hidden from a screen reader.
- **Two frames at most.** A page that sets up note types draws the section's frame and the controls' own; the rest is told by space, a line or the indent. The note types stand in a row above the form, so it has the page's width.
- **A sample's page opens with two lines.** The manifest's `intro` (EN and VI) is written for it, required of every sample; **More** shows the summary, which the Sample Library keeps whole.
- **The target band is one setting, with an exception per skill** (`target_band`, a feature of the IELTS sample). Exam cards read it from `window.omniaIelts`; without Omnia they aim for 7.5. The verdict keeps its distance from the target, so half a band under is Hard whatever the target is.

### Consequences
- (+) A new sample feature gets both lists by declaring; tests fail when a key is gone, when a sample uses a feature its page does not show, or when a drawing is missing.
- (−) A plugin that renames a setting must update the declarations that name it.
- (−) A setting that differs between cards takes a line for each value, so such a row is tall.

### Alternatives considered
- The other features' controls on this page too: rejected by the maintainer; two switches for one thing.
- Grouping the rows by feature: rejected; a learner looks for the setting, not for who owns it.
- One drawing or colour for all samples: rejected; the pages could not be told apart.

---

## ADR-164: A film's line is measured, asked about and talked about (extends ADR-151, ADR-152, ADR-155, ADR-159, ADR-163)

**Date**: 2026-12-28
**Status**: Accepted

### Context
Movie Listening 1 trained the ear: five modes, answers inside the line. It could not say how a line was spoken, whether
the scene was understood, or give the learner a reason to say something of their own. The next samples need the same
parts: a take measured, words looked up, a card talked about.

### Decision
1. **A take is measured in three parts, each from what a machine heard.** *Completeness* is the share of the line's words
   heard; *Sounds* compares phonemes, only when a model that hears them is chosen; *Pace* compares the words' times with the
   film's: the time taken and pauses the actor does not make. The overall number is their average, never more than
   completeness. What cannot be measured is left out: there is no number for intonation or "nativeness".
   The two models are asked at the same time and the card shows whichever is ready.
2. **What the card asks stands in the note.** Fields `IPA`, `Quiz` and `Talk`: written once, so a phone has them, they
   cost nothing at review, and the learner can correct them. IPA comes from the shipped dictionary. A text model writes
   questions in labelled lines, not JSON, and each is checked: four different answers, a line that is there, a right answer
   that is not that line said again, and at least one question on what is *meant*; else the scene is asked once more, then
   left without.
3. **A talk is a kind of the Assistant's conversation, opened by a feature.** `CardTalk` holds what it is about, its
   opening, how the partner behaves, its buttons and its model; the Assistant panel publishes `assistant_panel.talk` and
   knows nothing of films. It has no scope guard and no sources: it reads only what it was given, which is fenced as data.
   Nothing of it is saved and nothing is scored.
4. **Each mode's settings are a sample feature's** (`scene_player`, `scene_shadowing`, `scene_quiz`, `scene_chat`), told to the
   page as `window.omniaMovie.<part>` before its script runs (`PageFacts`). The page works without them.
5. **Older notes are completed on request**, never by the update: only the three fields, only where empty, in one undo step;
   work that is stopped or fails keeps what is ready.

### Rationale
A number a learner cannot check teaches nothing, so each part names what was counted. Writing questions while reviewing
would cost a request and a wait on every card, and leave phones without. A chat inside the card would have needed a second
panel, microphone and thread beside the Assistant's.

### Consequences
- The next sample reuses `SpokenPractice.record`, the measurer (`spoken_take.measurer`), `CardTalk`, `language/notes/tables` and `PageFacts`.
- The note type gains three fields: AnkiWeb asks once for a full sync.
- Pace was tuned on synthetic voices and few real takes: how much it counts is a setting, and *shown only* is one of them.
- `STTProvider.warm()` asks a model of the learner's own server with a short hum, so the first take does not wait for
  it to load. Cloud providers are never asked.

### Alternatives considered
- **One score from a speech model**: it could not say what to improve, and changed between runs.
- **Questions as JSON**: a 4-billion-parameter model closed its brackets wrongly and lost whole scenes.
- **A quiz feature shared with IELTS and Learning Quiz**: those questions carry lessons and grades; this one is three
  questions beside a film. Only the drawing ideas are common.

---

## ADR-165: A dictation is graded by its words, and a card may ask more as it is known (extends ADR-152, ADR-153, ADR-155, ADR-164)

**Date**: 2026-12-28
**Status**: Accepted

### Context
Dictation Notebook is one tape a note: four short sentences about a picture. Graded as the other lesson cards are, by its
weakest line, one small word missed would fail a sentence and so the tape. Writing every word of every sentence takes long
and is mostly *the* and *is*. The first tapes come from listening notes the learner already has.

### Decision
1. **Idea by Idea can grade by the share of words** (`grade_by = words`). A page message may say how many words of a line were
   right, of how many asked (`got`); the lines are added up, so a long one weighs more. Only the page knows tries and hints.
2. **Only blank words count, and the card's own history says which are blank.** The key phrases first; after a Good or Easy
   every word, after an Again the phrases once more. It is worked out from the answers in Anki's log (`card_answers`) and
   stored nowhere, so Undo and sync are right by themselves. `PageFacts` can tell a page something of the one card.
3. **What counts as the same word is decided in one place**: `core/language/spelling` and its twin for pages, in
   `docs/samples/shared`, as made for the film card.
4. **Lines are found by pauses, not by a speech model's word times.** On 200 sounds the pauses cut every one; word times
   began a line up to half a second early. The model only says *which words* are there, once for the whole sound and once
   more alone for a line that differs.
5. **Nothing is cut into files, and the old notes are only read.** The card plays a stretch of the one sound the old note
   has. A new note is known by an ID made of the old one's name, so a second run adds only what is new.
6. **A card drawn for the dark is left as drawn.** Anki switches Chromium's forced dark mode on when the theme turns dark
   while it runs, which recolours a card's own dark look. The Sample Library switches it off for a card whose styling
   declares `color-scheme: dark`; every other card keeps what Anki does.

### Consequences
- A new sample with a dark look declares `color-scheme: dark`, or it is recoloured after a change of theme.
- Notes added in a loop push the undo step out after thirty: `anki_compat.add_notes` adds them as one.
- The tapes share their sound and picture with the old notes: deleting those files breaks both.
- Without Omnia the card always asks the key phrases: a page cannot read the review log.

### Alternatives considered
- **A field that holds the card's level**: rejected; it changes the note at every review and goes wrong with Undo.
- **Two card types, phrases and whole sentences**: rejected; the learner would meet the same tape twice a day.
- **One file for each line**: rejected; 800 more files to sync, for what a start and an end say.

## ADR-166: A random voice of the learner's own server remembers the voices it picks from (extends ADR-025)

**Date**: 2026-12-28
**Status**: Accepted

### Context
ADR-025 picks among a provider's curated voices, because those are the same on every device. An
endpoint of the learner's own has none: only its server knows the voices of the model it runs, and
a list fetched at run time differs between devices and days.

### Decision
- The stored value carries the voices it was offered with: `random:<lang>:<id>|<id>|…`, in the same
  synced `voice` key. The pick is ADR-025's, over exactly those ids. Generating asks for no list.
- The picker makes the offer from the voices the server listed last, one for each model and language
  with two or more voices, and keeps showing a saved choice whose list is no longer the server's.
- A voice that is gone fails the notes that land on it. It is not replaced silently.

### Consequences
- (+) Every device and every run gives a note the same voice, also after the server was away.
- (+) Taking the server's new list moves only the notes of missing voices and those a new voice wins.
- (−) An Omnia from before this form keeps the value but speaks the field through Auto-detect.
- (−) The value is as long as its list (25 voices: about 300 characters).

### Alternatives considered
- **Asking the server for its voices at each run**: rejected. A changed list would move notes unseen,
  and a batch would depend on one more call.
- **Curated lists of omnia-infer's models inside Omnia**: rejected. They age with every release of the
  server, and another server's models would still have no choice.

## ADR-167: Each round of "Say a word to move on" is said or typed on its own (amends ADR-143)

**Date**: 2026-12-28
**Status**: Accepted

### Context
ADR-143 kept Voice | Keyboard one setting for both rounds. The maintainer read the two rounds as
independent: a synonym typed, then an antonym said. The setting also stood on the Round 1 tab, with
everything else the rounds share, so Round 2 looked as if it could only be said.

### Decision
- Round 2 has its own `done2_answer_by`, this computer's as round 1's is. While it is not stored it
  reads as round 1's, and the first start with two rounds stores it, so it no longer goes with it.
- Only the way of the round being asked shows: the typing bar goes before the microphone opens. The
  ⌨ button and its shortcut are about the round being asked, round 1 on a question.
- What the rounds share (how they listen and speak, the shortcut) is on a tab of its own, "Both
  rounds"; a round's tab holds what is its own.

### Consequences
- (+) An update never opens the microphone of who typed both rounds.
- (−) An Omnia from before this answers both rounds as round 1 is set.

## ADR-168: My films is part of Add a Film, and scenes not added wait on it (amends ADR-151)

**Date**: 2026-12-28
**Status**: Accepted

### Context
A learner closed *Add a film* before its last step and could not find the film: minutes of work were
thrown away, and nothing showed which films were in the collection.

### Decision
- `add_film/shelf/` reads the films from the notes themselves (`FilmShelf`, grouped by the Film field);
  nothing is stored. A film's picture is a still of a clip a third of the way in, made when the shelf
  opens and kept in memory.
- A press goes to the deck most of the film's cards are in, also from a review: it was asked for.
- Closing the window on scenes made puts the draft aside (`WaitingFilms`) with its clips, in this run of
  Anki only; closing the profile throws it away.
- A sample feature may bring a second button (`second_button`, `press_second`), drawn right after its
  first: Add a film, My films, Complete older scenes.

### Consequences
- (+) No setting, no file, nothing to migrate.
- (−) A draft does not outlive Anki: writing it down would need a format for a job's inner objects.

## ADR-169: A question that may be about a language is the model's to judge, never refused by the guard (amends ADR-146)

**Date:** 2026-12-29
**Status:** Accepted

### Context
"viable là gì" was refused in the Assistant's pane, and over a card the model answered that the note does
not mention the word (12 of 12 tries on a 26B model). The guard knew only longer ways to ask about a word, and
the prompt told the model what notes hold without saying that a word outside them is a question too.

### Decision
- **A word asked by itself** ("X là gì", "what is X", "define X") is a loose cue: the model's own knowledge is the
  whole answer unless something points at Omnia or Anki. After "what is" X is one word: a phrase is a topic.
- **A third strength, maybe**: a Vietnamese question with a foreign word in it, two words side by side, how to
  practise a skill. It is `BORDERLINE`, and so is what the guard was unsure of before: the guides are looked up, and
  own knowledge about a language is allowed beside them (`[OWN]`). The model refuses what is about neither.
- **The prompts say it**: any word or sentence is a question for the model, a word in no note is answered first, and
  in a mixed answer the word comes before the program.
- "là gì", "thế nào"… make a message Vietnamese however many foreign words it holds.
- Remembered card answers are asked again (`RememberedAnswers` version 3).

### Consequences
- (+) Off-topic questions are still refused: 90% and more of the set on this computer, the rest by the model.
- (−) A few off-topic questions with a foreign word in them now cost a model call.

## ADR-170: Each round may be answered over the card's audio, and what Omnia says meanwhile makes no sound (amends ADR-156)

**Date:** 2026-12-29
**Status:** Accepted

### Context
ADR-156 kept "Say a word to move on" for after the card's audio. With a long example on the back that is several
seconds of waiting, most needless where the items are typed: a keyboard hears nothing.

### Decision
- **One switch a round** (`done_over_audio`, `done2_over_audio`), per note type and card, off by default. New keys: the
  former `done_overlap` may still be stored as on by an older build, and stays ignored.
- **The usual order and time, muted.** While a round is answered over the card's audio, `BackSpeaker` does not play
  Omnia's clips: each takes its own length (`clip_ms`, read from the file's headers) in silence and ends as it would have.
  So the prompt is still waited for, and no other path had to learn a second flow. Its stop never stops the player, where
  only the card's audio is.
- **Typed, nothing is waited for**: the bar comes at once, and again for round 2 after the ✓ was seen; on speakers too.
- **Round 2 at once** where it is on there; where it is not, it waits for the audio, as after saying it again.
- **Moving on waits for the audio's end**, always: it is what the learner came to hear.
- **Said, headphones only**, as every listen over a sound (`AudioOverlap`); a line under the row says why not, unless the
  round is typed (`RoundOverlapLine`).

### Consequences
- (+) Off, nothing changes; saying it again keeps its own tick box and its own rules.
- (−) A clip of a format whose length is not read takes a second.

### Alternatives considered
- Skipping what Omnia would say: rejected, the learner asked for the same flow without the sound.
- Cutting the card's audio after the last right item: rejected, hearing the whole example is worth the wait.

## ADR-171: Auto types a round's items while the card is young (amends ADR-143, ADR-167)

**Date:** 2026-12-29
**Status:** Accepted

### Context
Typing teaches a new word's spelling; saying it is quicker and trains recall. The learner switched by hand, card by card.

### Decision
- A third value of `done_answer_by` / `done2_answer_by`, `auto`, this computer's like the other two. An older build reads
  it as Voice.
- **The number** (`done_typed_reviews`, `done2_typed_reviews`, 1 by default) is the last review that is typed, per note type
  and card. `anki_compat.card_reviews` counts from the end of learning: 0 while new or learning, 1 at the first review;
  relearning, filtered decks and reschedules by hand add none.
- **A switch in Auto** (the ⌨ button, its key) is for the review on screen and is stored nowhere, or one press would end Auto.
- **Typed is exact** (`DoneSetup.typed`, `same_spelling`): Answer match, sounds and other forms forgive a microphone and a
  speech model; a keyboard mishears nothing, and typing is there to learn the spelling. Case, spaces and final punctuation aside.
- The rows of how a round is answered moved to `cards/answer_way`.

### Consequences
- (+) Everything downstream asks `AnswerBy.keyboard(round)` as before.
- (−) One count of the card's reviews in the collection, once per card shown.

## ADR-172: Shortcuts holds the keys of a review: any key submits, and Anki's letters may be off (amends ADR-144)

**Date:** 2026-12-29
**Status:** Accepted

### Context
Typed Answers offered three keys by name. And a word typed before its box shows was a row of Anki shortcuts: "a" opens Add,
"b" the browser, "-" buries the card. Holding the typing keys (`hold_reviewer_typing_keys`) starts with the box, too late.

### Decision
- Typed Answers is renamed **Shortcuts**; its id, `answer_key`, is persisted and stays.
- **The submit key** (`submit_key`) is Qt's portable text, `""` for Anki's own; the three former names are read as it. The
  row is the shortcut control with two buttons (`off_label`: Default, and the key recorded). The recorder takes Tab.
  `page.press.page_press` says the key as a page hears it; Ctrl, ⌘ and Control are one there.
- **Letters off** (`letters_off`, off by default): `turn_off_letter_shortcuts` switches off the letter and punctuation
  `QShortcut`s of the main window, its own as well as the review's, while it reviews; the grading keys stay whatever they are.
  *2027-01-01:* only the letters Anki itself has (`Reviewer._shortcutKeys()` and the seven of `AnkiQt.setupKeys`); a letter only
  another add-on gave the window stays on. An add-on that takes over one of Anki's letters loses it too: nothing tells them apart.

### Consequences
- (+) An older build reads a key it does not know as Enter.
- (−) R, E and U are off with the rest; the guide names what to use instead.

## ADR-173: A scope keeps several named settings, one in use (amends ADR-098)

**Date:** 2026-12-29
**Status:** Accepted

### Context
A note type is studied in more than one way (answered aloud on the front; flipped by itself and said on the back). A scope of
`note_type_overrides` held one full copy, so changing the way meant setting every row again.

### Decision
- A scope may hold `saved`, a list of `{name, values}`, and `in_use`, a name (`NamedSettingsList`, pure). **`values` stays the
  only thing read**: using another copies it into `values`, after putting what was there back under its own name. The list's
  copy of the one in use may be behind and is never read. So no reader, writer or migration of a scope changed.
- Names are trimmed, unique within the scope whatever their case, up to 200 letters. A scope without a list shows one, "Settings 1".
- The switch (`enabled`) is the scope's, not a settings'. Each feature's list is its own; the same name in two is a habit, not a link.
- The Note types popover draws the list in place (`06-named-settings.js`, the `note-type` op's `named-…` actions, with Undo).

### Consequences
- (+) An older build keeps `saved` and `in_use` as unknown keys and reads the ones in use.
- (−) A setting added by a later build is filled in for `values` at startup only; another one gets it once it is used.

---

## ADR-174: What differs by card is a note type's own; only the machine and the keys are shared

**Date:** 2026-12-29
**Status:** Accepted

### Context
"Answer the items by" (voice or keyboard) was this computer's (`per_machine`), so choosing voice for one note type changed every
other one. A few rows of Auto Flip and Audio Speed were feature-wide for no reason but history. Round 1's switch sat on "Both
rounds", so it read as a switch for the two.

### Decision
- A setting that acts on the card on screen is `per_note_type`. Left feature-wide: keyboard shortcuts, the microphone and the headset
  (the machine's), statistics screens, and what is no card's.
- A switch made while reviewing (the ⌨ / 🎙 button) is stored where that card reads it: `NoteTypeSettings.with_values`, then
  `adopt` (or `rebase` for a card that reads the feature's own), so nothing restarts.
- The former machine value becomes the feature's once (`release_machine_keys`), then fills every stored scope (ADR-098).
- A section setting's tab offers it as a feature's pane does (`SectionTab.note_type_count`, `formHostOf`): Grading Status, whose
  grading order was in the same scopes already. Display Interval stays one for all, as the maintainer asked.
- Round 1's switch (`done_enabled`, same key) is on the Round 1 tab. A sub-tab may say `hides`: while its switch is off, one line
  stands for its rows.

### Consequences
- (+) Two decks studied side by side keep their own way of answering.
- (−) The choice syncs: a computer where one cannot speak needs a named settings of its own (ADR-173).

## ADR-175: The voice-activity model may hear a voice 8 dB under the Sensitivity's least level (amends ADR-149)

**Date:** 2026-12-30 · **Status:** accepted

**Context.** Under *AI*, a frame is voice when the model is sure of it and it reaches the Sensitivity's least level (-52 dBFS on
Medium). A headset's microphone gives the same word about 5 dB apart from one saying to the next: a word said again after a miss
was judged speech by the model (0.9 and more) and refused for its level, four times in one listen.

**Decision.** The least level under a model is `QUIET_DB` (8 dB) lower, for starting and for holding (`HYSTERESIS_DB` lower
still). Standard, Robust and AI's fallback keep theirs: there the level is all that tells a voice.

**Consequences.** Replayed over 120 recorded listens, 5 more start (4 hold words) and none is lost; over 60 recordings of a room
with no words, none more starts. A voice across the room is still kept out by the level that is left.

---

## ADR-176: Translation is a provider kind of its own, and a language model is one way to do it

**Date:** 2026-12-31 · **Status:** accepted

**Context.** The clippers translate a selection (`POST /translate`). Any language model can, but models made only for translation
exist and each wants its own published wording, and services such as DeepL are no language model at all. Sent through the `text`
kind, all three would end as special cases inside the feature.

**Decision.**
- `core/intelligence/providers/translate/`: `TranslationProvider.translate(text, target, source, instructions)` and
  `TRANSLATION_REGISTRY` (ADR-014), empty today. `LanguageModelTranslator` wraps any `LLMProvider`; how the model is asked is a
  `PromptStyle` picked by its id (general, Hunyuan MT, TranslateGemma), and the reply is cleaned of what models add.
- `AI_KINDS` gains `translate`. `ProviderHub.translator()` resolves the caller's pin, the feature's `translate` choice, then
  Omnia's default **text** model; a name in the registry builds that class, any other is a language model. No tab in AI settings.
- The general style fences the selection as data. The published wordings have no place for that; only Hy-MT2 and later have one for the learner's instructions.
- The source language is told by letters and common words, never by a second call; unsure is `""`.
- Phrase Check's answer cache became `core/intelligence/answers` and its languages `core/language/names`, for both features.
- `GET /features` serves `translate` only while the feature is on, unlike the older buttons.
- The provider layer holds seven subpackages, one per kind beside `hub`, `endpoints` and `infer`: pinned in `test_package_shape`.

**Consequences.**
- (+) A new translation service is one subclass and one registration.
- (−) A service with a key of its own will still need a settings section and a card in Keys; none exists yet.
- (−) TranslateGemma on a server that applies its chat template wants structured content, which is not sent.

## ADR-177: On Apple Silicon a take is recorded through Qt, not Anki's macOS helper

**Date:** 2027-01-01 · **Status:** accepted · amends ADR-045

**Context.** `MicRecorder` made Anki's own choice of recorder. On Apple Silicon that is `AVAudioRecorder`, started on the main
thread, and its start returns only once the microphone has given sound. A USB microphone that gave none for a while froze Anki for
15 s, twice, and the take failed. The stream that measures the sound (`LiveMicInput`) opens the same microphone without waiting.

**Decision.**
- On Apple Silicon every take goes through `_DeviceRecording`, as one from a chosen microphone already did. Elsewhere Anki's Qt
  recorder stays.
- `LiveMicInput` asks Qt for a 2 s buffer. With Qt's own 0.25 s, a main thread busy for 1 s lost 0.76 s of a take; with 2 s, none.

**Consequences.**
- (+) A microphone that gives nothing costs one answer, not the window.
- (−) A main thread busy for more than 2 s still loses sound, which the helper did not.

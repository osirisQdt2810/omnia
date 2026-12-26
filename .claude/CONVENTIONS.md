# Coding Conventions

This file defines coding standards for **Omnia** (a pluginized Anki add-on). All code must
comply. The `reviewer` agent uses this file as its rubric.

## How this file is organized

Three parts:
- **Part 1 — Universal Python Standards**: language-level, professional conventions that
  apply to any modern Python project (PEP 8, Google Python Style Guide, best practices).
- **Part 2 — Project-Specific Rules**: rules unique to *this* Anki add-on — the plugin
  model, the shared seams, vendoring, cross-platform, logic/glue separation.
- **Part 3 — Agent Working Principles**: how the agent should *work* (adapted from the
  karpathy guidelines): think before coding, simplicity first, surgical changes,
  goal-driven execution.

When standards conflict, Part 2 overrides Part 1, and both override personal preference.
Part 3 governs *behavior*, not code shape.

---

# PART 1 — Universal Python Standards

These define what professional Python looks like at companies like Google, Meta, Anthropic.

## Style Guide References
- **PEP 8** — https://peps.python.org/pep-0008/
- **Google Python Style Guide** — https://google.github.io/styleguide/pyguide.html
- **PEP 484 (type hints)**, **PEP 257 (docstrings)**, **PEP 604 (unions)**, **PEP 585 (generics)**

## Tooling (enforced automatically)

| Tool | Purpose | Config |
|---|---|---|
| Black | Code formatter | line length 88, target Python 3.13 |
| Ruff | Linter | rules: E, F, W, N, UP, B, SIM, RUF |
| isort | Import sorter | profile = "black" |
| mypy | Type checker | strict mode (manual / CI; not a commit gate yet) |
| pytest | Test runner | with `pytest-mock` |
| pre-commit | Git hooks | runs Black, Ruff, isort, hygiene on staged files |

Run checks locally before committing:
```bash
pre-commit run
pytest tests/ -vv
```

## Type Hints — Required
- **Mandatory** on all public function/method parameters and return values.
- Use `from __future__ import annotations` at the top of every file (keeps annotations as
  strings — cheap, import-safe, and avoids runtime evaluation surprises).
- Generic types: `list[str]` not `List[str]` (PEP 585).
- Unions: prefer `X | None` (PEP 604). `Optional[X]` is tolerated where it reads clearer.
- No bare `Any` without a comment explaining why.

```python
from __future__ import annotations

def accuracy_ratio(good: int, bad: int, missed: int) -> float:
    ...
```

## Naming

| Item | Convention | Example |
|---|---|---|
| Module | `snake_case` | `ease_pipeline.py` |
| Function/method | `snake_case` | `register_transformer` |
| Variable | `snake_case` | `card_id` |
| Class | `PascalCase` | `FeaturePlugin` |
| Constant | `UPPER_SNAKE_CASE` | `DEFAULT_THRESHOLD` |
| Private | prefix `_` | `_apply_ease` |
| Test file | `test_*.py` | `test_overdue_guard.py` |
| Test class | `Test*` (PascalCase) | `TestOverdueRule` |
| Test method | `test_*` | `test_forced_ease_when_overdue` |

## Docstrings (Google Style)
Required on every public function/method, every class, and every module (top-of-file).

**`Args:` / `Returns:` are optional when they add nothing to the typed signature.** A section
that says `card: The card.` for `card: Card` is a section that costs a reader time and gives
them nothing; delete it and keep the summary line. Write them whenever there IS something the
signature cannot carry: a unit, a range, a caller contract, what `None` means, which of two
plausible readings is the right one. 106 of this repo's 1375 docstrings are currently the
first kind (one summary line plus sections restating types) — that, and only that, is the
ceremony being cut here.

**Length is not the enemy, and a docstring longer than its function is not a smell.** This is
a deliberate rejection of ponytail's output rule ("if the explanation is longer than the code,
delete the explanation"), which the ladder in Part 3 otherwise adopts. Measured before
deciding: 4508 of this repo's docstring lines are prose rather than section boilerplate, and
the ones that have actually prevented regressions here are all longer than the code they sit
above — because what they record is *why the obvious version is wrong*, which is exactly the
thing a reader cannot recover from the code. Cut ceremony; never cut a reason.
```python
def forced_ease(card: Card, requested: int) -> int | None:
    """Return the ease an overdue card should be graded at.

    Args:
        card: The card being answered.
        requested: The ease the user/another feature requested (1-4).

    Returns:
        The forced ease (1 or 2), or None to leave ``requested`` unchanged.
    """
```

## Error Handling
- **No** bare `except:` / `except Exception:` without re-raising — catch specific types.
- **No** silent failures (`except: pass`).
- Log with context; re-raise after logging unless at a process/UI boundary.
- In Anki glue, surface failures to the user (a dialog / tooltip), never swallow silently.

## Imports
- isort order: stdlib → third-party → local (blank line between groups).
- No wildcard imports. Absolute imports preferred.
- **Lazy-import heavy or optional deps inside functions**, not at module top.

## Testing
- pytest only. File `test_<module>.py`. **Tests are grouped in `Test<Topic>` classes** —
  every test is a method `test_<behavior>_<condition>(self, …)`; **no bare module-level
  `def test_*` functions**. Module-level helpers/fixtures stay module-level (prefixed `_`).
- Coverage target ≥80% for new logic in `core/` and feature logic modules.
- Use `pytest.fixture` for setup (fixtures inject into methods normally).
- Anki is stubbed in `tests/conftest.py`; pure logic should be testable without it.
- **Provider functionality uses the contract pattern, not mock-only.** Default unit tests
  mock the HTTP/transport layer (inject a fake), but each provider's behaviour is also
  exercised against the REAL provider via an abstract base test class with two subclasses: a
  `Fake…` subclass that always runs (free, offline) and a real subclass marked
  `@pytest.mark.llm` (LLM) or `@pytest.mark.integration` (other live APIs) that builds the
  configured provider and **auto-skips when credentials are absent** (so CI stays green).
  Real creds come from an untracked override (`user_files/omnia.toml` or `OMNIA_TEST_CONFIG`),
  never the tracked bundled config. Run `-m "not llm and not integration"` to stay free.

## Code Organization
- Single Responsibility: 1 class = 1 clear purpose.
- Soft limits: function < 50 lines, class < 300 lines — split if larger.
- Constructor injection for dependencies — **no** global mutable state, no singletons
  (the one allowed singleton is the `PluginManager`, created once at add-on startup).

## Security
- **Never** hard-code secrets/API keys. Provider keys live in the config store.
- Validate input at boundaries (config values, `pycmd` payloads, note fields).
- **Never** log API keys, auth tokens, or PII.

## Comments
- Comments explain **why**, not **what**. No commented-out code (Git remembers).
- TODO format: `# TODO(username): description`.
- A **deliberate simplification with a known ceiling** is not a TODO and does not use that
  format. Mark it `# ponytail: <what it cannot do> -- <what to do when that day comes>`. A
  TODO is work someone forgot to finish; this is work someone decided not to do, with the
  decision and its limit recorded where the limit lives. `/ponytail-debt` harvests them into
  a ledger if the plugin is installed, but the convention stands without it.

## Git Commit
- Conventional Commits: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`.
- One commit = one logical change. Subject ≤72 chars, English, imperative.

## Convention Enforcement on Existing Code
"Touch it, fix it": bring lines you change up to standard; don't auto-format surrounding
unchanged lines. New files: full compliance. Pre-commit runs on **staged files only** —
never `black .` / `ruff check .` at the repo root.

---

# PART 2 — Project-Specific Rules (Omnia / Anki add-on)

## The plugin model (use it; don't bypass it)
- Every feature is a `FeaturePlugin` subclass in `src/omnia/plugins/<section>/<name>/`,
  registered with `@register("<id>")` from `core/registry.py`, and imported in
  `plugins/__init__.py` so the decorator runs at load time. A section's own setting is a
  `SectionSetting` and an always-on shared service a `SectionFacility` (`core/components/sections/`):
  components too, registered the same way, but never cards with a switch (ADR-063).
- A plugin implements `on_enable(ctx)` / `on_disable(ctx)` and must **fully tear down** on
  disable — remove its hooks, ease transformers, injected assets, and pycmd handlers. A
  user toggling a feature off at runtime must leave no trace behind.
- Plugins receive everything they need via the `PluginContext` (config, logger, the
  reviewer seams, providers). **No global state**, no reaching into `mw` for config.

## Use the shared seams — never patch Anki from a feature
- **Ease changes** (rewriting the graded ease) go through `core/reviewer/ease_pipeline`.
  Register an ordered transformer; never wrap `Reviewer._answerCard` from a feature.
- **Reviewer JS/CSS** goes through `core/reviewer/web_injector`. Register assets + a
  `pycmd` handler keyed `omnia:<plugin>:<op>`; never call `web.eval` ad-hoc from a feature.
- **LLM/TTS** goes through `core/intelligence/providers`. Features depend on `LLMProvider` /
  `TTSProvider` interfaces, never on a concrete SDK.
- **Config** goes through `ConfigRepository` (`ctx.config`), namespaced by plugin id. Never call
  `mw.addonManager.getConfig/writeConfig` directly from feature code.

## Object-Oriented Design (SOLID) — maximize classes with a real responsibility
- **Prefer a class** wherever there is a genuine responsibility, state, or >1 variant.
  Before writing a module-level function, ask: *should this be a method on a class?* Use a
  plain function ONLY for a genuinely stateless, single-purpose pure helper.
- **SRP**: one class = one reason to change. Split god-objects.
- **OCP/LSP**: model variants as a small ABC/Protocol + concrete implementations behind it
  (e.g. `LLMProvider`/`TTSProvider`, `HttpClient`, `TokenSource`). New variant = new subclass,
  no edits to existing ones. Subclasses must be substitutable for their base.
- **Template method** for shared-flow/variant-hook (e.g. `GeminiProvider` →
  `GeminiVertexProvider` overrides only `_endpoint`/`_headers`).
- **Strategy** for interchangeable behaviors selected at runtime (e.g. `TokenSource`
  strategies resolved from config).
- **ISP**: keep interfaces small — depend on the narrowest surface needed.
- **DIP**: inject collaborators through the constructor (e.g. providers receive an
  `HttpClient`; `TokenSource` receives http/signer/clock). Don't reach for module globals;
  this also makes tests inject fakes instead of monkeypatching.
- This is in tension with "simplicity first" (Part 3) — resolve it by earning each
  abstraction with a real need (state, a variant, or an injection seam), never speculatively.

## Package structure — nested packages by responsibility, never flat folders
The codebase grew by dropping one more module into the nearest folder, until folders held 10–16
sibling files (the old `smart_notes/integration/`, `providers/tts/`, `voice_answer/`, `sync/`…).
That is the shape to avoid. When you write or move code:
- **A package holds at most ~7 modules of its own.** Past that, split it into subpackages named
  after a responsibility (a noun: `generation/`, `graph/`, `tools/`, `transport/`, `ui/`), not
  after a file-type grab bag (`utils/`, `helpers/`, `misc/`).
- **`plugins/` mirrors the settings window's sections** (ADR-062, ADR-063): each direct child
  is a section package (`reviewing`, `grading`, `intelligence`, `editing`, `samples`,
  `progress`, `general`) whose `__init__.py` declares its `Section` with `@register_section`,
  and every component sits at `plugins/<section>/<plugin>/` under the section its `group`
  names (`tests/architecture/test_sections.py`). Grading's section settings sit under
  `plugins/grading/settings/`. Smart Notes sits in `plugins/intelligence/smart_notes` like any other
  plugin (ADR-078 moved the user-tool surface there). A plugin imports neither another plugin nor
  its own section package. `gui/` mirrors the same sections (`gui/<section>/<feature>/`), plus
  `gui/shell/` for the window, the shared `kit/`, guides, the Assistant and Sync.
- **A plugin's root holds exactly `__init__.py` and `config.py`** (ADR-077): `__init__.py` is the
  component + `@register` and nothing else (pinned by `test_plugin_init`; module-level constants
  that configure it may stay), `config.py` its settings model. Everything else lives in
  subpackages **named for what that plugin's code does** — `voice_answer/{listening, matching,
  feedback, panel, reviewer}`, `answer_grading/{scoring, stats}` — never a shared template
  (`domain/`, `integration/`, `ui/`, `logic`, `utils`, `helpers`, `misc`, `common` are banned
  names). A subpackage or module that loads without `aqt`/`anki` says so with a `Pure:` line in
  its docstring (`test_layering` checks it). Dialogs and web assets sit in `gui/<section>/<name>/`.
- **One primary public class per module**, the module named after it in snake_case
  (`thread_builder.py` → `ThreadBuilder`). Small value objects may sit beside the class that
  uses them.
- **One file per thing.** No `<x>.py` beside a `<x>_<suffix>.py` sibling: merge the sibling in
  (as a clearly separated section, under the module length limit), or, when the two are different
  responsibilities, give the sibling its own name.
- **Every implementation of an interface is its own subpackage, even a one-file one** (ADR-109).
  A package that defines an interface holds only its interface module (the abstract class and
  what it takes and gives back), named for its concept, not `contract.py` (ADR-110), its
  `registry.py` if it has one, and the modules its implementations share; each implementation is
  `<impl>/`, whose `__init__.py` exports the main class and whose modules (the class in one named
  for what it does, its private helpers) sit inside:
  `listening/activity/{activity,registry}.py` + `standard/`, `robust/`, `neural/`;
  `providers/tts/{provider,registry}.py` + `edge/`, `google_cloud/` and the other engines;
  `matching/strategies/{strategy,registry}.py` + `exact/`, `phrase/`, `tolerant/`, `word/`;
  `memory_stage/asking/forms/form.py` + `choice/`, `cue/`, `type/`;
  `note_maintenance/tasks/` one subpackage per task; `config/storage/` `files/` and
  `collection/`. Shared stages are sibling packages, not implementations. A subclass that other
  implementations build on (`native_runtimes/managed.py`'s `VenvRuntime`) is shared code and may
  stay beside the interface. Where ADR-039 froze a path (`smart_notes/engine/tools/base.py`), the
  interface keeps its name and the implementations sit in their own package (`smart_notes/toolbox/`,
  one subpackage per tool). A module is an interface module when it defines an abstract class
  (`ABC`, `ABCMeta`, an `@abstractmethod`, or an abstract method it inherits and leaves open:
  `tests/architecture/interfaces.py`); `base.py` only when no concept name fits.
  `tests/architecture/test_implementations.py` (R17) flags a module that subclasses a sibling
  module's abstract class.
- **Every package's `__init__.py` has a docstring** saying what the package is responsible for, and
  re-exports its public names; internals stay `_private`. Callers import from the package, not
  from deep internal modules. **A package with 5 or more own modules names each of them** in that
  docstring as an RST literal (`` ``stem`` ``, `` ``stem.py`` `` or `` ``stem.Class`` ``),
  so a module cannot join a crowded package without a line saying what it is for
  (`test_package_size.TestWidePackagesListTheirModules`).
- **The `core` root holds only the plugin framework** (`__init__`, `manager`, `plugin`,
  `registry`) **and six groups** (ADR-077): `components/` (sections, services, config, logs),
  `language/` (i18n, notes, guides), `system/` (anki_compat, concurrency, network,
  native_runtimes), `intelligence/` (providers, assistant, speech), `reviewer/`, `sync/`. Both
  sets are pinned in `tests/architecture/test_core_root.py`; changing either needs an ADR.
- **Names say what a module does, once.** No module or package name ends with a word its package
  path already says (`openai/audio.py`, not `openai/audio_router.py`); at most 2 siblings share a
  first or last word; no name shadows a stdlib module; a module under ~40 lines imported by only
  one sibling is merged into it. At most 6 subpackages per package (the pinned roots excepted) and
  at most 5 package levels below `omnia`, one sample's own code under
  `plugins/samples/sample/<name>/` one more (ADR-108), and an implementation folder one level
  below the folder holding its interface module (ADR-109, ADR-110; `test_names.py`,
  `test_package_shape.py`). An interface module may carry its package's concept word
  (`activity/activity.py`, `strategies/strategy.py`): it is the one module the name belongs to.
- **Shared code sits above per-item code, never beside it** (ADR-108): a folder `A/` holds one
  subpackage per item `A/B/`, `A/C/` and only the `A/x.py` modules every item shares. The
  Samples section: `plugins/samples/library/` manages samples (catalog, install, publishing),
  `plugins/samples/sample/*.py` is what every sample feature shares, and
  `plugins/samples/sample/<name>/` one sample's own features (`ielts/band_estimate`), and
  `plugins/samples/sample/shared_features/` the features two or more samples declare (a sample never
  imports another); `gui/samples/` mirrors it.
- **The package-size limit is enforced with no exceptions**: `OVER_LIMIT` in
  `tests/architecture/test_package_size.py` is empty (package layout v2 emptied it) and must stay
  so — split before you add the 8th module.
- **A module stays under 1000 lines** (`MAX_MODULE_LINES`, `tests/architecture/test_module_length.py`).
  `LONG_MODULES` is a shrink-only ratchet: a listed module may not grow past its ceiling, and
  its entry goes once it is back under the limit. It is empty now; a new entry needs its reason
  written beside it in the test, and "it is long" is not one. Help-content modules
  (words, not logic) are `CONTENT_MODULES`.
- **Splitting a module into a package keeps its import path**: `foo.py` becomes `foo/` with
  submodules, and `foo/__init__.py` re-exports the module's public names, so every importer of
  `foo` is unchanged. Private (`_name`) names are NOT re-exported: code and tests that need
  one import or patch it in the submodule that defines it (and a test patches a public name
  where it is looked up, which is the defining submodule unless the package calls through its
  own attribute, as `anki_compat` does). This is not a compatibility shim: the module path and
  the package path are the same path, and no old path survives a move — a module that moves
  elsewhere is `git mv`ed and its importers rewritten (`test_import_paths` catches a missed one).
- **Tests mirror the source tree** (`tests/plugins/<section>/<name>/<subpackage>/test_<module>.py`, …),
  not one flat `tests/<area>/` folder: every folder under `tests/core`, `tests/plugins` and
  `tests/gui` is a package at the same path under `src/omnia`, and `tests/scripts/` mirrors
  `scripts/` (`test_test_tree`).
- **Restructure before you add.** If a change would put an 8th module in a package, or give a
  class a second responsibility, do the split first as its own `refactor:` commit (or PR), then
  the feature.
- **Moves are mechanical:** `git mv`, update the imports, no compatibility re-export shims for
  internal modules (they have no outside importers; the user-tool surface below is the
  exception). What must never move or rename:
  - persisted or synced names (ADR-010): plugin ids, config keys and section names, `pycmd` op
    names, sample ids, sample feature ids (each is also its config section, card slot id and
    `pycmd` namespace), the `features` key of a sample's manifest, provider registry names;
  - the user-tool import surface (ADR-039): the one place where the add-on HAS outside
    importers. User tools, the tools inside samples and transfer bundles import those modules
    by path.

## One structure for the feature, its code and its interface
Who contains what is decided once and shows everywhere: in the packages, in the settings window, in
search and in the guides (ADR-158).
- **A contains B**: B's package is inside A's, and B is drawn inside A, set in one level, never beside it
  as an equal (IELTS and its four skills).
- **A and B are equals that share C**: C lives in the folder both share and is drawn once, in the common
  place, not inside either (Step-through: `sample/shared_features/`, the Features pane).
- **D belongs to A alone**: D is inside A's package and on A's page, never in the common place (Add a
  Film: `sample/movie_listening/`, Movie Listening's page).
- **A and B each run C in their own way** (settings and state of their own): each contains its own instance,
  drawn on its own page; only the code is shared, and there is no common place for it (Study Path: one path
  per course, ADR-128).
- **One place for a setting.** Another page that uses it shows its name and a button that opens that place,
  never a second form. For sample features `gui/samples/library/places.FeaturePlaces` decides the
  place from what the manifests declare: a new feature needs no list of its own. One that a second
  sample starts to use is drawn on the Features pane from then on; move its package to
  `shared_features/` in the same change.
- **A switch that is off hides what it contains**; children are set in one level per depth.
- **A deck is picked** from the learner's decks, never typed (`renders_as="deck"`).
- **A sample's page is about that sample**: no "for every note type" part on it.
- **A feature that changes place keeps every stored value**: the place is where it is drawn, never where it
  is stored (config section, `note_types` entry), and an entry the learner made for another note type stays
  listed at the new place.

## Coupling & cohesion (the design we protect)
- `plugins/*` → may import `core/*`. **`core/*` must NOT import `plugins/*`.** No
  circular deps. Seams are feature-agnostic.
- **Logic/glue separation:** put pure logic (accuracy math, overdue rule, provider HTTP,
  config validation) in modules that do **not** import `aqt`/`anki` at top level. The Anki
  glue is a thin shell around tested logic.

## Vendoring & cross-platform (macOS + Windows)
- Vendored deps go in the repo-root `vendor/universal/` (assembled next to the package at deploy) and must be **pure-Python, no compiled wheels**.
  If a dep needs a C extension, find a pure-Python alternative or call the REST API with
  stdlib/`requests`. Flag any binary dep in review.
- Use `pathlib`, not string path math. No `os.system`, no POSIX-only assumptions, no
  hard-coded `/tmp`. Don't assume `ffmpeg`/other binaries are on PATH.
- Target Python 3.13 (latest Anki's bundled interpreter); keep code 3.10+-compatible
  (Anki's minimum supported Python).

## Threading (never block the Qt main thread)
- Network/LLM/TTS/file-heavy work runs off the main thread via `QueryOp` / `mw.taskman`;
  results are applied back on the main thread (`mw.taskman.run_on_main` or the QueryOp
  success callback). Timers use `mw.progress.timer(..., repeat=False)`.

## Config schema
- `config.json` holds an `enabled` map (`{"<plugin_id>": bool}`) plus one nested object per
  plugin id for that plugin's settings. Provide sane defaults for everything.
- A plugin declares its options via `config_schema()` so the settings GUI can render them
  generically where practical.
- **Persisted models derive from `core/components/config/base.PersistedModel`** (`extra="allow"`); only
  never-stored payload models use `StrictModel`. Config lives in the *synced* collection, so a
  strict model turns a key written by a newer device into a `ValidationError` that
  `PluginManager` swallows — the feature then silently never enables. See ADR-010.
- **A dialog that rewrites a whole sub-map MUST read `ConfigRepository.raw_section()` and merge
  onto it — never rebuild the map from this build's registry.** `update_section` merges
  shallowly, so a rebuilt map DELETES every entry this version does not know about (a task, a
  note type, a provider added by a newer release, or one the user hand-wrote). Same rule for the
  values inside an entry: keep what you could not render, and keep what you could read but not
  parse. This cost four review rounds on `note_maintenance`; it will recur for the next
  map-shaped plugin.

## Interface language (i18n) — every user-visible string carries its Vietnamese
Omnia speaks ONE language at a time, English or Vietnamese: the synced `[ui] language`
(`core/language/i18n.UiLanguage`), switched by EN | VI beside Sync on the settings header. The EN / VI
buttons inside the guide window, the Sample Library and Memory Stages are mirrors of that one
setting (`UiLanguage(repo).choose(code)`), never settings of their own.

**Pairs live next to the code that shows them** — no catalog files, no keys:
- **`Text(en, vi)`** for anything defined at import time: class attributes (`description`,
  `usage`, `tooltip`), module tables, `Field(title=Text(...), description=Text(...))`, `Band`
  labels, `Bands.title`/`off_label`, `CategoryStyle.title`/`blurb`. A `Text` IS the English
  `str` (compare, hash, log, store and serialize it freely — all see English) and carries `.vi`.
- **`t(en, vi, **params)`** inside a function body — eager, the current language's half.
  Never at module or class level (the language is not known yet; the test refuses it).
- **`tr(value)`** at every render boundary — where a `Text` meets a widget, an HTML builder or a
  JSON payload for a page. **`message_of(exc)`** where a UI shows an exception (one raised with a
  `Text` logs English).
- **Whole sentences with `{placeholders}`**: `t("{on} of {total} on", "Bật {on}/{total}",
  on=n, total=m)`. Never an f-string inside a pair, never sentence fragments glued with `+`
  (`Text + str` is plain English and loses the Vietnamese).
- **Pass pairs and errors on as they are.** A placeholder takes a `Text` or the exception
  itself (`error=exc`, not `error=message_of(exc)`): each half is filled in its own language.
  Join pairs with `i18n.join("; ", parts)`, never `"; ".join` + `tr()` in pure modules; hand an
  error's message on with `text_of(exc)`. Only the code that SHOWS a string calls `tr()` — the
  same pair also reaches logs and clipper replies, which read its English.
- **Literal braces:** Python `t()` collapses `{{` to `{` only when params are passed (it then
  runs `format`); JS `t()` never does. Without params, write a single `{`.
- **Stored values never change.** A choice shown as words gets a label:
  `Field("semi_auto", choices=(...), choice_labels={"semi_auto": Text("Semi-auto", "Bán tự động")})`.
  A generic-form field always declares `title=Text(...)` (the humanised key has no Vietnamese).
- **Pages (JS):** every page builder wraps its script with `gui/shell/kit/assets.with_i18n(js)`, which
  defines the global `t(en, vi, params)` (`gui/shell/kit/web/i18n.js`) and bakes the language in when the
  page is built — a switch re-renders. Static template text carries `data-vi` (text; it REPLACES
  the element's content, so put it on the innermost element), `data-vi-html`, `data-vi-title`,
  `data-vi-placeholder`, `data-vi-aria-label`, `data-vi-alt`. Never name a local `t` in a
  bundle (it shadows the translator; the bundle lint's `id-denylist` refuses it).
- **Reviewer JS** gets its strings resolved by Python and passed as JSON (Voice Answer's
  `LABELS` pattern) — no English UI literal lives in reviewer JS.
- **Not translated:** anything sent to a model (prompts, auto-smart instructions), op names, CSS
  classes, config keys, pydantic validation text, provider HTTP error bodies, Anki's own dialogs,
  log lines, the word_lookup loopback responses. Long-form guides stay `README.vi.md` /
  `guide.vi.md` files and Memory Stages help stays `help/en.py` / `help/vi.py`.

**Vietnamese style:** natural and concise, written for a Vietnamese learner rather than word for
word (the register of `gui/reviewing/memory_stage/help/vi.py`). **Protected terms stay English verbatim**,
optionally glossed once in parentheses after the term — `Hard (khó)`: plugin names, provider and
model names, Omnia, Anki and its buttons and menus (Again, Hard, Good, Easy, Browse, Tools), note
type, card template, deck, field, FSRS, stability, retrievability, the Memory Stages answer
forms (choice, cue), and the brand/acronym list in
`tests/i18n/i18n_collect.PROTECTED_TERMS`. Keyboard shortcuts and `{placeholders}` are copied
exactly. A `→` path translates step by step: `Tools → Omnia → AI → Cài đặt`.

| English | Tiếng Việt | English | Tiếng Việt |
|---|---|---|---|
| Settings | Cài đặt | Details / Details → | Chi tiết / Chi tiết → |
| Configure… | Thiết lập… | How to use | Cách dùng |
| Save | Lưu | What it is | Đây là gì |
| Cancel | Hủy | What it does | Tác dụng |
| Close | Đóng | What it does on your cards | Tác dụng trên thẻ của bạn |
| Back | Quay lại | Example | Ví dụ |
| Open | Mở | Tips | Mẹo |
| Install | Cài | Terms | Thuật ngữ |
| Remove | Gỡ | Enabled / Disabled | Đang bật / Đang tắt |
| Delete | Xóa | On / Off | Bật / Tắt |
| Add | Thêm | Yes / No | Có / Không |
| Edit | Sửa | Language | Ngôn ngữ |
| Search | Tìm kiếm | Guide | Hướng dẫn |
| Apply | Áp dụng | Help | Trợ giúp |
| Reset | Đặt lại | Default | Mặc định |
| Refresh | Làm mới | Omnia’s default | Mặc định của Omnia |
| Copy | Sao chép | Loading… / Saving… | Đang tải… / Đang lưu… |
| Stop | Dừng | Saved | Đã lưu |
| Try again | Thử lại | Error | Lỗi |
| Preview | Xem trước | Status | Trạng thái |
| Sync | Đồng bộ | Why this matters / Show less | Vì sao nên quan tâm / Thu gọn |
| Settings | Cài đặt | Copied | Đã sao chép |
| Done | Xong | Running… | Đang chạy… |
| Generate | Tạo | Installing… / Not installed | Đang cài… / Chưa cài |
| Import | Nhập | Provider | Nhà cung cấp |
| (default) | (mặc định) | (not set) | (chưa đặt) |

Recurring words inside sentences: card → thẻ; note → note; review → ôn (a review → lượt ôn);
collection → bộ sưu tập; feature → tính năng; provider → nhà cung cấp; model → model; key / API
key → key / API key; interval → interval; computer → máy tính; see the Omnia log → xem log của
Omnia; see logs → xem log; image → ảnh; a TTS voice → giọng; overdue → quá hạn; measured →
đã đo; language model → model ngôn ngữ; "X failed" → "Không X được" (Không cài được). Category names: Reviewing → Ôn tập, Grading → Chấm điểm, AI → AI, Editing → Chỉnh sửa,
Samples & study → Mẫu & cách học, Progress → Tiến độ, General → Chung. The whole-string rows above
are enforced (`STANDARD_VI` in `tests/i18n/i18n_collect.py` is the machine copy — change both).

**Enforced by `tests/i18n/`:** `test_completeness` (no bare user-visible string outside the
areas listed in `tests/i18n/pending/*.txt`; a lane deletes its file in its last commit),
`test_glossary` (protected terms, placeholders, shortcuts, `→` paths, popover shape, the table
above, one Vietnamese per English). `python tests/i18n/i18n_collect.py [area|glob]` prints the
coverage of every area and the bare strings of one. **Opt out** of one line — a brand, a symbol,
a debug string — with `# i18n: keep` (Python), `// i18n: keep` (JS) or `<!-- i18n: keep -->`
(HTML), and say why when it is not obvious.

## Samples (`docs/samples/<id>/sample.md`)
- Bump a sample's manifest `version` whenever its note type, Smart Notes entry or tools change,
  so installed copies are offered **Update available**.
- **Every sample version bump adds a `changes` entry (EN + VI, learner-facing, ≤4 bullets)**:
  `{"version": "<the new version>", "en": [...], "vi": [...]}`, the two lists bullet for bullet.
  Say what the learner will notice on their cards, never how it was built. The sample's pane
  shows these before Update; `test_bundled_samples.TestEveryVersionSaysWhatChanged` fails a
  bump without one.
- **Card templates work fully without Omnia; Omnia only adds features.** A sample's cards must
  render and play (▶ buttons, quizzes, type-in, auto-advance) on Anki desktop with no add-on,
  AnkiDroid, AnkiMobile and AnkiWeb. Every `pycmd(` call sits behind `typeof pycmd ===
  "function"`, and no template depends on Omnia-injected JS; the sample template tests render
  each side with no `pycmd` and no Omnia script and fail otherwise.

## Logging
- Use the add-on logger from `core/components/logs`. Include the plugin id in messages.
- Never log secrets, auth tokens, raw note content beyond what's needed, or PII.

## When you discover a new project rule
1. Mention it in JOURNAL.md. 2. If significant, raise an ADR via `/adr`.
3. Once stable, add it here. Never add personal preference — only correctness/consistency.

---

# PART 3 — Agent Working Principles

Adapted from the *karpathy guidelines* (the karpathy agent guidelines). These govern
how the agent should work, not how code is shaped.

## 1. Think before coding
- State assumptions explicitly. If genuinely uncertain, ask — don't pick silently.
- If multiple interpretations exist, surface them. Push back when a simpler path exists.

## 2. Simplicity first

**The ladder.** Before writing code, stop at the first rung that holds. Adapted from
[ponytail](https://github.com/DietrichGebert/ponytail) (MIT), whose measured win came almost
entirely from rungs 2-5:

```
1. Does this need to exist?      -> no: skip it (YAGNI)
2. Already in this codebase?     -> reuse it, don't rewrite
3. Stdlib does it?               -> use it
4. Native platform feature?      -> use it (Anki/Qt/the browser already has it)
5. Vendored dependency does it?  -> use it
6. One line?                     -> one line
7. Only then: the minimum that works
```

Rung 2 is the one this repo cares about most: it *is* the four shared seams. A feature that
re-implements ease rewriting, JS injection, provider dispatch or config access has skipped
rung 2, and that is the single failure this architecture exists to prevent. Rung 4 in an Anki
add-on means Anki's own API and Qt's own widgets before anything hand-rolled.

The ladder runs **after** you understand the problem, not instead of it. Read the code the
change touches and trace the real flow before picking a rung — a small diff you do not
understand is laziness dressed up as efficiency.

Never on the chopping block, whatever rung you land on: understanding the problem, input
validation at trust boundaries, error handling that prevents data loss, security,
accessibility, cross-platform correctness, and anything the user explicitly asked to keep.

The ladder above is the whole adoption — it is text, and it belongs in this file where every
contributor and agent already reads it. Installing the ponytail PLUGIN is optional and adds
only its commands; `/ponytail-review` (over a diff) and `/ponytail-audit` (over the repo) are
worth having as on-demand checks. Run it at `off` or `lite`. Do **not** run `full` or `ultra`
here: those levels also enforce the output rule this repo rejects under *Docstrings*, and a
session-start hook cannot tell which of the two halves of ponytail you meant to adopt.

- The minimum code that solves the problem. No features beyond what was asked.
- No abstraction for single-use code; an abstraction is earned by ≥2 real call sites.
- No "flexibility"/config that wasn't requested. No error handling for impossible cases.
- Heuristic: "Would a senior engineer call this overcomplicated?" If yes, rewrite. If 200
  lines could be 50, rewrite. (This sits in tension with Part 2's seams — the seams *are*
  the earned abstractions here, justified by multiple features; do not invent new ones
  speculatively beyond them.)

## 3. Surgical changes
- Touch only what the task requires. Every changed line traces to the request.
- Don't "improve" adjacent code, comments, or formatting. Match existing style.
- Remove imports/vars/functions *your* change made unused; leave pre-existing dead code
  (mention it, don't delete it) unless asked.

## 4. Goal-driven execution
- Turn imperative tasks into verifiable goals:
  - "Add validation" → "write tests for invalid inputs, then make them pass".
  - "Fix the bug" → "write a test that reproduces it, then make it pass".
- For multi-step work, state a brief plan with a verification check per step, then loop
  until every check is green.

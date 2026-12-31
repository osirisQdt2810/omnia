# Recipes

Step-by-step recipes moved out of CLAUDE.md (read the one you need before starting).

## Adding a new feature plugin
1. Create `src/omnia/plugins/<section>/<name>/` under the settings section it belongs to
   (`reviewing`, `grading`, `intelligence`, `editing`, `samples`, `progress`, `general`), and
   set the class's `group` to that section's (a test keeps folder and `group` in step).
   Its root holds exactly two modules: `__init__.py`, ONLY its component, and `config.py`,
   its settings model (pinned by `tests/architecture/test_plugin_init.py`). Everything else
   goes in subpackages named for what the code does (`timing/`, `scoring/`, `overlay/`,
   `server/`), never `domain/`, `services/`, `integration/`, `ui/`, `logic`, `utils` or
   `helpers` (`test_names.py`); a subpackage of one module is fine. A package or module
   that loads without `aqt`/`anki` says so with a `Pure:` line in its docstring, which
   `test_layering.py` holds it to. A plugin never imports another plugin or its own
   section package.
   Its views (pane, dialog, `web/` assets) go in `src/omnia/gui/<section>/<name>/`, the
   same path under `gui/` (`tests/architecture/test_gui_tree.py`).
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
1. Subclass `SectionSetting` or `SectionFacility` (`core/components/sections/`) in
   `plugins/<section>/<name>/__init__.py` (settings sit under `plugins/<section>/settings/`,
   as Grading's do), and decorate it with `@register("<name>")`.
2. List its id in the section's `Section` — `settings` (in tab order) or `facilities` — the
   class declared with `@register_section` in `plugins/<section>/__init__.py`. A new section
   is a new `plugins/<section>/` package with its own `Section`.
3. Import it in `plugins/__init__.py` as for a feature. Other code reaches it with
   `PluginManager.component(id)`, never `plugins()` (which lists features only).

## Adding a new provider (LLM, TTS, STT or translation)
Four kinds, one registry mechanism. The steps below name LLM and TTS; STT is the same with
`STTProvider` and `@register_stt`. A **translation service** (DeepL, Google…; ADR-176) is one
`TranslationProvider` subclass (`core/intelligence/providers/translate/provider.py`) in
`translate/<name>/`, decorated `@register_translator("<name>")` under a name no LLM provider has, and
imported in `translate/__init__.py`: Translate's picker then offers it and the hub builds it, with no
change in the feature. A **language model** needs nothing: the hub wraps it. A family of models made
only for translation, with a wording of its own, is one `PromptStyle` subclass in
`translate/language_model/<family>/`, listed in `styles.py`.

1. Subclass `LLMProvider` (`core/intelligence/providers/llm/provider.py`) or `TTSProvider`
   (`core/intelligence/providers/tts/provider.py`) in a subpackage of its own beside the
   interface module, `core/intelligence/providers/<kind>/<name>/`: the class in a module inside
   (`api.py`, as `llm/gemini/` and `tts/google_cloud/` have it), exported by the package's
   `__init__.py`. Every implementation is a subpackage, even a one-file one.
2. Implement the abstract methods; keep network calls in pure modules (vendored HTTP lib
   or stdlib), no UI imports.
3. Register it — **one recipe, both kinds** (they share `ProviderRegistry`; ADR-014):
   - Implement `from_config(cls, config, http)` **on the class itself** — never inherit a
     parent's (that trap is why `GeminiVertexProvider` defines its own; a test pins it).
   - Decorate it `@register_llm("<name>")` / `@register_tts("<name>")` from the kind's
     `core/intelligence/providers/<kind>/registry.py`. Several names may share one class (the openai family).
   - Import the package in the kind's `__init__.py` so the decorator runs — the registry is
     empty until it does, and every generation then fails with "Unknown provider".
   - **TTS only:** declare `CURATED_VOICES` (so it shows in the voice pickers / Auto-detect map).
   - Add the matching `[llm.<name>]` / `[tts.<name>]` subsection to `LLMSettings`/`TTSSettings`
     and to `config/providers.example.toml` — a registered name with no settings field gets
     built with zero credentials (pinned by `test_provider_metadata`).
   - **LLM only:** add it to `LLM_PROVIDERS`/`_TEXT_MODELS` (`core/intelligence/providers/llm/__init__.py`)
     if it should appear in the picker, and to `KEY_CARD_SPECS` in
     `core/intelligence/providers/hub/views/accounts.py` or it gets no key-entry card in Settings.
4. Add tests with the HTTP layer mocked — never hit a real API in unit tests.

## Adding a Voice Answer matching strategy
How a short spoken answer is found in a transcript is pluggable
(`plugins/reviewing/voice_answer/matching/strategies/`):
1. Add one subpackage there, `strategies/<name>/`, with a `MatchStrategy` subclass in a module
   inside (`exact/exact_match.py`) that its `__init__.py` exports: a unique `id` (stored in the
   synced `match_strategy` setting, so never renamed), an EN/VI `label` and `help` (`Text`), and
   `match(request: MatchRequest) -> MatchResult`. Compare words with `self.scorer` and clean text
   with the shared `matching/tokens/` tools rather than your own.
2. Decorate it with `@register_strategy` and import the package in `strategies/__init__.py`.
3. The settings offer it at once; `tests/.../matching/strategies/test_strategy.py` runs it on the
   shared fixtures. Add its own tests at the mirrored path (`strategies/<name>/test_<module>.py`).

## Hiding a field on the back (`data-omnia-field`)
Voice Answer's "Hide" folds a note's item fields on the back while it waits for an item. It finds
them by marks Omnia writes itself (ADR-142); a template is never marked by hand:
1. `core/language/notes/template_marks/` works out the marked back (`TemplateMarks.marked`); marking
   a marked back gives the same back. `cards/item_marks/keeper.py` writes it, after a backup.
2. A shipped sample carries no mark. What hides with a field is its preset
   (`hide_with`, a list of block keys, in the field's table of `done_items`); a test checks that
   each key names a block of that card's back.
3. A field only a script draws cannot be reached. Its script may write `data-omnia-field="<field>"`
   on the element it draws: such a mark is the author's, and stays.

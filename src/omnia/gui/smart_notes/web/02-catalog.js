
  /**
   * Smart Notes config page — part 2 of 6 of the page IIFE.
   * Catalog helpers: which Provider names, Model ids, and TTS Voices to offer for a given
   * generation kind, read from the baked `window.__SN_CATALOG`. The Provider and Model/Voice
   * dropdowns are rebuilt from these whenever the kind or provider changes.
   */

  /**
   * Whether a generation kind speaks audio (uses the TTS provider + Voice picker).
   * @param {string} kind text | image | tts
   * @return {boolean}
   */
  function isTts(kind) {
    return kind === "tts";
  }

  /**
   * Replace the LLM half of the catalog — the provider list and the model ids per provider.
   *
   * The catalog is baked once, when the dialog opens, and the user can add and remove their
   * own endpoints while it is open. Whatever changed them sends the rebuilt half back.
   * @param {?Object} half {llm_providers, text_models, image_models}
   */
  function applyLlmCatalog(half) {
    if (!half) {
      return;
    }
    const keys = ["llm_providers", "image_providers", "text_models", "image_models"];
    keys.forEach(function (key) {
      if (half[key]) {
        CATALOG[key] = half[key];
      }
    });
  }

  /**
   * The provider names offered for a kind: TTS providers for sound, LLM providers otherwise.
   * @param {string} kind text | image | tts
   * @return {!Array<string>}
   */
  function providerNames(kind) {
    // image uses its own list (only providers that actually generate images — no openrouter,
    // which has no /images/generations endpoint); tts uses tts_providers; text uses llm.
    const names =
      kind === "image"
        ? CATALOG.image_providers
        : isTts(kind)
          ? CATALOG.tts_providers
          : CATALOG.llm_providers;
    return (names || []).slice();
  }

  /**
   * The curated model ids for a (kind, provider): image models for image, text models else.
   * @param {string} kind text | image | tts
   * @param {string} provider The selected provider.
   * @return {!Array<string>}
   */
  function modelValues(kind, provider) {
    const map = kind === "image" ? CATALOG.image_models : CATALOG.text_models;
    return map && map[provider] ? map[provider].slice() : [];
  }

  /**
   * The curated voices for a TTS provider.
   * @param {string} provider The selected TTS provider.
   * @return {!Array<!Object>} Entries of {voice, label, language, gender, model}.
   */
  function voiceEntries(provider) {
    return CATALOG.voices && CATALOG.voices[provider] ? CATALOG.voices[provider] : [];
  }

  /**
   * The "Random voice (<Language>)" choices a TTS provider offers a sound field.
   *
   * Built server-side from the provider's curated voices only, so each one lists exactly the
   * voices generation can pick from. Empty for "(inherit)": a random choice always names the
   * row's own provider.
   * @param {string} provider The selected TTS provider.
   * @return {!Array<!Object>} Entries of {value, lang, label, voices}.
   */
  function randomVoiceEntries(provider) {
    return (CATALOG.random_voices || {})[provider] || [];
  }

  /**
   * The languages offered in the sound-field Language picker.
   * @return {!Array<!Object>} Entries of {code, label} ("" code = auto-detect).
   */
  function languageOptions() {
    return (CATALOG.languages || []).slice();
  }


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
   * How a provider is named in a picker, as every other picker names it (`provider_labels`,
   * baked by Python: ProviderLabels): its own display name (`Gemini (Vertex)`), or an endpoint
   * by its label (ADR-073).
   * @param {string} kind text | image | tts
   * @param {string} name The provider id.
   * @return {string}
   */
  function providerLabel(kind, name) {
    const tags = (CATALOG.provider_labels || {})[isTts(kind) ? "tts" : "llm"] || {};
    return (tags[name] && tags[name].label) || name;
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
   * The TTS models a sound field's provider speaks with: the models its voices name (an
   * endpoint's are those of its voices fetched so far); none for a provider whose voices name
   * none (its one model, the provider's own).
   * @param {string} provider The selected TTS provider.
   * @return {!Array<string>}
   */
  function ttsModels(provider) {
    const found = [];
    voiceEntries(provider).forEach(function (v) {
      if (v.model && found.indexOf(v.model) < 0) { found.push(v.model); }
    });
    return found;
  }

  /**
   * The "Random voice (<Language>)" choices a TTS provider offers a sound field.
   *
   * Built by Python from the provider's curated voices, or from the voices an endpoint of the
   * learner's own listed last, so each one lists exactly the voices generation can pick from.
   * Empty for "(inherit)": a random choice always names the row's own provider.
   * @param {string} provider The selected TTS provider.
   * @param {string} model The row's model, "" when it names none.
   * @return {!Array<!Object>} Entries of {value, lang, label, model, voices}.
   */
  function randomVoiceEntries(provider, model) {
    return ((CATALOG.random_voices || {})[provider] || []).filter(function (r) {
      return !model || !r.model || r.model === model;
    });
  }

  /**
   * A saved random choice that remembers its voices ("random:vi:<id>|<id>", an endpoint's), as an
   * entry of its own: the server's list has changed since, or was not fetched on this computer.
   * @param {string} value The row's stored voice.
   * @return {?Object} An entry like randomVoiceEntries', or null for any other value.
   */
  function savedRandomVoice(value) {
    const found = /^random:([a-z]{2,3}):(.+)$/.exec(value);
    if (!found) {
      return null;
    }
    const voices = found[2].split("|");
    const known = (CATALOG.languages || []).find(function (l) {
      return l.code === found[1];
    });
    return {
      value: value,
      lang: found[1],
      label: t("Random voice ({language}), the {n} voices saved", "Giọng ngẫu nhiên ({language}), {n} giọng đã lưu", {
        language: known ? known.label : found[1],
        n: voices.length
      }),
      voices: voices
    };
  }

  /**
   * The languages offered in the sound-field Language picker.
   * @return {!Array<!Object>} Entries of {code, label} ("" code = auto-detect).
   */
  function languageOptions() {
    return (CATALOG.languages || []).slice();
  }

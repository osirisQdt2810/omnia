
  /**
   * AI settings page — part 2 of 6 of the page IIFE.
   * The Text / Image / Sound / Speech recognition panes: the central default picker, the
   * Auto-detect voice map, the usage table with the credit line, and the one-off test
   * playground (Speech recognition has only its default).
   */

  // The per-language Auto-detect voice map opens in its own popup (✕ / Done / backdrop close).
  function closeAutoVoices() {
    autovoicesModal.hidden = true;
  }
  autovoicesClose.addEventListener("click", closeAutoVoices);
  autovoicesDone.addEventListener("click", closeAutoVoices);
  autovoicesModal.addEventListener("click", function (e) {
    if (e.target === autovoicesModal) {
      closeAutoVoices();
    }
  });

  // --- Text / Image / Sound -------------------------------------------------------------
  // The merged models-in-use + usage tables (per kind), the OpenRouter credit line, and the
  // playground. Loaded once when the window opens (06-init.js).
  let acctModels = {text: [], image: [], sound: []};
  let acctDefaults = {
    text: {provider: "", model: "", mode: ""},
    image: {provider: "", model: "", mode: ""},
    sound: {provider: "", model: ""},
    stt: {provider: "", model: "", mode: ""}
  };
  // The sub-tabs that show a default picker: one per kind of AI work. Omnia's default for
  // each is what every feature reaches unless its own pane's Model section names another.
  const KIND_PANES = ["text", "image", "sound", "stt"];
  // A kind's default picked but not saved yet, by kind: {provider, model, mode}. A model belongs
  // to the provider it was picked for (and runs in the mode picked with it on an endpoint with
  // modes), so they are saved together, from the picker's Save bar, rather than one at a time.
  const acctDrafts = {};
  // Asked by the settings window before a language switch, which would draw this page anew from
  // what is stored (gui/shell/settings 06-embed): a default picked and not saved yet is lost then.
  window.omniaUnsaved = function () {
    return Object.keys(acctDrafts).length > 0;
  };
  let acctSubtab = "text";
  // Whether the credit line has been asked for in this window (06-init.js asks once).
  let creditLoaded = false;
  // The saved global Auto-detect map (lang -> "provider:voice"), cached from account_data. The
  // SOURCE OF TRUTH for generation; the catalog's auto_voice_options only populate the picker.
  let acctAutoVoices = {};
  // Keys subtab: lazily loaded provider credential cards.
  let keysLoaded = false;
  let keysData = [];
  // Each kind sub-tab has its OWN playground (input + last result) — switching tabs must not
  // carry one kind's prompt/result into another. Keyed by sub-tab name (text/image/sound).
  const pgState = {
    text: {input: "", result: null},
    image: {input: "", result: null},
    sound: {input: "", result: null}
  };

  /** Map a generation kind (text/image/tts) to its sub-tab name. */
  function kindToSub(kind) {
    return kind === "tts" ? "sound" : kind;
  }

  /** Stash the current playground prompt into the active kind's state (no-op on Keys). */
  function savePlayground() {
    if (pgState[acctSubtab]) {
      pgState[acctSubtab].input = acctInput.value;
    }
  }

  /** Restore the active kind's playground prompt + last result (clears on Keys). */
  function restorePlayground() {
    const st = pgState[acctSubtab];
    acctInput.value = st ? st.input : "";
    acctMsgEl.textContent = "";
    renderPlaygroundResult(st ? st.result : null);
  }

  /**
   * Receive the account_data response: cache the merged models + central defaults and render
   * the active kind pane.
   * @param {?Object} res {models: {text, image, sound}, defaults: {text, image, sound}}.
   */
  function renderAccount(res) {
    acctModels = (res && res.models) || {text: [], image: [], sound: []};
    if (res && res.defaults) {
      acctDefaults = res.defaults;
    }
    if (res && res.auto_voices) {
      acctAutoVoices = res.auto_voices;
    }
    renderAccountPane();
  }

  /** Render a kind sub-tab: the default-model picker, the Auto-detect editor (sound), the usage table. */
  function renderAccountPane() {
    renderDefaultPicker();
    renderAutoVoices();
    renderUsageTable();
  }

  /**
   * Render the global "Auto-detect voices" editor (sound subtab only): one row per language
   * mapping its detected language to a concrete provider·voice. The map is the source of truth
   * for generation; this editor only writes lang -> "provider:voice" via set_auto_voice. A
   * saved value not in the current options is preserved as a trailing "… (saved)" option so a
   * seed/refresh difference (or a value picked elsewhere) never silently drops the mapping.
   */
  function renderAutoVoices() {
    const isSound = acctSubtab === "sound";
    acctAutoVoicesEl.hidden = !isSound;
    acctAutoVoicesEl.innerHTML = "";
    if (!isSound) {
      return;
    }

    const head = document.createElement("div");
    head.className = "sn-acct-default-title";
    head.textContent = t(
      "Auto-detect voices — a sound whose voice is “Auto-detect” speaks in the detected language using the voice you map here.",
      "Giọng tự nhận diện — âm thanh có giọng là “Tự nhận diện” sẽ đọc theo ngôn ngữ nhận ra, bằng giọng bạn gán ở đây."
    );
    acctAutoVoicesEl.appendChild(head);

    // The section stays compact: one button to open the per-language map popup. (Refresh
    // voices lives in the Default-voice section above.)
    const configure = document.createElement("button");
    configure.type = "button";
    configure.className = "sn-btn sn-btn-magic";
    configure.textContent = t("Choose voices…", "Chọn giọng…");
    configure.addEventListener("click", openAutoVoices);
    acctAutoVoicesEl.appendChild(configure);
  }

  /** Open the per-language Auto-detect voice-map popup and render its rows. */
  function openAutoVoices() {
    renderAutoVoicesList();
    autovoicesModal.hidden = false;
  }

  /** Render one row per language (label + cross-provider voice select) into the popup list. */
  function renderAutoVoicesList() {
    autovoicesListEl.innerHTML = "";
    (CATALOG.languages || []).forEach(function (lang) {
      if (!lang.code) {
        return;
      }
      autovoicesListEl.appendChild(autoVoiceRow(lang));
    });
  }

  /**
   * Build one language's Auto-detect row: the language label + a select of its cross-provider
   * voice options (with a leading "(not set)" and the saved value preserved).
   * @param {!Object} lang {code, label}.
   * @return {!HTMLElement}
   */
  function autoVoiceRow(lang) {
    const opts = (CATALOG.auto_voice_options && CATALOG.auto_voice_options[lang.code]) || [];
    const options = [{value: "", label: t("(not set)", "(chưa đặt)")}].concat(opts);
    const wrap = labeledCell(lang.label);
    wrap.label.classList.add("sn-acct-autovoice-row");
    fillCellSelect(
      wrap.cell,
      "sn-acct-autovoice-sel",
      options,
      acctAutoVoices[lang.code] || "",
      function (value) {
        acctAutoVoices[lang.code] = value;
        send("set_auto_voice", {lang: lang.code, value: value}, function (res) {
          if (res && res.auto_voices) {
            acctAutoVoices = res.auto_voices;
          }
        });
      }
    );
    return wrap.label;
  }

  /**
   * Receive the refreshed voices (off-thread): merge the Auto-detect options AND the per-provider
   * voices into the catalog, then re-render the editor. NEVER touches the saved map — purely
   * additive to the pickers.
   * @param {?Object} res {auto_voice_options, voices} on success, {error} on failure.
   */
  window.__snVoicesRefreshed = function (res) {
    if (res && res.auto_voice_options) {
      CATALOG.auto_voice_options = res.auto_voice_options;
    }
    // Merge the refreshed per-provider voices so the Default/row voice pickers (voiceEntries →
    // CATALOG.voices) reflect them too, not just the Auto-detect dropdowns.
    if (res && res.voices) {
      CATALOG.voices = Object.assign({}, CATALOG.voices || {}, res.voices);
    }
    // Fetched once per page: a failure stays said in the voice list, and opening the list
    // again fetches it again.
    voicesFetch = res && res.error ? {error: res.error} : {done: true};
    if (acctSubtab === "sound") {
      renderDefaultPicker();
      if (!autovoicesModal.hidden) {
        renderAutoVoicesList();  // refresh the open popup's dropdowns
      }
    }
  };

  /**
   * The provider names a kind can be given: TTS engines for sound, speech-to-text engines for
   * stt, image-capable LLM providers for image, every LLM provider for text.
   * @param {string} kind text | image | sound | stt
   * @return {!Array<string>}
   */
  function kindProviders(kind) {
    if (kind === "stt") {
      return ((CATALOG.stt && CATALOG.stt.providers) || []).slice();
    }
    return providerNames(kind === "sound" ? "tts" : kind);
  }

  /**
   * The label + hint a provider of `kind` wears in a picker (baked by Python: ProviderLabels,
   * `provider_labels`, ADR-073); a provider it does not know shows its bare id.
   * @param {string} kind text | image | sound | stt
   * @param {string} name The provider id.
   * @return {{label: string, hint: string, endpoint: boolean}}
   */
  function providerTag(kind, name) {
    const family = kind === "sound" ? "tts" : kind === "stt" ? "stt" : "llm";
    const tags = (CATALOG.provider_labels || {})[family] || {};
    return tags[name] || {label: name, hint: "", endpoint: name.indexOf("custom:") === 0};
  }

  /**
   * The models a default picker offers for one provider of `kind`: the TTS models its voices
   * speak for sound (its one unnamed model, "(default)", when they name none), the speech
   * models for speech recognition, its curated and configured models for text and image. Led
   * by "(default)", the provider's own configured model, while that is what would be saved.
   * @param {string} kind text | image | sound | stt
   * @param {string} provider The provider id.
   * @param {boolean} ownDefault Whether to lead with "(default)".
   * @return {!Array<!Object>} Entries of {value, label}.
   */
  function kindModels(kind, provider, ownDefault) {
    const stt = CATALOG.stt || {};
    let models;
    if (kind === "sound") {
      const named = [];
      voiceEntries(provider).forEach(function (v) {
        if (v.model && named.indexOf(v.model) < 0) { named.push(v.model); }
      });
      // An endpoint's TTS models are its own to list (the picker asks it).
      if (provider.indexOf("custom:") === 0) {
        return [];
      }
      if (!named.length) {
        return [{value: "", label: t("(default)", "(mặc định)")}];
      }
      models = named.map(function (m) { return {value: m, label: m}; });
    } else if (kind === "stt") {
      // A cloud engine's curated models, or an endpoint's speech model (its card's, until the
      // endpoint answers itself) — every speech-to-text provider is reached over the network
      // now (ADR-071).
      const ids = (stt.offered || {})[provider] || (CATALOG.stt_endpoint_models || {})[provider] || [];
      models = ids.map(function (m) { return {value: m, label: m}; });
    } else {
      models = modelValues(kind, provider).map(function (m) {
        return {value: m, label: m};
      });
    }
    if (ownDefault && models.length) {
      models.unshift({value: "", label: t("(default)", "(mặc định)")});
    }
    return models;
  }

  /**
   * What `kind`'s default picker offers, as the shared model picker reads it: one ordered list
   * of providers, each wearing its label + hint, with its models (ADR-073). The user's own
   * endpoints come first (this computer's own ahead of the others), then the cloud providers by
   * name, as ModelSources orders them (core/intelligence/providers/hub/views/model_sources.py).
   * @param {string} kind text | image | sound | stt
   * @param {!Object} def The pair the picker shows: {provider, model}.
   * @return {{providers: !Array<!Object>, kind: string}}
   */
  function kindSources(kind, def) {
    const isEndpoint = function (name) { return name.indexOf("custom:") === 0; };
    const names = kindProviders(kind);
    const endpoints = names.filter(isEndpoint);
    const shipped = names.filter(function (n) { return !isEndpoint(n); }).sort();
    const providers = endpoints.concat(shipped).map(function (name) {
      const tag = providerTag(kind, name);
      // A provider just picked, with no model yet, keeps the one configured for it: the picker
      // says so rather than showing a model that would not be the one saved.
      const ownDefault = name !== def.provider || !def.model;
      const entry = {
        id: name, label: tag.label, hint: tag.hint || "",
        modes: !!tag.endpoint && !!tag.hint && tag.hint.indexOf("omnia-infer") === 0,
        models: kindModels(kind, name, ownDefault),
      };
      if (isEndpoint(name)) {
        // One of the learner's own endpoints: the control asks it for its models (and, for
        // sound, for the voices of the model chosen).
        entry.live = true;
      } else if (kind === "sound") {
        // Provider → Model → Voice: a cloud provider's voices, each with the model it speaks.
        entry.voices = voiceEntries(name).map(function (v) {
          return {value: v.voice, label: v.label, model: v.model || ""};
        });
        if (voicesFetch && !voicesFetch.done) {
          // The full voice list on its way, or why it did not come (opening it asks again).
          entry.status = voicesFetch;
        }
      }
      return entry;
    });
    const sources = {providers: providers, kind: kind === "sound" ? "tts" : kind};
    if (kind === "sound") {
      sources.auto_voice = autoVoiceSource();
    }
    return sources;
  }

  /**
   * Auto-detect as one of every model's voices (`model-source.js`'s `auto_voice`): offered
   * while the Auto-detect map gives a language a voice, named with those languages.
   * @return {!Object} {value, label, offered}
   */
  function autoVoiceSource() {
    const labels = CATALOG.model_source_labels || {};
    const langs = Object.keys(acctAutoVoices).filter(function (lang) {
      return String(acctAutoVoices[lang] || "").split(":")[0] !== "";
    }).sort();
    return {
      value: (CATALOG.auto_voice || {}).value || "",
      label: langs.length
        ? String(labels.voice_auto_langs || "").replace("{langs}", langs.join(", "))
        : labels.voice_auto || "",
      offered: langs.length > 0
    };
  }

  // The default picker on screen (the shared two-source control), for the playgrounds.
  let acctPicker = null;
  // The Sound tab's full voice list, fetched when the tab is first shown (no button asks for
  // it): null until then, {loading}, {error} or {done}.
  let voicesFetch = null;

  /** Fetch every provider's full voice list (edge_tts's, say) for the voice pickers. */
  function fetchVoices() {
    voicesFetch = {loading: true};
    send("refresh_voices", {}, null);
  }

  /**
   * The provider and model the open kind's default picker shows now, saved or not: what its
   * playground tests.
   * @return {{provider: string, model: string}}
   */
  function shownDefault() {
    if (acctPicker) {
      return acctPicker.value();
    }
    return acctDrafts[acctSubtab] || acctDefaults[acctSubtab] || {provider: "", model: ""};
  }

  /**
   * Render the central default-model picker for the active kind, in the shared model picker
   * (gui/shell/kit/web/model-source.js): Provider (the learner's own endpoints then the cloud
   * providers, each wearing its own name and hint, ADR-073), Model, Mode (CPU | GPU for an
   * omnia-infer endpoint, none for a cloud API) and, on the Sound tab, Voice (Provider → Model →
   * Voice for every provider); seeded from the cached defaults. Picking drafts the choice; the
   * Save bar persists Omnia's [llm]/[tts]/[stt] default — what every feature without a choice
   * of its own reaches. The Sound tab fetches the full voice list the first time it is shown.
   */
  function renderDefaultPicker() {
    if (KIND_PANES.indexOf(acctSubtab) < 0) {
      acctPicker = null;
      return;  // Keys / Local models: no default picker
    }
    const kind = acctSubtab;
    if (kind === "sound" && voicesFetch === null) {
      fetchVoices();
    }
    // What the picker shows: the unsaved pick, else what is saved.
    const def = acctDrafts[kind] || acctDefaults[kind] || {provider: "", model: ""};
    const isSound = kind === "sound";

    acctDefaultEl.innerHTML = "";
    const title = document.createElement("div");
    title.className = "sn-acct-default-title";
    title.textContent = isSound
      ? t(
          "Default voice — used for detect-language, ✨ Auto-prompt, ✦ Improve, and any field left on “(inherit)”.",
          "Giọng mặc định — dùng để nhận diện ngôn ngữ, cho ✨ Auto-prompt, ✦ Improve và mọi field để ở “(kế thừa)”."
        )
      : t(
          "Omnia’s default — used by every AI feature whose own Model section is left on “Omnia’s default”.",
          "Mặc định của Omnia — dùng cho mọi tính năng AI có mục Model riêng để ở “Mặc định của Omnia”."
        );
    acctDefaultEl.appendChild(title);

    const labels = Object.assign({}, CATALOG.model_source_labels || {});
    acctPicker = omniaModelSource(kindSources(kind, def), def, labels, function (value) {
      draftDefault(kind, value.provider, value.model, value.mode, value.voice);
    }, {refresh: fetchVoices});
    acctPicker.element.classList.add("sn-acct-default-row");
    acctDefaultEl.appendChild(acctPicker.element);
    if (acctDrafts[kind]) {
      acctDefaultEl.appendChild(defaultSaveBar(kind));
    }

  }

  /**
   * Build a labelled control wrapper: a <label> with a caption span + an inner cell the
   * caller fills (e.g. via fillCellSelect).
   * @param {string} text The caption.
   * @return {{label: !HTMLElement, cell: !HTMLElement}}
   */
  function labeledCell(text) {
    const label = document.createElement("label");
    label.className = "sn-acct-default-field";
    const span = document.createElement("span");
    span.className = "sn-acct-default-label";
    span.textContent = text;
    const cellDiv = document.createElement("div");
    label.appendChild(span);
    label.appendChild(cellDiv);
    return {label: label, cell: cellDiv};
  }

  /**
   * Pick a provider and model for `kind`'s default without saving it: the Save bar under the
   * picker saves the pair. A pick that puts back what is saved leaves nothing to save.
   * @param {string} kind text | image | sound | stt
   * @param {string} provider The provider picked.
   * @param {string} model The model picked ("" = the provider's own).
   * @param {string=} mode Where an endpoint runs it ("" or absent: not said).
   * @param {string=} voice Sound's voice of that model ("" or absent: the model's own).
   */
  function draftDefault(kind, provider, model, mode, voice) {
    if (isSaved(kind, provider, model, mode, voice)) {
      delete acctDrafts[kind];
    } else {
      acctDrafts[kind] = {provider: provider, model: model, mode: mode || "", voice: voice || ""};
    }
    renderDefaultPicker();
  }

  /**
   * @param {string} kind
   * @param {string} provider
   * @param {string} model
   * @param {string=} mode
   * @param {string=} voice
   * @return {boolean} Whether `provider`, `model`, `mode` and `voice` are what is saved for
   *     `kind`.
   */
  function isSaved(kind, provider, model, mode, voice) {
    const saved = acctDefaults[kind] || {provider: "", model: ""};
    return provider === (saved.provider || "") && model === (saved.model || "") &&
      (mode || "") === (saved.mode || "") && (voice || "") === (saved.voice || "");
  }

  /**
   * The Save bar under a default picker with an unsaved pick: what waits, Revert and Save.
   * @param {string} kind
   * @return {!HTMLElement}
   */
  function defaultSaveBar(kind) {
    const bar = document.createElement("div");
    bar.className = "sn-savebar";
    bar.setAttribute("role", "status");
    const text = document.createElement("span");
    text.className = "sn-savebar-text";
    text.textContent = t(
      "Not saved yet: a provider and its model are saved together.",
      "Chưa lưu: nhà cung cấp và model của nó được lưu cùng nhau."
    );
    const revert = document.createElement("button");
    revert.type = "button";
    revert.className = "sn-btn sn-savebar-revert";
    revert.textContent = t("Revert", "Hoàn lại");
    revert.addEventListener("click", function () {
      delete acctDrafts[kind];
      renderDefaultPicker();
    });
    const save = document.createElement("button");
    save.type = "button";
    save.className = "sn-btn sn-btn-primary sn-savebar-save";
    save.textContent = t("Save", "Lưu");
    save.addEventListener("click", function () {
      saveDefaultDraft(kind);
    });
    bar.appendChild(text);
    bar.appendChild(revert);
    bar.appendChild(save);
    return bar;
  }

  /**
   * Save `kind`'s unsaved provider and model, as one change.
   * @param {string} kind
   */
  function saveDefaultDraft(kind) {
    const draft = acctDrafts[kind];
    if (!draft) {
      return;
    }
    applyDefaultModel(kind, draft.provider, draft.model, draft.mode, draft.voice);
  }

  // Ctrl+S (⌘S on macOS) saves the open pane's unsaved default, as the Save bar does.
  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key || "").toLowerCase() === "s") {
      if (acctDrafts[acctSubtab]) {
        ev.preventDefault();
        saveDefaultDraft(acctSubtab);
      }
    }
  });

  /**
   * Persist a central default-model change and refresh the picker from the server's response
   * (the server recomputes both text & image since they share one LLM provider).
   * @param {string} kind text | image | sound | stt
   * @param {string} provider The chosen provider.
   * @param {string} model The chosen model ("" = keep the provider's stored model).
   * @param {string=} mode Where an endpoint runs it ("" or absent: not said).
   * @param {string=} voice Sound's voice of that model ("" or absent: the model's own).
   */
  function applyDefaultModel(kind, provider, model, mode, voice) {
    const choice = {kind: kind, provider: provider, model: model};
    if (mode) {
      choice.mode = mode;
    }
    if (voice) {
      choice.voice = voice;
    }
    send(
      "set_default_model",
      choice,
      function (res) {
        if (res && res.defaults) {
          acctDefaults = res.defaults;
        }
        if (!res || res.error) {
          // Refused: the pick stays on screen, unsaved, with the reason.
          acctMsgEl.className = "sn-msg sn-err";
          acctMsgEl.textContent = (res && res.error) ||
            t("Not saved — see the Omnia log.", "Chưa lưu — xem log của Omnia.");
        } else {
          delete acctDrafts[kind];
          // Text and image share one provider, so this save may have saved the other's pick.
          Object.keys(acctDrafts).forEach(function (other) {
            const draft = acctDrafts[other];
            if (isSaved(other, draft.provider, draft.model, draft.mode, draft.voice)) {
              delete acctDrafts[other];
            }
          });
          refreshAfterDefaultChange(kind);
        }
        renderDefaultPicker();
      }
    );
  }

  /**
   * A new default was saved: the usage tables list it and, for the language models, the credit
   * line is for it and the Keys card that is "active" moved. Each is asked again rather than
   * patched here.
   * @param {string} kind text | image | sound | stt
   */
  function refreshAfterDefaultChange(kind) {
    send("account_data", {}, renderAccount);
    if (kind === "text" || kind === "image") {
      keysLoaded = false;
      creditLoaded = true;
      send("account_credit", {}, null);
    }
  }

  /** Render the usage table for the active sub-tab (kind) from the cached models. */
  function renderUsageTable() {
    const rows = acctModels[acctSubtab] || [];
    if (!rows.length) {
      acctUsageEl.innerHTML =
        '<div class="sn-acct-empty">' +
        esc(t("No models in use for this kind yet.", "Loại này chưa dùng model nào.")) +
        "</div>";
      return;
    }
    const isSound = acctSubtab === "sound";
    const isText = acctSubtab === "text";
    let html =
      // The shared data table (gui/shell/kit/web/tokens.css): a figure column's header wears the class its
      // cells do, so the header sits over its figures.
      '<table class="omnia-table sn-usage"><thead><tr>' +
      "<th>" + esc(t("Provider", "Nhà cung cấp")) + "</th>" +
      "<th>" + esc(t("Model", "Model")) + "</th>" +
      (isSound ? "<th>" + esc(t("Voice", "Giọng")) + "</th>" : "") +
      '<th class="omnia-num">' + esc(t("Calls", "Lượt gọi")) + "</th>" +
      '<th class="omnia-num">' + esc(t("In", "Vào")) + "</th>" +
      '<th class="omnia-num">' + esc(t("Out", "Ra")) + "</th>" +
      '<th class="omnia-fit">' + esc(t("Last", "Gần nhất")) + "</th>" +
      "</tr></thead><tbody>";
    rows.forEach(function (r) {
      html +=
        "<tr><td>" +
        breakable(r.label || r.provider) +
        "</td><td>" +
        breakable(modelName(r.model)) +
        "</td>" +
        (isSound ? "<td>" + breakable(modelName(r.voice || "(default)")) + "</td>" : "") +
        '<td class="omnia-num">' +
        figure(r.calls) +
        '</td><td class="omnia-num">' +
        amount(r.in_tokens, r.in_chars) +
        '</td><td class="omnia-num">' +
        // What a picture or a sound gave back is a file: its size, not a count of characters.
        (isText ? amount(r.out_tokens, r.out_chars) : fileSize(r.out_chars)) +
        "</td>" + lastCell(r.last_used_ts) + "</tr>";
    });
    acctUsageEl.innerHTML = html + "</tbody></table>";
  }

  /**
   * A model or a voice as the table shows it: "(default)" is part of the row's key, so it is
   * translated only here, and a provider with no model to name shows "—".
   * @param {string} name
   * @return {string}
   */
  function modelName(name) {
    return name === "(default)" ? t("(default)", "(mặc định)") : name || "—";
  }

  /**
   * A name as HTML that breaks after its separators and between its CamelCase words first:
   * "en-US-Andrew|Multilingual|Neural" rather than mid-word, where the column is narrow.
   * @param {string} name
   * @return {string}
   */
  function breakable(name) {
    return String(name).split(/(?<=[-_./:])|(?<=[a-z])(?=[A-Z])/).map(esc).join("<wbr>");
  }

  /**
   * A number in the page's language, its thousands separated: 27,076,907 (27.076.907).
   * @param {?number} value
   * @param {number=} digits Decimals at most (none by default).
   * @return {string}
   */
  function figure(value, digits) {
    return (value || 0).toLocaleString(
      t("en-US", "vi-VN"), // i18n: keep (locale tags)
      {maximumFractionDigits: digits || 0}
    );
  }

  /**
   * Format a usage amount: exact tokens when the provider reported them, else the characters
   * sent or received (a text-to-speech service reports no tokens).
   * @param {?number} tokens Exact token count (0/absent → fall back to chars).
   * @param {?number} chars Character count.
   * @return {string}
   */
  function amount(tokens, chars) {
    if (tokens) {
      return t("{n} tok", "{n} token", {n: figure(tokens)});
    }
    return chars ? t("{n} ch", "{n} ký\u00a0tự", {n: figure(chars)}) : "0";
  }

  /**
   * A size in bytes as KB, MB or GB, of 1000 as macOS and disk makers count them.
   * @param {?number} bytes
   * @return {string}
   */
  function fileSize(bytes) {
    if (!bytes) {
      return "0";
    }
    const units = ["KB", "MB", "GB"]; // i18n: keep (units)
    let size = bytes / 1000;
    let unit = 0;
    // 999.95 is shown as 1,000.0: it belongs to the next unit.
    while (size >= 999.95 && unit < units.length - 1) {
      size /= 1000;
      unit += 1;
    }
    return figure(Math.max(size, 0.1), 1) + "\u00a0" + units[unit];
  }

  /**
   * The "Last" cell: the day of a unix timestamp (seconds), its time in the title, "—" when
   * never used. In Omnia's language, not the system's: a Vietnamese page says "6/12/2026".
   * @param {?number} ts Epoch seconds, or null.
   * @return {string} The cell's HTML.
   */
  function lastCell(ts) {
    if (!ts) {
      return '<td class="omnia-fit">—</td>';
    }
    const when = new Date(ts * 1000);
    const locale = t("en-US", "vi-VN"); // i18n: keep (locale tags)
    return '<td class="omnia-fit" title="' + esc(when.toLocaleString(locale)) + '">' +
      esc(when.toLocaleDateString(locale)) + "</td>";
  }

  /**
   * Receive the OpenRouter credit (off-thread). Shows remaining/total or hides on error.
   * @param {?Object} res {remaining, total, used} or {error}.
   */
  window.__snCreditResult = function (res) {
    if (res && typeof res.remaining === "number") {
      acctCreditEl.className = "sn-acct-credit sn-acct-credit-ok";
      acctCreditEl.textContent = t(
        "OpenRouter credit: {remaining} remaining of {total} (used {used}).",
        "Credit OpenRouter: còn {remaining} trên {total} (đã dùng {used}).",
        {
          remaining: res.remaining.toFixed(2),
          total: (res.total || 0).toFixed(2),
          used: (res.used || 0).toFixed(2),
        }
      );
      return;
    }
    // No fetchable balance — show the honest per-provider note (not a blank line).
    acctCreditEl.className = "sn-acct-credit";
    acctCreditEl.textContent = (res && (res.note || res.error)) || "";
  };

  // Playground: run the active kind's provider once with the typed input.
  acctRunBtn.addEventListener("click", function () {
    const input = acctInput.value;
    if (!input.trim()) {
      acctMsgEl.className = "sn-msg sn-err";
      acctMsgEl.textContent = t("Type something to test first.", "Hãy nhập gì đó để chạy thử.");
      return;
    }
    savePlayground();  // keep this kind's prompt
    acctRunBtn.disabled = true;
    acctMsgEl.className = "sn-msg";
    acctMsgEl.innerHTML = '<span class="sn-spin"></span>' + esc(t("Running…", "Đang chạy…"));
    acctOutEl.className = "sn-acct-out";
    acctOutEl.innerHTML = "";
    // The engine dispatches on the generation kind, where sound is "tts".
    const kind = acctSubtab === "sound" ? "tts" : acctSubtab;
    // Test exactly what the picker shows (its first option may not be a saved default yet),
    // not the stored config.
    const shown = shownDefault();
    send(
      "account_test",
      {
        kind: kind,
        input: input,
        provider: shown.provider,
        model: shown.model,
        voice: shown.voice || "",
      },
      null
    );
  });

  /**
   * Receive an account-test result (off-thread): render it + remember it for its kind's tab.
   * @param {?Object} res {kind, text|image|message} on success, {kind, error} on failure.
   */
  window.__snAccountTestResult = function (res) {
    acctRunBtn.disabled = false;
    acctMsgEl.textContent = "";
    renderPlaygroundResult(res);
    if (res && res.kind) {
      pgState[kindToSub(res.kind)].result = res;
    }
    // The run was recorded: the usage table counts it now, not after the window reopens.
    send("account_data", {}, renderAccount);
  };

  /**
   * Render a playground result into the output area: text HTML, the generated image, or a
   * sound line with a "Play again" button. Null clears it.
   * @param {?Object} res The result payload (or null to clear).
   */
  function renderPlaygroundResult(res) {
    if (!res) {
      acctOutEl.className = "sn-acct-out";
      acctOutEl.innerHTML = "";
      return;
    }
    if (res.error) {
      acctOutEl.className = "sn-acct-out sn-err";
      acctOutEl.textContent = res.error;
      return;
    }
    acctOutEl.className = "sn-acct-out";
    acctOutEl.innerHTML = "";
    if (res.kind === "text") {
      acctOutEl.textContent = res.text || t("(empty result)", "(kết quả trống)"); // model output as TEXT (XSS guard)
    } else if (res.kind === "image") {
      // A generated image can be several MB and would overflow the dialog if rendered inline —
      // show a line + a Preview button that opens the borderless full-screen lightbox.
      acctOutEl.appendChild(imageResultNode(res));
    } else if (res.kind === "tts") {
      const line = document.createElement("div");
      line.textContent = "🔊 " + (res.message || t("Audio played.", "Đã phát âm thanh."));
      acctOutEl.appendChild(line);
      if (res.can_replay) {
        const replay = document.createElement("button");
        replay.type = "button";
        replay.className = "sn-btn sn-acct-replay";
        replay.textContent = t("🔊 Play again", "🔊 Phát lại");
        replay.addEventListener("click", function () {
          send("replay_audio", {}, null);
        });
        acctOutEl.appendChild(replay);
      }
    }
  }

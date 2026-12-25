  /**
   * AI settings page — an omnia-infer's model rows on an endpoint's card in 🔑 Keys (after
   * 04-model-library; 03-keys draws the card). THE place models are installed and removed.
   *
   * An omnia-infer 0.8 server says what it can run (GET /admin/models with its machine): per
   * kind (text, image, speech, sound, sentence embedding, text in pictures, voice activity) and per mode, every
   * model it supports,
   * each "Installed · 2.5 GB" or, for one not installed yet, "⬇ Download · 1.6 GB" (its runtime,
   * when missing, and its weights as one size; an ⓘ gives the parts), and whether it is loaded
   * now. Each model row of the card is a model list (`OmniaModelList`, a family's sizes grouped)
   * beside CPU | GPU (ADR-067); the unit installed is a model in the row's mode:
   *
   * - a key the server lets manage models (`can_manage`; this computer's omnia-infer always
   *   has one) lists every supported model, each with ONE button: [Download] on one not
   *   installed (it prepares the runtime when missing, then fetches the weights: one bar under
   *   the row, with Cancel; once done the model is the row's), [Remove] on an installed one
   *   (after a confirm saying what it frees and what stays, and, when the model leaves every
   *   mode, every place that uses it, each falling back to Omnia's default or to nothing).
   *   Picking an installed one is the card's like any field: Save writes the row's model and
   *   its mode;
   * - a key that may only use the server lists what is installed there, and installs or
   *   removes nothing.
   *
   * A sounds model (the Pronunciation check's Sounds mode, ADR-101) is listed in the Speech row
   * to be downloaded and removed, never picked: it cannot write words. A mode the server cannot
   * run is disabled with its reason. A server that is not an omnia-infer keeps the card's plain
   * lists, with no mode. The GPU row's Stop follows what is LOADED on the server's GPU now.
   */

  // The poll of each endpoint's downloads, by provider id.
  const setupTimers = {};
  // The endpoints whose downloads this page follows (started here, or found running): only
  // their end is said and redrawn, so a download that ended before the card opened is not
  // "done" again.
  const setupFollowing = {};
  // The rows a download or a removal locks, by provider id: {kind: true} for the rows being
  // downloaded (every other row stays usable: the server runs downloads side by side), or
  // {"*": true} while a removal runs (it may change every row).
  const setupRows = {};
  // The downloads Cancel was pressed on: their rows are usable at once, whatever the server
  // still says while it stops them.
  const cancelledJobs = {};
  // What to say under an endpoint's rows once they are drawn again.
  const setupSaid = {};
  // The Remove waiting for its confirm's words, by provider id: {model, mode, name}.
  const removeAsked = {};
  // Polls in a row that could not reach the server, by provider id (a download is followed
  // through a few of them, more slowly, before the card gives up on it).
  const setupMisses = {};
  const SETUP_MISSES_MAX = 5;
  // When each card last asked its server what it can run, by provider id: an opened list asks
  // again only CAPS_GAP after that (the same gap the shared model picker keeps).
  const capsAskedAt = {};
  const CAPS_GAP = 2000;
  // The cards asking again with their unsaved picks kept (see refreshEndpointCapabilities).
  const capsKeepPicks = {};
  // The two modes, CPU first: CPU always works.
  const MODES = ["cpu", "gpu"];
  // A row's model field → the card field its mode is saved in.
  const MODE_FIELDS = {text_model: "text_mode", image_model: "image_mode", stt_model: "stt_mode",
    tts_model: "tts_mode", embedding_model: "embedding_mode", ocr_model: "ocr_mode",
    vad_model: "vad_mode"};

  /**
   * The block under an endpoint card's model rows: what a download or a removal said, and
   * what the server says (why a list has no Download, a mode it cannot run).
   * @return {!HTMLElement}
   */
  function servingBlock() {
    const block = document.createElement("div");
    block.className = "sn-key-serving";
    block.hidden = true;
    const job = document.createElement("div");
    job.className = "sn-key-setup";
    const notes = document.createElement("div");
    notes.className = "sn-key-mode-line sn-key-serving-notes";
    block.appendChild(job);
    block.appendChild(notes);
    return block;
  }

  /**
   * The CPU | GPU control of a model row, empty and hidden until the server says it has modes.
   * @return {!HTMLElement}
   */
  function rowModeControl() {
    const seg = document.createElement("span");
    seg.className = "sn-seg sn-key-row-mode";
    seg.setAttribute("role", "group");
    seg.setAttribute("aria-label", t("Mode", "Chế độ"));
    seg.hidden = true;
    return seg;
  }

  /**
   * The endpoint card of `provider` on the page, or null.
   * @param {string} provider The card's provider id.
   * @return {?HTMLElement}
   */
  function endpointCard(provider) {
    return Array.prototype.filter.call(
      document.querySelectorAll(".sn-key-card"),
      function (card) { return card.dataset.provider === provider; })[0] || null;
  }

  /**
   * What the card holds now for the server's address and key (saved or not).
   * @param {!HTMLElement} el The card element.
   * @return {!Object} {base_url, api_key}.
   */
  function endpointAccess(el) {
    const value = function (key) {
      const input = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      return input ? input.value.trim() : "";
    };
    return {base_url: value("base_url"), api_key: value("api_key")};
  }

  /**
   * Ask the card's server what it can run (the reply arrives in __snEndpointCapabilities).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {boolean} auto Whether the card just rendered (gives up fast, starts nothing).
   */
  function loadEndpointCapabilities(provider, el, auto) {
    const data = endpointAccess(el);
    data.provider = provider;
    data.auto = !!auto;
    capsAskedAt[provider] = Date.now();
    send("endpoint_capabilities", data, null);
  }

  /**
   * Ask a card's server again what it can run, keeping each row's mode: one of its lists
   * opened (not within CAPS_GAP of its last ask). Never while a download runs on it (the end
   * reads the server again anyway), and never starting the server (`auto`).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   */
  function refreshEndpointCapabilities(provider, el) {
    if (!el._caps || setupFollowing[provider] || setupTimers[provider]) {
      return;
    }
    if (Date.now() - (capsAskedAt[provider] || 0) < CAPS_GAP) {
      return;
    }
    capsKeepPicks[provider] = true;
    loadEndpointCapabilities(provider, el, true);
  }

  /**
   * "Try again", beside why the server could not be read: asks it again (and starts this
   * computer's omnia-infer if it may).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @return {!HTMLElement}
   */
  function retryCapabilitiesLink(provider, el) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-key-mode-retry";
    btn.textContent = t("Try again", "Thử lại");
    btn.addEventListener("click", function () {
      btn.disabled = true;
      loadEndpointCapabilities(provider, el, false);
    });
    return btn;
  }

  /**
   * A muted (or error) line under the rows.
   * @param {string} text Plain text.
   * @param {boolean=} isErr Whether it is an error.
   * @return {!HTMLElement}
   */
  function modeNote(text, isErr) {
    const note = document.createElement("span");
    note.className = "sn-key-models-note sn-key-mode-note" + (isErr ? " sn-err" : "");
    note.textContent = text;
    return note;
  }

  /**
   * Receive what an endpoint's server can run, and draw its model rows from it.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The catalog payload | {unsupported} | {not_running} | {error}.
   */
  window.__snEndpointCapabilities = function (provider, res) {
    const el = endpointCard(provider);
    const block = el && el.querySelector(".sn-key-serving");
    if (!block) {
      return;
    }
    const job = block.querySelector(".sn-key-setup");
    const notes = block.querySelector(".sn-key-serving-notes");
    job.innerHTML = "";
    notes.innerHTML = "";
    res = res || {};
    if (res.unsupported) {
      // Not an omnia-infer: the rows stay its plain lists, with no mode and no GPU state.
      block.hidden = true;
      el._caps = null;
      catalogRows(el).forEach(function (select) { plainRow(el, select); });
      gpuRowFollows(el, null);
      delete setupSaid[provider];
      return;
    }
    block.hidden = false;
    if (res.not_running || res.error) {
      if (setupSaid[provider]) {
        // A download's or a removal's result is said once, even when the server is down now.
        notes.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
        delete setupSaid[provider];
      }
      const line = document.createElement("div");
      line.className = "sn-key-mode-line";
      line.appendChild(modeNote(res.error || t(
        "omnia-infer is not running yet: it starts with its first request, or press Try again to start it now.",
        "omnia-infer chưa chạy: nó sẽ chạy khi có yêu cầu đầu tiên, hoặc bấm Thử lại để chạy ngay."), !!res.error));
      if (!res.too_old) {
        line.appendChild(retryCapabilitiesLink(provider, el));
      }
      notes.appendChild(line);
      return;
    }
    el._caps = res;
    const keep = !!capsKeepPicks[provider];
    delete capsKeepPicks[provider];
    drawServerRows(provider, el, res, keep);
    gpuRowFollows(el, res);
    if (setupSaid[provider]) {
      job.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
      delete setupSaid[provider];
    }
    // What the card's one key may do, as the server says (can_manage).
    notes.appendChild(modeNote(canChange(res)
      ? t("This key can download and remove models.", "Key này tải về và gỡ được model.")
      : t("This key can use installed models only.", "Key này chỉ dùng được các model đã cài.")));
    const gpu = (res.modes && res.modes.gpu) || {};
    if (!gpu.supported) {
      // Said and disabled, nothing more: no fallback, no install, no "try anyway".
      notes.appendChild(modeNote(gpu.reason
        ? t("GPU: not supported — {reason}", "GPU: không hỗ trợ — {reason}", {reason: gpu.reason})
        : t("GPU: not supported", "GPU: không hỗ trợ")));
    }
    if (canChange(res)) {
      // A download started earlier (another window, before a reload) is followed, not hidden.
      pollSetup(provider, 0);
    }
  };

  /**
   * Whether this key may install and remove the server's models.
   * @param {!Object} res The catalog payload.
   * @return {boolean}
   */
  function canChange(res) {
    return !!(res.control && res.control.can_setup);
  }

  /**
   * The model rows of a card that show a server's catalog now (or did).
   * @param {!HTMLElement} el The card element.
   * @return {!Array<!HTMLElement>} Their selects.
   */
  function catalogRows(el) {
    return modelSelects(el).filter(function (select) { return select._catalog; });
  }

  /**
   * A row back to the card's plain list (the server has no catalog of its kind, or none at all).
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   */
  function plainRow(el, select) {
    if (select._seg) {
      select._seg.hidden = true;
      select._seg.innerHTML = "";
    }
    if (select._list) {
      select._list.element.hidden = true;
    }
    if (select._progress) {
      select._progress.hidden = true;
      select._progress.innerHTML = "";
    }
    pictureTest(el, select, false);
    if (select._modeInput && select._modeInput.parentNode) {
      // A plain endpoint has no mode: its Save writes none.
      select._modeInput.parentNode.removeChild(select._modeInput);
      select._modeInput = null;
    }
    if (select._catalog) {
      select._catalog = false;
      select.hidden = false;
      select.disabled = false;
      // Still loading the plain list: said in it, as for any plain row.
      fillModelSelect(select, modelsLoading[el.dataset.provider] ? {loading: true} : null);
    }
  }

  /**
   * A row shown as the server's list: the list control, the hidden mode field Save writes and
   * the box a Download's bar is drawn in under the row, made once; the plain select stays as
   * the field Save writes the model from.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   */
  function catalogRow(el, select) {
    if (!select._list) {
      select._list = new OmniaModelList({
        label: select.getAttribute("aria-label") || "",
        empty: t("(not set)", "(chưa đặt)"),
        onSelect: function (row) { rowPicked(el, select, row); },
        onOpen: function () { refreshEndpointCapabilities(el.dataset.provider, el); },
      });
      select.parentNode.insertBefore(select._list.element, select);
    }
    if (!select._progress) {
      const box = document.createElement("div");
      box.className = "sn-key-row-progress";
      box.hidden = true;
      // Under the row's line (its label and controls), inside the row.
      select.parentNode.parentNode.appendChild(box);
      select._progress = box;
    }
    if (!select._modeInput) {
      const input = document.createElement("input");
      input.type = "hidden";
      input.className = "sn-key-input sn-key-row-mode-value";
      input.dataset.key = MODE_FIELDS[select.dataset.key] || "";
      input.dataset.ftype = "text";
      input.value = select._savedMode || "";
      select.parentNode.appendChild(input);
      select._modeInput = input;
    }
    select._catalog = true;
    select.hidden = true;
    select.disabled = false;
    select._list.element.hidden = false;
  }

  /**
   * Draw every model row whose kind the server lists; the others keep their plain list. The
   * models line above the GPU row says what is installed.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {boolean=} keep A refresh (see refreshEndpointCapabilities): a row with no model
   *     keeps the mode it shows.
   */
  function drawServerRows(provider, el, res, keep) {
    modelSelects(el).forEach(function (select) {
      const kind = select.dataset.kind;
      if ((res.kinds || []).indexOf(kind) < 0) {
        plainRow(el, select);
        return;
      }
      const supported = MODES.filter(function (m) { return ((res.modes || {})[m] || {}).supported; });
      const current = select._current || "";
      // The row's mode: where the card's model is installed (the mode the card keeps first),
      // else the mode the row already shows (the learner may just have pressed it, or be
      // following a Download there), else the first the server can run.
      const installedIn = supported.filter(function (m) { return !!entryOf(res, kind, current, m, true); });
      const savedMode = select._modeInput ? select._modeInput.value : select._savedMode;
      const shownMode = (keep || !current) && supported.indexOf(select._mode) >= 0 ? select._mode : "";
      select._mode = (installedIn.indexOf(savedMode) >= 0 && savedMode) || installedIn[0] ||
        shownMode || supported[0] || "cpu";
      catalogRow(el, select);
      if (savedMode && installedIn.indexOf(select._mode) >= 0) {
        // A stated mode follows where the server has the model installed now, which may have
        // changed behind Omnia's back (another profile, the server's admin). A card that states
        // none ("": the server decides) keeps stating none.
        select._modeInput.value = select._mode;
      }
      drawRow(provider, el, res, select);
    });
    // A row being downloaded (or every row, while a removal runs) stays locked until it ends.
    lockRows(provider, el);
    installedLine(el, res);
  }

  /**
   * `model` among `kind`'s models in `mode` (only an installed one with `installed`), or null.
   * @param {!Object} res The catalog payload.
   * @param {string} kind The row's kind.
   * @param {string} model The model id.
   * @param {string} mode cpu | gpu
   * @param {boolean} installed Only an installed one.
   * @return {?Object} The model entry.
   */
  function entryOf(res, kind, model, mode, installed) {
    if (!model) {
      return null;
    }
    return (((res.models || {})[kind] || {})[mode] || []).filter(function (m) {
      return m.id === model && (!installed || m.installed);
    })[0] || null;
  }

  /**
   * One row: its mode's models in the list, a family's sizes (two or more listed) grouped
   * under its name, smallest first — "Installed · 2.5 GB" with [Remove], or "⬇ Download ·
   * 1.6 GB" with [Download] and an ⓘ that gives the parts (a managing key) — and CPU | GPU
   * beside it. Only an installed model that writes words may be picked.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   */
  function drawRow(provider, el, res, select) {
    const kind = select.dataset.kind;
    const mode = select._mode;
    const editable = canChange(res);
    const models = ((res.models || {})[kind] || {})[mode] || [];
    const sizes = {};
    models.forEach(function (m) {
      if (m.family) { sizes[m.family] = (sizes[m.family] || 0) + 1; }
    });
    const rows = models.map(function (m) {
      return {
        value: m.id,
        name: m.name || m.id,
        // The weights' mark is Python's: one wording for the card and every picker.
        mark: m.installed || m.downloading ? {text: m.mark} : {icon: "⬇", text: m.mark},
        info: m.installed || m.downloading ? "" : (m.title || ""),
        // The speed is Python's words too ("about 31 tokens/s here"; omnia-infer 1.1).
        note: [m.sounds ? t("Sounds model · for the Pronunciation check", "Model nghe âm · cho phần Kiểm tra phát âm") : "",
          m.loaded ? t("Loaded now", "Đã nạp") : "", m.viable === false ? "" : (m.speed || "")]
          .filter(Boolean).join(" · "),
        warn: m.viable === false ? (m.speed
          ? t("too slow here: {speed}", "quá chậm trên máy này: {speed}", {speed: m.speed})
          : mode === "cpu"
            ? t("not recommended on CPU (slow)", "không khuyên dùng trên CPU (chậm)")
            : t("slow here", "chậm trên máy này")) : "",
        group: m.family && sizes[m.family] > 1 ? m.family : "",
        // A model not installed is downloaded by its button, never picked; a sounds model
        // cannot write words, so it is never the row's speech model.
        disabled: !m.installed || !!m.sounds,
        entry: m,
        action: !editable || m.downloading ? null : m.installed ? {
          icon: "🗑",
          word: t("Remove", "Gỡ"),
          title: t("Remove from {mode} · {size}", "Gỡ khỏi {mode} · {size}", {mode: mode.toUpperCase(), size: m.size}),
          run: function () { confirmRemove(provider, el, m, mode); },
        } : {
          icon: "⬇",
          word: t("Download", "Tải về"),
          title: [m.mark, m.title].filter(Boolean).join(" · "),
          run: function () { startDownload(provider, el, select, m); },
        },
      };
    });
    const current = select._current || "";
    const shown = entryOf(res, kind, current, mode, true) ? current : "";
    select._list.setRows(rows, shown);
    pictureTest(el, select, models.some(function (m) { return m.installed; }));
    drawRowMode(provider, el, res, select);
  }

  /**
   * A row's installed model was picked in its list: the card's at once (Save writes it, with
   * its mode).
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @param {!Object} row The list's row.
   */
  function rowPicked(el, select, row) {
    chooseModel(select, row.entry.id);
    if (select._modeInput) {
      select._modeInput.value = select._mode;
    }
  }

  /**
   * A model's [Download]: in the row's mode, its runtime prepared first when missing, then its
   * weights; one bar under the row. Preparing a remote server installs on someone else's
   * machine, so it is asked once first, naming the server and what it downloads (ADR-100).
   * Once done the model is written onto the card's row (a sounds model onto nothing).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @param {!Object} m The model's entry.
   */
  function startDownload(provider, el, select, m) {
    const mode = select._mode;
    const local = !!el.querySelector(".sn-key-local");
    const confirmed = !!m.preparable && !local;
    if (confirmed && !window.confirm(t(
      "Download {model} on {mode} to {server}? It installs its runtime on that server first ({size} in all: {parts}).",
      "Tải {model} trên {mode} về {server}? Việc này cài runtime của nó trên server đó trước ({size} tổng cộng: {parts}).",
      {model: m.name || m.id, mode: mode.toUpperCase(), server: endpointAccess(el).base_url || "",
        size: m.mark, parts: m.title || ""}))) {
      return;
    }
    const kind = m.sounds ? "phonemes" : select.dataset.kind;
    setupFollowing[provider] = true;
    const rows = setupRows[provider] || {};
    rows[select.dataset.kind] = true;
    setupRows[provider] = rows;
    lockRows(provider, el);
    // What the server has installed is about to change: the pickers' lists kept from before
    // would go on offering the old ones.
    if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    window.__snEndpointSetup(provider, {running: true, row: kind, model: m.id,
      step_label: t("Asking the server…", "Đang hỏi server…"), percent: -1});
    const data = endpointAccess(el);
    data.provider = provider;
    data.picks = {};
    data.picks[kind] = {model: m.id, mode: mode, prepare: !!m.preparable,
      runtime_mib: m.runtime_mib || 0, weights_mib: m.size_mb || 0};
    data.confirmed = confirmed;
    send("endpoint_install", data, null);
  }

  /**
   * The CPU | GPU of a row: the row's mode highlighted; the other one shows that mode's list,
   * keeping the row's model when it is installed there too. Disabled, with why, where the
   * server cannot run it or lists nothing of the row's kind in it.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   */
  function drawRowMode(provider, el, res, select) {
    const seg = select._seg;
    if (!seg) {
      return;
    }
    seg.hidden = false;
    seg.innerHTML = "";
    MODES.forEach(function (mode) {
      const state = (res.modes && res.modes[mode]) || {};
      const on = mode === select._mode;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-seg-btn" + (on ? " sn-seg-on" : "");
      btn.dataset.mode = mode;
      btn.textContent = mode.toUpperCase();
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      const offered = (((res.models || {})[select.dataset.kind] || {})[mode] || []).length > 0;
      btn.disabled = on || !state.supported || !offered;
      if (on) {
        btn.title = t("Where this model runs", "Nơi model này chạy");
      } else if (!state.supported) {
        btn.title = state.reason
          ? t("{mode}: not supported — {reason}", "{mode}: không hỗ trợ — {reason}", {mode: mode.toUpperCase(), reason: state.reason})
          : t("{mode}: not supported", "{mode}: không hỗ trợ", {mode: mode.toUpperCase()});
      } else if (!offered && !canChange(res)) {
        btn.title = t("{mode}: nothing of this kind is installed for it on this server.",
          "{mode}: chưa có model loại này được cài cho nó trên server này.", {mode: mode.toUpperCase()});
      } else if (!offered) {
        btn.title = t("{mode}: this server has no model of this kind that runs in it.",
          "{mode}: server này không có model loại này chạy được ở chế độ đó.", {mode: mode.toUpperCase()});
      }
      btn.addEventListener("click", function () {
        switchRowMode(provider, el, res, select, mode);
      });
      seg.appendChild(btn);
    });
  }

  /**
   * What a row shows once `mode` is pressed: the card's own model when it is installed there,
   * else one of the same family, else any installed one that writes words; else nothing.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   * @return {string} The installed model shown ("": none).
   */
  function modelInMode(res, select, mode) {
    const kind = select.dataset.kind;
    const own = [select._current || ""].filter(Boolean);
    const models = ((res.models || {})[kind] || {})[mode] || [];
    const installed = models.filter(function (m) { return m.installed && !m.sounds; });
    const family = own.map(function (id) {
      const entry = MODES.map(function (m) { return entryOf(res, kind, id, m, false); })
        .filter(Boolean)[0];
      return entry ? entry.family : "";
    }).filter(Boolean)[0] || "";
    // The row's own models in their order (the pick before the card's), not the list's.
    const chosen = own.map(function (id) {
      return installed.filter(function (m) { return m.id === id; })[0];
    }).filter(Boolean)[0] ||
      installed.filter(function (m) { return family && m.family === family; })[0] ||
      installed[0];
    return chosen ? chosen.id : "";
  }

  /**
   * The other mode was pressed on a row: its list, showing what modelInMode chose. Nothing is
   * sent until Save (or a model's own Download or Remove).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   */
  function switchRowMode(provider, el, res, select, mode) {
    const shown = modelInMode(res, select, mode);
    select._mode = mode;
    if (shown) {
      chooseModel(select, shown);
      if (select._modeInput) { select._modeInput.value = mode; }
    } else {
      // Nothing installed there: the row reads "(not set)", and Save writes no model.
      chooseModel(select, "");
      if (select._modeInput) { select._modeInput.value = ""; }
    }
    drawRow(provider, el, res, select);
  }

  /**
   * The models line of an omnia-infer card: what is installed, each with its modes, and what is
   * loaded now; or that nothing is installed yet and how to install one.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   */
  function installedLine(el, res) {
    const note = el.querySelector(".sn-key-models-count");
    if (!note) {
      return;
    }
    const modes = {};
    const order = [];
    Object.keys(res.models || {}).forEach(function (kind) {
      MODES.forEach(function (mode) {
        ((res.models[kind] || {})[mode] || []).forEach(function (m) {
          if (!m.installed) { return; }
          if (!modes[m.id]) { modes[m.id] = []; order.push(m.id); }
          if (modes[m.id].indexOf(mode) < 0) { modes[m.id].push(mode); }
        });
      });
    });
    const installed = order.map(function (id) {
      return t("{model} ({modes})", "{model} ({modes})",
        {model: id, modes: modes[id].map(function (m) { return m.toUpperCase(); }).join(", ")});
    });
    const loaded = (res.loaded || []).map(function (entry) {
      return t("{model} ({mode})", "{model} ({mode})", {model: entry.model, mode: entry.mode.toUpperCase()});
    });
    const offered = (res.kinds || []).length > 0;
    note.className = "sn-key-models-note sn-key-models-count" + (installed.length ? " sn-key-ok" : "");
    if (installed.length) {
      note.textContent = t("Installed: {models} · loaded now: {loaded}.", "Đã cài: {models} · đã nạp: {loaded}.",
        {models: installed.join(" · "), loaded: loaded.length ? loaded.join(", ") : t("none", "không có")});
    } else if (!offered) {
      note.textContent = t("This server lists no model you can use yet.",
        "Server này chưa liệt kê model nào bạn dùng được.");
    } else if (canChange(res)) {
      note.textContent = t("Nothing installed yet — open a row's list and press Download on a model.",
        "Chưa cài model nào — hãy mở danh sách của một dòng và bấm Tải về ở một model.");
    } else {
      note.textContent = t("Nothing installed yet — ask this server's admin to install a model.",
        "Chưa cài model nào — hãy nhờ người quản trị server này cài một model.");
    }
  }

  /**
   * The GPU row: **Stop GPU now** follows what is LOADED on the server's GPU now (a model loads
   * on its first use and the server stops it when idle), with a muted line naming them or "GPU
   * idle — nothing loaded"; it is blurred and not clickable while nothing is. **Auto-stop
   * after** and its Apply do not depend on that (idle is the ordinary state): usable whenever
   * the card may change the server's settings (a managing key, or this computer's own runtime). A
   * server without a catalog leaves the row as it is, and says nothing.
   * @param {!HTMLElement} el The card element.
   * @param {?Object} res The catalog payload, or null for a server without one.
   */
  function gpuRowFollows(el, res) {
    const row = el.querySelector(".sn-key-server");
    if (!row) {
      return;
    }
    const off = !!res && !res.gpu_in_use;
    el._gpuOnly = !!res;
    // Read again when a remote-control answer comes back (03-keys.js, __snEndpointServer).
    el._gpuStopOff = off;
    el._serverSettingsOff = !!res && !canChange(res) && !el.querySelector(".sn-key-local");
    row.classList.toggle("sn-key-server-off", off);
    const stop = row.querySelector(".sn-key-stop-gpu");
    if (stop) {
      stop.disabled = off;
      stop.title = off ? t("Nothing is loaded on the GPU now.", "Hiện không có gì được nạp trên GPU.")
        : t("Stop the models running on this server now, freeing its GPU",
          "Dừng ngay các model đang chạy trên server này để giải phóng GPU");
    }
    const state = row.querySelector(".sn-key-gpu-state");
    if (state) {
      const loaded = (res && res.gpu_loaded) || [];
      state.textContent = !res ? "" : loaded.length
        ? t("On GPU now: {models}", "Đang trên GPU: {models}", {models: loaded.join(", ")})
        : t("GPU idle — nothing loaded", "GPU rảnh — không có gì được nạp");
    }
    [".sn-key-idle", ".sn-key-idle-apply"].forEach(function (selector) {
      const node = row.querySelector(selector);
      if (node) {
        node.disabled = el._serverSettingsOff;
      }
    });
  }

  /**
   * Lock the rows a download or a removal is changing (setupRows), and only those: a row being
   * downloaded waits for its download, every row waits for a removal (it may change any of
   * them). The other rows, and a row whose download was cancelled, are usable.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   */
  function lockRows(provider, el) {
    const rows = setupRows[provider] || {};
    catalogRows(el).forEach(function (select) {
      const locked = !!(rows["*"] || rows[select.dataset.kind]);
      if (el._caps) {
        drawRowMode(provider, el, el._caps, select);
      }
      if (select._list) {
        select._list.setDisabled(locked, !locked ? "" : rows["*"]
          ? t("Wait until the server has removed the model.", "Hãy đợi server gỡ xong model.")
          : t("Wait until this model is downloaded, or press Cancel.", "Hãy đợi model này tải xong, hoặc bấm Hủy."));
      }
      if (locked && select._seg) {
        Array.prototype.forEach.call(select._seg.querySelectorAll(".sn-seg-btn"), function (btn) {
          btn.disabled = true;
        });
      }
    });
  }

  /**
   * The downloads and removals on a card ended: every row is usable again.
   * @param {string} provider The card's provider id.
   */
  function unlockRows(provider) {
    delete setupFollowing[provider];
    delete setupRows[provider];
  }

  /**
   * Put what Python wrote onto the card (a download done) into the card's rows.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} remembered {text_model?, text_mode?, …}.
   */
  function fillModelBoxes(el, remembered) {
    Object.keys(remembered).forEach(function (key) {
      const kindKey = key.replace(/_mode$/, "_model");
      const select = el.querySelector('.sn-key-input[data-key="' + kindKey + '"]');
      if (!select) {
        return;
      }
      if (key !== kindKey) {
        select._savedMode = remembered[key];
        if (select._modeInput) {
          select._modeInput.value = remembered[key];
        }
      } else {
        chooseModel(select, remembered[key]);
      }
    });
  }

  /**
   * Ask for the downloads' state in `delay` ms (one poll pending per endpoint). The card is
   * found when the timer fires: Keys may have been drawn again meanwhile.
   * @param {string} provider The card's provider id.
   * @param {number} delay Milliseconds.
   */
  function pollSetup(provider, delay) {
    if (setupTimers[provider]) {
      return;
    }
    setupTimers[provider] = setTimeout(function () {
      delete setupTimers[provider];
      const live = endpointCard(provider);
      if (!live) {
        return;  // the page left Keys: drawing the card again polls again
      }
      const data = endpointAccess(live);
      data.provider = provider;
      send("endpoint_job", data, null);
    }, delay);
  }

  /**
   * Where a Download's bar is drawn: under its row (a sounds model's under the Speech row),
   * else under the card's rows. Every row's box is emptied first: one Download is drawn at a
   * time.
   * @param {!HTMLElement} el The card element.
   * @param {string} row The download's kind ("" for none).
   * @return {!HTMLElement}
   */
  function setupBox(el, row) {
    const kind = row === "phonemes" ? "stt" : row;
    let found = null;
    catalogRows(el).forEach(function (select) {
      if (!select._progress) { return; }
      select._progress.innerHTML = "";
      select._progress.hidden = true;
      if (kind && select.dataset.kind === kind) { found = select._progress; }
    });
    const box = el.querySelector(".sn-key-setup");
    if (found) {
      box.innerHTML = "";
      found.hidden = false;
      return found;
    }
    return box;
  }

  /**
   * Receive the card's downloads: draw the one running (its model, one bar for its runtime and
   * weights, and Cancel) under its row; poll again while any is left; at the end write the
   * installed models into the card's rows and read the server again.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The download's payload | {unsupported} | {error, error_code}.
   */
  window.__snEndpointSetup = function (provider, res) {
    const el = endpointCard(provider);
    if (!el || !el.querySelector(".sn-key-setup")) {
      return;
    }
    res = res || {};
    const box = setupBox(el, res.running ? (res.row || "") : "");
    if (res.remembered) {
      // The boxes follow what Python wrote onto the card: a later Save must not put the old
      // model back. The pickers' lists of this server's models are asked anew.
      fillModelBoxes(el, res.remembered);
      if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    }
    const missed = res.error && !res.state && !res.error_code;
    if (missed && setupFollowing[provider] && (setupMisses[provider] || 0) < SETUP_MISSES_MAX) {
      // The server did not answer this once (a timeout, a 502): the download goes on there.
      // Say so beside the bar and ask again, more slowly.
      setupMisses[provider] = (setupMisses[provider] || 0) + 1;
      const old = box.querySelector(".sn-key-setup-miss");
      if (old) {
        old.parentNode.removeChild(old);
      }
      box.appendChild(modeNote(res.error, true)).className += " sn-key-setup-miss";
      pollSetup(provider, 1000 * (1 + setupMisses[provider]));
      return;
    }
    if (!res.running && !res.unsupported && !(res.error && !res.state) &&
        !setupFollowing[provider] && !res.remembered) {
      // A download that ended before this card was drawn (or already said): nothing to say.
      return;
    }
    box.innerHTML = "";
    if (res.unsupported) {
      unlockRows(provider);
      return;
    }
    if (res.error && !res.state) {
      // Refused (not prepared, a busy server…) or the server stopped answering: the rows are
      // drawn again from a fresh reading, the refusal said under them.
      box.appendChild(modeNote(res.error, true));
      const wasFollowing = !!setupFollowing[provider];
      unlockRows(provider);
      delete setupMisses[provider];
      if (wasFollowing) {
        setupSaid[provider] = {text: res.error, isErr: true};
        // Read again keeping the other rows' picks not saved yet.
        capsKeepPicks[provider] = true;
        loadEndpointCapabilities(provider, el, true);
      }
      return;
    }
    delete setupMisses[provider];
    if (res.running) {
      const head = document.createElement("div");
      head.className = "sn-key-models-note";
      // One bar for the whole Download: its runtime, then its weights (Python's percent).
      head.textContent = res.percent >= 0
        ? t("{model}: Downloading · {percent}%", "{model}: Đang tải · {percent}%", {model: res.model || "", percent: res.percent})
        : (res.model ? t("{model}: {step}", "{model}: {step}", {model: res.model, step: res.step_label}) : res.step_label);
      box.appendChild(head);
      if (res.percent >= 0) {
        const bar = document.createElement("div");
        bar.className = "sn-oinf-bar";
        const fill = document.createElement("div");
        fill.className = "sn-oinf-bar-fill";
        fill.style.width = Math.max(0, Math.min(100, res.percent)) + "%";
        bar.appendChild(fill);
        box.appendChild(bar);
      }
      if (res.cancellable && res.job_id) {
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "sn-btn sn-key-setup-cancel";
        cancel.textContent = t("Cancel", "Hủy");
        cancel.addEventListener("click", function () {
          cancel.disabled = true;
          // Its row is usable at once: the server may take a moment to stop the download.
          cancelledJobs[res.job_id] = true;
          if (setupRows[provider]) {
            delete setupRows[provider][res.row === "phonemes" ? "stt" : (res.row || "*")];
            if (!res.row) { setupRows[provider] = {}; }
          }
          lockRows(provider, el);
          const data = endpointAccess(el);
          data.provider = provider;
          data.job_id = res.job_id;
          send("endpoint_job_cancel", data, null);
        });
        box.appendChild(cancel);
      }
      if (res.state) {
        setupFollowing[provider] = true;
        pollSetup(provider, 1000);
      }
      if (cancelledJobs[res.job_id]) {
        // Cancel was pressed: still stopping on the server, its row already usable.
        box.innerHTML = "";
        box.appendChild(modeNote(t("Cancelling…", "Đang hủy…")));
      } else if (res.state) {
        // A download the server reports (started here, or one found running): its row waits.
        const rows = setupRows[provider] || {};
        rows[res.row === "phonemes" ? "stt" : (res.row || "*")] = true;
        setupRows[provider] = rows;
      }
      if (res.remembered && setupRows[provider]) {
        // One ended while another runs: its row is usable at once, the running one still waits.
        Object.keys(res.remembered).forEach(function (key) {
          const select = el.querySelector('.sn-key-input[data-key="' + key + '"]');
          const kind = select && /_model$/.test(key) ? select.dataset.kind : "";
          if (kind && kind !== (res.row === "phonemes" ? "stt" : res.row)) {
            delete setupRows[provider][kind];
          }
        });
      }
      lockRows(provider, el);
      return;
    }
    if (res.left > 0) {
      // One ended while another still waits: follow the next.
      setupFollowing[provider] = true;
      pollSetup(provider, 500);
      return;
    }
    const wasFollowing = !!setupFollowing[provider];
    unlockRows(provider);
    if (res.state === "done" || res.state === "failed" || res.state === "cancelled") {
      const said = res.state === "done"
        ? t("Done: {model} is installed.", "Xong: {model} đã được cài.", {model: res.model || ""})
        : res.state === "cancelled"
          ? t("Cancelled; nothing was changed.", "Đã hủy; chưa có gì thay đổi.")
          : res.error;
      if (said) {
        setupSaid[provider] = {text: said, isErr: res.state === "failed"};
      }
      // Drawn again from a fresh reading, which says it under the rows; the other rows' picks
      // not saved yet stay.
      capsKeepPicks[provider] = true;
      loadEndpointCapabilities(provider, el, true);
    } else if (wasFollowing) {
      // No download any more (the server restarted mid-way): say so, and draw the rows again
      // from what it has now, its lists usable.
      setupSaid[provider] = {text: t(
        "The server no longer reports your download (it may have restarted): check what is installed below, and download again if needed.",
        "Server không còn báo về lượt tải của bạn (có thể nó đã khởi động lại): hãy xem những gì đã cài bên dưới, và tải lại nếu cần."), isErr: true};
      capsKeepPicks[provider] = true;
      loadEndpointCapabilities(provider, el, true);
    }
  };

  // --- removing an installed model from a mode: the [Remove] on its row -------------------

  /**
   * An installed model's [Remove] was pressed: ask the server what removing it from `mode`
   * frees and what stays (the answer, with every place that uses it when it leaves every
   * mode, arrives in __snEndpointRemovePreview, which asks the learner).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} m The model's entry.
   * @param {string} mode The row's mode.
   */
  function confirmRemove(provider, el, m, mode) {
    removeAsked[provider] = {model: m.id, mode: mode, name: m.name || m.id};
    const data = endpointAccess(el);
    data.provider = provider;
    data.model = m.id;
    data.mode = mode;
    send("endpoint_remove_preview", data, null);
  }

  /**
   * What removing a model from a mode frees and what stays: the confirm, then the removal.
   * One that cannot go on its own (its files and runtime both still used) is said, not asked.
   * @param {string} provider The card's provider id.
   * @param {!Object} res {model, mode, possible, question, places, more} | {model, error}.
   */
  window.__snEndpointRemovePreview = function (provider, res) {
    const el = endpointCard(provider);
    const asked = removeAsked[provider];
    res = res || {};
    if (!el || !asked || asked.model !== res.model) {
      return;
    }
    delete removeAsked[provider];
    const box = el.querySelector(".sn-key-setup");
    if (res.error || !res.possible) {
      if (box) {
        box.innerHTML = "";
        box.appendChild(modeNote(res.error || res.question || "", true));
      }
      return;
    }
    const lines = [t("Remove {model} from {mode}?", "Gỡ {model} khỏi {mode}?",
      {model: asked.name, mode: asked.mode.toUpperCase()}), "", res.question || ""];
    const places = res.places || [];
    if (places.length) {
      lines.push("");
      lines.push(t("These use it, and will change:", "Những chỗ sau đang dùng nó và sẽ đổi:"));
      places.forEach(function (place) {
        lines.push("• " + t("{place} → {after}", "{place} → {after}", {place: place.label, after: place.after}));
      });
      if (res.more) {
        lines.push(t("and {count} more", "và {count} chỗ khác", {count: res.more}));
      }
    }
    if (!window.confirm(lines.join("\n"))) {
      return;
    }
    setupFollowing[provider] = true;
    setupRows[provider] = {"*": true};
    if (box) {
      box.innerHTML = "";
      box.appendChild(modeNote(t("Removing {model}…", "Đang gỡ {model}…", {model: asked.name})));
    }
    lockRows(provider, el);
    const data = endpointAccess(el);
    data.provider = provider;
    data.model = asked.model;
    data.mode = asked.mode;
    send("endpoint_remove", data, null);
  };

  /**
   * A removal ended: say what it freed and that the places that used the model fell back, keep
   * the card's own rows from writing the removed model back, and read the server and Omnia's
   * defaults again.
   * @param {string} provider The card's provider id.
   * @param {!Object} res {model, freed, fell_back} | {model, error}.
   */
  window.__snEndpointRemoved = function (provider, res) {
    const el = endpointCard(provider);
    res = res || {};
    unlockRows(provider);
    if (!el) {
      return;
    }
    if (res.error) {
      setupSaid[provider] = {text: res.error, isErr: true};
    } else {
      const words = [res.freed
        ? t("{model} was removed: {size} freed.", "Đã gỡ {model}: giải phóng {size}.", {model: res.model, size: res.freed})
        : t("{model} was removed.", "Đã gỡ {model}.", {model: res.model})];
      if (res.fell_back) {
        words.push(t("{count} settings that used it now use Omnia’s default or nothing.",
          "{count} chỗ cài đặt từng dùng nó giờ dùng Mặc định của Omnia hoặc để trống.", {count: res.fell_back}));
        // The card's own rows: what Python cleared stays cleared on the next Save.
        modelSelects(el).forEach(function (select) {
          if (select._current === res.model) {
            chooseModel(select, "");
            if (select._modeInput) { select._modeInput.value = ""; }
          }
        });
      }
      setupSaid[provider] = {text: words.join(" "), isErr: false};
      if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
      // Omnia's defaults may have fallen back: the default pickers are read again.
      send("account_data", {}, renderAccount);
    }
    capsKeepPicks[provider] = true;
    loadEndpointCapabilities(provider, el, true);
  };

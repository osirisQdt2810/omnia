  /**
   * AI settings page — an omnia-infer's model rows on an endpoint's card in 🔑 Keys (after
   * 04-model-library; 03-keys draws the card).
   *
   * An omnia-infer 0.8 server says what it can run (GET /admin/models with its machine): per
   * kind (text, image, speech, sound, sentence embedding) and per mode, every model it supports,
   * each "Installed · 2.5 GB" or, for one not installed yet, "⬇ Download · 2.5 GB", and whether
   * it is loaded now. Each model row of the card is a model list (`OmniaModelList`) beside
   * CPU | GPU (ADR-067):
   *
   * - a key the server lets manage models (`can_manage`; this computer's omnia-infer always
   *   has one) lists every supported model.
   *   Picking an installed one is the card's like any field: Save writes the row's model and
   *   its mode. Picking one not installed waits for Save, which downloads it (one download per
   *   such row, with its progress and Cancel under the rows), and writes it onto the card once
   *   it is installed. An installed model's row in the open list carries a 🗑, its own hit zone:
   *   it removes the model from the server, for every mode, after a confirm that says what it
   *   frees and every place that uses it, each falling back to Omnia's default or to nothing;
   * - a key that may only use the server lists what is installed there, and installs or
   *   removes nothing.
   *
   * A mode the server cannot run is disabled with its reason. A server that is not an
   * omnia-infer keeps the card's plain lists, with no mode. The GPU row's Stop follows what is
   * LOADED on the server's GPU now.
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
    tts_model: "tts_mode", embedding_model: "embedding_mode"};

  /**
   * The block under an endpoint card's model rows: the downloads' line, and what the server
   * says (why a list has no Download, a mode it cannot run, a pick not saved yet).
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
    const pending = document.createElement("div");
    pending.className = "sn-key-mode-line sn-key-pending";
    block.appendChild(job);
    block.appendChild(notes);
    block.appendChild(pending);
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
   * Ask a card's server again what it can run, keeping the card's unsaved picks: one of its
   * lists opened (not within CAPS_GAP of its last ask), or a job on Local models → Models
   * ended (`force`). Never while a download runs on it (the end reads the server again
   * anyway, keeping the picks), and never starting the server (`auto`).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {boolean=} force Ask even within CAPS_GAP of the last ask.
   */
  function refreshEndpointCapabilities(provider, el, force) {
    if (!el._caps || setupFollowing[provider] || setupTimers[provider]) {
      return;
    }
    if (!force && Date.now() - (capsAskedAt[provider] || 0) < CAPS_GAP) {
      return;
    }
    capsKeepPicks[provider] = true;
    loadEndpointCapabilities(provider, el, true);
  }

  /**
   * A Prepare, Remove or Update on Local models → Models ended: every omnia-infer card on
   * the page asks its server again, so its lists offer what it can run now.
   */
  function endpointModelsChanged() {
    Array.prototype.forEach.call(document.querySelectorAll(".sn-key-card"), function (el) {
      refreshEndpointCapabilities(el.dataset.provider, el, true);
    });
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
    block.querySelector(".sn-key-pending").innerHTML = "";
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
    if (select._modeInput && select._modeInput.parentNode) {
      // A plain endpoint has no mode: its Save writes none.
      select._modeInput.parentNode.removeChild(select._modeInput);
      select._modeInput = null;
    }
    if (select._catalog) {
      select._catalog = false;
      select._pick = null;
      select.hidden = false;
      select.disabled = false;
      // Still loading the plain list: said in it, as for any plain row.
      fillModelSelect(select, modelsLoading[el.dataset.provider] ? {loading: true} : null);
    }
  }

  /**
   * A row shown as the server's list: the list control and the hidden mode field Save writes,
   * made once; the plain select stays as the field Save writes the model from.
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
   * @param {boolean=} keep A refresh (see refreshEndpointCapabilities): a row's unsaved pick,
   *     and its mode, stay while the server still offers what it picked.
   */
  function drawServerRows(provider, el, res, keep) {
    modelSelects(el).forEach(function (select) {
      const kind = select.dataset.kind;
      if ((res.kinds || []).indexOf(kind) < 0) {
        plainRow(el, select);
        return;
      }
      const supported = MODES.filter(function (m) { return ((res.modes || {})[m] || {}).supported; });
      const pick = keep && select._catalog ? select._pick : null;
      const current = select._current || "";
      // The row's mode: its pick's, else where the card's model is installed (the mode the
      // card keeps first), else the mode a row with no model already shows (the learner may
      // just have pressed it), else the first the server can run.
      const installedIn = supported.filter(function (m) { return !!entryOf(res, kind, current, m, true); });
      const savedMode = select._modeInput ? select._modeInput.value : select._savedMode;
      const shownMode = !current && supported.indexOf(select._mode) >= 0 ? select._mode : "";
      select._mode = (pick && supported.indexOf(pick.mode) >= 0 && pick.mode) ||
        (installedIn.indexOf(savedMode) >= 0 && savedMode) || installedIn[0] ||
        shownMode || supported[0] || "cpu";
      catalogRow(el, select);
      if (savedMode && installedIn.indexOf(select._mode) >= 0) {
        // A stated mode follows where the server has the model installed now, which may have
        // changed behind Omnia's back (another profile, the server's admin). A card that states
        // none ("": the server decides) keeps stating none.
        select._modeInput.value = select._mode;
      }
      select._pick = pick && entryOf(res, kind, pick.model, pick.mode, false) ? pick : null;
      drawRow(provider, el, res, select);
    });
    // A row being downloaded (or every row, while a removal runs) stays locked until it ends.
    lockRows(provider, el);
    installedLine(el, res);
    drawPending(el);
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
   * One row: its mode's models in the list — "Installed · 2.5 GB" with its 🗑 (a managing key),
   * "⬇ Download · 2.5 GB" — the sizes of a family (two or more listed) grouped under its name,
   * smallest first; and CPU | GPU beside it.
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
        // The speed is Python's words too ("about 31 tokens/s here"; omnia-infer 1.1).
        note: [m.loaded ? t("Loaded now", "Đã nạp") : "", m.viable === false ? "" : (m.speed || "")]
          .filter(Boolean).join(" · "),
        warn: m.viable === false ? (m.speed
          ? t("too slow here: {speed}", "quá chậm trên máy này: {speed}", {speed: m.speed})
          : mode === "cpu"
            ? t("not recommended on CPU (slow)", "không khuyên dùng trên CPU (chậm)")
            : t("slow here", "chậm trên máy này")) : "",
        group: m.family && sizes[m.family] > 1 ? m.family : "",
        disabled: !m.installed && (!editable || m.downloading),
        entry: m,
        action: editable && m.installed ? {
          icon: "🗑",
          word: t("Remove", "Gỡ"),
          title: t("Remove · {size}", "Gỡ · {size}", {size: m.size}),
          run: function () { confirmRemove(provider, el, m); },
        } : null,
      };
    });
    const current = select._current || "";
    const shown = select._pick ? select._pick.model
      : (entryOf(res, kind, current, mode, true) ? current : "");
    select._list.setRows(rows, shown);
    drawRowMode(provider, el, res, select);
  }

  /**
   * A row's model was picked in its list: an installed one is the card's at once (Save writes
   * it, with its mode); one not installed waits for Save, which downloads it.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @param {!Object} row The list's row.
   */
  function rowPicked(el, select, row) {
    const m = row.entry;
    if (m.installed) {
      select._pick = null;
      chooseModel(select, m.id);
      if (select._modeInput) {
        select._modeInput.value = select._mode;
      }
    } else {
      select._pick = {model: m.id, mode: select._mode};
    }
    drawPending(el);
  }

  /**
   * Under the rows: each download not saved yet, with what it takes.
   * @param {!HTMLElement} el The card element.
   */
  function drawPending(el) {
    const box = el.querySelector(".sn-key-pending");
    if (!box) {
      return;
    }
    box.innerHTML = "";
    const caps = el._caps || {};
    catalogRows(el).forEach(function (select) {
      const pick = select._pick;
      if (!pick) {
        return;
      }
      const entry = entryOf(caps, select.dataset.kind, pick.model, pick.mode, false);
      const words = {model: entry ? (entry.name || entry.id) : pick.model,
        mode: pick.mode.toUpperCase(), mark: entry ? entry.mark : ""};
      box.appendChild(modeNote(entry && entry.preparable
        ? t("Not saved yet: {model} on {mode} ({mark}). Press Save to prepare the server for it, then download it.",
          "Chưa lưu: {model} trên {mode} ({mark}). Bấm Lưu để chuẩn bị server cho nó, rồi tải nó về.", words)
        : t("Not saved yet: {model} on {mode} ({mark}). Press Save to download it.",
          "Chưa lưu: {model} trên {mode} ({mark}). Bấm Lưu để tải nó về.", words)));
    });
  }

  /**
   * After the card's Save (its button: the only way a download starts): download every row's
   * pick that is not installed yet (one download each) and follow them. A pick of an installed
   * model was saved with the card's fields. A pick sent is no longer "not saved yet": it leaves
   * the note under the rows, and its row is locked until its download ends.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   */
  function savePicks(provider, el) {
    const picks = {};
    const preparing = [];
    let any = false;
    if (el._caps && canChange(el._caps)) {
      catalogRows(el).forEach(function (select) {
        if (select._pick) {
          const entry = entryOf(el._caps, select.dataset.kind, select._pick.model, select._pick.mode, false);
          const prepare = !!(entry && entry.preparable);
          picks[select.dataset.kind] = {model: select._pick.model, mode: select._pick.mode, prepare: prepare};
          if (prepare) { preparing.push(entry); }
          any = true;
        }
      });
    }
    // Preparing a remote server installs on someone else's machine: asked once, naming the
    // server, each mode and what it downloads (ADR-100). Cancel sends nothing: the picks stay
    // "not saved yet".
    const local = !!el.querySelector(".sn-key-local");
    const confirmed = preparing.length > 0 && !local;
    if (confirmed && !window.confirm(prepareQuestion(el, picks, preparing))) {
      el._picksSent = false;
      return;
    }
    el._picksSent = any;
    if (!any) {
      return;
    }
    setupFollowing[provider] = true;
    const rows = setupRows[provider] || {};
    Object.keys(picks).forEach(function (kind) { rows[kind] = true; });
    setupRows[provider] = rows;
    catalogRows(el).forEach(function (select) {
      if (picks[select.dataset.kind]) {
        select._pick = null;
        drawRow(provider, el, el._caps, select);
      }
    });
    drawPending(el);
    lockRows(provider, el);
    // What the server has installed is about to change: the pickers' lists kept from before
    // would go on offering the old ones.
    if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    window.__snEndpointSetup(provider, {running: true, step_label: t("Asking the server…", "Đang hỏi server…"), percent: -1});
    const data = endpointAccess(el);
    data.provider = provider;
    data.picks = picks;
    data.confirmed = confirmed;
    send("endpoint_install", data, null);
  }

  /**
   * The one question before a Save prepares a remote server: the server, and for each model
   * its mode and what preparing it, then downloading it, takes.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} picks The picks about to be sent, by kind.
   * @param {!Array<!Object>} preparing The entries of the picks that prepare.
   * @return {string}
   */
  function prepareQuestion(el, picks, preparing) {
    const server = endpointAccess(el).base_url || "";
    const lines = [t("Prepare {server} for these models? It downloads and installs their runtime on that server first.",
      "Chuẩn bị {server} cho các model này? Việc này tải về và cài runtime của chúng trên server đó trước.",
      {server: server})];
    preparing.forEach(function (entry) {
      const mode = Object.keys(picks).map(function (kind) { return picks[kind]; })
        .filter(function (p) { return p.model === entry.id; })[0].mode.toUpperCase();
      lines.push(t("• {model} on {mode}: runtime {runtime}, then {size}",
        "• {model} trên {mode}: runtime {runtime}, rồi {size}",
        {model: entry.name || entry.id, mode: mode, runtime: entry.runtime, size: entry.size}));
    });
    return lines.join("\n");
  }

  /**
   * Whether the card's last Save started downloads (they read the server again when they end).
   * @param {!HTMLElement} el The card element.
   * @return {boolean}
   */
  function pendingSelectionSent(el) {
    return !!el._picksSent;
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
        btn.title = el.querySelector(".sn-key-local")
          ? t("{mode}: nothing of this kind is prepared for it on this computer — prepare one in AI settings → Local models.",
            "{mode}: chưa có model loại này được chuẩn bị cho nó trên máy này — hãy chuẩn bị trong Cài đặt AI → Model trên máy.",
            {mode: mode.toUpperCase()})
          : t("{mode}: nothing of this kind is prepared for it on this server.",
            "{mode}: chưa có model loại này được chuẩn bị cho nó trên server này.",
            {mode: mode.toUpperCase()});
      }
      btn.addEventListener("click", function () {
        switchRowMode(provider, el, res, select, mode);
      });
      seg.appendChild(btn);
    });
  }

  /**
   * What a row shows once `mode` is pressed: the installed model there that is the row's own
   * (its pick's, else the card's), else one of the same family, else any; only when none of
   * the row's kind is installed there, the row's own model as a pick waiting for Save (when
   * the server offers it there); else nothing. An installed model always wins over a download.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   * @return {{installed: string, pick: string}} The model shown (at most one is set).
   */
  function modelInMode(res, select, mode) {
    const kind = select.dataset.kind;
    const own = [select._pick ? select._pick.model : "", select._current || ""].filter(Boolean);
    const models = ((res.models || {})[kind] || {})[mode] || [];
    const installed = models.filter(function (m) { return m.installed; });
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
    if (chosen) {
      return {installed: chosen.id, pick: ""};
    }
    const offered = own.filter(function (id) { return !!entryOf(res, kind, id, mode, false); })[0];
    return {installed: "", pick: canChange(res) && offered ? offered : ""};
  }

  /**
   * The other mode was pressed on a row: its list, showing what modelInMode chose. Nothing is
   * sent until Save.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   */
  function switchRowMode(provider, el, res, select, mode) {
    const shown = modelInMode(res, select, mode);
    select._mode = mode;
    select._pick = shown.pick ? {model: shown.pick, mode: mode} : null;
    if (shown.installed) {
      chooseModel(select, shown.installed);
      if (select._modeInput) { select._modeInput.value = mode; }
    } else {
      // Nothing installed there: the row reads "(not set)" (or the pick waiting for Save), and
      // Save writes no model.
      chooseModel(select, "");
      if (select._modeInput) { select._modeInput.value = ""; }
    }
    drawRow(provider, el, res, select);
    drawPending(el);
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
      note.textContent = el.querySelector(".sn-key-local")
        ? t("Nothing prepared on this server yet: prepare models in AI settings → Local models.",
          "Server này chưa chuẩn bị model nào: hãy chuẩn bị model trong Cài đặt AI → Model trên máy.")
        : t("Nothing prepared on this server yet: its operator prepares models on the server.",
          "Server này chưa chuẩn bị model nào: người quản trị server sẽ chuẩn bị model ở phía server.");
    } else if (canChange(res)) {
      note.textContent = t("Nothing installed yet — pick a model marked ⬇ Download in a row, then Save.",
        "Chưa cài model nào — hãy chọn một model có ⬇ Tải về ở một dòng, rồi bấm Lưu.");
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
   * Receive the card's downloads: draw the one running (its model, percent and Cancel); poll
   * again while any is left; at the end write the installed models into the card's rows and
   * read the server again.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The download's payload | {unsupported} | {error, error_code}.
   */
  window.__snEndpointSetup = function (provider, res) {
    const el = endpointCard(provider);
    const box = el && el.querySelector(".sn-key-setup");
    if (!box) {
      return;
    }
    res = res || {};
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
      head.textContent = res.percent >= 0 && res.kind === "prepare"  // i18n: keep (a job kind)
        ? t("{model}: {step} · {percent}%", "{model}: {step} · {percent}%", {model: res.model || "", step: res.step_label, percent: res.percent})
        : res.percent >= 0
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
            delete setupRows[provider][res.row || "*"];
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
        // A download the server reports (a Save here, or one found running): its row waits.
        const rows = setupRows[provider] || {};
        rows[res.row || "*"] = true;
        setupRows[provider] = rows;
      }
      if (res.remembered && setupRows[provider]) {
        // One ended while another runs: its row is usable at once, the running one still waits.
        Object.keys(res.remembered).forEach(function (key) {
          const select = el.querySelector('.sn-key-input[data-key="' + key + '"]');
          const kind = select && /_model$/.test(key) ? select.dataset.kind : "";
          if (kind && kind !== res.row) {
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

  // --- removing an installed model: the 🗑 on its row --------------------------------------

  /**
   * The modes `model` is installed in on the card's server, CPU first.
   * @param {?Object} res The catalog payload.
   * @param {string} model The model id.
   * @return {!Array<string>}
   */
  function installedModes(res, model) {
    return MODES.filter(function (mode) {
      return Object.keys((res && res.models) || {}).some(function (kind) {
        return !!entryOf(res, kind, model, mode, true);
      });
    });
  }

  /**
   * The 🗑 of an installed model's row was pressed: say what removing it frees and every place
   * that uses it (each with what it falls back to), and remove it once the learner agrees.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} m The model's entry.
   */
  function confirmRemove(provider, el, m) {
    send("endpoint_remove_preview", {provider: provider, model: m.id}, function (res) {
      res = res || {};
      const name = m.name || m.id;
      const lines = [t("Remove {model}? It frees {size} on the server.",
        "Gỡ {model}? Việc này giải phóng {size} trên server.", {model: name, size: m.size})];
      if (installedModes(el._caps, m.id).length > 1) {
        lines.push(t("It is removed for CPU and GPU.", "Nó bị gỡ cho cả CPU và GPU."));
      }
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
      const box = el.querySelector(".sn-key-setup");
      if (box) {
        box.innerHTML = "";
        box.appendChild(modeNote(t("Removing {model}…", "Đang gỡ {model}…", {model: name})));
      }
      lockRows(provider, el);
      const data = endpointAccess(el);
      data.provider = provider;
      data.model = m.id;
      send("endpoint_remove", data, null);
    });
  }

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
      }
      setupSaid[provider] = {text: words.join(" "), isErr: false};
      // The card's own rows: what Python cleared stays cleared on the next Save.
      modelSelects(el).forEach(function (select) {
        if (select._current === res.model) {
          chooseModel(select, "");
          if (select._modeInput) { select._modeInput.value = ""; }
        }
      });
      if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
      // Omnia's defaults may have fallen back: the default pickers are read again.
      send("account_data", {}, renderAccount);
    }
    loadEndpointCapabilities(provider, el, true);
  };

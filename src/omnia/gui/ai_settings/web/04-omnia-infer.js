  /**
   * AI settings page — the omnia-infer part of the page IIFE (after 04-runtimes).
   * The omnia-infer (local) row on Native runtimes (ADR-049), and the model rows of an endpoint
   * card in 🔑 Keys — each a model list beside CPU | GPU (ADR-067): the one place a server's
   * models and their modes are chosen, for this computer's omnia-infer and a remote one alike.
   */

  // --- the omnia-infer row ----------------------------------------------------------------
  // Drawn from `omnia_infer_status`, which only READS: opening the row never starts or stops
  // the server. Its buttons are exactly the state machine's `allowed`, so a stale page cannot
  // send an action the runtime would refuse. While an operation runs the row asks again every
  // second; the outcome arrives the same way.
  const oinfEl = document.getElementById("sn-omnia-infer");
  const oinfLogModal = document.getElementById("sn-oinf-log-modal");
  const oinfLogText = document.getElementById("sn-oinf-log-text");
  const oinfLogClose = document.getElementById("sn-oinf-log-close");
  oinfLogClose.addEventListener("click", function () {
    oinfLogModal.hidden = true;
  });

  // The states in which an operation is in flight: the row polls while it shows one.
  const OINF_BUSY = ["installing", "starting", "stopping", "restarting", "uninstalling"];
  let oinfTimer = null;
  // Whether the learner pressed Show on the key (kept across the one-second redraws).
  let oinfKeyShown = false;

  /** Ask for the row's state and draw it. */
  function loadOmniaInfer() {
    send("omnia_infer_status", {}, renderOmniaInfer);
  }

  /**
   * What the row says it is doing, in the page's language.
   * @param {!Object} st The status payload.
   * @return {string}
   */
  function oinfStateText(st) {
    switch (st.state) {
      case "not_installed":
        return t("Not installed", "Chưa cài");
      case "installing":
        return t("Installing…", "Đang cài…");
      case "idle":
        return t("Not started yet — it starts with the first request", "Chưa khởi động — sẽ chạy khi có yêu cầu đầu tiên");
      case "starting":
        return t("Starting omnia-infer…", "Đang khởi động omnia-infer…");
      case "running":
        return t("Running", "Đang chạy");
      case "stopping":
        return t("Stopping…", "Đang dừng…");
      case "stopped":
        return t("Stopped by you", "Đã dừng theo lệnh của bạn");
      case "restarting":
        return t("Restarting…", "Đang khởi động lại…");
      case "uninstalling":
        return t("Uninstalling…", "Đang gỡ cài đặt…");
      case "failed":
        return t("Failed", "Lỗi");
      default:
        return st.state;
    }
  }

  /**
   * Draw the row from a status payload, and keep polling while an operation runs.
   * @param {?Object} st The `omnia_infer_status` reply (or an action's), maybe with `error`.
   */
  function renderOmniaInfer(st) {
    if (!st || !st.state) {
      if (st && st.error) {
        oinfNote(st.error, true);
      }
      return;
    }
    oinfEl.innerHTML = "";
    const row = document.createElement("div");
    row.className = "sn-native-row sn-oinf-row";
    row.dataset.state = st.state;
    const main = document.createElement("div");
    main.className = "sn-native-main sn-oinf-main";

    const label = document.createElement("div");
    label.className = "sn-native-label";
    label.textContent = t("omnia-infer (local)", "omnia-infer (chạy trên máy)");
    main.appendChild(label);

    const status = document.createElement("div");
    const busy = OINF_BUSY.indexOf(st.state) >= 0;
    status.className = "sn-native-status" + (st.state === "running" ? " sn-native-ok" : "") +
      (st.state === "failed" ? " sn-err" : "");
    if (busy) {
      status.innerHTML = '<span class="sn-spin"></span>' + esc(oinfStateText(st));
    } else {
      status.textContent = oinfStateText(st);
    }
    main.appendChild(status);

    if (st.state === "not_installed") {
      main.appendChild(oinfLine(t("This computer: {platform}. Installs omnia-infer (~200 MB) and starts it with no model. It then shows its address and key: add it in 🔑 Keys as an endpoint and pick its models there; only what you pick is downloaded.",
        "Máy tính này: {platform}. Sẽ cài omnia-infer (~200 MB) và chạy khi chưa có model nào. Sau đó nó hiện địa chỉ và key: thêm nó làm endpoint trong 🔑 Key rồi chọn model ở đó; chỉ tải những gì bạn chọn.",
        {platform: st.platform || "?"})));
    }
    if (st.progress) {
      main.appendChild(oinfProgress(st.progress));
    }
    if (st.failure) {
      const where = st.failure.step
        ? t("{step}: {reason}", "{step}: {reason}", {step: st.failure.step, reason: st.failure.reason})
        : st.failure.reason;
      main.appendChild(oinfLine(where, "sn-err"));
    }
    if (st.notice) {
      main.appendChild(oinfLine(st.notice, "sn-err"));
    }
    if (st.address) {
      // Installed: what it serves on and its key, to add it in Keys like any server (ADR-068).
      // Nothing is added for the learner.
      main.appendChild(oinfCopyLine(t("Address", "Địa chỉ"), st.address, "address", false));
      main.appendChild(oinfCopyLine(t("API key", "API key"), st.key, "key", true));
      main.appendChild(oinfAddHint());
    }
    main.appendChild(oinfActions(st));
    const note = document.createElement("div");
    note.className = "sn-msg sn-oinf-note";
    main.appendChild(note);
    row.appendChild(main);
    oinfEl.appendChild(row);

    if (oinfTimer !== null) {
      clearTimeout(oinfTimer);
      oinfTimer = null;
    }
    if (busy) {
      oinfAskAgain();
    }
  }

  /**
   * One muted line of the row.
   * @param {string} text Plain text.
   * @param {string=} cls An extra class (sn-err).
   * @return {!HTMLElement}
   */
  function oinfLine(text, cls) {
    const line = document.createElement("div");
    line.className = "sn-native-size sn-oinf-line" + (cls ? " " + cls : "");
    line.textContent = text;
    return line;
  }

  /**
   * "Add it in 🔑 Keys as an endpoint to use it", with an ⓘ saying how (gui/web/info-marker.js).
   * @return {!HTMLElement}
   */
  function oinfAddHint() {
    const line = oinfLine(t("Add it in 🔑 Keys as an endpoint to use it",
      "Thêm nó làm endpoint trong 🔑 Key để dùng"));
    line.classList.add("sn-oinf-add");
    line.appendChild(omniaInfoMarker(t("Add it in 🔑 Keys", "Thêm trong 🔑 Key"), t(
      "In 🔑 Keys, name an endpoint and press Add endpoint. Paste this Address as its Base URL and this API key as its API key, then Save.\n\nThen pick its models on that card, each on CPU or GPU, and choose it wherever you pick a model.",
      "Trong 🔑 Key, đặt tên cho một endpoint rồi bấm Thêm endpoint. Dán Địa chỉ này vào Base URL và API key này vào API key, rồi bấm Lưu.\n\nSau đó chọn model trên thẻ đó, mỗi model chạy CPU hay GPU, và chọn nó ở bất cứ đâu bạn chọn model.")));
    return line;
  }

  /**
   * The step an operation is on, with a bar when it knows how far it is.
   * @param {!Object} progress {step, label, percent, detail}.
   * @return {!HTMLElement}
   */
  function oinfProgress(progress) {
    const box = document.createElement("div");
    box.className = "sn-oinf-progress";
    const head = document.createElement("div");
    head.className = "sn-native-size";
    head.textContent = progress.percent >= 0
      ? t("{step} — {percent}%", "{step} — {percent}%", {step: progress.label, percent: progress.percent})
      : progress.label;
    box.appendChild(head);
    if (progress.percent >= 0) {
      const bar = document.createElement("div");
      bar.className = "sn-oinf-bar";
      const fill = document.createElement("div");
      fill.className = "sn-oinf-bar-fill";
      fill.style.width = Math.max(0, Math.min(100, progress.percent)) + "%";
      bar.appendChild(fill);
      box.appendChild(bar);
    }
    if (progress.detail) {
      box.appendChild(oinfLine(progress.detail));
    }
    return box;
  }

  /**
   * "Address http://… [Copy]" or "API key •••• [Show] [Copy]".
   * @param {string} name The line's label.
   * @param {string} value The value.
   * @param {string} what "address" or "key" (Copy asks Python for it).
   * @param {boolean} secret Whether to mask it until Show.
   * @return {!HTMLElement}
   */
  function oinfCopyLine(name, value, what, secret) {
    const line = document.createElement("div");
    line.className = "sn-oinf-copy";
    const label = document.createElement("span");
    label.className = "sn-native-size";
    label.textContent = name;
    const code = document.createElement("code");
    code.className = "sn-oinf-value";
    const masked = "••••••••••••";
    code.textContent = secret && !oinfKeyShown ? masked : value;
    line.appendChild(label);
    line.appendChild(code);
    if (secret) {
      const show = document.createElement("button");
      show.type = "button";
      show.className = "sn-btn sn-oinf-show";
      show.textContent = oinfKeyShown ? t("Hide", "Ẩn") : t("Show", "Hiện");
      show.addEventListener("click", function () {
        oinfKeyShown = !oinfKeyShown;
        code.textContent = oinfKeyShown ? value : masked;
        show.textContent = oinfKeyShown ? t("Hide", "Ẩn") : t("Show", "Hiện");
      });
      line.appendChild(show);
    }
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "sn-btn sn-oinf-copy-btn";
    copy.dataset.what = what;
    copy.textContent = t("Copy", "Sao chép");
    copy.addEventListener("click", function () {
      send("omnia_infer_copy", {what: what}, function (res) {
        oinfNote(res && res.error ? res.error : t("Copied", "Đã sao chép"), !!(res && res.error));
      });
    });
    line.appendChild(copy);
    return line;
  }

  /**
   * The row's buttons: exactly the ones the runtime allows now, Restart and Stop side by side.
   * @param {!Object} st The status payload.
   * @return {!HTMLElement}
   */
  function oinfActions(st) {
    const bar = document.createElement("div");
    bar.className = "sn-oinf-actions";
    const allowed = st.allowed || [];
    const buttons = [
      ["install", st.state === "failed" ? t("Install again", "Cài lại") : t("Install", "Cài"), true],
      ["cancel", t("Cancel", "Hủy"), false],
      // "Restart" in every state, as the "press Restart" message a stopped runtime gives says.
      ["restart", t("Restart", "Khởi động lại"), st.state !== "running"],
      ["stop", t("Stop", "Dừng"), false],
      ["new_key", t("New key", "Key mới"), false],
      ["show_log", t("Show log", "Xem log"), false],
      ["uninstall", t("Uninstall", "Gỡ cài đặt"), false],
    ];
    buttons.forEach(function (spec) {
      if (allowed.indexOf(spec[0]) < 0) {
        return;
      }
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-oinf-" + spec[0].replace("_", "-") + (spec[2] ? " sn-btn-primary" : "");
      btn.dataset.action = spec[0];
      btn.textContent = spec[1];
      btn.addEventListener("click", function () {
        oinfClick(spec[0], btn);
      });
      bar.appendChild(btn);
    });
    return bar;
  }

  /**
   * A button of the row was pressed.
   * @param {string} action install | cancel | restart | stop | new_key | show_log | uninstall.
   * @param {!HTMLElement} btn The button (disabled until the reply).
   */
  function oinfClick(action, btn) {
    if (action === "show_log") {
      send("omnia_infer_log", {}, function (res) {
        oinfLogText.textContent = (res && (res.text || res.error)) || t("The log is empty.", "Log đang trống.");
        oinfLogModal.hidden = false;
      });
      return;
    }
    if (action === "uninstall" && !window.confirm(t(
      "Uninstall omnia-infer? Its engine and models are removed from this computer. Its key is kept for the next install, and endpoints you added stay in 🔑 Keys.",
      "Gỡ cài đặt omnia-infer? Engine và các model của nó sẽ bị xóa khỏi máy tính này. Key của nó được giữ cho lần cài sau, và các endpoint bạn đã thêm vẫn còn trong 🔑 Key."))) {
      return;
    }
    if (action === "new_key" && !window.confirm(t(
      "Make a new key? Endpoints in 🔑 Keys that used the old key get the new one; other programs using it stop working until you give them the new one.",
      "Tạo key mới? Các endpoint trong 🔑 Key đang dùng key cũ sẽ được đổi sang key mới; các chương trình khác dùng key cũ sẽ ngừng chạy cho đến khi bạn đưa key mới cho chúng."))) {
      return;
    }
    btn.disabled = true;
    send("omnia_infer_action", {action: action}, function (res) {
      renderOmniaInfer(res);
      if (res && res.error) {
        oinfNote(res.error, true);
      }
      oinfAskAgain();
    });
  }

  /**
   * Read the row again in a second, whatever it showed: an action runs on a thread of its own,
   * and its reply may still show the state from before the thread took its first step.
   */
  function oinfAskAgain() {
    if (oinfTimer === null) {
      oinfTimer = setTimeout(function () {
        oinfTimer = null;
        if (!runtimesEl.hidden) {
          loadOmniaInfer();
        }
      }, 1000);
    }
  }

  /**
   * Say something under the row's buttons (a copy, a refusal).
   * @param {string} text The message.
   * @param {boolean} isErr Whether it is an error.
   */
  function oinfNote(text, isErr) {
    const note = oinfEl.querySelector(".sn-oinf-note");
    if (note) {
      note.className = "sn-msg sn-oinf-note" + (isErr ? " sn-err" : "");
      note.textContent = text;
    }
  }


  // --- an omnia-infer's model rows on an endpoint's card --------------------------------
  // An omnia-infer server says what it can run (GET /capabilities): its modes, and per kind
  // (text, image, speech) every model with its size, whether it fits and is worth running in
  // each mode, which are recommended and downloaded, and which it serves in which mode. Each
  // model row of the card is then a list of that kind's models beside CPU | GPU (ADR-067): the
  // list is the row's mode's catalog, and a pick — a model, or the other mode — asks the server
  // to change (PUT /setup with that kind's {model, mode}, an admin key, which may be the API key
  // itself). It downloads what is missing and loads it while the block under the rows shows the
  // step, the percent and Cancel. A key that may only use the server shows the catalog with only
  // what it serves to pick, and says to paste an admin key; a mode the server cannot run is
  // disabled with its reason, never run another way. A server with no /capabilities keeps the
  // card's plain lists, with no mode.

  // The poll of each endpoint's running setup job, by provider id.
  const setupTimers = {};
  // The endpoints whose job this page is following (started here, or found running): only their
  // end is said and redrawn, so a job that ended before the card opened is not "done" again.
  const setupFollowing = {};
  // What to say under an endpoint's rows once they are drawn again after its job ended.
  const setupSaid = {};
  // Polls in a row that could not reach the server, by provider id (a job is followed through
  // a few of them, more slowly, before the card gives up on it).
  const setupMisses = {};
  const SETUP_MISSES_MAX = 5;
  // Endpoints whose followed job is not the learner's pick (refused as busy): its end is said
  // as an earlier change finishing, never as what they picked.
  const setupForeign = {};
  // The two modes, CPU first: CPU always works, and is what an install starts in.
  const MODES = ["cpu", "gpu"];

  /**
   * The block under an endpoint card's model rows: the setup job's line, and what the server
   * says (why the rows are read-only, a mode it cannot run). Filled when the server answers.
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
   * What the card holds now for the server's address and keys (saved or not).
   * @param {!HTMLElement} el The card element.
   * @return {!Object} {base_url, api_key, admin_token}.
   */
  function endpointAccess(el) {
    const value = function (key) {
      const input = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      return input ? input.value.trim() : "";
    };
    return {base_url: value("base_url"), api_key: value("api_key"), admin_token: value("admin_token")};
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
    send("endpoint_capabilities", data, null);
  }

  /**
   * "Try again", beside why the server could not be read: asks it again (and starts this
   * computer's omnia-infer if it may). Only a failure offers it; the rows are otherwise read
   * when the card is drawn and after each change, never by a reload button.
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
   * @param {!Object} res The capability payload | {unsupported} | {not_running} | {error}.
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
      // A stock server: the rows stay its plain lists, with no mode and no GPU state.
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
        // A pick's result (a refusal, say) is said once, even when the server is down now.
        notes.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
        delete setupSaid[provider];
      }
      const line = document.createElement("div");
      line.className = "sn-key-mode-line";
      line.appendChild(modeNote(res.error || t(
        "omnia-infer is not running yet: it starts with its first request, or press Try again to start it now.",
        "omnia-infer chưa chạy: nó sẽ chạy khi có yêu cầu đầu tiên, hoặc bấm Thử lại để chạy ngay."), !!res.error));
      line.appendChild(retryCapabilitiesLink(provider, el));
      notes.appendChild(line);
      return;
    }
    el._caps = res;
    drawServerRows(provider, el, res);
    gpuRowFollows(el, res);
    if (setupSaid[provider]) {
      job.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
      delete setupSaid[provider];
    }
    const locked = lockedReason(res);
    if (locked) {
      notes.appendChild(modeNote(locked));
    }
    if (res.mode_error) {
      notes.appendChild(modeNote(res.mode_error, true));
    }
    const gpu = (res.modes && res.modes.gpu) || {};
    if (!gpu.supported) {
      // Said and disabled, nothing more: no fallback, no install, no "try anyway".
      notes.appendChild(modeNote(gpu.reason
        ? t("GPU: not supported — {reason}", "GPU: không hỗ trợ — {reason}", {reason: gpu.reason})
        : t("GPU: not supported", "GPU: không hỗ trợ")));
    }
    if ((res.kinds || []).indexOf("stt") >= 0 && !res.speech_installed) {
      notes.appendChild(modeNote(t("Speech recognition is not installed on this server.",
        "Server này chưa cài phần nhận dạng giọng nói.")));
    }
    if (canChange(res)) {
      // A job started earlier (another window, before a reload) is followed, not hidden.
      pollSetup(provider, 0);
    }
  };

  /**
   * Whether this key may change what the server serves.
   * @param {!Object} res The capability payload.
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
    if (select._catalog) {
      select._catalog = false;
      select.disabled = false;
      // Still loading the plain list: said in it, as for any plain row.
      fillModelSelect(select, modelsLoading[el.dataset.provider] ? {loading: true} : null);
    }
  }

  /**
   * What the server serves as `kind`, first one: {model, mode}, or null.
   * @param {!Object} res The capability (or job) payload.
   * @param {string} kind text | image | stt
   * @return {?{model: string, mode: string}}
   */
  function servedOf(res, kind) {
    const selection = res.selection || {};
    const served = ((selection.models || {})[kind] || [])[0];
    if (!served || !served.model) {
      return null;
    }
    return {model: served.model, mode: served.mode || selection.mode || res.current_mode || "cpu"};
  }

  /**
   * Draw every model row whose kind the server lists from its catalog; the others keep their
   * plain list. The models line above the GPU row says what the server serves.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   */
  function drawServerRows(provider, el, res) {
    modelSelects(el).forEach(function (select) {
      if ((res.kinds || []).indexOf(select.dataset.kind) < 0) {
        plainRow(el, select);
        return;
      }
      const served = servedOf(res, select.dataset.kind);
      // The row's mode: where the server runs its model, else the one the card keeps, else
      // the first the server can run.
      const supported = MODES.filter(function (m) { return ((res.modes || {})[m] || {}).supported; });
      select._mode = (served && served.mode) || (supported.indexOf(select._mode) >= 0 && select._mode) ||
        (supported.indexOf(select._savedMode) >= 0 && select._savedMode) || supported[0] || "cpu";
      drawRow(provider, el, res, select);
    });
    servedLine(el, res);
  }

  /**
   * One row: its mode's catalog in the list (Recommended first, then what also runs there),
   * and CPU | GPU beside it.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {!HTMLElement} select The row's select.
   */
  function drawRow(provider, el, res, select) {
    const kind = select.dataset.kind;
    const mode = select._mode;
    const editable = canChange(res);
    const served = servedOf(res, kind);
    const here = served && served.mode === mode ? served.model : "";
    const models = ((res.models || {})[kind] || {})[mode] || [];
    select._catalog = true;
    select.disabled = false;
    select.textContent = "";
    const none = document.createElement("option");
    none.value = "";
    none.textContent = editable ? t("(none)", "(không có)") : t("(not set)", "(chưa đặt)");
    select.appendChild(none);
    const groups = [
      [t("Recommended", "Khuyên dùng"), models.filter(function (m) { return m.recommended; })],
      [t("Also runs here (slow, or may not fit)", "Cũng chạy được (chậm, hoặc có thể không đủ bộ nhớ)"),
        models.filter(function (m) { return !m.recommended; })],
    ];
    groups.forEach(function (group) {
      if (!group[1].length) {
        return;
      }
      const optgroup = document.createElement("optgroup");
      optgroup.label = group[0];
      group[1].forEach(function (m) {
        const option = document.createElement("option");
        option.value = m.id;
        option.textContent = modelLabel(m, mode);
        // A key that may only use the server picks among what it serves.
        option.disabled = !editable && m.id !== here;
        optgroup.appendChild(option);
      });
      select.appendChild(optgroup);
    });
    if (here && !models.some(function (m) { return m.id === here; })) {
      // A model the server serves from its own config: shown as it is.
      const option = document.createElement("option");
      option.value = here;
      option.textContent = t("{model} (served)", "{model} (đang phục vụ)", {model: here});
      select.appendChild(option);
    }
    select.value = here;
    if (!editable) {
      // What the card sends is what the server serves (Save keeps it).
      select._current = here || select._current;
    }
    select._onPick = function () {
      const value = select.value;
      if (!editable) {
        select._current = value;
        return;
      }
      const entry = models.filter(function (m) { return m.id === value; })[0];
      if (!window.confirm(pickQuestion(kind, entry, value, mode))) {
        select.value = here;
        return;
      }
      startSetup(provider, el, setupChange(res, kind, value, mode));
    };
    drawRowMode(provider, el, res, select);
  }

  /**
   * The CPU | GPU of a row: the row's mode highlighted; the other one moves this row's model
   * there (or, with nothing chosen, shows that mode's list). Disabled, with why, where the
   * server cannot run it or this key may not change the server.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {!HTMLElement} select The row's select.
   */
  function drawRowMode(provider, el, res, select) {
    const seg = select._seg;
    if (!seg) {
      return;
    }
    const editable = canChange(res);
    const locked = lockedReason(res);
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
      btn.disabled = on || !editable || !state.supported;
      if (on) {
        btn.title = t("Where the server runs this model", "Nơi server chạy model này");
      } else if (!state.supported) {
        btn.title = state.reason
          ? t("{mode}: not supported — {reason}", "{mode}: không hỗ trợ — {reason}", {mode: mode.toUpperCase(), reason: state.reason})
          : t("{mode}: not supported", "{mode}: không hỗ trợ", {mode: mode.toUpperCase()});
      } else if (!editable) {
        btn.title = locked;
      }
      btn.addEventListener("click", function () {
        switchRowMode(provider, el, res, select, mode);
      });
      seg.appendChild(btn);
    });
  }

  /**
   * The other mode was pressed on a row.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   */
  function switchRowMode(provider, el, res, select, mode) {
    const kind = select.dataset.kind;
    if (!res.per_model) {
      // An omnia-infer before 0.5 runs every model in one mode: the whole server moves.
      switchWholeServer(provider, el, res, mode);
      return;
    }
    const current = select.value;
    if (!current) {
      // Nothing chosen on this row: the other mode's list, nothing asked of the server.
      select._mode = mode;
      drawRow(provider, el, res, select);
      return;
    }
    const target = modelIn(res, kind, current, mode);
    if (!target) {
      window.alert(t("No model of this kind runs in {mode} mode on this server.",
        "Server này không có model loại này chạy được ở chế độ {mode}.", {mode: mode.toUpperCase()}));
      return;
    }
    const question = target.id === current
      ? t("Run {model} on {mode}? What that needs is downloaded first.",
        "Chạy {model} trên {mode}? Những gì cần cho việc đó sẽ được tải trước.",
        {model: current, mode: mode.toUpperCase()})
      : t("{model} is not listed for {mode}: use {other}, that mode's default, instead?",
        "{model} không có trong danh sách của {mode}: dùng {other}, model mặc định của chế độ đó, thay thế?",
        {model: current, mode: mode.toUpperCase(), other: target.id});
    if (!window.confirm(question)) {
      return;
    }
    select._mode = mode;
    startSetup(provider, el, setupChange(res, kind, target.id, mode));
  }

  /**
   * `model` among `kind`'s models in `mode`, else that mode's default (else recommended, else
   * the first that runs there); null when the mode lists none.
   * @param {!Object} res The capability payload.
   * @param {string} kind text | image | stt
   * @param {string} model The row's model.
   * @param {string} mode The mode.
   * @return {?Object} The model entry.
   */
  function modelIn(res, kind, model, mode) {
    const models = ((res.models || {})[kind] || {})[mode] || [];
    const same = models.filter(function (m) { return m.id === model; })[0];
    if (same) {
      return same;
    }
    const runs = models.filter(function (m) { return m.viable !== false; });
    return runs.filter(function (m) { return m.default; })[0] ||
      runs.filter(function (m) { return m.recommended; })[0] || runs[0] || null;
  }

  /**
   * What to send for one row's pick: that kind's {model, mode} (0.5+), or the older form.
   * @param {!Object} res The capability payload.
   * @param {string} kind text | image | stt
   * @param {string} model The model ("" serves none of the kind).
   * @param {string} mode The mode.
   * @return {!Object}
   */
  function setupChange(res, kind, model, mode) {
    if (res.per_model) {
      const selection = {};
      selection[kind] = kind === "stt" ? (model ? [{model: model, mode: mode}] : []) : {model: model, mode: mode};
      return {selection: selection};
    }
    return kind === "stt" ? {stt: model ? [model] : []} : {text: model};
  }

  /**
   * An older server (one mode for all) switched: every model reloads in `mode`, and each the
   * catalog marks not viable there is swapped for that mode's default, after one confirm.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {string} mode The mode switched to.
   */
  function switchWholeServer(provider, el, res, mode) {
    const swaps = modeSwaps(res, mode);
    const lines = [t(
      "This server runs every model in one mode: switch it to {mode}? Its models reload in that mode, and what that mode needs is downloaded first.",
      "Server này chạy mọi model ở cùng một chế độ: chuyển nó sang {mode}? Các model sẽ nạp lại ở chế độ đó, và những gì chế độ đó cần sẽ được tải trước.",
      {mode: mode.toUpperCase()})];
    swaps.forEach(function (swap) { lines.push(swapLine(swap, mode)); });
    if (!window.confirm(lines.join("\n\n"))) {
      return;
    }
    const change = {mode: mode};
    swaps.forEach(function (swap) {
      if (swap.kind === "stt") {
        change.stt = swap.to ? [swap.to] : [];
      } else {
        change.text = swap.to;
      }
    });
    startSetup(provider, el, change);
  }

  /**
   * The models the server serves now that its catalog marks not viable in `mode` (an older
   * server keeps its selection across a switch): each swapped for that mode's default.
   * @param {!Object} res The capability payload.
   * @param {string} mode The mode switched to.
   * @return {!Array<{kind: string, from: string, to: string}>}
   */
  function modeSwaps(res, mode) {
    const swaps = [];
    ["text", "stt"].forEach(function (kind) {
      const served = servedOf(res, kind);
      const models = ((res.models || {})[kind] || {})[mode] || [];
      const entry = served && models.filter(function (m) { return m.id === served.model; })[0];
      if (!entry || entry.viable !== false) {
        return;
      }
      const to = modelIn(res, kind, "", mode);
      swaps.push({kind: kind, from: served.model, to: to ? to.id : ""});
    });
    return swaps;
  }

  /**
   * What the switch question says of one swap.
   * @param {{kind: string, from: string, to: string}} swap The swap.
   * @param {string} mode The mode switched to.
   * @return {string}
   */
  function swapLine(swap, mode) {
    if (!swap.to) {
      return t("{model} is not recommended in {mode} mode, and that mode has no default: the server stops serving it.",
        "{model} không khuyên dùng ở chế độ {mode}, và chế độ đó không có model mặc định: server sẽ ngừng phục vụ nó.",
        {model: swap.from, mode: mode.toUpperCase()});
    }
    return t("{model} is not recommended in {mode} mode: it is replaced by {other}, that mode's default.",
      "{model} không khuyên dùng ở chế độ {mode}: nó sẽ được thay bằng {other}, model mặc định của chế độ đó.",
      {model: swap.from, mode: mode.toUpperCase(), other: swap.to});
  }

  /**
   * Why the rows cannot change the server from this card, or "" when they can.
   * @param {!Object} res The capability payload.
   * @return {string}
   */
  function lockedReason(res) {
    const control = res.control;
    if (!control) {
      return t("Shown only: this server's version cannot be changed from Omnia.",
        "Chỉ để xem: phiên bản server này không đổi được từ Omnia.");
    }
    if (control.can_setup) {
      return "";
    }
    if (control.reason_code === "not_managed") {
      return t("This server runs a hand-written config: its models and modes are fixed. Move it to a managed home to choose them here.",
        "Server này chạy theo tệp cấu hình viết tay: model và chế độ của nó cố định. Chuyển nó sang một managed home để chọn được ở đây.");
    }
    if (control.reason_code === "not_admin") {
      return t("This key can only use the server: paste an admin key to choose its models.",
        "Key này chỉ dùng được server: hãy dán một admin key để chọn model cho nó.");
    }
    return control.reason;
  }

  /**
   * The models line of an omnia-infer card: what the server serves, each with its mode, or that
   * nothing is chosen yet (a model-free install) and how to choose — never a bare "0 models".
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   */
  function servedLine(el, res) {
    const note = el.querySelector(".sn-key-models-count");
    if (!note) {
      return;
    }
    const served = [];
    (res.kinds || []).forEach(function (kind) {
      const selection = ((res.selection || {}).models || {})[kind] || [];
      selection.forEach(function (entry) {
        const mode = entry.mode || (res.selection || {}).mode || "cpu";
        served.push(t("{model} ({mode})", "{model} ({mode})", {model: entry.model, mode: mode.toUpperCase()}));
      });
    });
    note.className = "sn-key-models-note sn-key-models-count" + (served.length ? " sn-key-ok" : "");
    if (served.length) {
      note.textContent = t("Serving: {models}.", "Đang phục vụ: {models}.", {models: served.join(" · ")});
    } else if (canChange(res)) {
      note.textContent = t("No model chosen yet — pick one per row.",
        "Chưa chọn model nào — hãy chọn ở từng dòng.");
    } else {
      note.textContent = t("No model chosen yet — paste an admin key to choose models.",
        "Chưa chọn model nào — hãy dán một admin key để chọn model.");
    }
  }

  /**
   * The GPU row follows the card's models: usable (and Stop frees only the GPU's models, on a
   * server that runs each model in its own mode) while one of them runs on the GPU; blurred
   * and not clickable while none does. A server without a catalog leaves it as it is.
   * @param {!HTMLElement} el The card element.
   * @param {?Object} res The capability payload, or null for a server without one.
   */
  function gpuRowFollows(el, res) {
    const row = el.querySelector(".sn-key-server");
    if (!row) {
      return;
    }
    const off = !!res && !res.gpu_in_use;
    el._gpuOnly = !!(res && res.per_model);
    row.classList.toggle("sn-key-server-off", off);
    row.setAttribute("aria-disabled", off ? "true" : "false");
    row.title = off ? t("No model on this card runs on the GPU.", "Không model nào của thẻ này chạy trên GPU.") : "";
    [".sn-key-stop-gpu", ".sn-key-idle", ".sn-key-idle-apply"].forEach(function (selector) {
      const node = row.querySelector(selector);
      if (node) {
        node.disabled = off;
      }
    });
  }

  /**
   * "qwen3-1.7b-q4_k_m — CPU · 1107 MB · the default · downloaded".
   * @param {!Object} m A model entry.
   * @param {string} mode The mode it is listed for.
   * @return {string}
   */
  function modelLabel(m, mode) {
    // Where it runs, always: a speech model stays on the CPU in GPU mode on a Mac.
    const facts = [(m.runs_on || mode).toUpperCase()];
    if (m.size_mb) {
      facts.push(t("{size} MB", "{size} MB", {size: m.size_mb}));
    }
    if (m.default) {
      facts.push(t("the default", "mặc định"));
    }
    facts.push(m.present ? t("downloaded", "đã tải") : t("not downloaded yet", "chưa tải"));
    if (!m.viable && mode === "cpu") {
      facts.push(t("not recommended on CPU (slow)", "không khuyên dùng trên CPU (chậm)"));
    } else if (!m.viable) {
      facts.push(t("slow here", "chậm trên máy này"));
    }
    if (m.fits === false) {
      facts.push(t("may not fit", "có thể không đủ bộ nhớ"));
    }
    return m.id + " — " + facts.join(" · ");
  }

  /**
   * What to ask before a pick: what is downloaded, where it runs, and any warning.
   * @param {string} kind text | image | stt
   * @param {?Object} entry The model picked ("(none)": null).
   * @param {string} value Its id.
   * @param {string} mode The mode.
   * @return {string}
   */
  function pickQuestion(kind, entry, value, mode) {
    if (!value) {
      return kind === "stt"
        ? t("Stop serving a speech model?", "Ngừng phục vụ model giọng nói?")
        : kind === "image"
          ? t("Stop serving an image model?", "Ngừng phục vụ model ảnh?")
          : t("Stop serving a text model?", "Ngừng phục vụ model văn bản?");
    }
    let question = entry && !entry.present && entry.size_mb
      ? t("Download {model} (~{size} MB) and run it on {mode}?", "Tải {model} (~{size} MB) và chạy nó trên {mode}?",
        {model: value, size: entry.size_mb, mode: mode.toUpperCase()})
      : t("Run {model} on {mode}?", "Chạy {model} trên {mode}?", {model: value, mode: mode.toUpperCase()});
    if (entry && !entry.viable && mode === "cpu") {
      question += " " + t("It is slow on the CPU.", "Nó chạy chậm trên CPU.");
    }
    if (entry && entry.fits === false) {
      question += " " + t("It may not fit in this computer's memory.", "Nó có thể không đủ bộ nhớ của máy này.");
    }
    return question;
  }

  /**
   * Disable the rows' lists and modes while a job runs: one change at a time.
   * @param {!HTMLElement} el The card element.
   */
  function lockPickers(el) {
    catalogRows(el).forEach(function (select) {
      select.disabled = true;
      if (select._seg) {
        Array.prototype.forEach.call(select._seg.querySelectorAll(".sn-seg-btn"), function (btn) {
          btn.disabled = true;
        });
      }
    });
  }

  /**
   * Put what the server serves now into the card's rows: what Python wrote onto the card.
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
      } else if (select._catalog) {
        select._current = remembered[key];  // the rows are drawn again from a fresh report
      } else {
        chooseModel(select, remembered[key]);
      }
    });
  }

  /**
   * Ask the server for a change, and follow the job it starts.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} change {selection: {kind: {model, mode}}} (0.5+), or the older {mode} |
   *     {text} | {stt}.
   */
  function startSetup(provider, el, change) {
    setupFollowing[provider] = true;
    // What the server serves is about to change: the pickers' lists kept from before would
    // go on badging the old selection as served.
    if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    window.__snEndpointSetup(provider, {running: true, step_label: t("Asking the server…", "Đang hỏi server…"), percent: -1});
    const data = endpointAccess(el);
    data.provider = provider;
    Object.keys(change).forEach(function (key) {
      data[key] = change[key];
    });
    send("endpoint_setup", data, null);
  }

  /**
   * Ask for the job's state in `delay` ms (one poll pending per endpoint). The card is found
   * when the timer fires: Keys may have been drawn again meanwhile (an endpoint added), and
   * the poll goes on with the new card.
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
      send("endpoint_setup_status", data, null);
    }, delay);
  }

  /**
   * Receive a setup job's state: draw the step, percent and Cancel; poll again while it runs;
   * at the end write the served models into the card's rows and ask for the report again.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The job payload | {unsupported} | {error, error_code}.
   */
  window.__snEndpointSetup = function (provider, res) {
    const el = endpointCard(provider);
    const box = el && el.querySelector(".sn-key-setup");
    if (!box) {
      return;
    }
    res = res || {};
    if (res.state === "done") {
      // The boxes follow what Python wrote onto the card (a job asked for from this session;
      // only the kinds it named): a later Save must not put the old model back. The pickers'
      // lists of this server's models are asked anew whatever job it was.
      fillModelBoxes(el, res.remembered || {});
      if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    }
    const missed = res.error && !res.state && !res.error_code;
    if (missed && setupFollowing[provider] && (setupMisses[provider] || 0) < SETUP_MISSES_MAX) {
      // The server did not answer this once (a timeout, a 502): the job goes on there. Say
      // so beside the bar and ask again, more slowly.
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
        !setupFollowing[provider]) {
      // A job that ended before this card was drawn (or already said): what the row shows
      // now — the result line just written under it — stays.
      return;
    }
    box.innerHTML = "";
    if (res.unsupported) {
      if (setupFollowing[provider]) {
        // The server stopped offering its setup API mid-change: drawn again as it is now.
        delete setupFollowing[provider];
        delete setupForeign[provider];
        loadEndpointCapabilities(provider, el, true);
      }
      return;
    }
    if (res.error && !res.state) {
      box.appendChild(modeNote(res.error, true));
      const aboutJob = ["busy", "too_late", "no_job"].indexOf(res.error_code) >= 0;
      if (aboutJob && setupFollowing[provider]) {
        // Refused because a job is (or was just) running: that job goes on, so the row
        // keeps following it — its progress, its Cancel and its end — but it is not the
        // learner's pick, and its end will not be said as if it were.
        if (res.error_code === "busy") {
          setupForeign[provider] = true;
        }
        pollSetup(provider, 500);
        return;
      }
      const wasFollowing = !!setupFollowing[provider];
      delete setupFollowing[provider];
      delete setupMisses[provider];
      delete setupForeign[provider];
      if (wasFollowing) {
        // The pick was refused (disk full, an unknown model…) or the server stopped
        // answering: nothing runs, so the row is drawn again from a fresh report, its
        // pickers usable (or locked with their reason), the refusal said under it.
        setupSaid[provider] = {text: res.error, isErr: true};
        loadEndpointCapabilities(provider, el, true);
      }
      return;
    }
    delete setupMisses[provider];
    if (res.running) {
      const head = document.createElement("div");
      head.className = "sn-key-models-note";
      head.textContent = res.percent >= 0
        ? t("{step} — {percent}%", "{step} — {percent}%", {step: res.step_label, percent: res.percent})
        : res.step_label;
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
      if (res.name) {
        box.appendChild(modeNote(res.total_mb
          ? t("{name} — {done} of {total} MB", "{name} — {done}/{total} MB", {name: res.name, done: res.done_mb, total: res.total_mb})
          : res.name));
      }
      if (res.cancellable) {
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "sn-btn sn-key-setup-cancel";
        cancel.textContent = t("Cancel", "Hủy");
        cancel.addEventListener("click", function () {
          cancel.disabled = true;
          const data = endpointAccess(el);
          data.provider = provider;
          send("endpoint_setup_cancel", data, null);
        });
        box.appendChild(cancel);
      }
      if (res.state) {
        setupFollowing[provider] = true;
        pollSetup(provider, 1000);
      }
      lockPickers(el);
      if (setupForeign[provider]) {
        box.appendChild(modeNote(t("The server is still busy with an earlier change; pick again once it is done.",
          "Server vẫn đang bận với một thay đổi trước đó; hãy chọn lại khi nó xong.")));
      }
      return;
    }
    const wasFollowing = !!setupFollowing[provider];
    delete setupFollowing[provider];
    const foreign = !!setupForeign[provider];
    delete setupForeign[provider];
    if (res.state === "done" || res.state === "failed" || res.state === "cancelled") {
      let said = res.state === "done" ? t("Done: the server serves what you picked.", "Xong: server đang phục vụ model bạn đã chọn.") : res.error;
      if (foreign) {
        said = t("An earlier change on the server has ended; yours was not made: pick it again.",
          "Một thay đổi trước đó trên server đã xong; lựa chọn của bạn chưa được thực hiện: hãy chọn lại.");
      }
      if (said) {
        setupSaid[provider] = {text: said, isErr: res.state === "failed"};
      }
      // Drawn again from a fresh report, which says it under the row.
      loadEndpointCapabilities(provider, el, true);
    } else if (res.error) {
      box.appendChild(modeNote(res.error, true));
    } else if (wasFollowing) {
      // No job any more (the server restarted mid-change): say so, and draw the row again
      // from what it serves now, its pickers usable.
      setupSaid[provider] = {text: t(
        "The server no longer reports your change (it may have restarted): check what it serves below, and pick again if needed.",
        "Server không còn báo về thay đổi của bạn (có thể nó đã khởi động lại): hãy xem nó đang phục vụ gì bên dưới, và chọn lại nếu cần."), isErr: true};
      loadEndpointCapabilities(provider, el, true);
    }
  };

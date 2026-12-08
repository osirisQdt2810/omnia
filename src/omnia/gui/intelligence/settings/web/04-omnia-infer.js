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
  const OINF_BUSY = ["installing", "starting", "stopping", "restarting", "uninstalling", "updating"];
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
      case "updating":
        return t("Updating omnia-infer…", "Đang cập nhật omnia-infer…");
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
    modelLibraryFollows(st);
    // Not installed: the model list's install card says what it is for and installs it
    // (04-model-library.js); the row has nothing to add until something happened.
    oinfEl.hidden = st.state === "not_installed" && !st.failure && !st.notice;
    if (oinfEl.hidden) {
      return;
    }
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
    if (st.update) {
      // An install older than this Omnia's pin: Update installs over it, the models kept.
      main.appendChild(oinfLine(st.update, "sn-err"));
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
   * "Add it in 🔑 Keys as an endpoint to use it", with an ⓘ saying how (gui/shell/kit/web/info-marker.js).
   * @return {!HTMLElement}
   */
  function oinfAddHint() {
    const line = oinfLine(t("Add it in 🔑 Keys as an endpoint to use it",
      "Thêm nó làm endpoint trong 🔑 Key để dùng"));
    line.appendChild(omniaInfoMarker(t("Add it in 🔑 Keys", "Thêm trong 🔑 Key"), t(
      "In 🔑 Keys, name an endpoint and press Add endpoint. Paste this Address as its Base URL and this API key as its API key, then Save.\n\nPrepare models in the list below first; then pick them on that card, each on CPU or GPU, press Save (their weights download then), and choose the endpoint wherever you pick a model.",
      "Trong 🔑 Key, đặt tên cho một endpoint rồi bấm Thêm endpoint. Dán Địa chỉ này vào Base URL và API key này vào API key, rồi bấm Lưu.\n\nHãy chuẩn bị model trong danh sách bên dưới trước; sau đó chọn chúng trên thẻ đó, mỗi model chạy CPU hay GPU, bấm Lưu (lúc đó trọng số mới được tải), và chọn endpoint này ở bất cứ đâu bạn chọn model.")));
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
      ["update", t("Update", "Cập nhật"), true],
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
   * @param {string} action install | update | cancel | restart | stop | new_key | show_log |
   *     uninstall.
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
      "Uninstall omnia-infer? Its runtimes and models are removed from this computer. Its key is kept for the next install, and endpoints you added stay in 🔑 Keys.",
      "Gỡ cài đặt omnia-infer? Runtime và các model của nó sẽ bị xóa khỏi máy tính này. Key của nó được giữ cho lần cài sau, và các endpoint bạn đã thêm vẫn còn trong 🔑 Key."))) {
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
  // An omnia-infer 0.6 server says what it offers to pick (GET /admin/models with
  // its machine and its selection): per kind (text, image, speech, sound, sentence embedding) and
  // per mode, every model whose runtime the server has prepared, each "Ready" (its weights are
  // there) or "Downloads N" (what its pick fetches). Each model row of the card is a list of
  // that kind's models beside CPU | GPU (ADR-067). A pick is only the card's until Save: Save
  // sends every changed row in ONE PUT /admin/selection (an admin key, which may be the API key
  // itself), and the block under the rows shows the job — the weights downloading, then the
  // model loading — with Cancel. An unsaved pick sends nothing. A key that may only use the
  // server can choose among what it serves, and is told to paste an admin key; a mode the server
  // cannot run is disabled with its reason. A server that is not an omnia-infer keeps the card's
  // plain lists, with no mode.

  // The poll of each endpoint's running job, by provider id.
  const setupTimers = {};
  // The endpoints whose job this page is following (started here, or found running): only their
  // end is said and redrawn, so a job that ended before the card opened is not "done" again.
  const setupFollowing = {};
  // The job each endpoint's poll asks about, by provider id.
  const setupJob = {};
  // What to say under an endpoint's rows once they are drawn again after its job ended.
  const setupSaid = {};
  // Polls in a row that could not reach the server, by provider id (a job is followed through
  // a few of them, more slowly, before the card gives up on it).
  const setupMisses = {};
  const SETUP_MISSES_MAX = 5;
  // When each card last asked its server what it offers, by provider id: an opened list asks
  // again only CAPS_GAP after that (the same gap the shared model picker keeps).
  const capsAskedAt = {};
  const CAPS_GAP = 2000;
  // The cards asking again with their unsaved picks kept (see refreshEndpointCapabilities).
  const capsKeepPicks = {};
  // The two modes, CPU first: CPU always works.
  const MODES = ["cpu", "gpu"];
  // The kinds served as a list: "(none)" clears them. One model of the others is always
  // served once picked.
  const LIST_KINDS = ["stt", "tts"];

  /**
   * The block under an endpoint card's model rows: the job's line, and what the server says
   * (why the rows are read-only, a mode it cannot run, a pick not saved yet).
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
   * Ask the card's server what it offers (the reply arrives in __snEndpointCapabilities).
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
   * Ask a card's server again what it offers, keeping the card's unsaved picks: one of its
   * lists opened (not within CAPS_GAP of its last ask), or a job on Native runtimes → Models
   * ended (`force`). Never while a pick's job runs on it (its rows are locked until it ends,
   * and the end reads the server again anyway), and never starting the server (`auto`).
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
   * A Prepare, Remove or Update on Native runtimes → Models ended: every omnia-infer card on
   * the page asks its server again, so its lists offer what is ready now.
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
   * Receive what an endpoint's server offers, and draw its model rows from it.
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
        // A pick's result (a refusal, say) is said once, even when the server is down now.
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
    if (!canChange(res)) {
      notes.appendChild(modeNote(t(
        "This key can only use the server: paste an admin key to choose its models.",
        "Key này chỉ dùng được server: hãy dán một admin key để chọn model cho nó.")));
    }
    const gpu = (res.modes && res.modes.gpu) || {};
    if (!gpu.supported) {
      // Said and disabled, nothing more: no fallback, no install, no "try anyway".
      notes.appendChild(modeNote(gpu.reason
        ? t("GPU: not supported — {reason}", "GPU: không hỗ trợ — {reason}", {reason: gpu.reason})
        : t("GPU: not supported", "GPU: không hỗ trợ")));
    }
    if (canChange(res)) {
      // A pick started earlier (another window, before a reload) is followed, not hidden.
      pollSetup(provider, 0);
    }
  };

  /**
   * Whether this key may change what the server serves.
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
    if (select._catalog) {
      select._catalog = false;
      select._pick = null;
      select.disabled = false;
      // Still loading the plain list: said in it, as for any plain row.
      fillModelSelect(select, modelsLoading[el.dataset.provider] ? {loading: true} : null);
    }
  }

  /**
   * What the server serves as `kind`, first one: {model, mode, loaded}, or null. Selected is
   * not loaded: a selected model loads on first use, and the server stops it when idle.
   * @param {!Object} res The catalog payload.
   * @param {string} kind text | image | stt | tts | embeddings
   * @return {?{model: string, mode: string, loaded: boolean}}
   */
  function servedOf(res, kind) {
    const served = (((res.selection || {}).models || {})[kind] || [])[0];
    if (!served || !served.model) {
      return null;
    }
    return {model: served.model, mode: served.mode || "cpu", loaded: !!served.loaded};
  }

  /**
   * Draw every model row whose kind the server lists; the others keep their plain list. The
   * models line above the GPU row says what the server serves.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {boolean=} keep A refresh (see refreshEndpointCapabilities): a row's unsaved pick,
   *     and its mode, stay while the server still offers what it picked.
   */
  function drawServerRows(provider, el, res, keep) {
    modelSelects(el).forEach(function (select) {
      if ((res.kinds || []).indexOf(select.dataset.kind) < 0) {
        plainRow(el, select);
        return;
      }
      const served = servedOf(res, select.dataset.kind);
      // The row's mode: where the server runs its model, else the one the card keeps, else
      // the first the server can run.
      const supported = MODES.filter(function (m) { return ((res.modes || {})[m] || {}).supported; });
      const pick = keep && select._catalog ? select._pick : null;
      select._pick = null;
      select._mode = (pick && supported.indexOf(pick.mode) >= 0 && pick.mode) ||
        (served && served.mode) || (supported.indexOf(select._savedMode) >= 0 && select._savedMode) ||
        supported[0] || "cpu";
      drawRow(provider, el, res, select, pick ? pick.model : served ? served.model : "");
      if (pick && pick.mode === select._mode && select.value === pick.model) {
        select._pick = pick;
      }
    });
    servedLine(el, res);
    drawPending(el);
  }

  /**
   * One row: its mode's prepared models in the list, each Ready or "Downloads N", and CPU | GPU
   * beside it. The sizes of a family (two or more listed) are grouped under its name, smallest
   * first; the other models come under Recommended, then Prepared on this server. `value` is
   * selected.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} value The model to show selected ("" for none).
   */
  function drawRow(provider, el, res, select, value) {
    const kind = select.dataset.kind;
    const mode = select._mode;
    const editable = canChange(res);
    const served = servedOf(res, kind);
    const here = served && served.mode === mode ? served.model : "";
    // A key that may only use the server gets only what it serves.
    const models = (((res.models || {})[kind] || {})[mode] || []).filter(function (m) {
      return editable || m.id === here;
    });
    select._catalog = true;
    select.disabled = false;
    select.textContent = "";
    const none = document.createElement("option");
    none.value = "";
    none.textContent = editable && LIST_KINDS.indexOf(kind) >= 0 ? t("(none)", "(không có)") : t("(not set)", "(chưa đặt)");
    // One text (image, sentence-vectors) model is always served once picked: there is no
    // "none" to pick instead.
    none.disabled = !!served && LIST_KINDS.indexOf(kind) < 0;
    select.appendChild(none);
    const sizes = {};
    models.forEach(function (m) {
      if (m.family) { sizes[m.family] = (sizes[m.family] || 0) + 1; }
    });
    const inFamily = function (m) { return !!m.family && sizes[m.family] > 1; };
    const singles = models.filter(function (m) { return !inFamily(m); });
    // [label, models, whether its label is a family's]: Python already lists a family's sizes
    // together, smallest first.
    const groups = [[t("Recommended", "Khuyên dùng"), singles.filter(function (m) { return m.recommended; }), false]];
    models.forEach(function (m, index) {
      const first = models.map(function (x) { return x.family; }).indexOf(m.family) === index;
      if (inFamily(m) && first) {
        groups.push([m.family, models.filter(function (x) { return x.family === m.family; }), true]);
      }
    });
    groups.push([t("Prepared on this server", "Đã chuẩn bị trên server này"),
      singles.filter(function (m) { return !m.recommended; }), false]);
    groups.forEach(function (group) {
      if (!group[1].length) {
        return;
      }
      const optgroup = document.createElement("optgroup");
      optgroup.label = group[0];
      group[1].forEach(function (m) {
        const option = document.createElement("option");
        option.value = m.id;
        option.textContent = modelLabel(m, mode, m.id === here, m.id === here && served.loaded,
          group[2] && m.recommended);
        optgroup.appendChild(option);
      });
      select.appendChild(optgroup);
    });
    if (here && !models.some(function (m) { return m.id === here; })) {
      // A model the server serves from its own config: shown as it is.
      const option = document.createElement("option");
      option.value = here;
      option.textContent = t("{model} (selected)", "{model} (đã chọn)", {model: here});
      select.appendChild(option);
    }
    select.value = models.some(function (m) { return m.id === value; }) || value === here ? value : "";
    if (!editable) {
      // What the card sends on Save is what the server serves.
      select._current = here || select._current;
    }
    select._onPick = function () {
      if (!editable) {
        select._current = select.value;
        return;
      }
      notePick(el, select, res);
    };
    drawRowMode(provider, el, res, select);
  }

  /**
   * A row's pick changed (its model or its mode): kept on the card until Save, said under
   * the rows. Picking back what the server serves forgets it.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} select The row's select.
   * @param {!Object} res The catalog payload.
   */
  function notePick(el, select, res) {
    const served = servedOf(res, select.dataset.kind);
    const value = select.value;
    const same = served ? served.model === value && served.mode === select._mode : !value;
    // A cleared row names the model it showed: that one stops being served, whatever the
    // server lists first by the time Save sends it.
    select._pick = same ? null : {model: value, mode: select._mode, shown: served ? served.model : ""};
    drawPending(el);
  }

  /**
   * Under the rows: each pick not saved yet, with what Save downloads.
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
      const entry = (((caps.models || {})[select.dataset.kind] || {})[pick.mode] || [])
        .filter(function (m) { return m.id === pick.model; })[0];
      let text;
      if (!pick.model) {
        text = t("Not saved yet: stop serving this kind. Press Save to apply.",
          "Chưa lưu: ngừng phục vụ loại này. Bấm Lưu để áp dụng.");
      } else {
        // The weights' mark is Python's (one wording for the card, the pickers and the list).
        text = t("Not saved yet: {model} on {mode} ({mark}). Press Save to load it.",
          "Chưa lưu: {model} trên {mode} ({mark}). Bấm Lưu để nạp nó.",
          {model: pick.model, mode: pick.mode.toUpperCase(), mark: entry ? entry.mark : ""});
      }
      box.appendChild(modeNote(text));
    });
  }

  /**
   * The picks a Save sends: {kind: {model, mode}} for every row the learner changed.
   * @param {!HTMLElement} el The card element.
   * @return {?Object} The selection, or null when nothing changed.
   */
  function pendingSelection(el) {
    const selection = {};
    let any = false;
    catalogRows(el).forEach(function (select) {
      if (select._pick) {
        selection[select.dataset.kind] = select._pick.model
          ? {model: select._pick.model, mode: select._pick.mode}
          : {model: "", mode: select._pick.mode, shown: select._pick.shown};
        any = true;
      }
    });
    return any ? selection : null;
  }

  /**
   * The model fields Save writes itself: every one but a catalog row an admin key picks on
   * the server (the job writes those once the server serves them).
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} input A card input.
   * @return {boolean}
   */
  function savedByCard(el, input) {
    return !(input._catalog && el._caps && canChange(el._caps));
  }

  /**
   * After the card's Save: send its picks (one PUT /admin/selection) and follow the job.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   */
  function savePicks(provider, el) {
    const selection = el._caps && canChange(el._caps) ? pendingSelection(el) : null;
    el._picksSent = !!selection;
    if (!selection) {
      return;
    }
    setupFollowing[provider] = true;
    delete setupJob[provider];
    // What the server serves is about to change: the pickers' lists kept from before would
    // go on badging the old selection as served.
    if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    window.__snEndpointSetup(provider, {running: true, step_label: t("Asking the server…", "Đang hỏi server…"), percent: -1});
    const data = endpointAccess(el);
    data.provider = provider;
    data.selection = selection;
    send("endpoint_pick", data, null);
  }

  /**
   * Whether the card's last Save sent picks (their job reads the server again when it ends).
   * @param {!HTMLElement} el The card element.
   * @return {boolean}
   */
  function pendingSelectionSent(el) {
    return !!el._picksSent;
  }

  /**
   * The CPU | GPU of a row: the row's mode highlighted; the other one shows that mode's list,
   * keeping the row's model when it is prepared there too (a pick, saved by Save). Disabled,
   * with why, where the server cannot run it or this key may not change the server.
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
    const editable = canChange(res);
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
      // A mode the server cannot run, or with nothing of the row's kind prepared in it, is
      // never selectable: there is no model to put on the row there.
      const offered = (((res.models || {})[select.dataset.kind] || {})[mode] || []).length > 0;
      btn.disabled = on || !editable || !state.supported || !offered;
      if (on) {
        btn.title = t("Where the server runs this model", "Nơi server chạy model này");
      } else if (!state.supported) {
        btn.title = state.reason
          ? t("{mode}: not supported — {reason}", "{mode}: không hỗ trợ — {reason}", {mode: mode.toUpperCase(), reason: state.reason})
          : t("{mode}: not supported", "{mode}: không hỗ trợ", {mode: mode.toUpperCase()});
      } else if (!offered) {
        btn.title = el.querySelector(".sn-key-local")
          ? t("{mode}: nothing of this kind is prepared for it on this computer — prepare one in AI settings → Native runtimes.",
            "{mode}: chưa có model loại này được chuẩn bị cho nó trên máy này — hãy chuẩn bị trong Cài đặt AI → Runtime cục bộ.",
            {mode: mode.toUpperCase()})
          : t("{mode}: nothing of this kind is prepared for it on this server.",
            "{mode}: chưa có model loại này được chuẩn bị cho nó trên server này.",
            {mode: mode.toUpperCase()});
      } else if (!editable) {
        btn.title = t("This key can only use the server: paste an admin key to choose its models.",
          "Key này chỉ dùng được server: hãy dán một admin key để chọn model cho nó.");
      }
      btn.addEventListener("click", function () {
        switchRowMode(provider, el, res, select, mode);
      });
      seg.appendChild(btn);
    });
  }

  /**
   * The other mode was pressed on a row: its list, the row's model kept when it is prepared
   * there; else the learner is asked whether to take that mode's default instead (never a
   * silent "none"). Nothing is sent until Save.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   * @param {!HTMLElement} select The row's select.
   * @param {string} mode The mode pressed.
   */
  function switchRowMode(provider, el, res, select, mode) {
    const kind = select.dataset.kind;
    const current = select.value;
    const models = ((res.models || {})[kind] || {})[mode] || [];
    let target = models.filter(function (m) { return m.id === current; })[0] || null;
    if (current && !target) {
      const other = modelIn(res, kind, current, mode);
      if (!other || !window.confirm(t(
        "{model} is not prepared for {mode} on this server. Pick {other} for {mode} instead?",
        "{model} chưa được chuẩn bị cho {mode} trên server này. Chọn {other} cho {mode} thay thế?",
        {model: current, mode: mode.toUpperCase(), other: other ? (other.name || other.id) : ""}))) {
        return;  // the row stays as it was
      }
      target = other;
    }
    select._mode = mode;
    drawRow(provider, el, res, select, target ? target.id : "");
    notePick(el, select, res);
  }

  /**
   * `model` among `kind`'s models in `mode`, else that mode's default (else recommended, else
   * the first that runs there); null when the mode lists none.
   * @param {!Object} res The catalog payload.
   * @param {string} kind The row's kind.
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
   * The models line of an omnia-infer card: the models selected, each with its mode, and which
   * of them are loaded now (a selected model loads on first use and stops when idle); or that
   * nothing is chosen yet and how to choose — never a bare "0 models".
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The catalog payload.
   */
  function servedLine(el, res) {
    const note = el.querySelector(".sn-key-models-count");
    if (!note) {
      return;
    }
    const served = [];
    const loaded = [];
    Object.keys((res.selection || {}).models || {}).forEach(function (kind) {
      (res.selection.models[kind] || []).forEach(function (entry) {
        served.push(t("{model} ({mode})", "{model} ({mode})", {model: entry.model, mode: (entry.mode || "cpu").toUpperCase()}));
        if (entry.loaded && loaded.indexOf(entry.model) < 0) {
          loaded.push(entry.model);
        }
      });
    });
    const offered = (res.kinds || []).length > 0;
    note.className = "sn-key-models-note sn-key-models-count" + (served.length ? " sn-key-ok" : "");
    if (served.length) {
      note.textContent = t("Selected: {models} · loaded now: {loaded}.", "Đã chọn: {models} · đang nạp: {loaded}.",
        {models: served.join(" · "), loaded: loaded.length ? loaded.join(", ") : t("none", "không có")});
    } else if (!offered) {
      note.textContent = el.querySelector(".sn-key-local")
        ? t("Nothing prepared on this server yet: prepare models in AI settings → Native runtimes.",
          "Server này chưa chuẩn bị model nào: hãy chuẩn bị model trong Cài đặt AI → Runtime cục bộ.")
        : t("Nothing prepared on this server yet: its operator prepares models on the server.",
          "Server này chưa chuẩn bị model nào: người quản trị server sẽ chuẩn bị model ở phía server.");
    } else if (canChange(res)) {
      note.textContent = t("No model chosen yet — pick one per row, then Save.",
        "Chưa chọn model nào — hãy chọn ở từng dòng, rồi bấm Lưu.");
    } else {
      note.textContent = t("No model chosen yet — paste an admin key to choose models.",
        "Chưa chọn model nào — hãy dán một admin key để chọn model.");
    }
  }

  /**
   * The GPU row: **Stop GPU now** follows what is LOADED on the server's GPU now, never what is
   * merely selected (a selected GPU model the server stopped when idle holds no GPU memory),
   * with a muted line naming them or "GPU idle — nothing loaded"; it is blurred and not
   * clickable while nothing is. **Auto-stop after** and its Apply do not depend on that (idle
   * is the ordinary state): usable whenever the card may change the server's settings (an
   * admin key, or this computer's own runtime). A server without a catalog leaves the row as
   * it is, and says nothing.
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
   * "Qwen3 1.7B — CPU · Ready · selected" / "… · Ready · loaded" / "… — GPU · Downloads 1.1 GB".
   * "Ready" is that its weights are there (it loads on first use); only a model in memory now
   * says "loaded".
   * @param {!Object} m A model entry (its `mark`: Python's Ready / Downloads N wording).
   * @param {string} mode The mode it is listed for.
   * @param {boolean} served Whether the server has it selected in that mode.
   * @param {boolean} loaded Whether it is loaded now.
   * @param {boolean=} recommended Say it is recommended (a family's size: its group is the
   *     family's, not Recommended).
   * @return {string}
   */
  function modelLabel(m, mode, served, loaded, recommended) {
    const facts = [mode.toUpperCase(), m.mark];
    if (recommended) {
      facts.push(t("recommended", "khuyên dùng"));
    }
    if (served) {
      facts.push(loaded ? t("loaded", "đã nạp") : t("selected", "đã chọn"));
    }
    if (m.viable === false) {
      facts.push(mode === "cpu" ? t("not recommended on CPU (slow)", "không khuyên dùng trên CPU (chậm)")
        : t("slow here", "chậm trên máy này"));
    }
    return (m.name || m.id) + " — " + facts.join(" · ");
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
        select._current = remembered[key];  // the rows are drawn again from a fresh reading
      } else {
        chooseModel(select, remembered[key]);
      }
    });
  }

  /**
   * Ask for the job's state in `delay` ms (one poll pending per endpoint). The card is found
   * when the timer fires: Keys may have been drawn again meanwhile.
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
      data.job_id = setupJob[provider] || "";
      send("endpoint_job", data, null);
    }, delay);
  }

  /**
   * Receive a pick's job: draw the step, percent and Cancel; poll again while it runs; at the
   * end write the served models into the card's rows and read the server again.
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
    if (res.job_id) {
      setupJob[provider] = res.job_id;
    }
    if (res.state === "done") {
      // The boxes follow what Python wrote onto the card (a pick saved in this session; only
      // the kinds it named): a later Save must not put the old model back. The pickers' lists
      // of this server's models are asked anew whatever job it was.
      fillModelBoxes(el, res.remembered || {});
      if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    }
    const missed = res.error && !res.state && !res.error_code;
    if (missed && setupFollowing[provider] && setupJob[provider] &&
        (setupMisses[provider] || 0) < SETUP_MISSES_MAX) {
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
      // A job that ended before this card was drawn (or already said): nothing to say.
      return;
    }
    box.innerHTML = "";
    if (res.unsupported) {
      delete setupFollowing[provider];
      return;
    }
    if (res.error && !res.state) {
      // The pick was refused (not prepared, a busy server…) or the server stopped answering:
      // nothing runs, so the rows are drawn again from a fresh reading, the refusal said
      // under them.
      box.appendChild(modeNote(res.error, true));
      const wasFollowing = !!setupFollowing[provider];
      delete setupFollowing[provider];
      delete setupMisses[provider];
      delete setupJob[provider];
      if (wasFollowing) {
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
      if (res.cancellable && res.job_id) {
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "sn-btn sn-key-setup-cancel";
        cancel.textContent = t("Cancel", "Hủy");
        cancel.addEventListener("click", function () {
          cancel.disabled = true;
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
      lockPickers(el);
      return;
    }
    const wasFollowing = !!setupFollowing[provider];
    delete setupFollowing[provider];
    delete setupJob[provider];
    if (res.state === "done" || res.state === "failed" || res.state === "cancelled") {
      const said = res.state === "done"
        ? t("Done: the server serves what you picked.", "Xong: server đang phục vụ model bạn đã chọn.")
        : res.state === "cancelled"
          ? t("Cancelled; nothing was changed.", "Đã hủy; chưa có gì thay đổi.")
          : res.error;
      if (said) {
        setupSaid[provider] = {text: said, isErr: res.state === "failed"};
      }
      // Drawn again from a fresh reading, which says it under the rows.
      loadEndpointCapabilities(provider, el, true);
    } else if (wasFollowing) {
      // No job any more (the server restarted mid-pick): say so, and draw the rows again
      // from what it serves now, its pickers usable.
      setupSaid[provider] = {text: t(
        "The server no longer reports your pick (it may have restarted): check what it serves below, and pick again if needed.",
        "Server không còn báo về lựa chọn của bạn (có thể nó đã khởi động lại): hãy xem nó đang phục vụ gì bên dưới, và chọn lại nếu cần."), isErr: true};
      loadEndpointCapabilities(provider, el, true);
    }
  };

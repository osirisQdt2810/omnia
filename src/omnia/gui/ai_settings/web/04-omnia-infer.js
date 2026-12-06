  /**
   * AI settings page — the omnia-infer part of the page IIFE (after 04-runtimes).
   * The omnia-infer (local) row on Native runtimes (ADR-049), and the Models & mode row of an
   * endpoint card in 🔑 Keys: the one place a server's mode and models are chosen, for this
   * computer's omnia-infer and a remote one alike.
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
      main.appendChild(oinfLine(t("This computer: {platform}. Installs omnia-infer (~200 MB) and starts it in CPU mode with no model; you then pick its models and mode in 🔑 Keys, and only what you pick is downloaded.",
        "Máy tính này: {platform}. Sẽ cài omnia-infer (~200 MB) và chạy ở chế độ CPU, chưa có model nào; sau đó bạn chọn model và chế độ trong 🔑 Key, và chỉ tải những gì bạn chọn.",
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
    if (st.state === "running" || st.state === "idle" || st.state === "stopped") {
      main.appendChild(oinfLine(t("Its models and mode: 🔑 Keys → its endpoint card → Models & mode.",
        "Model và chế độ của nó: 🔑 Key → thẻ endpoint của nó → Model & chế độ.")));
    }
    if (st.state === "running" && st.address) {
      main.appendChild(oinfCopyLine(t("Address", "Địa chỉ"), st.address, "address", false));
      main.appendChild(oinfCopyLine(t("API key", "API key"), st.key, "key", true));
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
      "Uninstall omnia-infer? Its engine, models and key are removed from this computer; the endpoint stays in 🔑 Keys.",
      "Gỡ cài đặt omnia-infer? Engine, các model và key của nó sẽ bị xóa khỏi máy tính này; endpoint vẫn còn trong 🔑 Key."))) {
      return;
    }
    if (action === "new_key" && !window.confirm(t(
      "Make a new key? Other programs using the old key will stop working until you give them the new one.",
      "Tạo key mới? Các chương trình khác đang dùng key cũ sẽ ngừng chạy cho đến khi bạn đưa key mới cho chúng."))) {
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


  // --- Models & mode on an endpoint's card ---------------------------------------------
  // An omnia-infer server says what it can run (GET /capabilities): its modes, and per kind
  // (text, speech) every model with its size, whether it fits and is worth running in each
  // mode, which are recommended and which are downloaded. The row draws Mode (CPU | GPU) and a
  // picker per kind. A pick asks the server to change (PUT /setup, an admin key): it downloads
  // what is missing and loads it while the row shows the step, the percent and Cancel. Without
  // an admin key, or on a server run from a hand-written config, the row is shown read-only
  // with the reason. A server with no /capabilities keeps the card as it was.

  // The poll of each endpoint's running setup job, by provider id.
  const setupTimers = {};
  // The endpoints whose job this page is following (started here, or found running): only their
  // end is said and redrawn, so a job that ended before the card opened is not "done" again.
  const setupFollowing = {};
  // What to say under an endpoint's row once it is drawn again after its job ended.
  const setupSaid = {};
  // Polls in a row that could not reach the server, by provider id (a job is followed through
  // a few of them, more slowly, before the row gives up on it).
  const setupMisses = {};
  const SETUP_MISSES_MAX = 5;
  // Endpoints whose followed job is not the learner's pick (refused as busy): its end is said
  // as an earlier change finishing, never as what they picked.
  const setupForeign = {};

  /**
   * The Models & mode line of an endpoint card, filled when the server answers.
   * @return {!HTMLElement}
   */
  function modelsModeRow() {
    const row = document.createElement("div");
    row.className = "sn-key-field sn-key-mode";
    row.hidden = true;
    const label = keyLabel(t("Models & mode", "Model & chế độ"), t(
      "What this server can run in each mode (CPU or GPU) and which text and speech models it serves. A pick downloads what is missing; changing it needs an admin key.",
      "Server này chạy được gì ở mỗi chế độ (CPU hay GPU) và đang phục vụ model văn bản, giọng nói nào. Chọn một model sẽ tải những gì còn thiếu; muốn đổi cần có admin key."));
    const controls = document.createElement("div");
    controls.className = "sn-key-controls sn-key-mode-controls";
    row.appendChild(label);
    row.appendChild(controls);
    return row;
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
   * computer's omnia-infer if it may). Only a failure offers it; the row is otherwise read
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
   * A muted (or error) line of the row.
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
   * Receive what an endpoint's server can run, and draw its Models & mode row.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The capability payload | {unsupported} | {not_running} | {error}.
   */
  window.__snEndpointCapabilities = function (provider, res) {
    const el = endpointCard(provider);
    const row = el && el.querySelector(".sn-key-mode");
    if (!row) {
      return;
    }
    const controls = row.querySelector(".sn-key-mode-controls");
    controls.innerHTML = "";
    res = res || {};
    if (res.unsupported) {
      row.hidden = true;  // a stock server: the card stays as it was
      delete setupSaid[provider];
      return;
    }
    row.hidden = false;
    if (res.not_running || res.error) {
      if (setupSaid[provider]) {
        // A pick's result (a refusal, say) is said once, even when the server is down now.
        controls.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
        delete setupSaid[provider];
      }
      const line = document.createElement("div");
      line.className = "sn-key-mode-line";
      line.appendChild(modeNote(res.error || t(
        "omnia-infer is not running yet: it starts with its first request, or press Try again to start it now.",
        "omnia-infer chưa chạy: nó sẽ chạy khi có yêu cầu đầu tiên, hoặc bấm Thử lại để chạy ngay."), !!res.error));
      line.appendChild(retryCapabilitiesLink(provider, el));
      controls.appendChild(line);
      return;
    }
    drawModelsMode(provider, el, controls, res);
  };

  /**
   * Draw Mode, a picker per kind, the read-only reason or a GPU fallback, and the job line.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} controls Where to draw.
   * @param {!Object} res The capability payload.
   */
  function drawModelsMode(provider, el, controls, res) {
    const control = res.control;
    const editable = !!(control && control.can_setup);
    const selection = res.selection || {};
    const current = selection.mode || res.current_mode || "cpu";
    // The card's GPU row (Stop GPU now, auto-stop) is about a GPU: a server in CPU mode has
    // none to free, so the row goes while it runs on the CPU.
    const gpuRow = el.querySelector(".sn-key-server");
    if (gpuRow) {
      gpuRow.hidden = current !== "gpu";
    }

    controls.appendChild(modeSwitch(provider, el, res, current, editable));
    (res.kinds && res.kinds.length ? res.kinds : ["text"]).forEach(function (kind) {
      controls.appendChild(modelPicker(provider, el, res, kind, current, editable));
    });

    const job = document.createElement("div");
    job.className = "sn-key-setup";
    controls.appendChild(job);
    if (setupSaid[provider]) {
      job.appendChild(modeNote(setupSaid[provider].text, setupSaid[provider].isErr));
      delete setupSaid[provider];
    }

    const notes = document.createElement("div");
    notes.className = "sn-key-mode-line";
    const locked = lockedReason(res, current);
    if (locked) {
      notes.appendChild(modeNote(locked));
    }
    if (res.mode_error) {
      notes.appendChild(modeNote(res.mode_error, true));
    }
    if ((res.kinds || []).indexOf("stt") >= 0 && !res.speech_installed) {
      notes.appendChild(modeNote(t("Speech recognition is not installed on this server.",
        "Server này chưa cài phần nhận dạng giọng nói.")));
    }
    controls.appendChild(notes);
    if (editable) {
      // A job started earlier (another window, before a reload) is followed, not hidden.
      pollSetup(provider, 0);
    }
  }

  /**
   * "Mode: [CPU] [GPU]", the mode the server runs in highlighted, each with its backend. The
   * other mode is pressed to switch; it is disabled, with why, where it cannot run here or this
   * key may not change the server.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {string} current The mode the server runs in.
   * @param {boolean} editable Whether this key may change the server.
   * @return {!HTMLElement}
   */
  function modeSwitch(provider, el, res, current, editable) {
    const line = document.createElement("div");
    line.className = "sn-key-mode-line sn-key-modes";
    const caption = document.createElement("span");
    caption.className = "sn-key-mode-caption";
    caption.textContent = t("Mode", "Chế độ");
    line.appendChild(caption);
    const seg = document.createElement("span");
    seg.className = "sn-seg";
    ["cpu", "gpu"].forEach(function (mode) {
      const state = (res.modes && res.modes[mode]) || {};
      const on = mode === current;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-seg-btn" + (on ? " sn-seg-on" : "");
      btn.dataset.mode = mode;
      btn.textContent = mode.toUpperCase() + (state.backend ? " (" + state.backend + ")" : "");
      btn.disabled = on || !editable || !state.supported;
      if (on) {
        btn.title = t("The mode the server runs in", "Chế độ server đang chạy");
      } else if (!state.supported && state.reason) {
        btn.title = state.reason;
      }
      btn.addEventListener("click", function () {
        const swaps = modeSwaps(res, mode);
        const lines = [t(
          "Switch the server to {mode}? Its models reload in that mode, and what that mode needs is downloaded first.",
          "Chuyển server sang {mode}? Các model sẽ nạp lại ở chế độ đó, và những gì chế độ đó cần sẽ được tải trước.",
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
      });
      seg.appendChild(btn);
    });
    line.appendChild(seg);
    const gpu = (res.modes && res.modes.gpu) || {};
    if (!gpu.supported) {
      // Said and disabled, nothing more: no fallback, no install, no "try anyway".
      line.appendChild(modeNote(gpu.reason
        ? t("GPU: not supported — {reason}", "GPU: không hỗ trợ — {reason}", {reason: gpu.reason})
        : t("GPU: not supported", "GPU: không hỗ trợ")));
    }
    return line;
  }

  /**
   * The models the server serves now that its catalog marks not viable in `mode`: the server
   * keeps its selection across a switch, so each is swapped for that mode's default (its
   * recommended model, else the first that runs there; none when the mode lists no such model).
   * A model the catalog does not list for `mode` is left as it is.
   * @param {!Object} res The capability payload.
   * @param {string} mode The mode switched to.
   * @return {!Array<{kind: string, from: string, to: string}>}
   */
  function modeSwaps(res, mode) {
    const selection = res.selection || {};
    const swaps = [];
    ["text", "stt"].forEach(function (kind) {
      const served = kind === "stt" ? ((selection.stt || [])[0] || "") : (selection.text || "");
      const models = ((res.models || {})[kind] || {})[mode] || [];
      const entry = models.filter(function (m) { return m.id === served; })[0];
      if (!served || !entry || entry.viable !== false) {
        return;
      }
      const runs = models.filter(function (m) { return m.viable !== false; });
      const to = runs.filter(function (m) { return m.default; })[0] ||
        runs.filter(function (m) { return m.recommended; })[0] || runs[0] || null;
      swaps.push({kind: kind, from: served, to: to ? to.id : ""});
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
   * Why the mode and models cannot be changed from this card, or "" when they can.
   * @param {!Object} res The capability payload.
   * @param {string} current The mode the server runs in.
   * @return {string}
   */
  function lockedReason(res, current) {
    const control = res.control;
    const mode = current.toUpperCase();
    if (!control) {
      return t("Shown only: this server's version cannot be changed from Omnia (it runs in {mode}).",
        "Chỉ để xem: phiên bản server này không đổi được từ Omnia (nó đang chạy {mode}).", {mode: mode});
    }
    if (control.can_setup) {
      return "";
    }
    if (control.reason_code === "not_managed") {
      return t("This server runs a hand-written config: its mode is fixed at {mode}. Move it to a managed home to switch from here.",
        "Server này chạy theo tệp cấu hình viết tay: chế độ cố định là {mode}. Chuyển nó sang một managed home để đổi được từ đây.",
        {mode: mode});
    }
    if (control.reason_code === "not_admin") {
      return t("This key cannot change the server (it runs in {mode}): paste an admin key to change it.",
        "Key này không đổi được server (đang chạy {mode}): hãy dán một admin key để đổi.", {mode: mode});
    }
    return control.reason;
  }

  /**
   * One kind's model picker: Recommended first, then what also runs here (slow, or may not
   * fit), each with its size and whether it is downloaded; "(none)" serves no model.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} res The capability payload.
   * @param {string} kind text | stt
   * @param {string} mode The mode the server is in.
   * @param {boolean} editable Whether this key may change the server.
   * @return {!HTMLElement}
   */
  function modelPicker(provider, el, res, kind, mode, editable) {
    const wrap = document.createElement("label");
    wrap.className = "sn-key-mode-kind";
    const caption = document.createElement("span");
    caption.className = "sn-key-mode-caption";
    const speech = kind === "stt";
    caption.textContent = speech ? t("Speech model", "Model giọng nói") : t("Text model", "Model văn bản");
    wrap.appendChild(caption);
    const models = ((res.models || {})[kind] || {})[mode] || [];
    const selection = res.selection || {};
    const chosen = kind === "stt" ? ((selection.stt || [])[0] || "") : (selection.text || "");
    const pick = document.createElement("select");
    pick.className = "sn-select sn-key-mode-pick";
    pick.dataset.kind = kind;
    pick.disabled = !editable;
    const none = document.createElement("option");
    none.value = "";
    none.textContent = t("(none)", "(không có)");
    pick.appendChild(none);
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
        optgroup.appendChild(option);
      });
      pick.appendChild(optgroup);
    });
    if (chosen && !models.some(function (m) { return m.id === chosen; })) {
      // A model the server serves from its own config: shown as it is.
      const served = document.createElement("option");
      served.value = chosen;
      served.textContent = t("{model} (served)", "{model} (đang phục vụ)", {model: chosen});
      pick.appendChild(served);
    }
    pick.value = chosen;
    pick.addEventListener("change", function () {
      const value = pick.value;
      const entry = models.filter(function (m) { return m.id === value; })[0];
      if (!window.confirm(pickQuestion(kind, entry, value, mode))) {
        pick.value = chosen;
        return;
      }
      startSetup(provider, el, kind === "stt" ? {stt: value ? [value] : []} : {text: value});
    });
    wrap.appendChild(pick);
    return wrap;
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
    if (m.present) {
      facts.push(t("downloaded", "đã tải"));
    }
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
   * What to ask before a pick: what is downloaded, and any warning the server gave.
   * @param {string} kind text | stt
   * @param {?Object} entry The model picked ("(none)": null).
   * @param {string} value Its id.
   * @param {string} mode The mode.
   * @return {string}
   */
  function pickQuestion(kind, entry, value, mode) {
    if (!value) {
      return kind === "stt"
        ? t("Stop serving a speech model?", "Ngừng phục vụ model giọng nói?")
        : t("Stop serving a text model?", "Ngừng phục vụ model văn bản?");
    }
    let question = entry && !entry.present && entry.size_mb
      ? t("Download {model} (~{size} MB) and use it?", "Tải {model} (~{size} MB) và dùng nó?",
        {model: value, size: entry.size_mb})
      : t("Use {model}?", "Dùng {model}?", {model: value});
    if (entry && !entry.viable && mode === "cpu") {
      question += " " + t("It is slow on the CPU.", "Nó chạy chậm trên CPU.");
    }
    if (entry && entry.fits === false) {
      question += " " + t("It may not fit in this computer's memory.", "Nó có thể không đủ bộ nhớ của máy này.");
    }
    return question;
  }

  /**
   * Disable (or enable) the row's mode buttons and model pickers: one change at a time.
   * @param {!HTMLElement} el The card element.
   * @param {boolean} locked Whether a job runs.
   */
  function lockPickers(el, locked) {
    [".sn-key-mode-pick", ".sn-seg-btn"].forEach(function (selector) {
      Array.prototype.forEach.call(el.querySelectorAll(selector), function (node) {
        if (locked) {
          node.disabled = true;
        }
      });
    });
  }

  /**
   * Put what the server serves into the card's Text model and Speech model boxes.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} remembered {text_model?, stt_model?}: what Python wrote onto the card.
   */
  function fillModelBoxes(el, remembered) {
    Object.keys(remembered).forEach(function (key) {
      const select = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      if (select) {
        chooseModel(select, remembered[key]);
      }
    });
  }

  /**
   * Ask the server for a change, and follow the job it starts.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} change {mode} | {text} | {stt}.
   */
  function startSetup(provider, el, change) {
    setupFollowing[provider] = true;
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
   * at the end write the served models into the card's boxes and ask for the report again.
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
      lockPickers(el, true);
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

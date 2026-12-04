  /**
   * AI settings page — the omnia-llm part of the page IIFE (after 04-runtimes).
   * The omnia-llm (local) row on Native runtimes (ADR-049), and Mode + recommended models on an
   * endpoint card's GPU row in 🔑 Keys.
   */

  // --- the omnia-llm row ----------------------------------------------------------------
  // Drawn from `omnia_llm_status`, which only READS: opening the row never starts or stops
  // the server. Its buttons are exactly the state machine's `allowed`, so a stale page cannot
  // send an action the runtime would refuse. While an operation runs (an install downloads a
  // gigabyte) the row asks again every second; the outcome arrives the same way.
  const ollmEl = document.getElementById("sn-omnia-llm");
  const ollmLogModal = document.getElementById("sn-ollm-log-modal");
  const ollmLogText = document.getElementById("sn-ollm-log-text");
  const ollmLogClose = document.getElementById("sn-ollm-log-close");
  ollmLogClose.addEventListener("click", function () {
    ollmLogModal.hidden = true;
  });

  // The states in which an operation is in flight: the row polls while it shows one.
  const OLLM_BUSY = ["installing", "starting", "stopping", "restarting", "switching", "uninstalling"];
  let ollmTimer = null;
  // Whether the learner pressed Show on the key (kept across the one-second redraws).
  let ollmKeyShown = false;

  /** Ask for the row's state and draw it. */
  function loadOmniaLlm() {
    send("omnia_llm_status", {}, renderOmniaLlm);
  }

  /**
   * What the row says it is doing, in the page's language.
   * @param {!Object} st The status payload.
   * @return {string}
   */
  function ollmStateText(st) {
    switch (st.state) {
      case "not_installed":
        return t("Not installed", "Chưa cài");
      case "installing":
        return t("Installing…", "Đang cài…");
      case "idle":
        return t("Not started yet — it starts with the first request", "Chưa khởi động — sẽ chạy khi có yêu cầu đầu tiên");
      case "starting":
        return t("Starting omnia-llm…", "Đang khởi động omnia-llm…");
      case "running":
        return t("Running", "Đang chạy");
      case "stopping":
        return t("Stopping…", "Đang dừng…");
      case "stopped":
        return t("Stopped by you", "Đã dừng theo lệnh của bạn");
      case "restarting":
        return t("Restarting…", "Đang khởi động lại…");
      case "switching":
        return t("Changing the mode…", "Đang đổi chế độ…");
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
   * @param {?Object} st The `omnia_llm_status` reply (or an action's), maybe with `error`.
   */
  function renderOmniaLlm(st) {
    if (!st || !st.state) {
      if (st && st.error) {
        ollmNote(st.error, true);
      }
      return;
    }
    ollmEl.innerHTML = "";
    const row = document.createElement("div");
    row.className = "sn-native-row sn-ollm-row";
    row.dataset.state = st.state;
    const main = document.createElement("div");
    main.className = "sn-native-main sn-ollm-main";

    const label = document.createElement("div");
    label.className = "sn-native-label";
    label.textContent = t("omnia-llm (local)", "omnia-llm (chạy trên máy)");
    main.appendChild(label);

    const status = document.createElement("div");
    const busy = OLLM_BUSY.indexOf(st.state) >= 0;
    status.className = "sn-native-status" + (st.state === "running" ? " sn-native-ok" : "") +
      (st.state === "failed" ? " sn-err" : "");
    if (busy) {
      status.innerHTML = '<span class="sn-spin"></span>' + esc(ollmStateText(st));
    } else {
      status.textContent = ollmStateText(st);
    }
    main.appendChild(status);

    if (st.state === "not_installed") {
      main.appendChild(ollmLine(t("This computer: {platform}. Installs omnia-llm, a llama.cpp engine and a small model (~1.1 GB); no question asked, CPU first.",
        "Máy tính này: {platform}. Sẽ cài omnia-llm, engine llama.cpp và một model nhỏ (~1,1 GB); không hỏi gì thêm, chạy CPU trước.",
        {platform: st.platform || "?"})));
    }
    if (st.progress) {
      main.appendChild(ollmProgress(st.progress));
    }
    if (st.failure) {
      const where = st.failure.step
        ? t("{step}: {reason}", "{step}: {reason}", {step: st.failure.step, reason: st.failure.reason})
        : st.failure.reason;
      main.appendChild(ollmLine(where, "sn-err"));
    }
    if (st.notice) {
      main.appendChild(ollmLine(st.notice, "sn-err"));
    }
    if (st.state === "running" || st.state === "idle" || st.state === "stopped") {
      main.appendChild(ollmLine(t("Mode {mode} · model {model}", "Chế độ {mode} · model {model}",
        {mode: (st.mode || "cpu").toUpperCase(), model: st.model || "?"})));
    }
    if (st.state === "running" && st.address) {
      main.appendChild(ollmCopyLine(t("Address", "Địa chỉ"), st.address, "address", false));
      main.appendChild(ollmCopyLine(t("API key", "API key"), st.key, "key", true));
    }
    main.appendChild(ollmActions(st));
    const note = document.createElement("div");
    note.className = "sn-msg sn-ollm-note";
    main.appendChild(note);
    row.appendChild(main);
    ollmEl.appendChild(row);

    if (ollmTimer !== null) {
      clearTimeout(ollmTimer);
      ollmTimer = null;
    }
    if (busy) {
      ollmAskAgain();
    }
  }

  /**
   * One muted line of the row.
   * @param {string} text Plain text.
   * @param {string=} cls An extra class (sn-err).
   * @return {!HTMLElement}
   */
  function ollmLine(text, cls) {
    const line = document.createElement("div");
    line.className = "sn-native-size sn-ollm-line" + (cls ? " " + cls : "");
    line.textContent = text;
    return line;
  }

  /**
   * The step an operation is on, with a bar when it knows how far it is.
   * @param {!Object} progress {step, label, percent, detail}.
   * @return {!HTMLElement}
   */
  function ollmProgress(progress) {
    const box = document.createElement("div");
    box.className = "sn-ollm-progress";
    const head = document.createElement("div");
    head.className = "sn-native-size";
    head.textContent = progress.percent >= 0
      ? t("{step} — {percent}%", "{step} — {percent}%", {step: progress.label, percent: progress.percent})
      : progress.label;
    box.appendChild(head);
    if (progress.percent >= 0) {
      const bar = document.createElement("div");
      bar.className = "sn-ollm-bar";
      const fill = document.createElement("div");
      fill.className = "sn-ollm-bar-fill";
      fill.style.width = Math.max(0, Math.min(100, progress.percent)) + "%";
      bar.appendChild(fill);
      box.appendChild(bar);
    }
    if (progress.detail) {
      box.appendChild(ollmLine(progress.detail));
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
  function ollmCopyLine(name, value, what, secret) {
    const line = document.createElement("div");
    line.className = "sn-ollm-copy";
    const label = document.createElement("span");
    label.className = "sn-native-size";
    label.textContent = name;
    const code = document.createElement("code");
    code.className = "sn-ollm-value";
    const masked = "••••••••••••";
    code.textContent = secret && !ollmKeyShown ? masked : value;
    line.appendChild(label);
    line.appendChild(code);
    if (secret) {
      const show = document.createElement("button");
      show.type = "button";
      show.className = "sn-btn sn-ollm-show";
      show.textContent = ollmKeyShown ? t("Hide", "Ẩn") : t("Show", "Hiện");
      show.addEventListener("click", function () {
        ollmKeyShown = !ollmKeyShown;
        code.textContent = ollmKeyShown ? value : masked;
        show.textContent = ollmKeyShown ? t("Hide", "Ẩn") : t("Show", "Hiện");
      });
      line.appendChild(show);
    }
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "sn-btn sn-ollm-copy-btn";
    copy.dataset.what = what;
    copy.textContent = t("Copy", "Sao chép");
    copy.addEventListener("click", function () {
      send("omnia_llm_copy", {what: what}, function (res) {
        ollmNote(res && res.error ? res.error : t("Copied", "Đã sao chép"), !!(res && res.error));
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
  function ollmActions(st) {
    const bar = document.createElement("div");
    bar.className = "sn-ollm-actions";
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
      btn.className = "sn-btn sn-ollm-" + spec[0].replace("_", "-") + (spec[2] ? " sn-btn-primary" : "");
      btn.dataset.action = spec[0];
      btn.textContent = spec[1];
      btn.addEventListener("click", function () {
        ollmClick(spec[0], btn);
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
  function ollmClick(action, btn) {
    if (action === "show_log") {
      send("omnia_llm_log", {}, function (res) {
        ollmLogText.textContent = (res && (res.text || res.error)) || t("The log is empty.", "Log đang trống.");
        ollmLogModal.hidden = false;
      });
      return;
    }
    if (action === "uninstall" && !window.confirm(t(
      "Uninstall omnia-llm? Its engine, model and key are removed from this computer; the endpoint stays in 🔑 Keys.",
      "Gỡ cài đặt omnia-llm? Engine, model và key của nó sẽ bị xóa khỏi máy tính này; endpoint vẫn còn trong 🔑 Key."))) {
      return;
    }
    if (action === "new_key" && !window.confirm(t(
      "Make a new key? Other programs using the old key will stop working until you give them the new one.",
      "Tạo key mới? Các chương trình khác đang dùng key cũ sẽ ngừng chạy cho đến khi bạn đưa key mới cho chúng."))) {
      return;
    }
    btn.disabled = true;
    send("omnia_llm_action", {action: action}, function (res) {
      renderOmniaLlm(res);
      if (res && res.error) {
        ollmNote(res.error, true);
      }
      ollmAskAgain();
    });
  }

  /**
   * Read the row again in a second, whatever it showed: an action runs on a thread of its own,
   * and its reply may still show the state from before the thread took its first step.
   */
  function ollmAskAgain() {
    if (ollmTimer === null) {
      ollmTimer = setTimeout(function () {
        ollmTimer = null;
        if (!runtimesEl.hidden) {
          loadOmniaLlm();
        }
      }, 1000);
    }
  }

  /**
   * Say something under the row's buttons (a copy, a refusal).
   * @param {string} text The message.
   * @param {boolean} isErr Whether it is an error.
   */
  function ollmNote(text, isErr) {
    const note = ollmEl.querySelector(".sn-ollm-note");
    if (note) {
      note.className = "sn-msg sn-ollm-note" + (isErr ? " sn-err" : "");
      note.textContent = text;
    }
  }

  // --- Mode + models on an endpoint's GPU row ------------------------------------------
  // An omnia-llm 0.3+ says what its machine can run (GET /capabilities). The GPU row then shows
  // Mode (CPU | GPU) — GPU disabled with omnia-llm's reason where it cannot run — and the
  // recommended models for the chosen mode. Only this machine's managed endpoint can switch;
  // any other server's is shown read-only. A server without /capabilities keeps today's row.

  /**
   * The Mode line of an endpoint card, filled when the server answers.
   * @return {!HTMLElement}
   */
  function modeRow() {
    const row = document.createElement("div");
    row.className = "sn-key-field sn-key-mode";
    row.hidden = true;
    const label = document.createElement("div");
    label.className = "sn-key-label";
    label.textContent = t("Mode", "Chế độ");
    const controls = document.createElement("div");
    controls.className = "sn-key-controls sn-key-mode-controls";
    row.appendChild(label);
    row.appendChild(controls);
    return row;
  }

  /**
   * Ask the card's server what it can run (the reply arrives in __snEndpointCapabilities).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {boolean} auto Whether the card just rendered (gives up fast).
   */
  function loadEndpointCapabilities(provider, el, auto) {
    const value = function (key) {
      const input = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      return input ? input.value.trim() : "";
    };
    send("endpoint_capabilities", {provider: provider, base_url: value("base_url"),
                                   api_key: value("api_key"), auto: !!auto}, null);
  }

  /**
   * Receive what an endpoint's server can run, and draw Mode + models on its GPU row.
   * @param {string} provider The card's provider id.
   * @param {!Object} res The capability payload {modes, models, managed, can_switch, mode,
   *     model} | {unsupported} | {error}.
   */
  window.__snEndpointCapabilities = function (provider, res) {
    const el = Array.prototype.filter.call(
      document.querySelectorAll(".sn-key-card"),
      function (card) { return card.dataset.provider === provider; })[0];
    if (!el) {
      return;
    }
    const row = el.querySelector(".sn-key-mode");
    if (!row) {
      return;
    }
    const controls = row.querySelector(".sn-key-mode-controls");
    controls.innerHTML = "";
    res = res || {};
    if (res.unsupported) {
      row.hidden = true;  // an older or a different server: the GPU row stays as it was
      return;
    }
    row.hidden = false;
    if (res.error) {
      const err = document.createElement("span");
      err.className = "sn-key-models-note sn-err";
      err.textContent = res.error;
      controls.appendChild(err);
      return;
    }
    const current = res.managed ? (res.mode || "cpu") : (res.current_mode || "cpu");
    const editable = !!(res.managed && res.can_switch);
    let chosen = current;
    const modes = document.createElement("span");
    modes.className = "sn-key-modes";
    const models = document.createElement("div");
    models.className = "sn-key-mode-models";
    const note = document.createElement("span");
    note.className = "sn-key-models-note sn-key-mode-note";

    const drawModels = function () {
      models.innerHTML = "";
      const list = (res.models && res.models[chosen]) || [];
      if (!list.length) {
        models.textContent = t("No model is offered for this mode.", "Chế độ này không có model nào.");
        return;
      }
      list.forEach(function (m) {
        const item = document.createElement(editable ? "button" : "span");
        item.className = (editable ? "sn-btn " : "") + "sn-key-mode-model" +
          (res.managed && chosen === current && m.id === res.model ? " sn-key-ok" : "");
        item.dataset.model = m.id;
        const facts = [m.size_mb ? t("{size} MB", "{size} MB", {size: m.size_mb}) : ""];
        if (m.recommended) {
          facts.push(t("recommended", "khuyên dùng"));
        }
        if (m.present) {
          facts.push(t("downloaded", "đã tải"));
        }
        item.textContent = m.id + " (" + facts.filter(Boolean).join(", ") + ")";
        if (editable) {
          item.title = t("Use this model (omnia-llm restarts)", "Dùng model này (omnia-llm sẽ khởi động lại)");
          item.addEventListener("click", function () {
            switchMode(provider, chosen, m.id, note);
          });
        }
        models.appendChild(item);
      });
    };

    ["cpu", "gpu"].forEach(function (mode) {
      const state = (res.modes && res.modes[mode]) || {};
      const label = document.createElement("label");
      label.className = "sn-key-mode-option";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "sn-mode-" + provider;
      radio.value = mode;
      radio.checked = mode === current;
      radio.disabled = !editable || !state.supported;
      const text = document.createElement("span");
      text.textContent = mode.toUpperCase() + (state.backend ? " (" + state.backend + ")" : "");
      label.appendChild(radio);
      label.appendChild(text);
      if (!state.supported && state.reason) {
        label.title = state.reason;
        const why = document.createElement("span");
        why.className = "sn-key-models-note";
        why.textContent = state.reason;
        label.appendChild(why);
      }
      radio.addEventListener("change", function () {
        if (radio.checked) {
          chosen = mode;
          drawModels();
          note.textContent = mode === current ? "" :
            t("Pick a model to switch to {mode}.", "Chọn một model để chuyển sang {mode}.", {mode: mode.toUpperCase()});
        }
      });
      modes.appendChild(label);
    });
    controls.appendChild(modes);
    controls.appendChild(models);
    if (!res.managed) {
      note.textContent = t("Shown only: this server is not the one installed on this computer.",
        "Chỉ để xem: server này không phải bản đã cài trên máy tính này.");
    } else if (!res.can_switch) {
      note.textContent = t("The mode can be changed while omnia-llm is running or failed to start.",
        "Chỉ đổi được chế độ khi omnia-llm đang chạy hoặc khởi động lỗi.");
    }
    controls.appendChild(note);
    drawModels();
  };

  /**
   * Switch this machine's omnia-llm to `mode` with `model` (a learner action: it restarts).
   * @param {string} provider The card's provider id.
   * @param {string} mode cpu | gpu.
   * @param {string} model The model id.
   * @param {!HTMLElement} note Where to say what happens.
   */
  function switchMode(provider, mode, model, note) {
    if (!window.confirm(t("Switch omnia-llm to {mode} with {model}? It restarts, and downloads what is missing first.",
      "Chuyển omnia-llm sang {mode} với {model}? Nó sẽ khởi động lại, và tải trước những gì còn thiếu.",
      {mode: mode.toUpperCase(), model: model}))) {
      return;
    }
    note.className = "sn-key-models-note sn-key-mode-note";
    note.textContent = t("Switching — follow it in Native runtimes.", "Đang chuyển — theo dõi trong Runtime cục bộ.");
    send("omnia_llm_switch", {mode: mode, model: model}, function (res) {
      if (res && res.error) {
        note.className = "sn-key-models-note sn-key-mode-note sn-err";
        note.textContent = res.error;
      }
    });
  }

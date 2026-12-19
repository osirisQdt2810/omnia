  /**
   * AI settings page — the omnia-infer part of the page IIFE (after 04-runtimes): the
   * omnia-infer (local) row on Local models (ADR-049). An endpoint card's model rows are
   * 05-installed-models.js.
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
      "What it is\n• In 🔑 Keys, name an endpoint and press Add endpoint.\n• Paste this Address as its Base URL and this API key as its API key, then Save.\nWhat it's for\n• Features can then pick this server's models.\nDetails\n• Prepare models in the list below first; then, on that card, pick a model marked ⬇ Download on CPU or GPU and press Save to install it.\n• Choose the endpoint wherever you pick a model.",
      "Là gì\n• Trong 🔑 Key, đặt tên cho một endpoint rồi bấm Thêm endpoint.\n• Dán Địa chỉ này vào Base URL và API key này vào API key, rồi bấm Lưu.\nĐể làm gì\n• Sau đó các tính năng chọn được model của server này.\nChi tiết\n• Hãy chuẩn bị model trong danh sách bên dưới trước; sau đó, trên thẻ đó, chọn một model có ⬇ Tải về trên CPU hay GPU rồi bấm Lưu để cài nó.\n• Chọn endpoint này ở bất cứ đâu bạn chọn model.")));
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

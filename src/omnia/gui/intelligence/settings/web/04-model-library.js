  /**
   * AI settings page — the model list part of the page IIFE (after 04-omnia-infer).
   * Native runtimes → Models (§5.5): every model this computer's omnia-infer can run, grouped
   * by kind, each with a CPU / GPU chip per mode this machine has, its runtime's state (Prepare,
   * progress, Cancel, Retry, Update, Remove) and its weights' state (they download when the
   * model is picked in 🔑 Keys). The words are Python's (ModelLibraryView); this part only
   * draws them and sends the clicks.
   */

  // --- the model list ------------------------------------------------------------------
  const mlibEl = document.getElementById("sn-model-library");
  // The page's filters: its own state, kept in localStorage (never config).
  const MLIB_FILTERS_KEY = "omnia.ai.modelLibrary.filters";
  let mlibFilters = mlibReadFilters();
  // The last list drawn while the server ran: shown greyed, read-only, while it is stopped.
  let mlibLast = null;
  let mlibTimer = null;
  // The runtime row's last state: when it changes (installed, started, stopped) the list is
  // read again.
  let mlibRuntimeState = null;
  // Which row's menu (Prepare ▾ or ⋯) is open, by "model:menu".
  let mlibOpenMenu = "";

  /** @return {!Object} {kind, prepared_only} as last chosen. */
  function mlibReadFilters() {
    try {
      const saved = JSON.parse(window.localStorage.getItem(MLIB_FILTERS_KEY) || "{}");
      return {kind: String(saved.kind || ""), prepared_only: !!saved.prepared_only};
    } catch (err) {
      return {kind: "", prepared_only: false};
    }
  }

  /** Keep the filters for the next time the page opens. */
  function mlibKeepFilters() {
    try {
      window.localStorage.setItem(MLIB_FILTERS_KEY, JSON.stringify(mlibFilters));
    } catch (err) {
      // No storage in this webview: the filters last as long as the page.
    }
  }

  /**
   * Ask for the list (the answer is pushed to window.__snModelLibrary).
   * @param {boolean=} poll The once-a-second ask while a job runs: the server's jobs only.
   */
  function loadModelLibrary(poll) {
    const data = {kind: mlibFilters.kind, prepared_only: mlibFilters.prepared_only};
    if (poll) {
      data.poll = true;
    }
    send("model_library", data, null);
  }

  /**
   * The runtime row was drawn: a new state (installed, started, stopped) reads the list again.
   * @param {!Object} st The omnia-infer status payload.
   */
  function modelLibraryFollows(st) {
    if (mlibRuntimeState !== null && st.state !== mlibRuntimeState) {
      loadModelLibrary();
    }
    mlibRuntimeState = st.state;
  }

  /** Read the list again in a second (one read pending at a time), while the tab is open. */
  function mlibAskAgain() {
    if (mlibTimer === null) {
      mlibTimer = setTimeout(function () {
        mlibTimer = null;
        if (!runtimesEl.hidden) {
          loadModelLibrary(true);
        }
      }, 1000);
    }
  }

  /**
   * Receive the page and draw it.
   * @param {?Object} res The ModelLibraryView payload, or {notice, refresh}.
   */
  window.__snModelLibrary = function (res) {
    res = res || {};
    if (!res.page) {
      // A request the list no longer allows: said, and the list read again.
      mlibNotice(res.notice || "", true);
      if (res.refresh) { loadModelLibrary(); }
      return;
    }
    mlibEl.innerHTML = "";
    mlibEl.setAttribute("data-page", res.page);
    if (res.page === "not_installed") {
      mlibEl.appendChild(mlibInstallCard(res));
      return;
    }
    const head = document.createElement("div");
    head.className = "sn-mlib-head";
    const title = document.createElement("div");
    title.className = "sn-native-title sn-mlib-title";
    title.textContent = t("Models", "Model");
    head.appendChild(title);
    head.appendChild(mlibLine(res.headline, res.page === "probe_failed" ? "sn-err" : ""));
    mlibEl.appendChild(head);
    const notice = document.createElement("div");
    notice.className = "sn-msg sn-mlib-notice";
    mlibEl.appendChild(notice);
    if (res.notice) { mlibNotice(res.notice, true); }

    if (res.page === "probing" || res.page === "installing") {
      if (res.page === "probing") { mlibEl.appendChild(mlibSkeleton()); }
      mlibAskAgain();
      return;
    }
    if (res.page === "stopped") {
      mlibEl.appendChild(mlibStartBar());
      if (mlibLast) { mlibEl.appendChild(mlibList(mlibLast, true)); }
      return;
    }
    if (res.page === "probe_failed") {
      mlibEl.appendChild(mlibFailedBar(res));
    }
    if (res.groups) {
      mlibLast = res;
      mlibEl.appendChild(mlibList(res, false));
    }
    if (res.busy) {
      mlibAskAgain();
    }
  };

  /**
   * One muted line.
   * @param {string} text Plain text.
   * @param {string=} cls An extra class (sn-err).
   * @return {!HTMLElement}
   */
  function mlibLine(text, cls) {
    const line = document.createElement("div");
    line.className = "sn-native-size sn-mlib-line" + (cls ? " " + cls : "");
    line.textContent = text || "";
    return line;
  }

  /**
   * Say something above the list (a refusal, a failure).
   * @param {string} text The message.
   * @param {boolean} isErr Whether it is an error.
   */
  function mlibNotice(text, isErr) {
    const note = mlibEl.querySelector(".sn-mlib-notice");
    if (note) {
      note.className = "sn-msg sn-mlib-notice" + (isErr ? " sn-err" : "");
      note.textContent = text;
    }
  }

  /**
   * The empty state: what omnia-infer is for, what it costs, and Install.
   * @param {!Object} res The payload ({install: {bullets, size, how, platform}}).
   * @return {!HTMLElement}
   */
  function mlibInstallCard(res) {
    const install = res.install || {};
    const card = document.createElement("div");
    card.className = "sn-native-row sn-mlib-install";
    const main = document.createElement("div");
    main.className = "sn-native-main sn-oinf-main";
    const title = document.createElement("div");
    title.className = "sn-native-label sn-mlib-install-title";
    title.textContent = res.headline;
    main.appendChild(title);
    const list = document.createElement("ul");
    list.className = "sn-mlib-bullets";
    (install.bullets || []).forEach(function (text) {
      const item = document.createElement("li");
      item.textContent = text;
      list.appendChild(item);
    });
    main.appendChild(list);
    main.appendChild(mlibLine(install.size));
    if (install.platform) {
      main.appendChild(mlibLine(t("This computer: {platform}", "Máy tính này: {platform}",
        {platform: install.platform})));
    }
    main.appendChild(mlibLine(install.how));
    const button = document.createElement("button");
    button.type = "button";
    button.className = "sn-btn sn-btn-primary sn-mlib-install-btn";
    button.textContent = t("Install omnia-infer", "Cài omnia-infer");
    button.addEventListener("click", function () {
      button.disabled = true;
      send("omnia_infer_action", {action: "install"}, function (st) {
        renderOmniaInfer(st);
        oinfAskAgain();
      });
    });
    const actions = document.createElement("div");
    actions.className = "sn-oinf-actions";
    actions.appendChild(button);
    main.appendChild(actions);
    card.appendChild(main);
    return card;
  }

  /** @return {!HTMLElement} Three grey rows while the server is read. */
  function mlibSkeleton() {
    const box = document.createElement("div");
    box.className = "sn-mlib-skeleton";
    for (let i = 0; i < 3; i++) {
      const bar = document.createElement("div");
      bar.className = "sn-mlib-skel";
      box.appendChild(bar);
    }
    return box;
  }

  /** @return {!HTMLElement} Start, for a stopped runtime (the row's own Restart). */
  function mlibStartBar() {
    const bar = document.createElement("div");
    bar.className = "sn-oinf-actions sn-mlib-start";
    const start = document.createElement("button");
    start.type = "button";
    start.className = "sn-btn sn-btn-primary sn-mlib-start-btn";
    start.textContent = t("Start omnia-infer", "Chạy omnia-infer");
    start.addEventListener("click", function () {
      start.disabled = true;
      send("omnia_infer_action", {action: "restart"}, function (st) {
        renderOmniaInfer(st);
        oinfAskAgain();
      });
    });
    bar.appendChild(start);
    return bar;
  }

  /**
   * Why the machine could not be read, with Retry and Show log.
   * @param {!Object} res The payload ({reason, gpu_note}).
   * @return {!HTMLElement}
   */
  function mlibFailedBar(res) {
    const box = document.createElement("div");
    box.className = "sn-mlib-failed";
    if (res.reason) { box.appendChild(mlibLine(res.reason, "sn-err")); }
    if (res.gpu_note) { box.appendChild(mlibLine(res.gpu_note)); }
    const bar = document.createElement("div");
    bar.className = "sn-oinf-actions";
    const retry = document.createElement("button");
    retry.type = "button";
    retry.className = "sn-btn sn-mlib-retry";
    retry.textContent = t("Try again", "Thử lại");
    retry.addEventListener("click", function () {
      retry.disabled = true;
      loadModelLibrary();
    });
    bar.appendChild(retry);
    bar.appendChild(mlibLogButton());
    box.appendChild(bar);
    return box;
  }

  /** @return {!HTMLElement} Show log: omnia-infer's log, in the row's own window. */
  function mlibLogButton() {
    const log = document.createElement("button");
    log.type = "button";
    log.className = "sn-btn sn-mlib-log";
    log.textContent = t("Show log", "Xem log");
    log.addEventListener("click", function () {
      send("omnia_infer_log", {}, function (res) {
        oinfLogText.textContent = (res && (res.text || res.error)) || t("The log is empty.", "Log đang trống.");
        oinfLogModal.hidden = false;
      });
    });
    return log;
  }

  /**
   * The machine and disk lines, the filters, then each kind's models.
   * @param {!Object} res A payload with groups.
   * @param {boolean} frozen Read-only (the server is stopped): greyed, no button.
   * @return {!HTMLElement}
   */
  function mlibList(res, frozen) {
    const box = document.createElement("div");
    box.className = "sn-mlib-list" + (frozen ? " sn-mlib-frozen" : "");
    if (res.machine) { box.appendChild(mlibLine(res.machine, "sn-mlib-machine")); }
    if (res.disk) { box.appendChild(mlibLine(res.disk, "sn-mlib-disk")); }
    if (!frozen) { box.appendChild(mlibFilterBar(res.filters || {})); }
    (res.groups || []).forEach(function (group) {
      const head = document.createElement("div");
      head.className = "sn-native-section sn-mlib-group";
      head.dataset.kind = group.kind;
      head.textContent = (group.title || "").toUpperCase();
      box.appendChild(head);
      if (!group.rows.length && group.empty) {
        box.appendChild(mlibLine(group.empty));
      }
      group.rows.forEach(function (row) {
        box.appendChild(mlibRow(row, frozen));
      });
    });
    return box;
  }

  /**
   * The filters: one kind (or all), and "Prepared only".
   * @param {!Object} filters {kinds: [{id, label}], kind, prepared_only}.
   * @return {!HTMLElement}
   */
  function mlibFilterBar(filters) {
    const bar = document.createElement("div");
    bar.className = "sn-mlib-filters";
    const seg = document.createElement("span");
    seg.className = "sn-seg sn-mlib-kinds";
    seg.setAttribute("role", "group");
    (filters.kinds || []).forEach(function (kind) {
      const on = kind.id === (filters.kind || "");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-seg-btn" + (on ? " sn-seg-on" : "");
      btn.dataset.kind = kind.id;
      btn.textContent = kind.label;
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.addEventListener("click", function () {
        mlibFilters.kind = kind.id;
        mlibKeepFilters();
        loadModelLibrary();
      });
      seg.appendChild(btn);
    });
    bar.appendChild(seg);
    const label = document.createElement("label");
    label.className = "sn-mlib-prepared";
    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "sn-mlib-prepared-only";
    check.checked = !!filters.prepared_only;
    check.addEventListener("change", function () {
      mlibFilters.prepared_only = check.checked;
      mlibKeepFilters();
      loadModelLibrary();
    });
    const words = document.createElement("span");
    words.textContent = t("Prepared only", "Chỉ đã chuẩn bị");
    label.appendChild(check);
    label.appendChild(words);
    bar.appendChild(label);
    return bar;
  }

  /**
   * One model: name, size, chips; licence and language; the runtime's and the weights' lines;
   * and what may be done now.
   * @param {!Object} row A LibraryRow payload.
   * @param {boolean} frozen Read-only.
   * @return {!HTMLElement}
   */
  function mlibRow(row, frozen) {
    const el = document.createElement("div");
    el.className = "sn-native-row sn-mlib-row" + (row.blocked ? " sn-mlib-blocked" : "");
    el.dataset.model = row.id;
    el.dataset.state = row.state;
    const main = document.createElement("div");
    main.className = "sn-native-main sn-mlib-main";

    const top = document.createElement("div");
    top.className = "sn-mlib-top";
    const name = document.createElement("span");
    name.className = "sn-native-label sn-mlib-name";
    name.textContent = row.name;
    top.appendChild(name);
    if (row.recommended) {
      const star = document.createElement("span");
      star.className = "sn-mlib-star";
      star.textContent = t("★ Recommended", "★ Khuyên dùng");
      top.appendChild(star);
    }
    const size = document.createElement("span");
    size.className = "sn-mlib-size";
    size.textContent = row.size;
    top.appendChild(size);
    top.appendChild(mlibChips(row.chips || []));
    main.appendChild(top);

    const facts = [row.language, row.licence].filter(function (x) { return !!x; });
    if (facts.length) { main.appendChild(mlibLine(facts.join(" · "), "sn-mlib-facts")); }
    const status = mlibLine(row.status, "sn-mlib-status" +
      (row.state === "failed" ? " sn-err" : row.state === "prepared" ? " sn-native-ok" : ""));
    main.appendChild(status);
    main.appendChild(mlibLine(row.weights_line, "sn-mlib-weights"));
    if (row.job) { main.appendChild(mlibJob(row)); }
    if (!frozen) { main.appendChild(mlibActions(row)); }
    el.appendChild(main);
    return el;
  }

  /**
   * A chip per mode with a build here: "CPU ✓", or greyed with its reason (its ⓘ).
   * @param {!Array<!Object>} chips [{mode, label, available, prepared, reason}].
   * @return {!HTMLElement}
   */
  function mlibChips(chips) {
    const box = document.createElement("span");
    box.className = "sn-mlib-chips";
    chips.forEach(function (chip) {
      const el = document.createElement("span");
      el.className = "sn-mlib-chip" + (chip.available ? "" : " sn-mlib-chip-off") +
        (chip.prepared ? " sn-mlib-chip-ready" : "");
      el.dataset.mode = chip.mode;
      el.textContent = chip.available ? chip.label + " ✓" : chip.label;  // i18n: keep (a mode and a tick)
      if (chip.reason) {
        el.title = chip.reason;
        el.appendChild(omniaInfoMarker(chip.label, chip.reason));
      }
      box.appendChild(el);
    });
    return box;
  }

  /**
   * The running job's bar and Cancel.
   * @param {!Object} row A LibraryRow payload with a job.
   * @return {!HTMLElement}
   */
  function mlibJob(row) {
    const box = document.createElement("div");
    box.className = "sn-oinf-progress sn-mlib-job";
    if (row.job.percent >= 0) {
      const bar = document.createElement("div");
      bar.className = "sn-oinf-bar";
      const fill = document.createElement("div");
      fill.className = "sn-oinf-bar-fill";
      fill.style.width = Math.max(0, Math.min(100, row.job.percent)) + "%";
      bar.appendChild(fill);
      box.appendChild(bar);
    }
    if (row.job.cancellable) {
      const cancel = document.createElement("button");
      cancel.type = "button";
      cancel.className = "sn-btn sn-mlib-cancel";
      cancel.textContent = t("Cancel", "Hủy");
      cancel.addEventListener("click", function () {
        cancel.disabled = true;
        mlibSend("cancel_model_job", {job_id: row.job.job_id});
      });
      box.appendChild(cancel);
    }
    return box;
  }

  /**
   * Prepare ▾ (the main mode, and a menu of every mode with its size), Update, Retry with
   * Show log, and ⋯ (Remove the weights, a mode, or everything).
   * @param {!Object} row A LibraryRow payload.
   * @return {!HTMLElement}
   */
  function mlibActions(row) {
    const bar = document.createElement("div");
    bar.className = "sn-oinf-actions sn-mlib-actions";
    if (row.prepare && row.prepare.length) {
      bar.appendChild(mlibButton(row.prepare[0].label, "sn-btn-primary sn-mlib-prepare", function () {
        mlibSend("prepare_model", {model: row.id, modes: row.prepare[0].modes});
      }));
      if (row.prepare.length > 1) {
        bar.appendChild(mlibMenu(row.id, "prepare", "▾", t("Prepare for…", "Chuẩn bị cho…"),
          row.prepare.slice(1).map(function (option) {
            return [option.label, function () {
              mlibSend("prepare_model", {model: row.id, modes: option.modes});
            }];
          })));
      }
    }
    if (row.update) {
      bar.appendChild(mlibButton(row.update.label, "sn-mlib-update", function () {
        mlibSend("prepare_model", {model: row.id, modes: row.update.modes});
      }));
    }
    if (row.retry) {
      bar.appendChild(mlibButton(row.retry.label, "sn-mlib-retry-row", function () {
        mlibSend("prepare_model", {model: row.id, modes: row.retry.modes});
      }));
      bar.appendChild(mlibLogButton());
    }
    if (row.remove && row.remove.length) {
      bar.appendChild(mlibMenu(row.id, "remove", "⋯", t("More", "Thêm"),
        row.remove.map(function (option) {
          return [option.label, function () {
            if (!window.confirm(mlibRemoveQuestion(row, option))) {
              return;
            }
            mlibSend("remove_model", {model: row.id, mode: option.mode, part: option.part});
          }];
        })));
    }
    return bar;
  }

  /**
   * What to ask before a removal: what goes, and whether it is in use now.
   * @param {!Object} row A LibraryRow payload.
   * @param {!Object} option {mode, part, label}.
   * @return {string}
   */
  function mlibRemoveQuestion(row, option) {
    let question = t("{action}: {model}?", "{action}: {model}?", {action: option.label, model: row.name});
    if (row.in_use) {
      question += "\n\n" + t(
        "omnia-infer serves it now: what uses it on this computer stops working until you pick it again in 🔑 Keys.",
        "omnia-infer đang phục vụ nó: những gì dùng nó trên máy tính này sẽ ngừng chạy cho đến khi bạn chọn lại nó trong 🔑 Key.");
    }
    return question;
  }

  /**
   * A button of a row.
   * @param {string} label Its words.
   * @param {string} cls Its classes.
   * @param {function()} onClick What it does.
   * @return {!HTMLElement}
   */
  function mlibButton(label, cls, onClick) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-btn " + cls;
    btn.textContent = label;
    btn.addEventListener("click", function () {
      btn.disabled = true;
      onClick();
    });
    return btn;
  }

  /**
   * A small menu: its button, and the entries it opens.
   * @param {string} model The row's model id.
   * @param {string} name prepare | remove.
   * @param {string} symbol The button's mark (▾ or ⋯).
   * @param {string} title The button's tooltip.
   * @param {!Array<!Array>} entries [[label, onClick]].
   * @return {!HTMLElement}
   */
  function mlibMenu(model, name, symbol, title, entries) {
    const key = model + ":" + name;
    const wrap = document.createElement("span");
    wrap.className = "sn-mlib-menu sn-mlib-menu-" + name;
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "sn-btn sn-mlib-menu-btn";
    toggle.textContent = symbol;
    toggle.title = title;
    toggle.setAttribute("aria-label", title);
    const list = document.createElement("div");
    list.className = "sn-mlib-menu-list";
    list.hidden = mlibOpenMenu !== key;
    entries.forEach(function (entry) {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "sn-mlib-menu-item";
      item.textContent = entry[0];
      item.addEventListener("click", function () {
        mlibOpenMenu = "";
        list.hidden = true;
        entry[1]();
      });
      list.appendChild(item);
    });
    toggle.addEventListener("click", function () {
      mlibOpenMenu = list.hidden ? key : "";
      list.hidden = !list.hidden;
    });
    wrap.appendChild(toggle);
    wrap.appendChild(list);
    return wrap;
  }

  /**
   * Send one of the list's actions, with the filters, and follow it (the answer is the page).
   * @param {string} op prepare_model | remove_model | cancel_model_job.
   * @param {!Object} data Its fields.
   */
  function mlibSend(op, data) {
    data.kind = mlibFilters.kind;
    data.prepared_only = mlibFilters.prepared_only;
    send(op, data, null);
  }

  /**
   * AI settings page — the model list part of the page IIFE (after 04-omnia-infer).
   * Native runtimes → Models (§5.5): every model this computer's omnia-infer can run, one kind
   * at a time (a tab per kind), one card per family with a size control when it has several
   * sizes. A runtime is its engine's, shared by every size, so the FAMILY has the runtime's
   * state and its actions, once per mode (Prepare, progress, Cancel, Retry, Update, Remove the
   * runtime); the size shown has its CPU / GPU chips and its weights' state (they download when
   * the model is picked in 🔑 Keys), with Remove the weights. A mode whose sizes do not share a
   * runtime keeps its own state and actions on each size. The words are Python's
   * (ModelLibraryView); this part only draws them, swaps a card's size, and sends the clicks.
   */

  // --- the model list ------------------------------------------------------------------
  const mlibEl = document.getElementById("sn-model-library");
  // The page's filter (the kind shown): its own state, kept in localStorage (never config).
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
  // The size picked on each family's card, by its key, for as long as the page is open (a
  // card opens on the size the payload names until one is picked).
  let mlibSizes = {};
  // Whether the last page drawn had a job running, and whether a click here started one
  // since: once a page has none, the omnia-infer cards in 🔑 Keys read their servers again
  // (what they offer to pick follows what was just prepared or removed).
  let mlibWasBusy = false;
  let mlibActed = false;

  /** @return {!Object} {kind} as last chosen ("": the first kind listed). */
  function mlibReadFilters() {
    try {
      const saved = JSON.parse(window.localStorage.getItem(MLIB_FILTERS_KEY) || "{}");
      return {kind: String(saved.kind || "")};
    } catch (err) {
      return {kind: ""};
    }
  }

  /** Keep the filter for the next time the page opens. */
  function mlibKeepFilters() {
    try {
      window.localStorage.setItem(MLIB_FILTERS_KEY, JSON.stringify(mlibFilters));
    } catch (err) {
      // No storage in this webview: the filter lasts as long as the page.
    }
  }

  /**
   * Ask for the list (the answer is pushed to window.__snModelLibrary).
   * @param {boolean=} poll The once-a-second ask while a job runs: the server's jobs only.
   */
  function loadModelLibrary(poll) {
    const data = {kind: mlibFilters.kind};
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
    if ((mlibWasBusy || mlibActed) && !res.busy) {
      mlibActed = false;
      endpointModelsChanged();
    }
    mlibWasBusy = !!res.busy;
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
   * The machine and disk lines, the kind tabs, then the shown kind's cards.
   * @param {!Object} res A payload with groups (the one kind shown).
   * @param {boolean} frozen Read-only (the server is stopped): greyed, no button, no tab.
   * @return {!HTMLElement}
   */
  function mlibList(res, frozen) {
    const box = document.createElement("div");
    box.className = "sn-mlib-list" + (frozen ? " sn-mlib-frozen" : "");
    if (res.machine) { box.appendChild(mlibLine(res.machine, "sn-mlib-machine")); }
    if (res.disk) { box.appendChild(mlibLine(res.disk, "sn-mlib-disk")); }
    if (!frozen) { box.appendChild(mlibKindTabs(res.filters || {})); }
    (res.groups || []).forEach(function (group) {
      if (frozen) {
        // No tab bar on a read-only list: its kind is said above it instead.
        const head = document.createElement("div");
        head.className = "sn-native-section sn-mlib-group";
        head.dataset.kind = group.kind;
        head.textContent = group.title || "";
        box.appendChild(head);
      }
      (group.families || []).forEach(function (family) {
        box.appendChild(mlibCard(family, frozen));
      });
    });
    return box;
  }

  /**
   * Arrow keys, Home and End move the focus along a row of buttons (roving focus).
   * @param {!Object} ev The keydown event.
   * @param {!Array<!HTMLElement>} buttons The row, in order.
   * @param {number} index The focused button's place in it.
   * @return {number} The place the focus moved to, or -1 for any other key.
   */
  function mlibRove(ev, buttons, index) {
    const last = buttons.length - 1;
    let next = -1;
    if (ev.key === "ArrowRight" || ev.key === "ArrowDown") {
      next = index === last ? 0 : index + 1;
    } else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") {
      next = index === 0 ? last : index - 1;
    } else if (ev.key === "Home") {
      next = 0;
    } else if (ev.key === "End") {
      next = last;
    }
    if (next < 0) {
      return -1;
    }
    ev.preventDefault();
    buttons.forEach(function (btn, i) { btn.tabIndex = i === next ? 0 : -1; });
    buttons[next].focus();
    return next;
  }

  /**
   * A tab per kind this computer has a model of (one is always shown), as a tablist: arrows
   * move between them, Enter or Space opens one.
   * @param {!Object} filters {kinds: [{id, label}], kind}.
   * @return {!HTMLElement}
   */
  function mlibKindTabs(filters) {
    const tabs = document.createElement("div");
    tabs.className = "sn-mlib-kinds";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", t("Kind of model", "Loại model"));
    const buttons = [];
    (filters.kinds || []).forEach(function (kind, index) {
      const on = kind.id === filters.kind;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-mlib-kind" + (on ? " sn-mlib-kind-on" : "");
      btn.dataset.kind = kind.id;
      btn.textContent = kind.label;
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", on ? "true" : "false");
      btn.tabIndex = on ? 0 : -1;
      btn.addEventListener("click", function () {
        if (on) { return; }
        mlibFilters.kind = kind.id;
        mlibKeepFilters();
        loadModelLibrary();
      });
      btn.addEventListener("keydown", function (ev) { mlibRove(ev, buttons, index); });
      buttons.push(btn);
      tabs.appendChild(btn);
    });
    return tabs;
  }

  /**
   * One family's card: the size picked (else the payload's default) drawn as a row with the
   * family's runtime (and the size's own, in a mode the sizes do not share), and the family's
   * size control under its name when it has several sizes.
   * @param {!Object} family A ModelFamily payload {key, title, runtime, variants: [{id,
   *     size_label, row, runtime}], default}.
   * @param {boolean} frozen Read-only.
   * @return {!HTMLElement}
   */
  function mlibCard(family, frozen) {
    const variants = family.variants || [];
    const byId = function (id) {
      return variants.filter(function (v) { return v.id === id; })[0];
    };
    const chosen = byId(mlibSizes[family.key]) || byId(family.default) || variants[0];
    const runtimes = [family.runtime, chosen.runtime].filter(function (rt) { return !!rt; });
    const card = mlibRow(chosen.row, runtimes, frozen, family.title);
    card.dataset.family = family.key;
    if (variants.length > 1) {
      const top = card.querySelector(".sn-mlib-top");
      top.parentNode.insertBefore(mlibSizeControl(family, chosen, function (id) {
        mlibSizes[family.key] = id;
        const fresh = mlibCard(family, frozen);
        card.parentNode.insertBefore(fresh, card);
        card.parentNode.removeChild(card);
        const picked = fresh.querySelector(".sn-mlib-size-on");
        if (picked) { picked.focus(); }
      }), top.nextSibling);
    }
    return card;
  }

  /**
   * A family's sizes as a segmented control (a radio group): the size shown is raised. A click,
   * or an arrow key, shows that size's details (its weights); the runtime is the family's, so
   * no size is marked prepared.
   * @param {!Object} family A ModelFamily payload.
   * @param {!Object} chosen The variant shown.
   * @param {function(string)} pick Shows the variant of this id.
   * @return {!HTMLElement}
   */
  function mlibSizeControl(family, chosen, pick) {
    const group = document.createElement("div");
    group.className = "sn-mlib-sizes";
    group.setAttribute("role", "radiogroup");
    group.setAttribute("aria-label", t("Size", "Kích cỡ"));
    const buttons = [];
    family.variants.forEach(function (variant, index) {
      const on = variant === chosen;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-mlib-size-btn" + (on ? " sn-mlib-size-on" : "");
      btn.dataset.model = variant.id;
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", on ? "true" : "false");
      btn.tabIndex = on ? 0 : -1;
      const label = document.createElement("span");
      label.textContent = variant.size_label;
      btn.appendChild(label);
      btn.addEventListener("click", function () {
        if (!on) { pick(variant.id); }
      });
      btn.addEventListener("keydown", function (ev) {
        const next = mlibRove(ev, buttons, index);
        if (next >= 0 && next !== index) { pick(family.variants[next].id); }
      });
      buttons.push(btn);
      group.appendChild(btn);
    });
    return group;
  }

  /**
   * One model: name, size, chips; licence and language; each runtime's line, the weights'
   * line; and what may be done now.
   * @param {!Object} row A LibraryRow size payload.
   * @param {!Array<!Object>} runtimes LibraryRow runtime payloads: the family's, then the
   *     size's own (a mode its sizes do not share).
   * @param {boolean} frozen Read-only.
   * @param {string=} title The card's name (its family's), else the model's own.
   * @return {!HTMLElement}
   */
  function mlibRow(row, runtimes, frozen, title) {
    const el = document.createElement("div");
    el.className = "sn-native-row sn-mlib-row" + (row.blocked ? " sn-mlib-blocked" : "");
    el.dataset.model = row.id;
    el.dataset.state = runtimes.length ? runtimes[0].state : "";
    const main = document.createElement("div");
    main.className = "sn-native-main sn-mlib-main";

    const top = document.createElement("div");
    top.className = "sn-mlib-top";
    const name = document.createElement("span");
    name.className = "sn-native-label sn-mlib-name";
    name.textContent = title || row.name;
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
    runtimes.forEach(function (rt) {
      main.appendChild(mlibLine(rt.status, "sn-mlib-status" +
        (rt.state === "failed" ? " sn-err" : rt.state === "prepared" ? " sn-native-ok" : "")));
    });
    main.appendChild(mlibLine(row.weights_line, "sn-mlib-weights"));
    runtimes.forEach(function (rt) {
      if (rt.job) { main.appendChild(mlibJob(rt)); }
    });
    if (!frozen) { main.appendChild(mlibActions(row, runtimes, title || row.name)); }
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
   * @param {!Object} row A LibraryRow runtime payload with a job.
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
   * Each runtime's Prepare ▾ (the main mode, and a menu of every mode with its size), Update
   * and Retry with Show log; then ⋯: Remove each prepared runtime, and the size's weights.
   * @param {!Object} row A LibraryRow size payload.
   * @param {!Array<!Object>} runtimes LibraryRow runtime payloads (see mlibRow).
   * @param {string} name What the card is called (the family's name), for the questions.
   * @return {!HTMLElement}
   */
  function mlibActions(row, runtimes, name) {
    const bar = document.createElement("div");
    bar.className = "sn-oinf-actions sn-mlib-actions";
    const removals = [];
    runtimes.forEach(function (rt) {
      const prepare = function (modes) {
        mlibSend("prepare_model", {model: rt.model, modes: modes});
      };
      if (rt.prepare && rt.prepare.length) {
        bar.appendChild(mlibButton(rt.prepare[0].label, "sn-btn-primary sn-mlib-prepare", function () {
          prepare(rt.prepare[0].modes);
        }));
        if (rt.prepare.length > 1) {
          bar.appendChild(mlibMenu(rt.model + "/" + (rt.modes || []).join(","), "prepare", "▾",
            t("Prepare for…", "Chuẩn bị cho…"),
            rt.prepare.slice(1).map(function (option) {
              return [option.label, function () { prepare(option.modes); }];
            })));
        }
      }
      if (rt.update) {
        bar.appendChild(mlibButton(rt.update.label, "sn-mlib-update", function () {
          prepare(rt.update.modes);
        }));
      }
      if (rt.retry) {
        bar.appendChild(mlibButton(rt.retry.label, "sn-mlib-retry-row", function () {
          prepare(rt.retry.modes);
        }));
        bar.appendChild(mlibLogButton());
      }
      (rt.remove || []).forEach(function (option) {
        removals.push([option, rt.model, rt.in_use]);
      });
    });
    if (row.remove_weights) {
      removals.push([row.remove_weights, row.id, row.in_use]);
    }
    if (removals.length) {
      bar.appendChild(mlibMenu(row.id, "remove", "⋯", t("More", "Thêm"),
        removals.map(function (entry) {
          const option = entry[0];
          return [option.label, function () {
            if (!window.confirm(mlibRemoveQuestion(name, option, entry[2]))) {
              return;
            }
            mlibSend("remove_model", {model: entry[1], mode: option.mode, part: option.part});
          }];
        })));
    }
    return bar;
  }

  /**
   * What to ask before a removal: what goes, who else it touches (a runtime is shared), and
   * whether it is in use now.
   * @param {string} name What the card is called.
   * @param {!Object} option {mode, part, label, note?}.
   * @param {boolean} inUse Whether the server serves what it removes now.
   * @return {string}
   */
  function mlibRemoveQuestion(name, option, inUse) {
    let question = t("{action}: {model}?", "{action}: {model}?", {action: option.label, model: name});
    if (option.note) {
      question += "\n\n" + option.note;
    }
    if (inUse) {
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
   * Send one of the list's actions, with the kind shown, and follow it (the answer is the page).
   * @param {string} op prepare_model | remove_model | cancel_model_job.
   * @param {!Object} data Its fields.
   */
  function mlibSend(op, data) {
    data.kind = mlibFilters.kind;
    mlibActed = true;
    send(op, data, null);
  }

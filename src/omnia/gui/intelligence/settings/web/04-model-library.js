  /**
   * AI settings page — the model catalog part of the page IIFE (after 04-omnia-infer).
   * Local models → Models (§5.5): every model this computer's omnia-infer can run, one kind
   * at a time (a tab per kind), one card per family with a size control when it has several
   * sizes: its size, language, licence, CPU / GPU badges and whether it is installed. READ
   * ONLY: a model is downloaded and removed in a mode on an omnia-infer card in 🔑 Keys, never
   * here. The words are Python's (ModelLibraryView); this part only draws them and swaps a
   * card's size.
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
  // The size picked on each family's card, by its key, for as long as the page is open (a
  // card opens on the size the payload names until one is picked).
  let mlibSizes = {};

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

  /** Ask for the list (the answer is pushed to window.__snModelLibrary). */
  function loadModelLibrary() {
    send("model_library", {kind: mlibFilters.kind}, null);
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

  /**
   * Read the list again in a second (one read pending at a time), while the tab is open:
   * the server is starting, or omnia-infer is being installed.
   */
  function mlibAskAgain() {
    if (mlibTimer === null) {
      mlibTimer = setTimeout(function () {
        mlibTimer = null;
        if (!runtimesEl.hidden) {
          loadModelLibrary();
        }
      }, 1000);
    }
  }

  /**
   * Receive the page and draw it.
   * @param {?Object} res The ModelLibraryView payload.
   */
  window.__snModelLibrary = function (res) {
    res = res || {};
    if (!res.page) {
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
   * @param {boolean} frozen The server is stopped: greyed, no tab.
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
      if (group.note) { box.appendChild(mlibLine(group.note, "sn-mlib-note")); }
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
   * One family's card: the size picked (else the payload's default) drawn as a row, and the
   * family's size control under its name when it has several sizes.
   * @param {!Object} family A ModelFamily payload {key, title, variants: [{id, size_label,
   *     row}], default}.
   * @param {boolean} frozen The server is stopped.
   * @return {!HTMLElement}
   */
  function mlibCard(family, frozen) {
    const variants = family.variants || [];
    const byId = function (id) {
      return variants.filter(function (v) { return v.id === id; })[0];
    };
    const chosen = byId(mlibSizes[family.key]) || byId(family.default) || variants[0];
    const card = mlibRow(chosen.row, family.title);
    card.dataset.family = family.key;
    if (variants.length > 1 && !frozen) {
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
   * or an arrow key, shows that size's details.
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
   * One model: name, size, badges; licence and language; its state. Nothing to press.
   * @param {!Object} row A LibraryRow payload.
   * @param {string=} title The card's name (its family's), else the model's own.
   * @return {!HTMLElement}
   */
  function mlibRow(row, title) {
    const el = document.createElement("div");
    el.className = "sn-native-row sn-mlib-row" + (row.blocked ? " sn-mlib-blocked" : "");
    el.dataset.model = row.id;
    el.dataset.state = row.installed ? "installed" : row.blocked ? "blocked" : "absent";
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
    main.appendChild(mlibLine(row.status, "sn-mlib-status" + (row.installed ? " sn-native-ok" : "")));
    el.appendChild(main);
    return el;
  }

  /**
   * A badge per mode with a build here: "CPU ✓" where it runs, greyed with its reason (its
   * ⓘ) where it cannot, outlined in green where it is installed.
   * @param {!Array<!Object>} chips [{mode, label, available, installed, reason}].
   * @return {!HTMLElement}
   */
  function mlibChips(chips) {
    const box = document.createElement("span");
    box.className = "sn-mlib-chips";
    chips.forEach(function (chip) {
      const el = document.createElement("span");
      el.className = "sn-mlib-chip" + (chip.available ? "" : " sn-mlib-chip-off") +
        (chip.installed ? " sn-mlib-chip-ready" : "");
      el.dataset.mode = chip.mode;
      el.textContent = chip.available ? chip.label + " ✓" : chip.label;  // i18n: keep (a mode and a tick)
      if (chip.installed) {
        el.title = t("Installed", "Đã cài");
      }
      if (chip.reason) {
        el.title = chip.reason;
        el.appendChild(omniaInfoMarker(chip.label, chip.reason));
      }
      box.appendChild(el);
    });
    return box;
  }

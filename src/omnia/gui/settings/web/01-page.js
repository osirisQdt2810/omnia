/**
 * @fileoverview Settings page behavior — part 1 of 7 of the page IIFE: the shell.
 * This fragment OPENS the IIFE; load order matters (01-page, 02-tips, 03-controls, 04-bands,
 * 05-form, 06-search, 07-panel are concatenated with "\n" by gui/settings/html.py, and the last
 * one closes it). 03-controls, 04-bands and 05-form are the settings FORM, shared with a
 * category's settings window; the rest is this page's own.
 *
 * The page is a sidebar beside one view at a time: the overview, a feature's pane, or search
 * results. Every view is already in the document; this part switches between them, keeps every
 * switch, dot and count of one feature saying the same thing, and wires the windows, the jobs,
 * the guides and the EN | VI switch to the Omnia WebDialog bridge. Words this script writes
 * itself go through `t()` (web/i18n.js).
 */

(function () {
  /**
   * Post an Omnia envelope to Python via the WebDialog bridge.
   * @param {string} op The op name (one of SettingsDialog.HANDLERS).
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   */
  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "settings", op: op, data: data}), cb);
  }

  const main = document.getElementById("omnia-main");
  const overview = document.getElementById("omnia-overview");
  const results = document.getElementById("omnia-results");

  /**
   * The elements matching `selector` whose `attr` is `value`. Matched by attribute rather than
   * by a built selector: a plugin id is not our string to put inside one.
   * @param {string} selector
   * @param {string} attr
   * @param {string} value
   * @return {!Array<!Element>}
   */
  function withAttr(selector, attr, value) {
    return Array.prototype.filter.call(document.querySelectorAll(selector), function (node) {
      return node.getAttribute(attr) === value;
    });
  }

  /** @return {?Element} Feature `id`'s pane. */
  function paneOf(id) {
    return withAttr(".omnia-pane", "data-pane", id)[0] || null;
  }

  // A feature's on/off switch, wherever it is drawn (its row, its pane's master switch). The
  // switches inside a pane's form are settings, not features, and carry no role.
  const FEATURE_SWITCH = 'input[role="switch"]';

  // The view on screen: a feature's id, or "" for the overview.
  let current = "";

  /** Mark the sidebar item of the view on screen. */
  function markCurrent() {
    document.querySelectorAll(".omnia-nav").forEach(function (item) {
      // None while search results are on screen: no item is where you are then.
      const on = results.hidden && item.getAttribute("data-pane") === current;
      if (on) {
        item.setAttribute("aria-current", "page");
      } else {
        item.removeAttribute("aria-current");
      }
    });
  }

  /**
   * Put one view on screen — the overview ("") or feature `id`'s pane — and hide the others.
   * It only shows: loading the pane's settings is `goTo`'s (07-panel).
   * @param {string} id
   */
  function show(id) {
    const pane = id ? paneOf(id) : null;
    const target = pane || overview;
    document.querySelectorAll(".omnia-pane").forEach(function (each) {
      each.hidden = each !== target;
    });
    overview.hidden = target !== overview;
    results.hidden = true;
    current = pane ? id : "";
    document.body.dataset.view = pane ? "pane" : "overview";
    markCurrent();
    main.scrollTop = 0;
    // The heading, not the view: it names where you have arrived.
    const heading = target.querySelector("h1");
    if (heading) {
      heading.focus();
    }
  }

  /** The overview's "n / m features on", counted from its rows' own switches. */
  function recount() {
    const on = Array.prototype.filter.call(document.querySelectorAll(".omnia-frow"), function (row) {
      const input = row.querySelector(FEATURE_SWITCH);
      return !!input && input.checked;
    });
    const count = document.querySelector(".omnia-ov-on");
    if (count) {
      count.textContent = String(on.length);
    }
  }

  /**
   * Re-state one feature everywhere it is drawn: its switches, its sidebar dot, its overview
   * row and its pane. Python sends the state after every toggle and save — a reload can fail,
   * and a page left saying "on" would be lying — and the counts are taken from the switches
   * afterwards, so a failed enable that bounced back off is never counted.
   * @param {{id: string, enabled: boolean, active: boolean, status: string, line: string}} state
   */
  function setFeatureState(state) {
    const on = !!state.enabled;
    const failed = on && !state.active;
    withAttr(FEATURE_SWITCH, "data-id", state.id).forEach(function (input) {
      input.checked = on;
    });
    withAttr(".omnia-nav-state", "data-id", state.id).forEach(function (dot) {
      dot.setAttribute("data-state", failed ? "failed" : on ? "on" : "off");
    });
    withAttr(".omnia-frow", "data-id", state.id).forEach(function (row) {
      row.classList.toggle("omnia-off", !on);
      row.classList.toggle("omnia-failed", failed);
      const fail = row.querySelector(".omnia-frow-fail-text");
      if (fail) {
        fail.textContent = failed ? state.status || "" : "";
      }
      const line = row.querySelector(".omnia-frow-status");
      if (line && state.line) {
        line.textContent = state.line;
      }
    });
    const pane = paneOf(state.id);
    if (pane) {
      pane.classList.toggle("omnia-off", !on);
      pane.classList.toggle("omnia-failed", failed);
      const word = pane.querySelector(".omnia-master-state");
      if (word) {
        word.textContent = on ? t("On", "Bật") : t("Off", "Tắt");
      }
    }
    recount();
  }

  /**
   * Switch feature `id` on or off, and re-state it from what Python answers.
   * @param {string} id
   * @param {boolean} enabled
   */
  function toggle(id, enabled) {
    send("toggle", {id: id, enabled: enabled}, function (res) {
      // The switch stays where it was put — that is what is stored — and an enable that could
      // not start says so beside it. Without a media server the bridge answers nothing (inert
      // callbacks); then what was asked is what is shown.
      setFeatureState({
        id: id,
        enabled: enabled,
        active: res ? !!res.active : enabled,
        status: (res && res.status) || "",
      });
    });
  }

  document.querySelectorAll(FEATURE_SWITCH).forEach(function (input) {
    input.addEventListener("change", function () {
      toggle(input.getAttribute("data-id"), input.checked);
    });
  });
  // "Turn on" in a pane's off strip: the same as its master switch.
  document.querySelectorAll(".omnia-turn-on").forEach(function (button) {
    button.addEventListener("click", function () {
      toggle(button.getAttribute("data-id"), true);
    });
  });

  /**
   * Open what a sidebar item or an overview row stands for: a feature's pane (`data-pane`),
   * or one of Omnia's windows (`data-action`, with its category in `data-for`). A window is
   * opened by Python and answers nothing.
   * @param {?Element} item
   */
  function activate(item) {
    if (!item) {
      return;
    }
    const action = item.getAttribute("data-action");
    if (action) {
      send(action, {category: item.getAttribute("data-for") || ""}, null);
      return;
    }
    if (item.hasAttribute("data-pane")) {
      goTo(item.getAttribute("data-pane"), "");
    }
  }

  document.querySelectorAll(".omnia-nav").forEach(function (item) {
    item.addEventListener("click", function () {
      activate(item);
    });
  });
  // The WHOLE row opens it, except its own switch and Stop. One listener on the row, not one
  // on its button as well: a press on the button bubbles here, and would open it twice.
  document.querySelectorAll(".omnia-frow").forEach(function (row) {
    row.addEventListener("click", function (ev) {
      if (ev.target.closest(".omnia-switch") || ev.target.closest(".omnia-job-stop")) {
        return;
      }
      activate(row.querySelector(".omnia-frow-open"));
    });
  });

  /**
   * Show how far a background job behind a window (Sync) has got, on every item that opens it.
   *
   * Pushed in by Python rather than polled from here: the job outlives this page, and a page
   * that asked would have to know what to ask about.
   *
   * @param {string} op Which window, by its data-action.
   * @param {?number} percent 0-100, or null when the size is not yet known.
   * @param {string} tip What the readout says. Empty clears it.
   */
  function setActionProgress(op, percent, tip) {
    withAttr("[data-action]", "data-action", op).forEach(function (item) {
      const readout = item.querySelector(".omnia-action-tip");
      if (readout) { readout.textContent = tip || ""; }
      if (percent === null || percent === undefined) {
        item.setAttribute("data-progress", tip ? "unknown" : "none");
        item.style.removeProperty("--progress");
        return;
      }
      item.setAttribute("data-progress", "known");
      item.style.setProperty("--progress", percent + "%");
    });
  }

  /**
   * Show how far a feature's background job has got, in its overview row: a bar, the count
   * and Stop. A row is left alone — its job strip hidden — unless Python sends something for
   * it, so a feature with no job never grows a bar.
   *
   * @param {string} id The plugin id.
   * @param {?number} percent 0-100, or null when the size is not yet known.
   * @param {string} text The count, e.g. "142 of 300". Empty hides the whole strip.
   * @param {boolean} stoppable Whether Stop accepts a press.
   */
  function setCardProgress(id, percent, text, stoppable) {
    withAttr(".omnia-frow", "data-id", id).forEach(function (row) {
      const readout = row.querySelector(".omnia-job-text");
      if (readout) {
        readout.textContent = text || "";
      }
      const stop = row.querySelector(".omnia-job-stop");
      if (stop) {
        stop.disabled = !stoppable;
      }
      if (!text) {
        row.setAttribute("data-progress", "none");
        row.style.removeProperty("--progress");
        return;
      }
      if (percent === null || percent === undefined) {
        row.setAttribute("data-progress", "unknown");
        row.style.removeProperty("--progress");
        return;
      }
      row.setAttribute("data-progress", "known");
      row.style.setProperty("--progress", percent + "%");
    });
  }

  document.querySelectorAll(".omnia-job-stop").forEach(function (button) {
    button.addEventListener("click", function () {
      // Disabled immediately so a second press cannot ask twice, and left that way: the next
      // poll re-states it from what the job actually reports.
      button.disabled = true;
      send("stop-job", {id: button.getAttribute("data-stop")}, null);
    });
  });

  // Guide opens the feature's guide in a window of its own; nothing comes back to the page.
  document.querySelectorAll(".omnia-guide").forEach(function (button) {
    button.addEventListener("click", function () {
      send("guide", {id: button.getAttribute("data-id")}, null);
    });
  });
  // A feature whose settings are a window of its own: Python opens it, on a later turn.
  document.querySelectorAll(".omnia-configure").forEach(function (button) {
    button.addEventListener("click", function () {
      send("configure", {id: button.getAttribute("data-id")}, null);
    });
  });

  // A language chosen while a pane had unsaved edits, applied once they are saved or dropped.
  let pendingLang = "";

  /**
   * Ask Python to re-render the page in `lang`, on the view on screen. Not while the open pane
   * has unsaved edits: the re-render would throw them away (the switch is disabled then), so a
   * switch made elsewhere meanwhile waits for them (`releaseLanguage`).
   * @param {string} lang The language code.
   */
  function setLanguage(lang) {
    if (dirty()) {
      pendingLang = lang;
      return;
    }
    send("set-language", {language: lang, view: current}, null);
  }

  /** @param {boolean} off Whether the EN | VI switch should refuse presses. */
  function lockLanguage(off) {
    document.querySelectorAll('[data-op="set-language"]').forEach(function (button) {
      button.disabled = off;
    });
  }

  /** The open pane's edits were saved or dropped: unlock, then apply a language that waited. */
  function releaseLanguage() {
    lockLanguage(false);
    const lang = pendingLang;
    pendingLang = "";
    if (lang) {
      window.setTimeout(function () {
        setLanguage(lang);
      }, 0);
    }
  }

  document.querySelectorAll('[data-op="set-language"]').forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.getAttribute("aria-pressed") !== "true") {
        setLanguage(button.getAttribute("data-lang"));
      }
    });
  });

  // The sidebar is one list for the arrow keys: ↑/↓ move between the items on screen.
  document.querySelectorAll(".omnia-nav").forEach(function (item) {
    item.addEventListener("keydown", function (ev) {
      const step = {ArrowDown: 1, ArrowUp: -1}[ev.key];
      if (step === undefined) {
        return;
      }
      ev.preventDefault();
      const items = Array.prototype.filter.call(
        document.querySelectorAll(".omnia-nav"),
        function (each) { return !each.hidden && !each.closest(".omnia-nav-group[hidden]"); }
      );
      const next = items[items.indexOf(item) + step];
      if (next) {
        next.focus();
      }
    });
  });

  // Escape: a dropdown first (closing a popup is what that key does there), then the search
  // (06-search answers it in its own box), then a pane goes back to the overview. On the
  // overview it is left alone, so the dialog still closes.
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape" || ev.target === searchBox) {
      return;
    }
    if (closeOpenDropdown()) {
      ev.preventDefault();
      return;
    }
    if (current) {
      ev.preventDefault();
      goTo("", "");
    }
  });

  window.omniaSettings = {
    setActionProgress: setActionProgress,
    setCardProgress: setCardProgress,
    // Another window (a guide's EN | VI) switched the language: redraw on the same view.
    rerender: setLanguage,
    // A shortcut recorded by the Qt side for the open pane's form.
    setShortcut: setShortcut,
    // A feature's state, re-stated by Python after a toggle or a save.
    setCardState: setFeatureState,
  };

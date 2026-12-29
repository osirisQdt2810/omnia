/**
 * @fileoverview Settings page behavior — part 1 of the page IIFE: the shell.
 * This fragment OPENS the IIFE; load order matters (the pieces gui/shell/settings/document.py lists in
 * _PAGE_JS_PARTS are concatenated with "\n", and 07-panel, the last, closes it). 03-controls to
 * 05-preview are the settings FORM, kept apart so another page could draw one; the rest is this
 * page's own.
 *
 * The page is a sidebar beside one view at a time: the overview, a pane — a feature's, a
 * sample's, or a category's settings — or search results. Every view is already in the
 * document; this part switches between them, keeps every switch, dot and count of one feature
 * saying the same thing, and wires the windows, the jobs, the guides and the EN | VI switch to
 * the Omnia WebDialog bridge. Words this script writes itself go through `t()` (web/i18n.js).
 */

(function () {
  /**
   * Post an Omnia envelope to Python via the WebDialog bridge (`omniaSend`, gui/shell/kit/web/bridge.js,
   * which waits for the bridge: this page asks for its pane's settings while it loads).
   * @param {string} op The op name (one of SettingsDialog.HANDLERS).
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   */
  function send(op, data, cb) {
    omniaSend("settings", op, data, cb);
  }

  // The shared model picker asks one of the learner's endpoints for its models through this
  // (gui/shell/kit/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("endpoint-models", request, null);
  };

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

  /**
   * Where a component's own form is drawn: a feature's pane, else its tab of a section's settings
   * (Grading Status), which holds the same parts.
   * @param {string} id
   * @return {?Element}
   */
  function formHostOf(id) {
    return paneOf(id) || withAttr(".omnia-tab-panel", "data-tab", id)[0] || null;
  }

  // A feature's on/off switch, wherever it is drawn (its row, its pane's master switch). The
  // switches inside a pane's form are settings, not features, and carry no role.
  const FEATURE_SWITCH = 'input[role="switch"]';

  // The view on screen: a feature's id, or "" for the overview.
  let current = "";

  // The sample nested under Samples in the sidebar: the one open, else the last one opened (its
  // pane id), so it can be gone back to. Python draws the page with it shown.
  const shownChild = Array.prototype.filter.call(
    document.querySelectorAll(".omnia-nav-child"), function (item) { return !item.hidden; }
  )[0];
  let openedSample = shownChild ? shownChild.getAttribute("data-pane") : "";

  /**
   * Every element matching any of `selectors`, in their order.
   * @param {!Array<string>} selectors
   * @return {!Array<!Element>}
   */
  function allOf(selectors) {
    return selectors.reduce(function (found, selector) {
      return found.concat(Array.prototype.slice.call(document.querySelectorAll(selector)));
    }, []);
  }

  /**
   * Mark the sidebar item of the view on screen (a feature, a category's settings, Samples, a
   * sample, Features), and show the sample nested under Samples.
   */
  function markCurrent() {
    // None while search results are on screen, as no item is marked then: search narrows the
    // sidebar to what it finds, and the sample open is not one of those unless Samples is. A
    // bundle's member comes with its bundle (`data-inside`), which it is drawn under.
    const opened = withAttr(".omnia-nav-child", "data-pane", openedSample)[0];
    const bundle = opened ? opened.getAttribute("data-inside") : null;
    document.querySelectorAll(".omnia-nav-child").forEach(function (item) {
      const pane = item.getAttribute("data-pane");
      item.hidden = !results.hidden || (pane !== openedSample && pane !== bundle);
    });
    allOf([".omnia-nav", ".omnia-side-settings", ".omnia-brand-action",
      ".omnia-side-features"]).forEach(function (item) {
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
    if (current.indexOf("sample:") === 0) {  // i18n: keep (a pane id)
      openedSample = current;
    }
    document.body.dataset.view = pane ? "pane" : "overview";
    // A pane that draws another page in a frame lays the frame over the rest of the window —
    // except while its guide is read: that is plain content, and `.omnia-main` must scroll it
    // (06-guide's `drawGuide`/`closeGuide` keep this attribute in step the rest of the time,
    // the paths that do not come back through `show`: opening/closing the guide, going back).
    const framed = pane && pane.getAttribute("data-mode") !== "guide";
    document.body.dataset.kind = framed ? pane.getAttribute("data-kind") || "feature" : "";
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
      const active = res ? !!res.active : enabled;
      setFeatureState({
        id: id,
        enabled: enabled,
        active: active,
        status: (res && res.status) || "",
      });
      // A pane that draws what its running feature computes: its page is drawn anew for the
      // feature's new state (06-embed). A page that only sets a feature up stays either way.
      if (res && res.pageFollows) {
        featurePageFollows(id);
      }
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
   * Open the pane a sidebar item or an overview row stands for (`data-pane`).
   * @param {?Element} item
   */
  function activate(item) {
    if (item && item.hasAttribute("data-pane")) {
      goTo(item.getAttribute("data-pane"), "");
    }
  }

  // The sidebar's items, and a category's settings buttons (at its heading in the sidebar, at
  // its heading on the overview), and Features on the Samples and AI headings.
  allOf([".omnia-nav", ".omnia-settings-link", ".omnia-brand-action",
    ".omnia-side-features"]).forEach(function (item) {
    item.addEventListener("click", function () {
      activate(item);
    });
  });
  // The WHOLE row opens it, except its own switch, Stop and a sample's button. One listener on
  // the row, not one on its button as well: a press on the button bubbles here, and would open
  // it twice.
  document.querySelectorAll(".omnia-frow").forEach(function (row) {
    row.addEventListener("click", function (ev) {
      if (ev.target.closest(".omnia-switch") || ev.target.closest(".omnia-job-stop") ||
          ev.target.closest(".omnia-frow-action")) {
        return;
      }
      activate(row.querySelector(".omnia-frow-open"));
    });
  });

  /**
   * Show how far a background job (Sync's pull) has got, on every button that shows it.
   *
   * Pushed in by Python rather than polled from here: the job outlives this page, and a page
   * that asked would have to know what to ask about.
   *
   * @param {string} op Which job, by its button's data-job.
   * @param {?number} percent 0-100, or null when the size is not yet known.
   * @param {string} tip What the readout says. Empty clears it.
   */
  function setActionProgress(op, percent, tip) {
    withAttr("[data-job]", "data-job", op).forEach(function (item) {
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

  // A feature whose settings are a window of its own: Python opens it, on a later turn.
  document.querySelectorAll(".omnia-configure").forEach(function (button) {
    button.addEventListener("click", function () {
      send("configure", {id: button.getAttribute("data-id")}, null);
    });
  });

  /**
   * Ask Python to re-render the page in `lang`, on the view on screen, with the same sample nested
   * under Samples. The re-render draws every page anew from what is stored. A form's change still
   * waiting to be saved is saved first. A page with a Save bar of its own (06-embed) that holds
   * unsaved changes is not drawn over: its pane is put on screen, and it says to save or revert
   * them first; a note type's form (06-note-types) saves what still waits first, as leaving the
   * pane does. The page drawn anew opens where the
   * reader is (`placeHere`, 07-panel): the pane, its tab, its scroll, and a guide read there
   * with its way back.
   * @param {string} lang The language code.
   */
  function setLanguage(lang) {
    if (noteTypeHeld("")) {
      return;
    }
    const unsaved = unsavedPane();
    if (unsaved) {
      if (unsaved !== current) {
        goTo(unsaved, "");
      }
      toast(t(
        "{name} has unsaved changes. Save or revert them, then switch the language.",
        "{name} có thay đổi chưa lưu. Hãy lưu hoặc hoàn lại, rồi đổi ngôn ngữ.",
        {name: paneName(unsaved)}
      ));
      return;
    }
    flushAll(function () {
      send("set-language",
        {language: lang, view: current, sample: openedSample, place: placeHere()}, null);
    });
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
    // A guide read in a pane goes back to the pane's settings first.
    if (current && closeGuide(paneOf(current))) {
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
    // A framed page's Details link: a feature's guide, read on its pane (06-guide).
    showGuide: showGuide,
    // A framed page's guide link (Memory Stages' terms): read over its pane (06-guide).
    showGuideLink: showGuideLink,
    // A framed page's link to another pane (Smart Notes' to the AI settings).
    openPane: function (id) { goTo(id, ""); },
    // A row that leads to where its setting is changed (04-leads, 06-samples).
    openLead: openLead,
    // A shortcut recorded by the Qt side for the open pane's form.
    setShortcut: setShortcut,
    // A feature's state, re-stated by Python after a toggle or a save.
    setCardState: setFeatureState,
    // A sample, drawn again by Python once one of its buttons has run (06-samples).
    showSample: showSample,
  };

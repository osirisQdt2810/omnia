/**
 * @fileoverview Settings page behavior — part 1 of 6 of the page IIFE.
 * This fragment OPENS the IIFE; load order matters (01-page, 02-tips, 03-controls, 04-bands,
 * 05-form, 06-panel are concatenated with "\n" by gui/settings/html.py, and the last one closes
 * it). 03-controls, 04-bands and 05-form are the settings FORM, shared with a category's settings
 * window; the rest is this page's own.
 *
 * Two jobs: switch between the category landing and a category's detail view (both are
 * already in the document — only one is visible), and wire the per-plugin enable switches and
 * "Configure…" buttons to the Omnia WebDialog bridge. Each switch posts a `toggle` op and
 * reflects a failed enable; each button posts a `configure` op. The view switching is entirely
 * client-side — no extra op, no round trip. The header's EN | VI posts `set-language`; Python
 * re-renders the page in that language, on the view it names. Words this script writes itself
 * go through `t()` (web/i18n.js).
 */

(function () {
  /**
   * Post an Omnia envelope to Python via the WebDialog bridge.
   * @param {string} op The op name (`toggle` or `configure`).
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   */
  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "settings", op: op, data: data}), cb);
  }

  const landing = document.getElementById("omnia-landing");
  // The tile that opened the current category, so Escape/Back can hand focus back to it.
  let openTile = null;

  /**
   * Restart an entrance animation on an element that is already in the DOM.
   * An element revealed from `display: none` animates on its own the first time, but on a
   * second visit the class is still there and nothing replays — removing it, forcing a
   * reflow, and re-adding it is what makes the browser start the animation over.
   * @param {!Element} el The view to re-animate.
   */
  function replay(el) {
    el.classList.remove("omnia-enter");
    void el.offsetWidth;
    el.classList.add("omnia-enter");
  }

  /**
   * Find the tile that opens a category.
   * @param {string} key The category's `data-category` handle.
   * @return {?Element} The tile, or null.
   */
  function tileFor(key) {
    // Safe to interpolate: the key is a Python-built slug restricted to [a-z0-9-].
    return document.querySelector('.omnia-tile[data-category="' + key + '"]');
  }

  /**
   * Show one category's detail view and hide the landing.
   * @param {!Element} tile The tile that was activated.
   */
  function showCategory(tile) {
    const key = tile.getAttribute("data-category");
    const view = document.querySelector('.omnia-category[data-category="' + key + '"]');
    if (!view) {
      return;
    }
    openTile = tile;
    landing.hidden = true;
    view.hidden = false;
    replay(view);
    document.body.dataset.view = "category";
    window.scrollTo(0, 0);
    // The heading, not the section: it names where you have arrived, and a ring around one
    // heading looks deliberate where a ring around the whole view looked like an error.
    (view.querySelector(".omnia-cat-name") || view).focus();
  }

  /** Hide whichever category is open and bring the landing back. */
  function showLanding() {
    document.querySelectorAll(".omnia-category").forEach(function (view) {
      view.hidden = true;
    });
    landing.hidden = false;
    replay(landing);
    document.body.dataset.view = "landing";
    window.scrollTo(0, 0);
    if (openTile) {
      openTile.focus();
      openTile = null;
    }
  }

  /**
   * Re-derive a category's "N of M on" tile label from its switches.
   * Counting the live DOM (rather than tracking a number) is what keeps a failed enable
   * honest: the toggle handler unchecks the input first, so the recount never sees it.
   * @param {!Element} card The `.omnia-card` whose switch just changed.
   */
  function refreshCount(card) {
    const view = card.closest(".omnia-category");
    if (!view) {
      return;
    }
    const tile = tileFor(view.getAttribute("data-category"));
    if (!tile) {
      return;
    }
    const on = view.querySelectorAll(".omnia-switch input:checked").length;
    // Only the number: the sentence around it is Python's, written once at render time.
    const label = tile.querySelector(".omnia-tile-on");
    if (label) {
      label.textContent = String(on);
    }
    tile.classList.toggle("omnia-on", on > 0);
  }

  /**
   * Update a card's status line and failed-enable styling.
   * @param {!Element} card The `.omnia-card` element.
   * @param {string} text The status text to show.
   * @param {boolean} failed Whether to mark the card as failed-to-enable.
   */
  function setStatus(card, text, failed) {
    const s = card.querySelector(".omnia-card-status");
    if (s) {
      s.textContent = text;
    }
    card.classList.toggle("omnia-failed", !!failed);
  }

  document.querySelectorAll(".omnia-tile").forEach(function (tile) {
    tile.addEventListener("click", function () {
      showCategory(tile);
    });
  });

  // Omnia's own actions sit on the header row rather than in the grid: they open a window
  // instead of a category, and a tile among the features would imply Sync is one of them.
  // Bound by the ATTRIBUTE, not by the button class, so moving one of these somewhere else on
  // the page cannot quietly disconnect it — which is exactly what happened when the Sync tile
  // became a header button and the tile handler stopped seeing it.
  // They open a window and answer nothing; one answered with a panel payload has it drawn in
  // place, like Configure…. A category's button names its category (`data-for`), which goes
  // with the op, so one op serves every category that has the button.
  document.querySelectorAll("[data-action]").forEach(function (button) {
    button.addEventListener("click", function () {
      const data = {category: button.getAttribute("data-for") || ""};
      send(button.getAttribute("data-action"), data, function (payload) {
        if (payload && payload.fields) {
          openConfig(payload, button);
        }
      });
    });
  });

  /**
   * Show how far a background job on an action button has got.
   *
   * Pushed in by Python rather than polled from here: the job outlives this page, and a page
   * that asked would have to know what to ask about.
   *
   * @param {string} op Which action button, by its data-action.
   * @param {?number} percent 0-100, or null when the size is not yet known.
   * @param {string} tip What the hover readout says. Empty clears it.
   */
  function setActionProgress(op, percent, tip) {
    const button = document.querySelector('[data-action="' + op + '"]');
    if (!button) { return; }
    const readout = button.querySelector(".omnia-action-tip");
    if (readout) { readout.textContent = tip || ""; }
    if (percent === null || percent === undefined) {
      button.setAttribute("data-progress", tip ? "unknown" : "none");
      button.style.removeProperty("--progress");
      return;
    }
    button.setAttribute("data-progress", "known");
    button.style.setProperty("--progress", percent + "%");
  }

  // `:not(.omnia-config-back)`: the config panel's Back wears the same class for the same look
  // but returns to the CATEGORY it was opened from, not to the landing.
  /**
   * Show how far a background job on a PLUGIN CARD has got.
   *
   * The same idea as `setActionProgress`, on a different element: pushed in by Python rather
   * than polled from here, because the job outlives this page and a page that asked would have
   * to know what to ask about. A card is left alone — and its strip stays hidden — unless
   * Python sends something for it, so a plugin with no job never grows a bar.
   *
   * @param {string} id The plugin id, matched against the card's data-id.
   * @param {?number} percent 0-100, or null when the size is not yet known.
   * @param {string} text The count, e.g. "142 of 300". Empty hides the whole strip.
   * @param {boolean} stoppable Whether the Stop button accepts a press.
   */
  function setCardProgress(id, percent, text, stoppable) {
    const cards = document.querySelectorAll(".omnia-card");
    for (let i = 0; i < cards.length; i++) {
      if (cards[i].getAttribute("data-id") !== id) {
        continue;
      }
      // The CARD carries the state: it is the bar, and the readout beside Configure is a
      // reading of it. Both are driven from the one attribute so they cannot disagree.
      const card = cards[i];
      const readout = card.querySelector(".omnia-card-job-text");
      if (readout) {
        readout.textContent = text || "";
      }
      const stop = card.querySelector(".omnia-card-job-stop");
      if (stop) {
        stop.disabled = !stoppable;
      }
      if (!text) {
        card.setAttribute("data-progress", "none");
        card.style.removeProperty("--progress");
        return;
      }
      if (percent === null || percent === undefined) {
        card.setAttribute("data-progress", "unknown");
        card.style.removeProperty("--progress");
        return;
      }
      card.setAttribute("data-progress", "known");
      card.style.setProperty("--progress", percent + "%");
      return;
    }
  }

  document.querySelectorAll(".omnia-card-job-stop").forEach(function (button) {
    button.addEventListener("click", function () {
      // Disabled immediately so a second press cannot ask twice, and left that way: the next
      // poll re-states it from what the job actually reports.
      button.disabled = true;
      send("stop-job", {id: button.getAttribute("data-stop")}, null);
    });
  });

  document.querySelectorAll(".omnia-back:not(.omnia-config-back)").forEach(function (btn) {
    btn.addEventListener("click", showLanding);
  });

  // Escape unwinds ONE step: config -> category -> landing. On the landing it is left alone so
  // the dialog still closes, which is the behaviour people expect of the outermost view.
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape") {
      return;
    }
    const view = document.body.dataset.view;
    if (view === "config") {
      ev.preventDefault();
      // A dropdown swallows the first Escape: closing a popup is what that key does there.
      if (!closeOpenDropdown()) {
        leaveConfig();
      }
      return;
    }
    if (view === "category") {
      ev.preventDefault();
      showLanding();
    }
  });

  document.querySelectorAll(".omnia-switch input").forEach(function (input) {
    input.addEventListener("change", function () {
      const card = input.closest(".omnia-card");
      const id = input.getAttribute("data-id");
      const enabled = input.checked;
      send("toggle", {id: id, enabled: enabled}, function (res) {
        const active = !!(res && res.active);
        const failed = enabled && !active;
        if (failed) {
          input.checked = false;
        }
        // Python already worked out the wording and handed it over; falling back to our own
        // only covers the bridge returning nothing (no media server -> inert callbacks).
        setStatus(
          card,
          (res && res.status) || (active ? t("active", "đang chạy") : t("off", "tắt")),
          failed
        );
        // AFTER the failed-enable uncheck above, so the tile can't count a switch that
        // bounced back off.
        refreshCount(card);
      });
    });
  });

  document.querySelectorAll(".omnia-configure").forEach(function (btn) {
    btn.addEventListener("click", function () {
      // Python answers with the panel payload for a plugin whose settings are declared fields,
      // and with null for one that owns a bespoke dialog — which it opens itself, on a later
      // event-loop turn (see SettingsDialog._on_configure).
      send("configure", {id: btn.getAttribute("data-id")}, function (payload) {
        if (payload && payload.fields) {
          openConfig(payload, btn);
        }
      });
    });
  });

  // Details (in a card's (i) popover) opens the plugin's guide in a window of its own; nothing
  // comes back to the page. stopPropagation is defensive: nothing on the card listens today.
  document.querySelectorAll(".omnia-guide").forEach(function (btn) {
    btn.addEventListener("click", function (event) {
      event.stopPropagation();
      send("guide", {id: btn.getAttribute("data-id")}, null);
    });
  });

  /**
   * The category view on screen, as its handle, or "" on the landing — what a re-render in
   * another language reopens.
   * @return {string}
   */
  function currentView() {
    if (document.body.dataset.view !== "category") {
      return "";
    }
    const open = document.querySelector(".omnia-category:not([hidden])");
    return open ? open.getAttribute("data-category") : "";
  }

  // A language chosen in another window while a config panel was open, applied once it closes.
  let pendingLang = "";

  /**
   * Ask Python to re-render the page in `lang`, on the view on screen. Not while a config panel
   * is open: the re-render would throw its unsaved edits away (the switch is disabled there), so
   * a switch made elsewhere meanwhile waits for the panel to close (`releaseLanguage`).
   * @param {string} lang The language code.
   */
  function setLanguage(lang) {
    if (document.body.dataset.view === "config") {
      pendingLang = lang;
      return;
    }
    send("set-language", {language: lang, view: currentView()}, null);
  }

  /** @param {boolean} off Whether the EN | VI switch should refuse presses. */
  function lockLanguage(off) {
    document.querySelectorAll('[data-op="set-language"]').forEach(function (btn) {
      btn.disabled = off;
    });
  }

  /** A config panel closed: unlock the switch, then apply a language that waited for it. */
  function releaseLanguage() {
    lockLanguage(false);
    const lang = pendingLang;
    pendingLang = "";
    if (lang) {
      // On a later turn, once the caller has put the category back on screen to redraw on.
      window.setTimeout(function () {
        setLanguage(lang);
      }, 0);
    }
  }

  document.querySelectorAll('[data-op="set-language"]').forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (btn.getAttribute("aria-pressed") !== "true") {
        setLanguage(btn.getAttribute("data-lang"));
      }
    });
  });

  /**
   * Re-state one card from Python. Configuring a plugin reloads it, and a reload can fail —
   * leaving a card that says "active" and a tile that counts it. There is no re-render to lean
   * on (that would throw the reader back to the landing), so the Qt side pushes the new state
   * for the one card it touched.
   * @param {{id: string, enabled: boolean, active: boolean, status: string}} state
   */
  window.omniaSettings = {
    setActionProgress: setActionProgress,
    setCardProgress: setCardProgress,
    // Another window (a guide's EN | VI) switched the language: redraw on the same view.
    rerender: setLanguage,
    // A shortcut recorded by the Qt side for the open config panel.
    setShortcut: setShortcut,
    setCardState: function (state) {
      // Matched by attribute rather than a built selector: a plugin id is not our string.
      const cards = document.querySelectorAll(".omnia-card");
      for (let i = 0; i < cards.length; i++) {
        if (cards[i].getAttribute("data-id") !== state.id) {
          continue;
        }
        const input = cards[i].querySelector(".omnia-switch input");
        if (input) {
          input.checked = !!state.enabled;
        }
        setStatus(cards[i], state.status, !!state.enabled && !state.active);
        refreshCount(cards[i]);
        return;
      }
    },
  };

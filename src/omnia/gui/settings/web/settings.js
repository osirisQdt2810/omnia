/**
 * @fileoverview Settings page behavior. Two jobs: switch between the category landing and a
 * category's detail view (both are already in the document — only one is visible), and wire
 * the per-plugin enable switches and "Configure…" buttons to the Omnia WebDialog bridge.
 * Each switch posts a `toggle` op and reflects a failed enable; each button posts a
 * `configure` op. The view switching is entirely client-side — no extra op, no round trip.
 * The header's EN | VI posts `set-language`; Python re-renders the page in that language, on
 * the view it names. Words this script writes itself go through `t()` (web/i18n.js).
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
  // Most open a window and answer nothing. One that opens a feature's settings (the Grading
  // category's "Grading status") is answered like Configure…, and its panel is drawn in place.
  document.querySelectorAll("[data-action]").forEach(function (button) {
    button.addEventListener("click", function () {
      send(button.getAttribute("data-action"), {}, function (payload) {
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

  // The (i) help popover is anchored below its icon by default. CSS alone cannot know where
  // the window's edges are, so just before it shows it is measured and placed:
  //   * BELOW the icon when it fits there;
  //   * else ABOVE it when it fits there. "Above" ends at the sticky header, not at the
  //     window's top: the header paints over every card, so a popover under it is cut;
  //   * else PINNED: slid up or down until the whole popover is inside the window, even if it
  //     then covers its own icon. A popover is a child of its (i), so the pointer resting on
  //     it still counts as hovering the (i) and it stays open. Only a window too short for the
  //     popover at all makes its body scroll — never one that is merely cut off;
  //   * and nudged LEFT (or right) through --tip-dx when it would run off the window's side.
  //     The arrow is counter-shifted in CSS, so it still points at the icon.
  // Everything is reset first, so a popover measured in a small window is not stuck there
  // after the window grows. A closed popover is display:none; by the time mouseenter/focus
  // fires, :hover/:focus already applies and it can be measured. Should an engine update
  // that state a frame late, the popover measures 0 and is placed once more on the next frame.
  const TIP_GAP = 8; // between the icon and the popover: `top: calc(100% + 8px)` in the CSS
  const TIP_EDGE = 8; // kept clear of every window edge
  const TIP_CHROME = 26; // the popover's vertical padding + border around its scrolling body

  function placeTip(info, retried) {
    const tip = info.querySelector(".omnia-tip");
    const body = info.querySelector(".omnia-tip-body");
    if (!tip || !body) {
      return;
    }
    if (!tip.offsetHeight) {
      if (!retried) {
        window.requestAnimationFrame(function () {
          placeTip(info, true);
        });
      }
      return;
    }
    info.classList.remove("omnia-tip-above", "omnia-tip-pinned");
    tip.style.removeProperty("--tip-dx");
    tip.style.removeProperty("top");
    tip.style.removeProperty("bottom");
    body.style.removeProperty("max-height");

    const icon = info.getBoundingClientRect();
    const header = document.querySelector(".omnia-header");
    const ceiling = (header ? Math.max(header.getBoundingClientRect().bottom, 0) : 0) + TIP_EDGE;
    const floor = window.innerHeight - TIP_EDGE;
    let height = tip.offsetHeight;
    if (height > floor - (icon.bottom + TIP_GAP)) {
      if (icon.top - TIP_GAP - height >= ceiling) {
        info.classList.add("omnia-tip-above");
      } else {
        if (height > floor - ceiling) {
          body.style.maxHeight = Math.max(floor - ceiling - TIP_CHROME, 60) + "px";
          height = tip.offsetHeight;
        }
        const top = Math.max(ceiling, Math.min(icon.bottom + TIP_GAP, floor - height));
        info.classList.add("omnia-tip-pinned");
        tip.style.top = top - icon.top + "px";
        tip.style.bottom = "auto";
      }
    }

    const box = tip.getBoundingClientRect();
    let dx = 0;
    const overflowRight = box.right - (window.innerWidth - TIP_EDGE);
    if (overflowRight > 0) {
      dx = -overflowRight;
    }
    if (box.left + dx < TIP_EDGE) {
      dx = TIP_EDGE - box.left;
    }
    tip.style.setProperty("--tip-dx", dx + "px");
  }

  document.querySelectorAll(".omnia-info").forEach(function (info) {
    const place = function () {
      placeTip(info, false);
    };
    info.addEventListener("mouseenter", place);
    info.addEventListener("focus", place);
  });

  // ======================================================================================
  // Config panel — one plugin's settings, rendered in place of a second window.
  //
  // Everything below builds DOM with createElement and textContent rather than innerHTML. Not
  // ceremony: a field's value is whatever the user last typed into it, and a label is authored
  // by a plugin — neither has any business being parsed as markup.
  //
  // WHICH control a field gets is decided in Python (gui/settings/config_panel.py), where it
  // can be tested without a browser. This half draws what it is told and reads the answers back.
  // ======================================================================================

  const configView = document.getElementById("omnia-config");
  const configFields = document.getElementById("omnia-config-fields");
  const configName = document.getElementById("omnia-config-name");
  const configNote = document.getElementById("omnia-config-note");

  // The open panel: which plugin, which category to go back to, and one reader per field.
  let config = null;
  // The Configure button that opened it, so Back/Escape hands focus to where the eye was.
  let configButton = null;

  /** @return {?Element} The open dropdown, if any. */
  function openDropdown() {
    return configView.querySelector(".omnia-drop.omnia-open");
  }

  /**
   * Close whichever dropdown is open.
   * @return {boolean} Whether one was actually open — Escape uses this to decide whether it
   *     has already been spent on closing a popup, or should leave the panel.
   */
  function closeOpenDropdown() {
    const drop = openDropdown();
    if (!drop) {
      return false;
    }
    drop.classList.remove("omnia-open");
    const row = drop.closest(".omnia-field");
    if (row) { row.classList.remove("omnia-raised"); }
    const list = drop.querySelector(".omnia-drop-list");
    const btn = drop.querySelector(".omnia-drop-btn");
    if (list) { list.hidden = true; }
    if (btn) { btn.setAttribute("aria-expanded", "false"); btn.focus(); }
    return true;
  }

  /**
   * Build an element.
   * @param {string} tag The tag name.
   * @param {string=} cls Class name.
   * @param {string=} text Text content.
   * @return {!Element}
   */
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  /**
   * A switch, drawn exactly like the ones on the cards so the page has one kind of switch.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function switchControl(field) {
    const label = el("label", "omnia-switch");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = !!field.value;
    label.appendChild(input);
    label.appendChild(el("span", "omnia-slider"));
    return {node: label, read: function () { return input.checked; }};
  }

  /**
   * A segmented control: every option visible, one click to pick.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function segmentedControl(field) {
    const group = el("div", "omnia-seg");
    group.setAttribute("role", "group");
    let current = String(field.value);
    const buttons = [];
    (field.choices || []).forEach(function (choice, index) {
      const btn = el("button", "omnia-seg-btn", labelFor(field, index));
      btn.type = "button";
      btn.setAttribute("aria-pressed", String(choice === current));
      btn.addEventListener("click", function () {
        current = choice;
        buttons.forEach(function (other) {
          other.setAttribute("aria-pressed", String(other === btn));
        });
      });
      buttons.push(btn);
      group.appendChild(btn);
    });
    return {node: group, read: function () { return current; }};
  }

  /**
   * A dropdown. Omnia's own rather than a native `<select>`, whose popup is drawn by the OS
   * and cannot be given this page's gradient, radius or animation.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function dropdownControl(field) {
    const wrap = el("div", "omnia-drop");
    const btn = el("button", "omnia-drop-btn");
    btn.type = "button";
    btn.setAttribute("aria-haspopup", "listbox");
    btn.setAttribute("aria-expanded", "false");
    const value = el(
      "span", "omnia-drop-value", labelFor(field, (field.choices || []).indexOf(String(field.value)))
    );
    btn.appendChild(value);
    btn.appendChild(el("span", "omnia-drop-caret", "\u25be"));
    const list = el("div", "omnia-drop-list");
    list.setAttribute("role", "listbox");
    list.hidden = true;
    let current = String(field.value);

    (field.choices || []).forEach(function (choice, index) {
      const item = el("button", "omnia-drop-item");
      item.type = "button";
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", String(choice === current));
      item.appendChild(el("span", "omnia-drop-tick", "\u2713"));
      item.appendChild(el("span", null, labelFor(field, index)));
      item.addEventListener("click", function () {
        current = choice;
        value.textContent = labelFor(field, index);
        list.querySelectorAll(".omnia-drop-item").forEach(function (other) {
          other.setAttribute("aria-selected", String(other === item));
        });
        closeOpenDropdown();
      });
      list.appendChild(item);
    });

    btn.addEventListener("click", function () {
      const isOpen = wrap.classList.contains("omnia-open");
      closeOpenDropdown();
      if (isOpen) {
        return;  // it was open and the click closed it
      }
      wrap.classList.add("omnia-open");
      const row = wrap.closest(".omnia-field");
      if (row) { row.classList.add("omnia-raised"); }
      list.hidden = false;
      btn.setAttribute("aria-expanded", "true");
      const selected = list.querySelector('[aria-selected="true"]');
      if (selected) { selected.focus(); }
    });

    wrap.appendChild(btn);
    wrap.appendChild(list);
    return {node: wrap, read: function () { return current; }};
  }

  /**
   * What a choice reads as on screen: its label from Python (`choiceLabels`, index for index
   * with `choices`, already in the page's language), else the stored value itself.
   *
   * An empty option means "whatever Omnia is set to" rather than "nothing", and a blank line in
   * a dropdown is a line people skip over wondering whether it is broken.
   * @param {!Object} field The field payload.
   * @param {number} index The choice's position in `field.choices`.
   * @return {string}
   */
  function labelFor(field, index) {
    const labels = field.choiceLabels || [];
    const choice = (field.choices || [])[index];
    let text = labels[index];
    if (text === undefined || text === null) {
      text = choice === null || choice === undefined ? "" : String(choice);
    }
    return text === "" ? t("Omnia\u2019s default", "Mặc định của Omnia") : text;
  }

  /**
   * A slider with a live readout, for a number that has both ends. The bounds are the useful
   * part of such a setting and a spin box hides them.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function sliderControl(field) {
    const row = el("div", "omnia-slide-row");
    const input = document.createElement("input");
    input.type = "range";
    input.className = "omnia-range";
    input.min = String(field.min);
    input.max = String(field.max);
    // `any`, NOT the field's step. A range input snaps its value to `min + n * step`, and the
    // two are rarely aligned: Audio Speed's rate is min 0.25 step 0.1, so a stored 1.0 landed
    // on 1.05 the moment the panel opened. Opening settings to LOOK at them and pressing Save
    // would then have shifted every rate by 0.05, silently. The step still governs what a drag
    // produces — see `snap` — it just no longer rewrites the value on the way in.
    input.step = "any";
    input.value = String(field.value);
    const isInt = field.kind === "int";
    // An EDITABLE readout, not a label. Dragging is for "about here"; a particular value is
    // typed. Without it the reachable values are whatever the track's pixel count allows, and
    // a default you nudged off can be unreachable — which is what a range input is, and why the
    // spin box this replaced was not simply worse.
    const readout = document.createElement("input");
    readout.type = "number";
    readout.className = "omnia-slide-value";
    readout.min = String(field.min);
    readout.max = String(field.max);
    readout.step = String(field.step);
    readout.setAttribute("aria-label", field.label);
    const step = Number(field.step) || (isInt ? 1 : 0.1);

    /**
     * The nearest value on the step grid, anchored at zero rather than at `min`.
     *
     * Anchored at zero so a rate lands on 1.0, 1.1, 1.2 — the numbers someone means — instead
     * of on 1.05, 1.15 as it would if the grid started wherever the minimum happened to be.
     * `toFixed` mops up the binary-float dust that `round(v / 0.1) * 0.1` leaves behind.
     */
    const snap = function (value) {
      const on = Math.round(Number(value) / step) * step;
      return isInt ? Math.round(on) : Number(on.toFixed(4));
    };

    // The value to report. Until the slider is actually moved it is the STORED one, untouched:
    // a form must not change a setting because it was looked at.
    let picked = isInt ? Math.round(Number(field.value)) : Number(field.value);

    const low = Number(field.min);
    const high = Number(field.max);
    const clamp = function (value) { return Math.min(high, Math.max(low, value)); };

    // `writeBox` is skipped while the box itself is being typed into: rewriting the input under
    // the cursor turns "1" on the way to "12" into a fight with the user.
    const paint = function (writeBox) {
      const span = high - low;
      const at = span ? ((picked - low) / span) * 100 : 0;
      input.style.setProperty("--fill", Math.max(0, Math.min(100, at)) + "%");
      input.value = String(picked);
      if (writeBox) {
        readout.value = String(picked);
      }
    };

    input.addEventListener("input", function () {
      picked = clamp(snap(input.value));
      paint(true);
    });
    // The range's own arrow keys move by a fraction of the span, because `step` is "any" — so
    // they are handled here instead, by exactly one step, which is what the declared step is
    // for. Page keys move ten, the way a spin box does.
    input.addEventListener("keydown", function (ev) {
      const by = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1,
                  PageDown: -10, PageUp: 10}[ev.key];
      if (by === undefined) {
        return;
      }
      ev.preventDefault();
      picked = clamp(snap(picked + by * step));
      paint(true);
    });
    readout.addEventListener("input", function () {
      const typed = isInt ? parseInt(readout.value, 10) : parseFloat(readout.value);
      if (isNaN(typed)) {
        return;  // mid-edit: "", "-", "1." are all on the way to something
      }
      picked = clamp(typed);
      paint(false);
    });
    // Only once editing ends is the box allowed to tidy what was typed — out-of-range back
    // inside it, an abandoned edit back to the value that is actually stored.
    readout.addEventListener("blur", function () {
      paint(true);
    });
    paint(true);

    row.appendChild(input);
    row.appendChild(readout);
    return {node: row, read: function () { return picked; }};
  }

  /**
   * One track, N handles, N+1 bands: several cutoffs that split the same axis.
   *
   * Separate sliders can hold the same numbers. What they cannot show is the RELATIONSHIP —
   * which band starts where — and that is the whole content of the setting. Each band between
   * the handles is a button: its label is what the band does, and clicking it switches the band
   * to the "off" value (drawn as `offLabel`) and back. A band carries its declared `tone` as a
   * colour, so bands stay distinguishable where a label does not fit.
   *
   * A narrow band cannot hold its label: drawn anyway it is clipped ("Goo") and half under a
   * handle. So the label shows inside a segment only when it fits, measured after layout, and a
   * row of chips under the track names every open band in full — with its range — and toggles it
   * exactly as the segment does.
   *
   * Three rules carry the weight, and each is here because breaking it changed a stored setting:
   *
   * - LOOKING CHANGES NOTHING. Stored values in order come back exactly as stored — no snapping
   *   to the step grid, no rounding — so opening the panel and pressing Save to change something
   *   else leaves every cutoff where it was. Out-of-order values (synced from another device)
   *   are shown and saved as the grading they already produce: the lead cutoff is
   *   authoritative, one below it reads as at most the lead, one above it at least the lead.
   * - WHICH HANDLE A PRESS MEANS IS NEVER DECIDED BY PAINT ORDER. Handles that share a position
   *   wait for the first movement: right takes the highest, left the lowest.
   * - A CLOSED TOP BAND IS A STATE, NOT A POSITION. With `topClosedValue` set, dragging the top
   *   handle PAST the end of the track (or clearing its box, or typing a value the grader reads
   *   as closed) closes the band and stores that value; the handle then parks hollow just past
   *   the end, where it cannot cover a handle at the end. A release AT the end, typing the
   *   maximum, or a key press to it keeps the band open with no width — "only a perfect
   *   answer" — which is a different setting from "no top band".
   *
   * @param {!Object} field The field payload: `cutoffs` and `bands`, low to high.
   * @return {{node: !Element, read: function(): *, extra: !Object}}
   */
  function bandsControl(field) {
    const cutoffs = field.cutoffs || [];
    const bands = field.bands || [];
    const n = cutoffs.length;
    const lead = Math.max(0, cutoffs.findIndex(function (c) { return c.key === field.key; }));
    const low = Number(field.min);
    const high = Number(field.max);
    const step = Number(field.step) || 0.05;
    const span = high - low;
    const closedValue = field.topClosedValue === null || field.topClosedValue === undefined
      ? null : Number(field.topClosedValue);
    const top = n - 1;
    // Only a top band that is not the lead's own can close: the lead's row IS its value.
    const canClose = closedValue !== null && n > 1 && top !== lead;

    const clampToScale = function (v) { return Math.min(high, Math.max(low, v)); };
    const snap = function (value) {
      return Number((Math.round(Number(value) / step) * step).toFixed(4));
    };

    // Positions as the grader reads them; see "looking changes nothing" above.
    const raw = cutoffs.map(function (c) { return Number(c.value); });
    const pos = raw.map(clampToScale);
    for (let i = lead - 1; i >= 0; i--) { pos[i] = Math.min(pos[i], pos[i + 1]); }
    for (let i = lead + 1; i < n; i++) { pos[i] = Math.max(pos[i], pos[i - 1]); }
    let closed = canClose && (raw[top] === closedValue || raw[top] < pos[top - 1]);
    const toggles = bands.map(function (b) { return String(b.value); });

    const isClosed = function (i) { return closed && i === top; };
    const lowerBound = function (i) { return i === 0 ? low : pos[i - 1]; };
    const upperBound = function (i) {
      if (i === top || (i + 1 === top && closed)) { return high; }
      return pos[i + 1];
    };
    /** Clamp to the scale, then between the neighbours: handles never cross, never push. */
    const place = function (i, v) {
      pos[i] = Math.min(upperBound(i), Math.max(lowerBound(i), clampToScale(v)));
    };

    // Only a track whose top handle can park past the end needs room for it there.
    const wrap = el("div", canClose ? "omnia-bands omnia-bands-closable" : "omnia-bands");
    const track = el("div", "omnia-bands-track");
    const chipRow = el("div", "omnia-bands-chips");
    const legend = el("div", "omnia-bands-legend");
    const segs = [];
    const segLabels = [];
    const chips = [];
    const handles = [];
    const boxes = [];

    // DOM order seg0, h0, seg1, h1, …: Tab walks the track left to right.
    bands.forEach(function (band, j) {
      const seg = el("button", "omnia-bands-seg");
      seg.type = "button";
      seg.setAttribute("data-band", String(j));
      if (band.tone) { seg.setAttribute("data-tone", band.tone); }
      seg.style.setProperty("--band-t", String(bands.length > 1 ? j / (bands.length - 1) : 1));
      seg.title = band.help || "";
      seg.addEventListener("click", function () { toggle(j); });
      // A span, so the label can be hidden while it does not fit without the segment losing the
      // width the measurement reads.
      const segLabel = el("span", "omnia-bands-seg-label");
      seg.appendChild(segLabel);
      segs.push(seg);
      segLabels.push(segLabel);
      track.appendChild(seg);

      const chip = el("button", "omnia-bands-chip");
      chip.type = "button";
      if (band.tone) { chip.setAttribute("data-tone", band.tone); }
      chip.title = band.help || "";
      chip.appendChild(el("span", "omnia-bands-chip-name"));
      chip.appendChild(el("span", "omnia-bands-chip-range"));
      // The same function as the segment: two ways to reach one toggle, never two toggles.
      chip.addEventListener("click", function () { toggle(j); });
      chips.push(chip);
      chipRow.appendChild(chip);
      if (j >= n) { return; }
      const c = cutoffs[j];
      const h = el("div", "omnia-bands-handle");
      h.tabIndex = 0;
      h.setAttribute("role", "slider");
      h.setAttribute("aria-label", c.label);
      h.setAttribute("aria-valuemin", String(low));
      h.setAttribute("aria-valuemax", String(high));
      // The lead's help is printed under the row already; the others have no row of their own.
      if (j !== lead) { h.title = c.help || ""; }
      h.addEventListener("mousedown", function (ev) { startDrag(ev, j); });
      h.addEventListener("keydown", function (ev) { onKey(ev, j); });
      handles.push(h);
      track.appendChild(h);

      const out = el("label", "omnia-bands-out", c.label);
      const box = document.createElement("input");
      box.type = "number";
      box.className = "omnia-slide-value";
      box.min = String(low);
      box.max = String(high);
      box.step = String(step);
      box.setAttribute("aria-label", c.label);
      if (j !== lead) { box.title = c.help || ""; }
      if (canClose && j === top) {
        // Empty with "off" showing, rather than the stored 0: 0 is how "closed" is STORED, not
        // what it means — and clearing the box is how it is typed.
        box.placeholder = t("off", "tắt");
      }
      box.addEventListener("input", function () { onType(j, box); });
      // Only once editing ends is a box tidied: out of range back inside, an abandoned edit
      // back to the value actually held.
      box.addEventListener("blur", function () { paint(null); });
      boxes.push(box);
      out.appendChild(box);
      legend.appendChild(out);
    });

    const pct = function (v) { return span ? ((v - low) / span) * 100 : 0; };
    /** A cutoff as the chips print it: "0.9", "1.0", "0.42" — tenths at least, never dust. */
    const fmt = function (v) {
      const r = Math.round(v * 100) / 100;
      return r % 1 === 0 ? r.toFixed(1) : String(r);
    };

    /**
     * Show a segment's label only where it fits. Measured on the laid-out segment — the label
     * keeps its space while hidden (`visibility`), so a re-measure reads the same width — and
     * re-run whenever positions change or the track is resized. Before the control is in the
     * document both widths are 0, which reads as "fits"; the resize observer fires once it is
     * laid out.
     */
    const fit = function () {
      segs.forEach(function (seg) {
        if (seg.hidden) { return; }
        const over = Number(seg.scrollWidth) > Number(seg.clientWidth);
        seg.setAttribute("data-fit", String(!over));
      });
    };
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(fit).observe(track);
    }
    /**
     * Where cutoff `i` is drawn, as CSS. An open top band is never narrower than
     * `--omnia-bands-sliver`: at the far end it would otherwise have no width to click, and a
     * band that is on but cannot be seen reads as one that is off.
     *
     * The cap applies to EVERY handle of a closable track, not only the top one: capped alone,
     * the top handle at 1.0 was drawn left of a pass mark at 0.95 on a narrow track. `min()` is
     * monotonic, so capping them all keeps the drawn order the stored order.
     */
    const edge = function (i) {
      if (isClosed(i)) { return "100%"; }
      const at = pct(pos[i]) + "%";
      return canClose ? "min(" + at + ", calc(100% - var(--omnia-bands-sliver)))" : at;
    };

    /**
     * Draw the current state. `editing` is the box being typed into, which is left alone:
     * rewriting an input under the cursor turns "0" on the way to "0.95" into a fight.
     * @param {?Element=} editing
     */
    const paint = function (editing) {
      bands.forEach(function (band, j) {
        const seg = segs[j];
        const from = j === 0 ? "0%" : edge(j - 1);
        const to = j === n ? "100%" : edge(j);
        const startV = j === 0 ? low : (isClosed(j - 1) ? high : pos[j - 1]);
        const endV = j === n ? high : (isClosed(j) ? high : pos[j]);
        // The open top band of a closable track keeps its sliver even at the far end.
        const sliver = canClose && j === n && !closed;
        seg.hidden = (j === n && closed) || (!sliver && !(endV > startV));
        seg.style.left = from;
        seg.style.width = "calc(" + to + " - " + from + ")";
        const on = toggles[j] !== String(band.off);
        const text = on ? band.label : (field.offLabel || t("Off", "Tắt"));
        segLabels[j].textContent = text;
        seg.setAttribute("aria-pressed", String(on));
        seg.setAttribute(
          "aria-label", t("{band} band: {state}", "Dải {band}: {state}", {band: band.label, state: text})
        );

        const chip = chips[j];
        const range = startV === endV ? fmt(startV) : fmt(startV) + "\u2013" + fmt(endV);
        chip.hidden = seg.hidden;
        chip.children[0].textContent = text;
        chip.children[1].textContent = range;
        chip.setAttribute("aria-pressed", String(on));
        chip.setAttribute("aria-label", t(
          "{band} band, {range}: {state}",
          "Dải {band}, {range}: {state}",
          {band: band.label, range: range, state: text}
        ));
      });
      // The rounded ends belong to whichever bands are visible at the ends right now: with no
      // Again band the Hard band starts the track, with no top band the one below ends it.
      const shown = segs.filter(function (seg) { return !seg.hidden; });
      segs.forEach(function (seg) {
        const first = seg === shown[0];
        const last = seg === shown[shown.length - 1];
        seg.setAttribute("data-edge", first && last ? "both" : first ? "start" : last ? "end" : "");
      });
      handles.forEach(function (h, i) {
        const shut = isClosed(i);
        h.style.left = shut ? "" : edge(i);
        h.classList.toggle("omnia-bands-parked", shut);
        h.setAttribute("aria-valuenow", String(shut ? high : pos[i]));
        h.setAttribute("aria-valuetext", shut ? t("off", "tắt") : String(pos[i]));
        if (editing !== boxes[i]) {
          boxes[i].value = shut ? "" : String(pos[i]);
        }
      });
      fit();
    };

    /**
     * Move handle `i` to the step-grid value nearest `v`, as a drag does. A closable top handle
     * dragged PAST the end — into the zone where it parks — closes its band; dragged back in
     * from there, it reopens at the pointer.
     *
     * Past the end, not "snaps to the end": released AT the end the handle is 1.0, only a
     * perfect answer, and a closing rule keyed on the snapped value made that unreachable by
     * mouse and silently turned a stored 1.0 into "no top band" the moment it was nudged.
     */
    const dragTo = function (i, v) {
      if (canClose && i === top) {
        closed = v > high;
        if (closed) { paint(null); return; }
      }
      place(i, snap(v));
      paint(null);
    };

    const valueAt = function (clientX) {
      const box = track.getBoundingClientRect();
      if (!box.width) { return low; }
      return low + ((clientX - box.left) / box.width) * span;
    };

    const startDrag = function (ev, i) {
      ev.preventDefault();
      if (typeof handles[i].focus === "function") { handles[i].focus(); }
      // Every OPEN handle at this one's position. Several handles can share a value (an empty
      // band between them), and the one painted last would take every press — so a shared
      // press waits for the first movement and lets the direction choose.
      const group = isClosed(i) ? [i] : handles.map(function (_h, j) { return j; })
        .filter(function (j) { return !isClosed(j) && pos[j] === pos[i]; });
      let which = group.length > 1 ? null : i;
      const x0 = ev.clientX;
      const move = function (e) {
        if (which === null) {
          const dx = e.clientX - x0;
          if (Math.abs(dx) < 1) { return; }
          which = dx > 0 ? group[group.length - 1] : group[0];
        }
        dragTo(which, valueAt(e.clientX));
      };
      const stop = function () {
        window.removeEventListener("mousemove", move);
        window.removeEventListener("mouseup", stop);
      };
      window.addEventListener("mousemove", move);
      window.addEventListener("mouseup", stop);
    };

    /**
     * Arrows move one step, Page keys ten, Home/End to the neighbours. On a closable top handle
     * End closes the band, a step right from the end closes it, and a step left (or Home) from
     * closed reopens it at the end (only a perfect answer) — so the keyboard reaches every state
     * the mouse does.
     */
    const onKey = function (ev, i) {
      const by = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1,
                  PageDown: -10, PageUp: 10}[ev.key];
      const closable = canClose && i === top;
      if (ev.key === "Home" && closable && closed) {
        closed = false;
        pos[i] = high;
      } else if (ev.key === "Home") {
        pos[i] = lowerBound(i);
      } else if (ev.key === "End") {
        if (closable) { closed = true; } else { pos[i] = upperBound(i); }
      } else if (by === undefined) {
        return;
      } else if (closable && closed) {
        if (by < 0) {
          closed = false;
          pos[i] = high;
        }
      } else if (closable && by > 0 && pos[i] >= high) {
        closed = true;
      } else {
        place(i, snap(pos[i] + by * step));
      }
      ev.preventDefault();
      paint(null);
    };

    /**
     * A typed value is taken EXACTLY — snapped, the box could not reach 0.72 any more than the
     * track can — and only clamped into range and between the neighbours. `badInput` is the
     * browser saying the text is not a number YET ("-", "1."), which is mid-edit, not a value.
     *
     * In a closable top box, a value the grader reads as closed (the closed value itself, or
     * one below the mark beneath) closes the band, exactly as it would on load. Clamping it up
     * to that mark instead would open the band at the pass mark: every pass Easy, from typing
     * the "0" the help says means "no Easy band". Mid-edit is safe — "0" on the way to "0.95"
     * closes for a keystroke, then reopens, and the box being typed into is never rewritten.
     */
    const onType = function (i, box) {
      if (box.validity && box.validity.badInput) { return; }
      const text = String(box.value).trim();
      if (!text) {
        // Cleared on purpose closes a closable top band; any other box is mid-edit.
        if (canClose && i === top) {
          closed = true;
          paint(box);
        }
        return;
      }
      const v = parseFloat(text);
      if (isNaN(v)) { return; }
      if (canClose && i === top) {
        closed = v === closedValue || v < pos[top - 1];
        if (closed) {
          paint(box);
          return;
        }
      }
      place(i, v);
      paint(box);
    };

    const toggle = function (j) {
      toggles[j] = toggles[j] === String(bands[j].off) ? String(bands[j].on)
                                                        : String(bands[j].off);
      paint(null);
    };

    const readCutoff = function (i) {
      return function () { return isClosed(i) ? closedValue : pos[i]; };
    };

    wrap.appendChild(track);
    wrap.appendChild(chipRow);
    wrap.appendChild(legend);
    paint(null);

    // Every setting the track owns except the lead, whose row this is: saving is a plain
    // "read every key" loop, and a key with no reader here would simply not be saved.
    const extra = {};
    cutoffs.forEach(function (c, i) {
      if (i !== lead) { extra[c.key] = readCutoff(i); }
    });
    bands.forEach(function (b, j) {
      extra[b.key] = function () { return toggles[j]; };
    });
    // `_set` / `_toggle` are for the tests, and are the same functions a drag and a click call:
    // a harness driving a copy of the logic passes while the shipped control is broken.
    return {node: wrap, read: readCutoff(lead), extra: extra, _set: dragTo, _toggle: toggle};
  }

  /**
   * A plain number field, for a number with an open end — a slider needs somewhere to stop.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function numberControl(field) {
    const input = document.createElement("input");
    input.type = "number";
    input.className = "omnia-input";
    input.value = String(field.value);
    input.step = String(field.step);
    if (field.min !== null && field.min !== undefined) { input.min = String(field.min); }
    if (field.max !== null && field.max !== undefined) { input.max = String(field.max); }
    const isInt = field.kind === "int";
    return {
      node: input,
      read: function () {
        const n = isInt ? parseInt(input.value, 10) : parseFloat(input.value);
        if (isNaN(n)) {
          return field.value;
        }
        // CLAMPED, like the slider. `min`/`max` on a number input only drive `:invalid`
        // styling — `.value` still hands back whatever was typed, and a bound the settings
        // model enforces (`Field(ge=…, le=…)`) would then reject the saved section. That
        // leaves the plugin unloadable AND its panel unopenable, with nothing said.
        const low = field.min === null || field.min === undefined ? n : Number(field.min);
        const high = field.max === null || field.max === undefined ? n : Number(field.max);
        return Math.min(high, Math.max(low, n));
      },
    };
  }

  /**
   * A text field. `secret` is the same control with the characters hidden.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function textControl(field) {
    const input = document.createElement("input");
    input.type = field.control === "secret" ? "password" : "text";
    input.className = "omnia-input";
    input.value = String(field.value);
    return {node: input, read: function () { return input.value; }};
  }

  /**
   * A colour swatch plus the hex it stands for, because a colour people can also type is a
   * colour they can copy out of somewhere else.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function colorControl(field) {
    const wrap = el("div", "omnia-color");
    const input = document.createElement("input");
    input.type = "color";
    const start = /^#[0-9a-fA-F]{6}$/.test(String(field.value)) ? String(field.value) : "#000000";
    input.value = start;
    const hex = el("span", "omnia-color-hex", start);
    input.addEventListener("input", function () { hex.textContent = input.value; });
    wrap.appendChild(input);
    wrap.appendChild(hex);
    return {node: wrap, read: function () { return input.value; }};
  }

  const CONTROLS = {
    switch: switchControl,
    segmented: segmentedControl,
    dropdown: dropdownControl,
    slider: sliderControl,
    bands: bandsControl,
    number: numberControl,
    text: textControl,
    secret: textControl,
    color: colorControl,
  };

  /**
   * Build one field row.
   * @param {!Object} field The field payload.
   * @param {number} index Its position, for the entrance stagger.
   * @return {{node: !Element, read: function(): *}}
   */
  function fieldRow(field, index) {
    const row = el("div", "omnia-field");
    row.style.setProperty("--i", String(index));
    row.setAttribute("data-control", field.control);
    // The hover wash, on its own clipped layer so the row itself can let a dropdown out.
    row.appendChild(el("span", "omnia-field-wash"));
    const head = el("div", "omnia-field-head");
    head.appendChild(el("div", "omnia-field-label", field.label));
    const control = (CONTROLS[field.control] || textControl)(field);
    const holder = el("div", "omnia-field-control");
    holder.appendChild(control.node);
    // A switch and a colour chip are small enough to sit on the label's line; everything else
    // needs the width and goes underneath.
    if (field.control === "switch" || field.control === "color") {
      head.appendChild(holder);
      row.appendChild(head);
    } else {
      row.appendChild(head);
      row.appendChild(holder);
    }
    appendHelp(row, field.help || "");
    // `extra` forwarded, not swallowed: a control that owns more than one setting registers the
    // others through here, and a row that dropped them would save only part of what was set.
    return {node: row, read: control.read, extra: control.extra || {}};
  }

  /**
   * Render help text into `parent`: the first paragraph, then the rest behind a toggle.
   *
   * A plugin's help is written for someone deciding what to set, so the first paragraph says
   * what the setting does and what follows says why it is worth setting. Printing all of it
   * under every row turns a form into an essay — which is what the first draft of this panel
   * looked like.
   *
   * @param {!Element} parent The field row.
   * @param {string} help The authored help text.
   */
  function appendHelp(parent, help) {
    const paragraphs = String(help).split(/\n\s*\n/).filter(function (p) { return p.trim(); });
    if (!paragraphs.length) {
      return;
    }
    parent.appendChild(helpBlock(paragraphs[0]));
    if (paragraphs.length === 1) {
      return;
    }
    const rest = el("div", "omnia-field-more");
    rest.hidden = true;
    paragraphs.slice(1).forEach(function (text) { rest.appendChild(helpBlock(text)); });
    const why = t("Why this matters", "Vì sao nên quan tâm");
    const toggle = el("button", "omnia-field-why", why);
    toggle.type = "button";
    toggle.setAttribute("aria-expanded", "false");
    toggle.addEventListener("click", function () {
      rest.hidden = !rest.hidden;
      toggle.textContent = rest.hidden ? why : t("Show less", "Thu gọn");
      toggle.setAttribute("aria-expanded", String(!rest.hidden));
    });
    parent.appendChild(toggle);
    parent.appendChild(rest);
  }

  /**
   * One paragraph of help, with ``inline code`` rendered as code.
   *
   * The plugins author these with RST double backticks, which reached the screen as literal
   * characters — `` ``vi`` `` rather than a value you could type. Built as nodes rather than
   * markup: the text is authored by a plugin, and nothing here needs an HTML parser.
   *
   * @param {string} text One paragraph.
   * @return {!Element}
   */
  function helpBlock(text) {
    const block = el("div", "omnia-field-help");
    // Split on ``code`` spans, keeping them: odd indexes are the code, even the prose.
    String(text).split(/``([^`]+)``/).forEach(function (part, index) {
      if (!part) {
        return;
      }
      block.appendChild(index % 2 ? el("code", null, part) : document.createTextNode(part));
    });
    return block;
  }

  /**
   * Show one plugin's settings.
   * @param {!Object} payload What Python sent: id, name, category, accent, fields.
   * @param {?Element} button The Configure button that opened it.
   */
  function openConfig(payload, button) {
    configButton = button || null;
    const readers = {};
    configFields.textContent = "";
    (payload.fields || []).forEach(function (field, index) {
      const built = fieldRow(field, index);
      readers[field.key] = built.read;
      // A control may own more than one setting — a bands track writes every cutoff and every
      // band toggle. Registering the extra readers here keeps saving a plain "read every key"
      // loop rather than something that knows which controls are special.
      Object.keys(built.extra || {}).forEach(function (key) {
        readers[key] = built.extra[key];
      });
      configFields.appendChild(built.node);
    });
    if (!(payload.fields || []).length) {
      configFields.appendChild(el(
        "div", "omnia-config-empty", t("This feature has no options.", "Tính năng này không có tùy chọn nào.")
      ));
    }
    config = {id: payload.id, category: payload.category || "", readers: readers};

    configName.textContent = payload.name || "";
    configNote.textContent = "";
    // The category's own gradient, so the panel is visibly the same colour as the tile that
    // opened it rather than a generic form that could belong to anything.
    const accent = payload.accent || [];
    if (accent.length === 2) {
      configView.style.setProperty("--cat-from", accent[0]);
      configView.style.setProperty("--cat-to", accent[1]);
    }

    document.querySelectorAll(".omnia-category").forEach(function (view) { view.hidden = true; });
    landing.hidden = true;
    configView.hidden = false;
    replay(configView);
    document.body.dataset.view = "config";
    lockLanguage(true);
    window.scrollTo(0, 0);
    configName.focus();
  }

  /** Leave the panel without saving, back to the category it was opened from. */
  function leaveConfig() {
    const key = config ? config.category : "";
    config = null;
    configView.hidden = true;
    releaseLanguage();
    const tile = key ? tileFor(key) : null;
    if (tile) {
      showCategory(tile);
      if (configButton) {
        configButton.focus();
        configButton = null;
      }
      return;
    }
    showLanding();
  }

  /** Read every control and ask Python to persist it. */
  function saveConfig() {
    if (!config) {
      return;
    }
    const values = {};
    Object.keys(config.readers).forEach(function (key) {
      values[key] = config.readers[key]();
    });
    const id = config.id;
    configNote.textContent = t("Saving\u2026", "Đang lưu\u2026");
    send("save-config", {id: id, values: values}, function (res) {
      // A save that could not be applied is not a save that did not happen: the value is
      // stored, and what failed is re-applying it to a running plugin. Saying so beats closing
      // the panel as though all was well.
      if (res && res.error) {
        configNote.textContent = res.error;
        return;
      }
      leaveConfig();
    });
  }

  configView.querySelector(".omnia-config-back").addEventListener("click", leaveConfig);
  configView.querySelector(".omnia-config-cancel").addEventListener("click", leaveConfig);
  configView.querySelector(".omnia-config-save").addEventListener("click", saveConfig);

  // A click anywhere else closes an open dropdown, which is what a popup does.
  document.addEventListener("click", function (ev) {
    const drop = openDropdown();
    if (drop && !drop.contains(ev.target)) {
      closeOpenDropdown();
    }
  }, true);

})();

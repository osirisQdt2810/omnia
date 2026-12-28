  /**
   * Settings form — the simple controls (switch, segmented, dropdown, slider, picker, shortcut).
   * Each control is a function from a field payload to `{node, read}`; 05-form registers them in
   * `CONTROLS`. Shared by every page that draws a feature's declared settings (the settings page
   * and a category's settings window), so nothing here names a page's own elements.
   */

  // ======================================================================================
  // A feature's settings, drawn from the fields Python declares.
  //
  // Everything below builds DOM with createElement and textContent rather than innerHTML. Not
  // ceremony: a field's value is whatever the user last typed into it, and a label is authored
  // by a plugin — neither has any business being parsed as markup.
  //
  // WHICH control a field gets is decided in Python (gui/shell/settings/form/kinds.py), where it
  // can be tested without a browser. This half draws what it is told and reads the answers back.
  // ======================================================================================

  // The open dropdown and its list, while the list is drawn on <body> ({drop, list}).
  let floating = null;

  /** @return {?Element} The open dropdown, if any. */
  function openDropdown() {
    return floating ? floating.drop : document.querySelector(".omnia-drop.omnia-open");
  }

  /**
   * Whether `target` is inside the open dropdown: its button or its list, which is drawn on
   * <body> while it is open.
   * @param {?Node} target
   * @return {boolean}
   */
  function inOpenDropdown(target) {
    const drop = openDropdown();
    return !!drop && (drop.contains(target) || (!!floating && floating.list.contains(target)));
  }

  /**
   * Open `drop`, its list drawn on <body> in the window's coordinates, under the dropdown, or
   * over it when the window has more room above. Inside the row, the list was painted under
   * whatever came later in an outer row that isolates (a card's form in a per-card map) and cut
   * off by any container that scrolls; on <body> nothing paints over it and nothing clips it.
   * It follows the dropdown as the page scrolls or the window resizes.
   * @param {!Element} drop The dropdown (`.omnia-drop`).
   * @param {!Element} list Its list (`.omnia-drop-list`).
   */
  function showDropList(drop, list) {
    drop.classList.add("omnia-open");
    list.hidden = false;
    list.classList.add("omnia-drop-floating");
    document.body.appendChild(list);
    floating = {drop: drop, list: list};
    placeDropList();
    document.addEventListener("scroll", placeDropList, true);
    window.addEventListener("resize", placeDropList);
  }

  /**
   * Tell the control a pick was made in its list. The list is on <body> while it is open, so
   * the pick's own click never reaches the control or anything around it (a browser fixes an
   * event's path before it is dispatched: putting the list back does not change it). What
   * follows a control's value listens for this `change` instead.
   * @param {!Element} control The dropdown, or a picker's box.
   */
  function notifyPicked(control) {
    control.dispatchEvent(new Event("change", {bubbles: true}));
  }

  /** Place the open list beside its dropdown, flipped up when there is no room below. */
  function placeDropList() {
    if (!floating) { return; }
    const list = floating.list;
    const box = floating.drop.getBoundingClientRect();
    const gap = 4;
    const edge = 8;
    const tallest = 232;  // the list's own max-height (page.css)
    const high = window.innerHeight || 0;
    const wide = window.innerWidth || 0;
    const top = box.top || 0;
    const bottom = box.bottom === undefined ? top : box.bottom;
    const below = high - bottom - gap - edge;
    const above = top - gap - edge;
    const wanted = Math.min(list.scrollHeight || tallest, tallest);
    const up = wanted > below && above > below;
    list.style.maxHeight = Math.max(0, Math.min(tallest, up ? above : below)) + "px";
    list.style.minWidth = (box.width || 0) + "px";
    list.style.top = up ? "auto" : (bottom + gap) + "px";
    list.style.bottom = up ? (high - top + gap) + "px" : "auto";
    list.style.right = Math.max(edge, wide - (box.right || 0)) + "px";
    list.style.left = "auto";
  }

  /**
   * Close whichever dropdown is open.
   * @param {boolean=} keepFocus Leave the focus where it is. Only a close the dropdown itself
   *     caused (Escape, a pick, its own button) hands the focus back to its button; one caused
   *     by opening another control, or by a click elsewhere, must not pull it away from there.
   * @return {boolean} Whether one was actually open — Escape uses this to decide whether it
   *     has already been spent on closing a popup, or should leave the panel.
   */
  function closeOpenDropdown(keepFocus) {
    const drop = openDropdown();
    if (!drop) {
      return false;
    }
    drop.classList.remove("omnia-open");
    const list = floating ? floating.list : drop.querySelector(".omnia-drop-list");
    if (floating) {
      // Back in its dropdown, where its control fills it while it is closed.
      list.classList.remove("omnia-drop-floating");
      drop.appendChild(list);
      floating = null;
      document.removeEventListener("scroll", placeDropList, true);
      window.removeEventListener("resize", placeDropList);
    }
    const btn = drop.querySelector(".omnia-drop-btn");
    if (list) { list.hidden = true; }
    if (btn) {
      btn.setAttribute("aria-expanded", "false");
      if (!keepFocus) { btn.focus(); }
    }
    // A picker's box keeps the focus it has: it is where the name is typed.
    const combo = drop.querySelector('[role="combobox"]');
    if (combo) { combo.setAttribute("aria-expanded", "false"); }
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
   * A tick box with its words beside it, drawn on a switch's row (`companion`, 05-form.js).
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function tickControl(field) {
    const label = el("label", "omnia-tick");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = !!field.value;
    label.appendChild(input);
    label.appendChild(el("span", "omnia-tick-words", field.label));
    return {node: label, read: function () { return input.checked; }};
  }

  /**
   * A segmented control: every option visible, one click to pick. Drawn as cards — each option
   * with the sentence saying what picking it does — when the field carries one per option
   * (`choiceHelp`), unless it asks for tabs (`tabs`): then only the picked option's sentence
   * shows, on a line under them.
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function segmentedControl(field) {
    const help = field.choiceHelp || [];
    if (!field.tabs && help.some(function (line) { return !!line; })) {
      return choiceCards(field);
    }
    const group = el("div", "omnia-seg");
    group.setAttribute("role", "group");
    let current = String(field.value);
    const buttons = [];
    const unavailable = field.choiceUnavailable || [];
    const notes = [];
    const picked = field.tabs
      ? el("div", "omnia-seg-note", help[(field.choices || []).indexOf(current)] || "") : null;
    (field.choices || []).forEach(function (choice, index) {
      const btn = el("button", "omnia-seg-btn", labelFor(field, index));
      btn.type = "button";
      btn.setAttribute("aria-pressed", String(choice === current));
      // An option this computer cannot use now: greyed, with why (the stored one stays shown).
      if (unavailable[index] && choice !== current) {
        btn.disabled = true;
        btn.title = unavailable[index];
        notes.push(labelFor(field, index) + ": " + unavailable[index]);
      }
      btn.addEventListener("click", function () {
        current = choice;
        buttons.forEach(function (other) {
          other.setAttribute("aria-pressed", String(other === btn));
        });
        if (field.tabs) { picked.textContent = help[index] || ""; }
      });
      buttons.push(btn);
      group.appendChild(btn);
    });
    if (!notes.length && !picked) {
      return {node: group, read: function () { return current; }};
    }
    const wrap = el("div", "omnia-seg-wrap");
    wrap.appendChild(group);
    if (picked) { wrap.appendChild(picked); }
    notes.forEach(function (line) { wrap.appendChild(el("div", "omnia-seg-note", line)); });
    return {node: wrap, read: function () { return current; }};
  }

  /**
   * A choice of two or three, each a card with what picking it does: a radio group (the arrow
   * keys move the choice, as in any radio group).
   * @param {!Object} field The field payload: `choices`, `choiceLabels`, `choiceHelp`.
   * @return {{node: !Element, read: function(): *}}
   */
  function choiceCards(field) {
    const group = el("div", "omnia-choices");
    group.setAttribute("role", "radiogroup");
    group.setAttribute("aria-label", field.label || "");
    const choices = field.choices || [];
    let current = String(field.value);
    const cards = [];
    const pick = function (index, focus) {
      current = choices[index];
      cards.forEach(function (card, at) {
        card.setAttribute("aria-checked", String(at === index));
        card.tabIndex = at === index ? 0 : -1;
      });
      if (focus) { cards[index].focus(); }
    };
    choices.forEach(function (choice, index) {
      const card = el("button", "omnia-choice");
      card.type = "button";
      card.setAttribute("role", "radio");
      card.appendChild(el("span", "omnia-choice-dot"));
      const words = el("span", "omnia-choice-words");
      words.appendChild(el("span", "omnia-choice-title", labelFor(field, index)));
      const line = (field.choiceHelp || [])[index];
      if (line) {
        words.appendChild(el("span", "omnia-choice-help", line));
      }
      card.appendChild(words);
      card.addEventListener("click", function () { pick(index, false); });
      card.addEventListener("keydown", function (ev) {
        const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[ev.key];
        if (step === undefined) {
          return;
        }
        ev.preventDefault();
        pick((index + step + choices.length) % choices.length, true);
      });
      cards.push(card);
      group.appendChild(card);
    });
    const at = choices.indexOf(current);
    cards.forEach(function (card, index) {
      card.setAttribute("aria-checked", String(index === at));
      // One stop for Tab: the picked card, or the first when none is.
      card.tabIndex = index === (at < 0 ? 0 : at) ? 0 : -1;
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
        notifyPicked(wrap);
      });
      list.appendChild(item);
    });

    btn.addEventListener("click", function () {
      const isOpen = wrap.classList.contains("omnia-open");
      closeOpenDropdown(!isOpen);
      if (isOpen) {
        return;  // it was open and the click closed it
      }
      showDropList(wrap, list);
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
    // A fraction reads as a percentage and a ratio with its ×, in the box and as typed; the
    // value kept and saved stays the stored one (0.7, not 70).
    const look = numberLook(field);
    const readout = document.createElement("input");
    readout.type = "number";
    readout.className = "omnia-slide-value";
    readout.min = String(look.shown(Number(field.min)));
    readout.max = String(look.shown(Number(field.max)));
    readout.step = String(look.shown(Number(field.step)));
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
        readout.value = String(look.shown(picked));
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
      const typed = parseFloat(readout.value);
      if (isNaN(typed)) {
        return;  // mid-edit: "", "-", "1." are all on the way to something
      }
      const value = look.stored(typed);
      picked = clamp(isInt ? Math.round(value) : value);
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
    if (look.unit) {
      row.appendChild(el("span", "omnia-unit", look.unit));
    }
    return {node: row, read: function () { return picked; }};
  }

  /**
   * How a number field reads on screen (`format`, `unit`): the scale it is shown at and the
   * unit beside it. A fraction reads as a percentage (0.7 → 70 %), a ratio with × (0.8 ×);
   * anything else as itself with its unit, if it has one.
   * @param {!Object} field The field payload.
   * @return {{unit: string, shown: function(number): number, stored: function(number): number}}
   */
  function numberLook(field) {
    const percent = field.format === "percent";
    const unit = percent ? "%" : field.format === "multiplier" ? "\u00d7" : (field.unit || "");
    const scale = percent ? 100 : 1;
    return {
      unit: unit,
      // toFixed mops up float dust: 0.07 * 100 is 7.000000000000001.
      shown: function (value) { return Number((value * scale).toFixed(4)); },
      stored: function (value) { return value / scale; },
    };
  }

  /**
   * A note type, picked from the collection's own names: type to narrow the list, then
   * pick one. With `allowNew`, a name the collection does not have may be kept as typed — the
   * feature creates it the first time it is used. A stored name that is not in the collection is
   * kept, and the line under the control says so, rather than being swapped for the first name
   * the list happens to offer.
   * @param {!Object} field The field payload: `options` (the collection's names), `allowNew`.
   * @return {{node: !Element, read: function(): *}}
   */
  function pickerControl(field) {
    const root = el("div", "omnia-pick");
    const drop = el("div", "omnia-drop");
    const input = document.createElement("input");
    input.type = "text";
    input.className = "omnia-input omnia-pick-input";
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-expanded", "false");
    input.placeholder = field.allowNew
      ? t("Pick one, or type a new name", "Chọn một mục, hoặc gõ tên mới")
      : t("Pick one", "Chọn một mục");
    const list = el("div", "omnia-drop-list");
    list.setAttribute("role", "listbox");
    list.hidden = true;
    const note = el("div", "omnia-pick-note");
    const options = field.options || [];
    let value = String(field.value || "");
    input.value = value;

    // Whether the name is one this collection has, said under the control.
    const describe = function () {
      const absent = value !== "" && options.indexOf(value) < 0;
      let state = "";
      note.textContent = "";
      if (absent && field.allowNew) {
        state = "new";
        note.textContent = t(
          "Not in this collection yet: created the first time it is used.",
          "Chưa có trong bộ sưu tập: được tạo ở lần dùng đầu tiên."
        );
      } else if (absent) {
        state = "missing";
        note.textContent = t(
          "Not in this collection: kept as it is.",
          "Không có trong bộ sưu tập: được giữ nguyên."
        );
      }
      note.hidden = !absent;
      root.setAttribute("data-state", state);
    };

    const close = function () {
      if (drop.classList.contains("omnia-open")) {
        closeOpenDropdown();
      }
      input.setAttribute("aria-expanded", "false");
    };

    // Typed text becomes the value only where it may: a name the collection has, or with
    // `allowNew` any name. Otherwise the box goes back to the value it had.
    const commit = function () {
      const typed = input.value.trim();
      if (typed && (field.allowNew || options.indexOf(typed) >= 0)) {
        value = typed;
      }
      input.value = value;
      describe();
    };

    const pick = function (name) {
      value = name;
      input.value = name;
      describe();
      close();
      notifyPicked(input);
    };

    const fill = function () {
      // The whole list while the box shows the current value: narrowing to it hides the rest.
      const needle = input.value === value ? "" : input.value.trim().toLowerCase();
      const shown = options.filter(function (name) {
        return name.toLowerCase().indexOf(needle) >= 0;
      });
      list.textContent = "";
      shown.forEach(function (name) {
        const item = el("button", "omnia-drop-item");
        item.type = "button";
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", String(name === value));
        item.appendChild(el("span", "omnia-drop-tick", "\u2713"));
        item.appendChild(el("span", null, name));
        item.addEventListener("click", function () { pick(name); });
        list.appendChild(item);
      });
      if (!shown.length) {
        list.appendChild(el("div", "omnia-pick-empty", field.allowNew
          ? t("No match: Enter keeps the name as typed.", "Không có mục khớp: Enter để giữ tên vừa gõ.")
          : t("No match.", "Không có mục nào khớp.")));
      }
    };

    // Filled before it is placed: an empty list measures as fitting anywhere.
    const open = function () {
      fill();
      if (!drop.classList.contains("omnia-open")) {
        closeOpenDropdown(true);
        showDropList(drop, list);
        input.setAttribute("aria-expanded", "true");
      } else {
        placeDropList();
      }
    };

    input.addEventListener("focus", open);
    input.addEventListener("click", open);
    input.addEventListener("input", open);
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        ev.preventDefault();
        commit();
        close();
      }
    });
    input.addEventListener("blur", commit);
    drop.appendChild(input);
    drop.appendChild(list);
    root.appendChild(drop);
    root.appendChild(note);
    describe();
    return {node: root, read: function () { return value; }};
  }

  /**
   * A deck, or a sub-deck's own name (`leaf`), picked from the collection's: never typed as
   * free text. Add deck… asks for a new name; a full deck is made at once (`create-deck`), a
   * leaf name kept for the feature to make where it needs it (gui/shell/kit/web/deck-picker.js).
   * @param {!Object} field The field payload: `options` (the collection's names), `leaf`.
   * @return {{node: !Element, read: function(): *}}
   */
  function deckPickerControl(field) {
    let picker = null;
    picker = omniaDeckPicker({
      value: field.value,
      decks: field.options || [],
      leaf: !!field.leaf,
      blankLabel: field.blankLabel || "",
      label: field.label,
      onChange: function () { notifyPicked(picker.element); },
      onCreate: field.leaf ? null : function (name, done) {
        send("create-deck", {name: name}, function (res) {
          done(res && res.error ? res.error : (res ? "" : t("No answer.", "Không có phản hồi.")),
               res && res.name);
        });
      },
    });
    return {node: picker.element, read: function () { return picker.value(); }};
  }

  /**
   * A key combination, recorded by pressing it. The page cannot record one itself: Qt matches a
   * shortcut through its own key mapping, per platform and keyboard layout, which a browser key
   * event knows nothing of. So Record… asks Python for the native recorder, and its answer comes
   * back through `setShortcut` (05-form). The stored text is saved back untouched until a new
   * one is recorded; ✕ leaves the setting unbound (""). A field with an `offLabel` has a key of
   * its own while none is recorded: it is drawn as two buttons, that one ("Default") and the key
   * recorded, whose press records it.
   * @param {!Object} field The field payload: `value` as stored, `display` as this platform
   *     writes it (⇧⌘R on macOS).
   * @param {?Object} form The form it is drawn in (05-form), whose other shortcuts it is
   *     checked against.
   * @return {{node: !Element, read: function(): *, set: function(!Object),
   *     warn: function(!Array<string>)}}
   */
  function shortcutControl(field, form) {
    const wrap = el("div", "omnia-keys");
    const two = !!field.offLabel;
    const row = el("div", two ? "omnia-seg" : "omnia-keys-row");
    const keys = el("kbd", "omnia-keys-value");
    const record = el("button", two ? "omnia-seg-btn omnia-keys-record" : "omnia-btn omnia-keys-record");
    record.type = "button";
    const clear = two ? el("button", "omnia-seg-btn omnia-keys-default", field.offLabel)
      : el("button", "omnia-keys-clear", "\u2715");
    clear.type = "button";
    if (two) {
      row.setAttribute("role", "group");
    } else {
      clear.setAttribute("aria-label", t("Clear", "Bỏ gán"));
    }
    const warn = el("div", "omnia-keys-warn");
    let value = String(field.value || "");
    // The menu actions the recorder found holding these keys; the panel adds its own fields.
    let menuHolders = [];

    // Who else holds these keys. Warned about, never refused — the learner may be about to
    // move the other one.
    const warnAbout = function (alsoHere) {
      const holders = menuHolders.concat(alsoHere || []);
      warn.textContent = holders.length ? t(
        "Also used by {holders}.", "Cũng đang được dùng cho {holders}.",
        {holders: holders.join(", ")}
      ) : "";
      warn.hidden = !holders.length;
      wrap.setAttribute("data-state", holders.length ? "taken" : "");
    };

    const paint = function (display) {
      const isSet = value !== "";
      if (two) {
        clear.setAttribute("aria-pressed", String(!isSet));
        record.setAttribute("aria-pressed", String(isSet));
        record.textContent = isSet ? (display || value) : t("Press a key\u2026", "Bấm một phím\u2026");
        record.title = isSet ? t("Press to change the key", "Bấm để đổi phím") : "";
        return;
      }
      keys.textContent = isSet ? (display || value) : t("Not set", "Chưa đặt");
      keys.setAttribute("data-state", isSet ? "set" : "empty");
      record.textContent = isSet ? t("Change\u2026", "Đổi\u2026") : t("Record\u2026", "Ghi phím\u2026");
      clear.hidden = !isSet;
    };

    record.addEventListener("click", function () {
      send("capture-shortcut", {key: field.key, value: value, label: field.label}, null);
    });
    clear.addEventListener("click", function () {
      value = "";
      menuHolders = [];
      paint("");
      if (form) { recheckShortcuts(form); }
    });
    (two ? [clear, record] : [keys, record, clear]).forEach(function (part) {
      row.appendChild(part);
    });
    wrap.appendChild(row);
    wrap.appendChild(warn);
    paint(field.display);
    warnAbout([]);
    return {
      node: wrap,
      read: function () { return value; },
      set: function (captured) {
        value = String(captured.value || "");
        menuHolders = captured.takenBy || [];
        paint(captured.display);
      },
      warn: warnAbout,
    };
  }

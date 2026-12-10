  /**
   * Settings form — one note type's entry of a map kept per card (`byCard`, ADR-095): which of
   * its cards are ticked, and each ticked card's own form. Shared like 04-map, which draws it in
   * a note type's pane instead of the one entry form.
   *
   * The note type's name is a button: it opens the tick list (All cards, then each card
   * template). The ticked cards are chips under it; a click on a chip selects it, and the form
   * below is that card's. Its ✕ unticks it, and the save that follows says so in the toast, whose
   * Undo brings it back. All cards is one chip and stands alone: ticking it unticks the others,
   * and ticking a card unticks it.
   *
   * Every card's form is built at once and kept, so what the entry reads never changes because
   * a card was looked at, and an edit survives moving to another card and back. A ticked card
   * whose required setting (`required`) is blank is marked incomplete.
   */

  /**
   * @param {!Object} entry The note type's row: `name`, `cards` [{key, label, all, ticked,
   *     stale, fields}].
   * @return {{title: !Element, node: !Element, read: function(): !Object,
   *     tickDefault: function()}} The title (the name, opening the tick list), the chips and
   *     forms, what a save sends (`{cards: {key: values}, unticked: [key]}`), and a way to tick
   *     All cards when nothing is (a note type just added).
   */
  function cardSetupsControl(entry) {
    const cards = entry.cards || [];
    const drop = el("div", "omnia-drop omnia-ticks-pick");
    const title = el("button", "omnia-drop-btn omnia-ticks-title");
    title.type = "button";
    title.setAttribute("aria-haspopup", "listbox");
    title.setAttribute("aria-expanded", "false");
    title.appendChild(el("span", "omnia-ticks-name", entry.name));
    title.appendChild(el("span", "omnia-ticks-caret", "▾"));  // i18n: keep (a symbol)
    const list = el("div", "omnia-drop-list");
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-multiselectable", "true");
    list.hidden = true;
    drop.appendChild(title);
    drop.appendChild(list);

    const root = el("div", "omnia-ticks");
    const chips = el("div", "omnia-ticks-chips");
    chips.setAttribute("role", "listbox");
    const note = el("div", "omnia-ticks-note");
    const forms = el("div", "omnia-ticks-forms");
    root.appendChild(chips);
    root.appendChild(note);
    root.appendChild(forms);

    const built = {};
    cards.forEach(function (card) {
      const pane = el("div", "omnia-ticks-form");
      forms.appendChild(pane);
      built[card.key] = {card: card, pane: pane, form: buildForm(pane, card.fields || [], true)};
    });
    const keys = cards.map(function (card) { return card.key; });
    const allKey = (cards.filter(function (card) { return card.all; })[0] || {}).key;
    let ticked = cards.filter(function (card) { return card.ticked; }).map(function (card) {
      return card.key;
    });
    let selected = ticked.length ? ticked[0] : null;

    // The required settings of `key`'s form that are blank now, by label.
    const missing = function (key) {
      const values = formValues(built[key].form);
      return (built[key].card.fields || []).filter(function (field) {
        return field.required && !String(values[field.key] || "").trim();
      }).map(function (field) { return field.label; });
    };

    const mark = function () {
      chips.querySelectorAll(".omnia-ticks-chip").forEach(function (chip) {
        const key = chip.getAttribute("data-card");
        const card = built[key].card;
        chip.setAttribute("data-state",
          missing(key).length ? "incomplete" : (card.stale ? "stale" : ""));
      });
      const lacking = selected !== null ? missing(selected) : [];
      note.textContent = lacking.length ? t(
        "Incomplete: choose a {setting}.", "Chưa đủ: hãy chọn {setting}.",
        {setting: lacking[0]}) : "";
      note.hidden = !lacking.length;
    };

    const draw = function (focus) {
      chips.textContent = "";
      if (!ticked.length) {
        chips.appendChild(el("span", "omnia-fields-blank", t(
          "No card is ticked: click the name to tick one.",
          "Chưa tick thẻ nào: nhấn vào tên để tick."
        )));
      }
      ticked.forEach(function (key) {
        const card = built[key].card;
        const chip = el("button", "omnia-chip omnia-ticks-chip");
        chip.type = "button";
        chip.setAttribute("role", "option");
        chip.setAttribute("data-card", key);
        chip.setAttribute("aria-selected", String(key === selected));
        chip.appendChild(el("span", "omnia-chip-label", card.label));
        const cross = el("span", "omnia-chip-x", "✕");  // i18n: keep (a symbol)
        cross.setAttribute("role", "button");
        cross.setAttribute("aria-label", t("Remove {name}", "Gỡ {name}", {name: card.label}));
        cross.addEventListener("click", function (ev) {
          // Not the chip's own click (it would select the card just unticked); the click
          // then never reaches the document, so the save is asked for here.
          ev.stopPropagation();
          untick(key);
          pokeAll();
        });
        chip.appendChild(cross);
        chip.addEventListener("click", function () { select(key, true); });
        chip.addEventListener("keydown", function (ev) {
          if (ev.key === "Delete" || ev.key === "Backspace") {
            ev.preventDefault();
            untick(key);
          }
        });
        chips.appendChild(chip);
        if (focus && key === selected) { chip.focus(); }
      });
      Object.keys(built).forEach(function (key) {
        built[key].pane.hidden = key !== selected;
      });
      fill();
      mark();
    };

    const select = function (key, focus) {
      selected = key;
      draw(focus);
    };

    const tick = function (key) {
      noteNextSave("");
      if (key === allKey) {
        ticked = [key];
      } else {
        ticked = ticked.filter(function (other) { return other !== allKey; }).concat([key]);
        ticked.sort(function (a, b) { return keys.indexOf(a) - keys.indexOf(b); });
      }
      select(key, false);
    };

    const untick = function (key) {
      const at = ticked.indexOf(key);
      ticked = ticked.filter(function (other) { return other !== key; });
      // The save this causes says what went, and its Undo brings it back.
      noteNextSave(t("{card} removed from {noteType}", "Đã gỡ {card} khỏi {noteType}",
        {card: built[key].card.label, noteType: entry.name}));
      if (selected === key) {
        selected = ticked.length ? ticked[Math.min(at, ticked.length - 1)] : null;
      }
      draw(true);
    };

    // The tick list: every card, ticked or not.
    const fill = function () {
      list.textContent = "";
      cards.forEach(function (card) {
        const on = ticked.indexOf(card.key) >= 0;
        const item = el("button", "omnia-drop-item omnia-ticks-item");
        item.type = "button";
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", String(on));
        item.appendChild(el("span", "omnia-ticks-mark", on ? "☑" : "☐"));  // i18n: keep
        item.appendChild(el("span", null, card.label));
        item.addEventListener("click", function () {
          closeOpenDropdown(true);
          if (on) { untick(card.key); } else { tick(card.key); }
        });
        list.appendChild(item);
      });
    };

    title.addEventListener("click", function () {
      const isOpen = drop.classList.contains("omnia-open");
      closeOpenDropdown(!isOpen);
      if (isOpen) {
        return;
      }
      drop.classList.add("omnia-open");
      const row = drop.closest(".omnia-field");
      if (row) { row.classList.add("omnia-raised"); }
      list.hidden = false;
      title.setAttribute("aria-expanded", "true");
    });
    // A field picked or typed in a card's form may complete it, or leave it incomplete.
    ["click", "change", "keyup"].forEach(function (type) {
      forms.addEventListener(type, mark);
    });

    draw(false);
    return {
      title: drop,
      node: root,
      read: function () {
        const sent = {};
        ticked.forEach(function (key) { sent[key] = formValues(built[key].form); });
        return {
          cards: sent,
          unticked: keys.filter(function (key) { return ticked.indexOf(key) < 0; }),
        };
      },
      tickDefault: function () {
        if (!ticked.length && allKey !== undefined) { tick(allKey); }
      },
    };
  }

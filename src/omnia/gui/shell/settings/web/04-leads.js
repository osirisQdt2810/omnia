  /**
   * Settings form — rows that show what is set in another place, and lead there. A row says the
   * setting (or the feature) and what it does here, whose it is, and what it is now; its button,
   * Open, puts the one place it is changed on screen, that setting marked for a moment. Nothing
   * here sets anything. Python works the rows out (gui/samples/library/leads); the same list is
   * drawn under a note type's entry (04-map) and on a sample's page (06-samples), and nowhere is
   * a row drawn another way.
   */

  // The lists left open, by what they are about: as the reader left them while the window is open.
  const leadsOpen = {};

  /**
   * The rows, on one grid: every column lines up from row to row.
   * @param {!Array<!Object>} rows Python's rows: name, line, owner, icon, hue, values
   *     [{text, cards}], on (null: not asked), note, target {pane, tab, key, note_type, card}.
   * @return {!Element}
   */
  function leadList(rows) {
    const list = el("ul", "omnia-leads");
    // Rows about features carry the feature's own tile, and have no owner to name.
    list.setAttribute("data-owned", String(rows.some(function (row) { return !!row.owner; })));
    rows.forEach(function (row) { list.appendChild(leadRow(row)); });
    return list;
  }

  /** @return {!Element} One row of `leadList`. */
  function leadRow(row) {
    const item = el("li", "omnia-lead");
    const what = el("div", "omnia-lead-what");
    if (!row.owner) { what.appendChild(leadTile(row)); }
    const words = el("div", "omnia-lead-words");
    words.appendChild(el("div", "omnia-lead-name", row.name));
    const line = el("div", "omnia-lead-line", row.line);
    line.setAttribute("title", row.line);
    words.appendChild(line);
    what.appendChild(words);
    item.appendChild(what);
    if (row.owner) {
      // In a column of its own; under the words where the window is narrow (leads.css).
      words.appendChild(leadOwner(row));
      item.appendChild(leadOwner(row));
    }
    item.appendChild(leadNow(row));
    const go = el("button", "omnia-btn omnia-lead-go", t("Open", "Mở"));
    go.type = "button";
    // Read alone, "Open" says nothing: what it opens is in its name.
    go.setAttribute("aria-label", row.owner ? t(
      "Open {name} in {owner}", "Mở {name} trong {owner}", {name: row.name, owner: row.owner}
    ) : t("Open {name}", "Mở {name}", {name: row.name}));
    go.addEventListener("click", function () {
      if (window.omniaSettings && window.omniaSettings.openLead) {
        window.omniaSettings.openLead(row.target);
      }
    });
    const way = el("div", "omnia-lead-way");
    way.appendChild(go);
    item.appendChild(way);
    return item;
  }

  /** @return {!Element} Whose setting it is, and what keeps that feature from acting now. */
  function leadOwner(row) {
    const owner = el("div", "omnia-lead-owner");
    owner.appendChild(leadTile(row));
    const named = el("span", "omnia-lead-whose", row.owner);
    if (row.note) { named.appendChild(el("small", null, row.note)); }
    owner.appendChild(named);
    return owner;
  }

  /** @return {!Element} What the setting is now, a line per value; or whether the feature is on. */
  function leadNow(row) {
    const now = el("div", "omnia-lead-now");
    if (row.on === true) {
      const on = el("span", "omnia-lead-on");
      on.appendChild(leadIcon("M5 12l5 5 9-11"));
      on.appendChild(el("span", null, t("On", "Bật")));
      now.appendChild(on);
    } else if (row.on === false) {
      now.appendChild(el("span", "omnia-lead-off", t("– Off", "– Tắt")));
    }
    (row.values || []).forEach(function (value) {
      const line = el("span", "omnia-lead-value");
      if (value.cards) { line.appendChild(el("small", null, value.cards)); }
      line.appendChild(el("b", null, value.text));
      line.setAttribute("title", value.text);
      now.appendChild(line);
    });
    return now;
  }

  /** @return {!Element} The owner's icon on its hue. */
  function leadTile(row) {
    const tile = el("span", "omnia-lead-tile");
    tile.setAttribute("data-hue", row.hue);
    tile.setAttribute("aria-hidden", "true");
    tile.appendChild(leadIcon(row.icon));
    return tile;
  }

  /** @return {!Element} An icon from its path data (Python's constant, never a learner's text). */
  function leadIcon(path) {
    const holder = el("span", "omnia-lead-icon");
    holder.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path + '"/></svg>';
    return holder;
  }

  /**
   * The rows folded behind their heading, "Set in other features · 6 ›". The whole line is the
   * button; it opens as the reader left it.
   * @param {string} title What is inside.
   * @param {!Array<!Object>} rows As `leadList` takes them.
   * @param {string} about What the list is about: each remembers its own state.
   * @return {!Element}
   */
  function leadFold(title, rows, about) {
    const fold = el("section", "omnia-leads-fold");
    const head = el("button", "omnia-leads-head");
    head.type = "button";
    head.appendChild(leadIcon("M9 6l6 6-6 6"));
    head.appendChild(el("span", null, title));
    head.appendChild(el("span", "omnia-leads-count", "· " + rows.length));
    const list = leadList(rows);
    const show = function (open) {
      leadsOpen[about] = open;
      fold.setAttribute("data-open", String(open));
      head.setAttribute("aria-expanded", String(open));
      list.hidden = !open;
    };
    head.addEventListener("click", function () { show(!leadsOpen[about]); });
    show(leadsOpen[about] === true);
    fold.appendChild(head);
    fold.appendChild(list);
    return fold;
  }

  /**
   * Draw the face at a page's head with the values on that page: what each part of it may say is
   * in ``faces`` (Python). A setting the page does not have leaves its part as the file has it.
   * @param {?Element} face
   * @param {!Object<string, *>} values
   */
  function paintFace(face, values) {
    if (!face) {
      return;
    }
    const each = function (name, paint) {
      Array.prototype.forEach.call(face.querySelectorAll("[" + name + "]"), function (part) {
        paint(part, part.getAttribute(name));
      });
    };
    each("data-when", function (part, said) {
      const asked = said.split("=");
      if (values[asked[0]] !== undefined) {
        part.setAttribute("display", String(values[asked[0]]) === asked[1] ? "inline" : "none");
      }
    });
    each("data-text", function (part, key) {
      const value = values[key];
      if (value === undefined || value === "") {
        return;
      }
      const share = part.getAttribute("data-as") === "percent";
      const said = typeof value === "number" ? Math.round(value * (share ? 100 : 10)) : value;
      part.textContent = share ? said + "%"
        : (said === value ? value : said / 10) + (part.getAttribute("data-unit") || "");
    });
    each("data-bind", function (part, said) {
      const asked = said.split(":");
      const of = asked[1].split("/").map(function (key) { return Number(values[key]); });
      const share = of.length > 1 ? of[0] / (of[0] + of[1]) : of[0];
      if (isFinite(share)) {
        const at = Number(asked[2]) + Math.max(0, Math.min(1, share)) * (asked[3] - asked[2]);
        part.setAttribute(asked[0], at + (asked[0] === "stroke-dasharray" ? " 100" : ""));
      }
    });
  }

  /**
   * Keep a page's face as the form on it is: now, and at each change of a control.
   * @param {?Element} face
   * @param {!Element} container The form's element; drawn again, it is followed anew.
   * @param {function(): !Object<string, *>} read The form's values now.
   */
  function followForm(face, container, read) {
    if (!face) {
      return;
    }
    const paint = function () { paintFace(face, container.omniaFaceValues()); };
    if (!container.omniaFaceValues) {
      ["input", "change", "click", "keyup", "pointermove", "pointerup"].forEach(function (type) {
        container.addEventListener(type, function () { paint(); });
      });
    }
    container.omniaFaceValues = read;
    paint();
  }

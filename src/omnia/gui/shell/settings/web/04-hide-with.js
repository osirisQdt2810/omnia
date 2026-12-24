  /**
   * Settings form — what hides with one field of a list (`item_sources`, 04-item-sources): the
   * last line of the field's card, a chip per chosen part of the card and a menu of the others,
   * shown while the list's "Hide" is ticked. The parts are read from the scope's card templates
   * (`note-type` op, `item-blocks`), named by what they say on the card; a chosen one that is no
   * longer there is kept and marked. Kept in the field's own table, as `hide_with`.
   */

  /**
   * @param {!Object} asked What each message names: {id, noteType, card, key}.
   * @param {!Object} table The field's table: `field`, and `hide_with` (part keys; none: absent).
   * @param {function()} changed Tells the list of an edit.
   * @return {{node: !Element, turn: function(boolean), refresh: function()}} `turn` hears the
   *     tick; `refresh` asks again for another field.
   */
  function hideWithLine(asked, table, changed) {
    const node = el("div", "omnia-blocks");
    const row = el("div", "omnia-isrc-line");
    row.appendChild(el("span", "omnia-isrc-label", t("Hide with it", "Ẩn kèm")));
    const parts = el("div", "omnia-fields");
    row.appendChild(parts);
    node.appendChild(row);
    node.appendChild(el("p", "omnia-blocks-help",
      t("Another part of the card that gives this field away, such as a line repeating one of " +
        "its words.",
        "Phần khác trên thẻ làm lộ field này, ví dụ một dòng lặp lại một từ của nó.")));
    let on = false;
    // The card's parts, {key: label}, once read, and the field they were read for.
    let known = null;
    let read = "";

    function chosen() { return table.hide_with || []; }

    /** The parts of the card, asked once per field, while the line shows. */
    function refresh() {
      const name = table.field || "";
      node.hidden = !on || !name;
      if (node.hidden) { return; }
      if (read !== name) {
        read = name;
        known = null;
        send("note-type", Object.assign({action: "item-blocks", fields: [name]}, asked),
          function (out) {
            if (read !== name || !out || !out.fields) { return; }
            known = {};
            ((out.fields[0] || {}).blocks || []).forEach(function (block) {
              known[block.key] = block.label;
            });
            draw();
          });
      }
      draw();
    }

    function draw() {
      while (parts.firstChild) { parts.removeChild(parts.firstChild); }
      chosen().forEach(function (key) { parts.appendChild(chip(key)); });
      const left = Object.keys(known || {}).filter(function (key) {
        return chosen().indexOf(key) < 0;
      });
      if (left.length) {
        parts.appendChild(menu(left));
      } else if (known && !chosen().length) {
        parts.appendChild(el("span", "omnia-fields-blank",
          t("Nothing else on the card", "Trên thẻ không có gì khác")));
      }
    }

    /**
     * @param {string} key A chosen part.
     * @return {!Element} Its chip; a click takes it out.
     */
    function chip(key) {
      const gone = !!known && known[key] === undefined;
      const label = (known && known[key]) || key;
      const made = el("button", "omnia-chip");
      made.type = "button";
      made.title = gone ?
        t("{name} (no longer on the card)", "{name} (không còn trên thẻ)", {name: key}) : label;
      made.setAttribute("data-state", gone ? "stale" : "");
      made.setAttribute("aria-label", t("Remove {name}", "Gỡ {name}", {name: label}));
      made.appendChild(el("span", "omnia-chip-label", label));
      made.appendChild(el("span", "omnia-chip-x", "✕"));  // i18n: keep (a symbol)
      made.addEventListener("click", function () {
        pick(chosen().filter(function (one) { return one !== key; }));
      });
      return made;
    }

    /**
     * @param {!Array<string>} left The parts not chosen yet.
     * @return {!Element} The menu that adds one.
     */
    function menu(left) {
      const drop = el("div", "omnia-drop omnia-fields-add");
      const add = el("button", "omnia-drop-btn omnia-fields-add-btn", t("Add", "Thêm"));
      add.type = "button";
      add.setAttribute("aria-haspopup", "listbox");
      add.setAttribute("aria-expanded", "false");
      add.setAttribute("aria-label",
        t("Hide something with {name}", "Ẩn thêm thứ khác cùng {name}", {name: read}));
      const list = el("div", "omnia-drop-list");
      list.setAttribute("role", "listbox");
      list.hidden = true;
      left.forEach(function (key) {
        const item = el("button", "omnia-drop-item");
        item.type = "button";
        item.title = key;
        item.setAttribute("role", "option");
        item.appendChild(el("span", null, known[key]));
        item.addEventListener("click", function () {
          closeOpenDropdown();
          pick(chosen().concat([key]));
        });
        list.appendChild(item);
      });
      add.addEventListener("click", function () {
        const isOpen = drop.classList.contains("omnia-open");
        closeOpenDropdown(!isOpen);
        if (isOpen) { return; }
        showDropList(drop, list);
        add.setAttribute("aria-expanded", "true");
      });
      drop.appendChild(add);
      drop.appendChild(list);
      return drop;
    }

    /** @param {!Array<string>} keys What hides with the field now. */
    function pick(keys) {
      if (keys.length) {
        table.hide_with = keys;
      } else {
        delete table.hide_with;
      }
      draw();
      changed();
    }

    refresh();
    return {
      node: node,
      turn: function (now) {
        on = now;
        refresh();
      },
      refresh: refresh,
    };
  }

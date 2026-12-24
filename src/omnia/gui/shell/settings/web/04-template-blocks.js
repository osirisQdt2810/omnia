  /**
   * Settings form — what hides with each field of a list (`template_blocks`): on one row, each
   * field `field.blocksOf` lists (04-item-sources) with the blocks of the card template chosen to
   * go with it, one chip each, and a menu of the others. It follows that list as it is edited.
   * The blocks are read from the scope's card templates (`note-type` op, `item-blocks`), named by
   * what they say on the card; a chosen one that is no longer there is kept and marked. Shared
   * like 03-controls; 05-form registers it in `CONTROLS`.
   */

  /**
   * @param {!Object} field The field payload: `value` ({field: [block key]}), `blocksOf` (the
   *     list's key), `scope` {id, noteType, card}.
   * @param {!Object} form The form it is on (`readers`).
   * @return {{node: !Element, read: ?function(): !Object, follow: function()}} `follow` hears an
   *     edit of the list.
   */
  function templateBlocksControl(field, form) {
    if (!field.scope) {
      return scopeNoteControl(field);
    }
    const root = el("div", "omnia-blocks");
    const chosen = JSON.parse(JSON.stringify(field.value || {}));
    // Each field's blocks, {key: label}, once read.
    let known = {};
    let names = [];
    // The question asked last: an answer to an older one is dropped.
    let asked = 0;

    function changed() {
      root.dispatchEvent(new Event("change", {bubbles: true}));
    }

    /** The fields listed now; their blocks are asked when the list is not the one drawn. */
    function follow() {
      const read = form.readers[field.blocksOf];
      const now = (read ? read() : []).map(function (one) { return one.field; })
        .filter(function (name, at, all) { return !!name && all.indexOf(name) === at; });
      if (now.join("\n") === names.join("\n")) { return; }
      names = now;
      draw();
      if (!names.length) { return; }
      asked += 1;
      const mine = asked;
      send("note-type", Object.assign({action: "item-blocks", key: field.blocksOf,
        fields: names}, field.scope), function (out) {
        if (mine !== asked || !out || !out.fields) { return; }
        known = {};
        out.fields.forEach(function (one) {
          known[one.field] = {};
          one.blocks.forEach(function (block) { known[one.field][block.key] = block.label; });
        });
        draw();
      });
    }

    function draw() {
      while (root.firstChild) { root.removeChild(root.firstChild); }
      names.forEach(function (name) {
        if ((chosen[name] || []).length || Object.keys(known[name] || {}).length) {
          root.appendChild(group(name));
        }
      });
      if (!root.firstChild) {
        root.appendChild(el("span", "omnia-fields-blank",
          t("Nothing on the card to hide with them.", "Trên thẻ không có gì để ẩn kèm.")));
      }
    }

    /**
     * One field: its name, a chip per chosen block, and the menu of the others.
     * @param {string} name
     * @return {!Element}
     */
    function group(name) {
      const box = el("div", "omnia-fields omnia-blocks-field");
      box.setAttribute("data-field", name);
      box.appendChild(el("span", "omnia-blocks-name", name));
      const blocks = known[name];
      const keys = chosen[name] || [];
      keys.forEach(function (key) {
        const gone = !!blocks && blocks[key] === undefined;
        const label = (blocks && blocks[key]) || key;
        const chip = el("button", "omnia-chip");
        chip.type = "button";
        chip.title = gone ?
          t("{name} (no longer on the card)", "{name} (không còn trên thẻ)", {name: key}) : label;
        chip.setAttribute("data-state", gone ? "stale" : "");
        chip.setAttribute("aria-label", t("Remove {name}", "Gỡ {name}", {name: label}));
        chip.appendChild(el("span", "omnia-chip-label", label));
        chip.appendChild(el("span", "omnia-chip-x", "✕"));  // i18n: keep (a symbol)
        chip.addEventListener("click", function () {
          pick(name, keys.filter(function (one) { return one !== key; }));
        });
        box.appendChild(chip);
      });
      const left = Object.keys(blocks || {}).filter(function (key) {
        return keys.indexOf(key) < 0;
      });
      if (left.length) {
        box.appendChild(menu(name, left));
      }
      return box;
    }

    /**
     * The menu of the blocks `name` can still take with it.
     * @param {string} name
     * @param {!Array<string>} left Their keys.
     * @return {!Element}
     */
    function menu(name, left) {
      const drop = el("div", "omnia-drop omnia-fields-add");
      const add = el("button", "omnia-drop-btn omnia-fields-add-btn", t("Add", "Thêm"));
      add.type = "button";
      add.setAttribute("aria-haspopup", "listbox");
      add.setAttribute("aria-expanded", "false");
      add.setAttribute("aria-label",
        t("Hide something with {name}", "Ẩn thêm thứ khác cùng {name}", {name: name}));
      const list = el("div", "omnia-drop-list");
      list.setAttribute("role", "listbox");
      list.hidden = true;
      left.forEach(function (key) {
        const item = el("button", "omnia-drop-item");
        item.type = "button";
        item.title = key;
        item.setAttribute("role", "option");
        item.appendChild(el("span", null, known[name][key]));
        item.addEventListener("click", function () {
          closeOpenDropdown();
          pick(name, (chosen[name] || []).concat([key]));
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

    /** `name` now takes `keys` with it. */
    function pick(name, keys) {
      if (keys.length) {
        chosen[name] = keys;
      } else {
        delete chosen[name];
      }
      draw();
      changed();
    }

    draw();
    return {
      node: root,
      read: function () { return JSON.parse(JSON.stringify(chosen)); },
      follow: follow,
    };
  }

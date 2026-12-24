  /**
   * The Assistant's pane — its Quick asks view (the ⚡ in the header): the questions kept to ask
   * about the card being reviewed, and above them the button and the key of the panel that asks
   * them. It takes the thread's place while it is open, and saves as it changes
   * (`save-quick-asks`, half a second after the last keystroke; at once for a pick or a move).
   * An ask is deleted by its × only, by name: one whose question is emptied keeps the one stored
   * until another is typed.
   * A row is drawn closed (its name and where it is offered) and opens to be edited, one at a
   * time. Its key is recorded by Anki's own dialog, whose answer comes back as `askShortcut`.
   */

  const asksButton = byId("as-asks-open");
  const asksView = byId("as-asks");
  const mainBox = byId("as-main");
  const asks = {rows: [], types: [], deleted: [], open: -1, timer: null, shortcut: null};

  /** @return {string} An id for a new ask: its own from the start, so saving twice is one ask. */
  function newAskId() {
    return "my-" + Math.random().toString(16).slice(2, 10) + Date.now().toString(16).slice(-4);
  }

  /** @param {!Object} row @return {boolean} Whether it has a question. */
  function hasQuestion(row) {
    return !!String(row.text).trim();
  }

  /** Send the whole list now. */
  function saveAsks() {
    window.clearTimeout(asks.timer);
    asks.timer = null;
    const deleted = asks.deleted.slice();
    send("save-quick-asks", {
      deleted: deleted,
      asks: asks.rows.map(function (row) {
        return {id: row.id, name: row.name || row.text.trim().slice(0, 40), text: row.text,
                shortcut: row.shortcut.value, where: row.where, remember: row.remember !== false};
      }),
    }, function (res) {
      if (res && !res.error) {
        asks.deleted = asks.deleted.filter(function (id) { return deleted.indexOf(id) < 0; });
      }
      byId("as-asks-state").textContent = (res && res.error) || t("Saved", "Đã lưu");
    });
  }

  function saveAsksSoon() {
    window.clearTimeout(asks.timer);
    byId("as-asks-state").textContent = "";
    asks.timer = window.setTimeout(saveAsks, 500);
  }

  /** @param {boolean} open Show the view in the thread's place, or the thread again. */
  function showAsks(open) {
    if (!open && asks.timer) {
      saveAsks();
    }
    asksView.hidden = !open;
    mainBox.setAttribute("data-asks", open ? "true" : "false");
    asksButton.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) {
      return;
    }
    send("quick-asks", {}, function (payload) {
      if (!payload || !payload.asks) {
        return;
      }
      asks.rows = payload.asks;
      asks.types = payload.noteTypes || [];
      asks.open = -1;
      byId("as-asks-button").checked = !!payload.button;
      drawPanelKey(payload.shortcut);
      drawAsks();
    });
  }

  /** @param {!Object} shortcut {value, display} The panel's own key. */
  function drawPanelKey(shortcut) {
    asks.shortcut = shortcut || {value: "", display: ""};
    byId("as-asks-key").textContent = asks.shortcut.display || t("Set a key", "Đặt phím");
  }

  /**
   * @param {string} label
   * @param {!Element} control
   * @return {!Element} A labelled control.
   */
  function askField(label, control) {
    const box = el("label", "as-ask-field");
    box.appendChild(el("span", "as-ask-label", label));
    box.appendChild(control);
    return box;
  }

  /**
   * @param {!Array<!Array<string>>} options [value, words] each.
   * @param {string} value The one picked.
   * @param {function(string)} pick
   * @return {!Element}
   */
  function askSelect(options, value, pick) {
    const select = el("select", "as-ask-select");
    options.forEach(function (pair) {
      const option = el("option", "", pair[1]);
      option.value = pair[0];
      option.selected = pair[0] === value;
      select.appendChild(option);
    });
    select.value = value;
    select.addEventListener("change", function () { pick(select.value); });
    return select;
  }

  /** @param {!Object} scope @return {?Object} The collection's note type it names. */
  function typeOf(scope) {
    return asks.types.filter(function (type) {
      return scope.note_type_id ? type.id === scope.note_type_id : type.name === scope.name;
    })[0] || null;
  }

  /** @param {!Object} row @return {string} Where it is offered, in words. */
  function whereWords(row) {
    if (!row.where.length) {
      return t("Every card", "Mọi thẻ");
    }
    return row.where.map(function (scope) {
      const type = typeOf(scope);
      const name = type ? type.name : scope.name;
      return scope.card ? name + " › " + scope.card : name;
    }).join(", ");
  }

  /** @param {!Object} row @return {!Array<string>} The fields it may name. */
  function fieldsFor(row) {
    const types = row.where.length ? row.where.map(typeOf).filter(Boolean) : asks.types;
    const names = [];
    types.forEach(function (type) {
      type.fields.forEach(function (name) {
        if (names.indexOf(name) < 0) {
          names.push(name);
        }
      });
    });
    return names;
  }

  /** @param {!Object} row @return {!Element} Where the ask is offered: its cards, and one more. */
  function whereEditor(row) {
    const box = el("div", "as-ask-where");
    function redraw() {
      saveAsks();
      drawAsks();
    }
    row.where.forEach(function (scope, index) {
      const type = typeOf(scope);
      const line = el("div", "as-ask-scope");
      line.appendChild(el("span", "as-ask-scope-name", type ? type.name : scope.name));
      const cards = [["", t("Every card", "Mọi thẻ")]].concat(
        (type ? type.cards : [scope.card]).filter(Boolean)
          .map(function (name) { return [name, name]; }));
      const select = askSelect(cards, scope.card, function (card) {
        scope.card = card;
        redraw();
      });
      select.setAttribute("aria-label", t("Card", "Thẻ"));
      line.appendChild(select);
      line.appendChild(askIcon("×", t("Remove", "Gỡ"), function () {
        row.where.splice(index, 1);
        redraw();
      }));
      box.appendChild(line);
    });
    const first = row.where.length ? t("Add a note type…", "Thêm note type…")
                                   : t("Every card; pick a note type…",
                                       "Mọi thẻ; chọn note type…");
    const add = askSelect([["", first]].concat(asks.types.map(function (type) {
      return [type.id, type.name];
    })), "", function (id) {
      const type = asks.types.filter(function (each) { return each.id === id; })[0];
      if (type) {
        row.where.push({note_type_id: type.id, name: type.name, card: ""});
        redraw();
      }
    });
    add.setAttribute("aria-label", t("Shown on", "Hiện ở"));
    box.appendChild(add);
    return box;
  }

  /**
   * @param {string} icon
   * @param {string} name Its accessible name and tooltip.
   * @param {function()} act
   * @return {!Element}
   */
  function askIcon(icon, name, act) {
    const button = el("button", "as-ask-icon", icon);
    button.type = "button";
    button.title = name;
    button.setAttribute("aria-label", name);
    button.addEventListener("click", function (ev) {
      ev.stopPropagation();
      act();
    });
    return button;
  }

  /** @param {!Object} row @param {number} index @return {!Element} The open row's form. */
  function askForm(row, index) {
    const form = el("div", "as-ask-form");
    const name = el("input", "as-ask-input");
    name.type = "text";
    name.maxLength = 80;
    name.value = row.name;
    name.addEventListener("input", function () {
      row.name = name.value;
      saveAsksSoon();
    });
    form.appendChild(askField(t("Name", "Tên"), name));

    const text = el("textarea", "as-ask-input as-ask-text");
    text.rows = 5;
    text.maxLength = 1000;
    text.value = row.text;
    const needed = el("p", "as-ask-needed", t(
      "Type a question. Until you do, the last one saved is kept; × deletes the quick ask.",
      "Hãy nhập câu hỏi. Khi còn trống, câu đã lưu trước đó vẫn được giữ; bấm × để xóa."));
    needed.setAttribute("role", "alert");
    // A new ask is not told off before anything is typed.
    needed.hidden = true;
    text.addEventListener("input", function () {
      row.text = text.value;
      needed.hidden = hasQuestion(row);
      saveAsksSoon();
    });
    form.appendChild(askField(t("Question", "Câu hỏi"), text));
    form.appendChild(needed);

    const insert = askSelect(
      [["", t("Insert a field…", "Chèn field…")],
       ["Selection",  // i18n: keep (the placeholder's name, as the question writes it)
        t("The text I select on the card", "Phần tôi bôi chọn trên thẻ")]]
        .concat(fieldsFor(row).map(function (field) { return [field, field]; })), "",
      function (field) {
        if (!field) {
          return;
        }
        const at = typeof text.selectionStart === "number" ? text.selectionStart
                                                           : text.value.length;
        const end = typeof text.selectionEnd === "number" ? text.selectionEnd : at;
        text.value = text.value.slice(0, at) + "{{" + field + "}}" + text.value.slice(end);
        row.text = text.value;
        needed.hidden = true;
        insert.value = "";
        text.focus();
        saveAsks();
      });
    insert.setAttribute("aria-label", t("Insert a field", "Chèn field"));
    form.appendChild(insert);

    const where = el("div", "as-ask-field");
    where.appendChild(el("span", "as-ask-label", t("Shown on", "Hiện ở")));
    where.appendChild(whereEditor(row));
    form.appendChild(where);

    const key = el("button", "as-btn as-ask-key",
                   row.shortcut.display || t("Set a key", "Đặt phím"));
    key.type = "button";
    key.addEventListener("click", function () {
      send("ask-shortcut", {row: index, value: row.shortcut.value, label: row.name});
    });
    const keyBox = el("div", "as-ask-field as-ask-field--row");
    keyBox.appendChild(el("span", "as-ask-label",
                          t("Its own shortcut (optional)", "Phím tắt riêng (không bắt buộc)")));
    keyBox.appendChild(key);
    form.appendChild(keyBox);

    const remember = el("input", "");
    remember.type = "checkbox";
    remember.setAttribute("role", "switch");
    remember.checked = row.remember !== false;
    remember.addEventListener("change", function () {
      row.remember = !!remember.checked;
      saveAsks();
    });
    const rememberBox = el("label", "as-ask-field as-ask-field--row as-ask-remember");
    rememberBox.title = t(
      "Asked again about an unchanged card, it shows the answer it had. Off for a quiz.",
      "Hỏi lại về một thẻ không đổi thì hiện câu trả lời đã có. Tắt với câu hỏi kiểu đố.");
    rememberBox.appendChild(el("span", "as-ask-label", t("Remember its answer", "Nhớ câu trả lời")));
    const rememberSwitch = el("span", "as-toggle as-asks-switch");
    rememberSwitch.appendChild(remember);
    rememberBox.appendChild(rememberSwitch);
    form.appendChild(rememberBox);
    return form;
  }

  /** Draw the list: every ask closed but the open one. */
  function drawAsks() {
    const list = byId("as-asks-list");
    list.textContent = "";
    byId("as-asks-empty").hidden = asks.rows.length > 0;
    asks.rows.forEach(function (row, index) {
      const item = el("li", "as-ask");
      const head = el("div", "as-ask-head");
      const open = el("button", "as-ask-open");
      open.type = "button";
      open.setAttribute("aria-expanded", asks.open === index ? "true" : "false");
      open.appendChild(el("span", "as-ask-name", row.name || t("New quick ask", "Câu hỏi mới")));
      open.appendChild(el("span", "as-ask-sub", whereWords(row)));
      open.addEventListener("click", function () {
        asks.open = asks.open === index ? -1 : index;
        drawAsks();
      });
      head.appendChild(open);
      if (row.shortcut.display) {
        head.appendChild(el("kbd", "as-ask-kbd", row.shortcut.display));
      }
      function move(step) {
        const to = index + step;
        if (to < 0 || to >= asks.rows.length) {
          return;
        }
        asks.rows.splice(to, 0, asks.rows.splice(index, 1)[0]);
        asks.open = -1;
        saveAsks();
        drawAsks();
      }
      const up = askIcon("↑", t("Move up", "Chuyển lên"), function () { move(-1); });
      up.disabled = index === 0;
      const down = askIcon("↓", t("Move down", "Chuyển xuống"), function () { move(1); });
      down.disabled = index === asks.rows.length - 1;
      head.appendChild(up);
      head.appendChild(down);
      head.appendChild(askIcon("×", t("Delete", "Xóa"), function () {
        asks.rows.splice(index, 1);
        asks.deleted.push(row.id);
        asks.open = -1;
        saveAsks();
        drawAsks();
      }));
      item.appendChild(head);
      if (asks.open === index) {
        item.appendChild(askForm(row, index));
      }
      list.appendChild(item);
    });
  }

  /** @param {!Object} payload {value, display, takenBy, row} A key Anki's dialog recorded. */
  function onAskShortcut(payload) {
    const key = {value: payload.value || "", display: payload.display || ""};
    if (payload.row === null || payload.row === undefined) {
      drawPanelKey(key);
    } else if (asks.rows[payload.row]) {
      asks.rows[payload.row].shortcut = key;
      saveAsks();
      drawAsks();
    }
    const taken = payload.takenBy || [];
    if (taken.length) {
      byId("as-asks-state").textContent = t(
        "Already used by {holders}. Pick another key if it does nothing.",
        "Đã được dùng cho {holders}. Hãy chọn phím khác nếu bấm không có tác dụng.",
        {holders: taken.join(", ")});
    }
  }

  asksButton.addEventListener("click", function () { showAsks(asksView.hidden); });
  byId("as-asks-back").addEventListener("click", function () { showAsks(false); });
  byId("as-asks-add").addEventListener("click", function () {
    asks.rows.push({id: newAskId(), name: "", text: "", shortcut: {value: "", display: ""}, where: [], remember: true});
    asks.open = asks.rows.length - 1;
    drawAsks();
  });
  byId("as-asks-button").addEventListener("change", function () {
    send("card-button", {on: !!byId("as-asks-button").checked});
  });
  byId("as-asks-key").addEventListener("click", function () {
    send("ask-shortcut", {
      value: asks.shortcut ? asks.shortcut.value : "",
      label: t("Open or close the panel", "Mở hoặc đóng bảng"),
    });
  });

  // The window closes, or the language is switched: what waits is saved first.
  window.omniaFlush = function (then) {
    if (asks.timer) {
      saveAsks();
    }
    if (then) {
      then();
    }
  };

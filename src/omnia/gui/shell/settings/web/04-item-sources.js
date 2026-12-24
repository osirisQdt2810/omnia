  /**
   * Settings form — fields whose items count (`item_sources`): a list of the note type's fields,
   * each with how its items and each item's answer part are read. Shared like 03-controls;
   * 05-form registers it in `CONTROLS`.
   *
   * Drawn on a note type's (or card's) form, where the payload names its scope: each field is a
   * card that folds to "Synonyms · 3 items", its body the field, its two rules (the shared rule
   * editor, gui/shell/kit/web/item-rule.js) and an example of what it reads. Rules are checked
   * on the note type's notes (`note-type` op, `item-rule`), and what each field reads is asked
   * as the list opens and after an edit (`item-preview`). Every edit tells the form (a bubbling
   * `change`), and its "Hide" tick (the row's `companion`) turns on what hides with each field, at
   * the foot of its card (04-hide-with), and the lines under the list about fields that cannot be
   * hidden (04-template-marks). The list reads back as its tables, with whatever else they held.
   */

  /**
   * The list of fields whose items count, or, on the feature's own page (no scope), the line
   * saying where to set it.
   * @param {!Object} field The field payload: `value` (the tables), `options` (the scope's
   *     fields), `scope` {id, noteType, card}, `skeletons` {items, answer_part}, `ruleSources`
   *     (each table's {items, answer_part}: {source, missing}).
   * @return {{node: !Element, read: ?function(): !Array<!Object>,
   *     companion: function(boolean)}} `companion` hears the row's tick, as drawn and as it
   *     changes.
   */
  function itemSourcesControl(field) {
    if (!field.scope) {
      return scopeNoteControl(field);
    }
    const scope = field.scope;
    const root = el("div", "omnia-isrc");
    const list = el("div", "omnia-isrc-list");
    const add = el("button", "omnia-btn omnia-isrc-add", t("+ Add a field", "+ Thêm field"));
    add.type = "button";
    root.appendChild(list);
    root.appendChild(add);
    const named = {id: scope.id, noteType: scope.noteType, card: scope.card, key: field.key};
    // The row's "Hide" is ticked.
    let hides = false;
    const marks = templateMarkLines(named,
      function () { return sources.map(function (item) { return item.table.field || ""; }); });
    root.appendChild(marks.node);
    // The preview asked last: an answer to an older one is dropped.
    let asked = 0;
    let wait = null;

    const sources = (field.value || []).map(function (table, index) {
      return source(table, (field.ruleSources || [])[index] || {}, false);
    });

    /** What changed is the form's to follow (its Save, its dirty mark). */
    function changed() {
      root.dispatchEvent(new Event("change", {bubbles: true}));
    }

    /**
     * One field's card: its table (a copy: unknown keys kept), built once and kept, so a fold
     * or a removal above it never loses what was typed in its rules.
     * @param {!Object} stored The table as stored.
     * @param {!Object} code Its rules' stored code ({items, answer_part}: {source, missing}).
     * @param {boolean} open Drawn open.
     * @return {!Object}
     */
    function source(stored, code, open) {
      const item = {table: JSON.parse(JSON.stringify(stored || {})), code: code, open: open,
        preview: null, body: null, hideWith: null};
      const row = el("div", "omnia-isrc-item");
      const head = el("div", "omnia-isrc-head");
      const toggle = el("button", "omnia-isrc-toggle");
      toggle.type = "button";
      const name = el("span", "omnia-isrc-name");
      const count = el("span", "omnia-isrc-count");
      toggle.appendChild(name);
      toggle.appendChild(count);
      toggle.appendChild(el("span", "omnia-isrc-chevron", "›"));  // i18n: keep (a symbol)
      toggle.addEventListener("click", function () {
        item.open = !item.open;
        fold();
      });
      const drop = el("button", "omnia-isrc-remove", "✕");  // i18n: keep (a symbol)
      drop.type = "button";
      drop.title = t("Remove this field", "Gỡ field này");
      drop.setAttribute("aria-label", drop.title);
      drop.addEventListener("click", function () {
        sources.splice(sources.indexOf(item), 1);
        drawList();
        changed();
        previewSoon();
        marks.refresh();
      });
      head.appendChild(toggle);
      head.appendChild(drop);
      row.appendChild(head);
      const example = el("p", "omnia-isrc-example");

      function fold() {
        if (item.open && !item.body) {
          item.body = body(item, example, summary);
          row.appendChild(item.body);
        }
        if (item.body) { item.body.hidden = !item.open; }
        row.classList.toggle("omnia-open", item.open);
        toggle.setAttribute("aria-expanded", String(item.open));
      }

      /** "Synonyms · 3 items", from the last preview; its example, too. */
      function summary() {
        name.textContent = item.table.field || t("(not set)", "(chưa đặt)");
        const seen = item.preview;
        count.textContent = seen ? " · " + t("{count} items", "{count} mục",  // i18n: keep (a separator)
          {count: seen.count}) : "";
        const shown = seen ? (seen.items || []).slice(0, 5) : [];
        if (seen && seen.items && seen.items.length > shown.length) {
          shown.push("…");  // i18n: keep (a symbol)
        }
        example.textContent = shown.length ?
          t("e.g. {items}", "ví dụ {items}", {items: shown.join(" · ")}) : "";  // i18n: keep (a separator)
        example.hidden = !shown.length;
      }

      item.row = row;
      item.summary = summary;
      summary();
      fold();
      return item;
    }

    /**
     * A card's body: its field, its two rules, what hides with it and its example.
     * @param {!Object} item
     * @param {!Element} example
     * @param {function()} summary Redraws the card's header and example.
     * @return {!Element}
     */
    function body(item, example, summary) {
      const box = el("div", "omnia-isrc-body");
      const fieldLine = el("div", "omnia-isrc-line");
      fieldLine.appendChild(el("span", "omnia-isrc-label", t("Field", "Field")));
      const picker = fieldPicker(item.table.field || "");
      picker.node.addEventListener("change", function () {
        item.table.field = picker.read();
        summary();
        // What hid with the field before is no choice for this one.
        delete item.table.hide_with;
        item.hideWith.refresh();
        previewSoon();
        changed();
        marks.refresh();
      });
      fieldLine.appendChild(picker.node);
      box.appendChild(fieldLine);
      box.appendChild(rule(item, "items", t("Items", "Các mục"),
        t("Each match is an item, e.g. [^;,]+", "Mỗi kết quả khớp là một mục, ví dụ [^;,]+")));
      box.appendChild(rule(item, "answer_part", t("Answer part", "Phần đáp án"),
        t("The first match is the answer, e.g. ^([^(:]+)",
          "Kết quả khớp đầu tiên là đáp án, ví dụ ^([^(:]+)")));
      item.hideWith = hideWithLine(named, item.table, changed);
      item.hideWith.turn(hides);
      box.appendChild(item.hideWith.node);
      box.appendChild(example);
      return box;
    }

    /**
     * The note type's fields in a dropdown; a stored field it lacks is kept, marked.
     * @param {string} value
     * @return {{node: !Element, read: function(): string}}
     */
    function fieldPicker(value) {
      const choices = (field.options || []).slice();
      const labels = choices.slice();
      if (!value) {
        choices.unshift("");
        labels.unshift(t("(not set)", "(chưa đặt)"));
      } else if (choices.indexOf(value) < 0) {
        choices.push(value);
        labels.push(t("{name} (not in this note type)", "{name} (không có trong note type này)",
          {name: value}));
      }
      return dropdownControl({value: value, choices: choices, choiceLabels: labels});
    }

    /**
     * One of a card's rules, in the shared rule editor, checked on the note type's notes.
     * @param {!Object} item
     * @param {string} kind `items` or `answer_part`.
     * @param {string} words The rule's name.
     * @param {string} placeholder What a regular expression of it does.
     * @return {!Element}
     */
    function rule(item, kind, words, placeholder) {
      return omniaItemRule({
        kind: kind,
        rule: item.table[kind] || {mode: "auto"},
        stored: item.code[kind] || {},
        skeleton: (field.skeletons || {})[kind] || "",
        title: el("span", "omnia-isrc-label", words),
        labels: {
          name: words, auto: t("Auto", "Tự động"), custom: t("Custom", "Tự viết"),
          how: t("Custom rule", "Quy tắc tự viết"),
          regex: "Regex", python: "Python",  // i18n: keep (names)
          placeholder: placeholder, check: t("Check", "Kiểm tra"),
          checked: t("Checked and saved on this computer.",
            "Đã kiểm tra và lưu trên máy tính này."),
          missing: t("This code is not on this computer: the field is read the Auto way here.",
            "Code này không có trên máy tính này: ở đây field được đọc theo cách tự động."),
          input: t("Input:", "Đầu vào:"), output: t("Output:", "Đầu ra:"),
          none: t("(nothing)", "(không có gì)"), another: t("Another sample", "Mẫu khác"),
        },
        check: function (posted, done) {
          send("note-type", {id: scope.id, action: "item-rule", noteType: scope.noteType,
            card: scope.card, key: field.key, field: item.table.field || "", kind: kind,
            rule: posted, items: item.table.items || {mode: "auto"}}, function (out) {
            done(out && out.error ? {ok: false, problems: [out.error], samples: []} : out);
          });
        },
        onChange: function (next) {
          item.table[kind] = next;
          previewSoon();
          changed();
        },
      }).node;
    }

    function drawList() {
      // Taken out one by one: the cards are kept and put back.
      while (list.firstChild) { list.removeChild(list.firstChild); }
      if (!sources.length) {
        list.appendChild(el("p", "omnia-isrc-empty", t("No field added yet.", "Chưa thêm field nào.")));
      }
      sources.forEach(function (item) { list.appendChild(item.row); });
    }

    /** What each field reads from one note, asked now. */
    function preview() {
      window.clearTimeout(wait);
      asked += 1;
      const mine = asked;
      const shown = sources.slice();
      if (!shown.length) { return; }
      send("note-type", {id: scope.id, action: "item-preview", noteType: scope.noteType,
        card: scope.card, key: field.key,
        sources: shown.map(function (item) { return item.table; })}, function (out) {
        if (mine !== asked || !out || !out.sources) { return; }
        shown.forEach(function (item, index) {
          item.preview = out.sources[index] || null;
          item.summary();
        });
      });
    }

    /** The preview asked again once the edits pause. */
    function previewSoon() {
      window.clearTimeout(wait);
      wait = window.setTimeout(preview, 400);
    }

    add.addEventListener("click", function () {
      sources.push(source({field: "", items: {mode: "auto"}, answer_part: {mode: "auto"}}, {},
        true));
      drawList();
      changed();
    });

    drawList();
    preview();
    return {
      node: root,
      read: function () {
        return sources.map(function (item) { return JSON.parse(JSON.stringify(item.table)); });
      },
      companion: function (ticked) {
        hides = ticked;
        marks.turn(ticked);
        sources.forEach(function (item) { if (item.hideWith) { item.hideWith.turn(ticked); } });
      },
    };
  }

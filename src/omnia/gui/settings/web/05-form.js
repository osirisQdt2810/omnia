  /**
   * Settings form — the number, text and colour controls, the `CONTROLS` registry, the field
   * rows, and `buildForm`, which draws a feature's fields into a container and hands back a
   * reader per setting. Shared like 03-controls: the page that includes it owns where a form
   * goes and what saving it means.
   */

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
    shortcut: shortcutControl,
    picker: pickerControl,
    field_picker: fieldPickerControl,
    fields_picker: fieldsPickerControl,
    note_type_map: noteTypeMapControl,
  };

  /**
   * Build one field row.
   * @param {!Object} field The field payload.
   * @param {number} index Its position, for the entrance stagger.
   * @param {?Object=} form The form it belongs to, handed to its control.
   * @return {{node: !Element, read: function(): *, setAvailable: function(boolean)}}
   */
  function fieldRow(field, index, form) {
    const row = el("div", "omnia-field");
    row.style.setProperty("--i", String(index));
    row.setAttribute("data-control", field.control);
    // So a search result can point at its row.
    row.setAttribute("data-key", field.key);
    // The hover wash, on its own clipped layer so the row itself can let a dropdown out.
    row.appendChild(el("span", "omnia-field-wash"));
    const head = el("div", "omnia-field-head");
    head.appendChild(el("div", "omnia-field-label", field.label));
    const control = (CONTROLS[field.control] || textControl)(field, form);
    // Every control's root names its control, so one can be restyled without knowing how it
    // is built.
    control.node.classList.add("omnia-ctl", "omnia-ctl--" + field.control);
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
    // Only set when Python found the switch this field depends on (`linkRequires` drives it).
    let reason = null;
    if (field.requires) {
      row.setAttribute("data-requires", field.requires);
      reason = el("div", "omnia-field-reason", t(
        "Turn on \u201c{name}\u201d to use this.",
        "Bật \u201c{name}\u201d để dùng mục này.",
        {name: field.requiresLabel || ""}
      ));
      reason.hidden = true;
      row.appendChild(reason);
    }
    // `extra` forwarded, not swallowed: a control that owns more than one setting registers the
    // others through here, and a row that dropped them would save only part of what was set.
    return {
      node: row,
      read: control.read,
      extra: control.extra || {},
      // A control whose value can arrive from outside the page (a recorded shortcut), and
      // which can be told about a clash on the panel.
      set: control.set || null,
      warn: control.warn || null,
      // Greyed, not hidden, and still read on save: the value is kept as it is, and the row
      // says which switch brings it back.
      setAvailable: function (on) {
        row.setAttribute("aria-disabled", String(!on));
        holder.inert = !on;
        if (reason) { reason.hidden = on; }
      },
    };
  }

  /**
   * Grey each field whose switch is off, and follow the switch while the panel is open.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   */
  function linkRequires(fields, rows) {
    fields.forEach(function (field) {
      const parent = field.requires ? rows[field.requires] : null;
      if (!parent) {
        return;
      }
      // Python sends `requires` only when it names a switch on this panel. Its row's reader is
      // the switch's state, and the checkbox's change bubbles up to the row.
      const follow = function () { rows[field.key].setAvailable(!!parent.read()); };
      parent.node.addEventListener("change", follow);
      follow();
    });
  }

  /**
   * Put a row in its form, inside its section. Fields that follow one another with the same
   * `section` share one group under one heading; a field with none sits in the form itself.
   * @param {!Element} container The form's element.
   * @param {!Element} row The built row.
   * @param {string} name Its section heading, or "".
   * @param {?Element} open The group the previous row went into, if any.
   * @return {?Element} The group this row went into.
   */
  function placeRow(container, row, name, open) {
    if (!name) {
      container.appendChild(row);
      return null;
    }
    let group = open;
    if (!group || group.getAttribute("data-section") !== name) {
      group = el("section", "omnia-section");
      group.setAttribute("data-section", name);
      group.appendChild(el("h3", "omnia-section-head", name));
      container.appendChild(group);
    }
    group.appendChild(row);
    return group;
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

  // The forms on the page now. A page that replaces its form drops the old one first
  // (`dropForms`), so a shortcut recorded for a closed panel lands nowhere.
  let forms = [];

  /**
   * Draw `fields` into `container`, replacing what was there.
   * @param {!Element} container Where the rows go.
   * @param {!Array<!Object>} fields The field payloads, in order.
   * @param {boolean=} nested A form inside another one's control (a note type's entry in a
   *     map): read through that control, so it is not one of the page's forms.
   * @return {{readers: !Object<string, function(): *>, shortcuts: !Object}} One reader per
   *     setting (a control that owns several settings registers each), and the shortcut
   *     controls by key.
   */
  function buildForm(container, fields, nested) {
    const form = {readers: {}, shortcuts: {}};
    const rows = {};
    let group = null;
    container.textContent = "";
    fields.forEach(function (field, index) {
      const built = fieldRow(field, index, form);
      form.readers[field.key] = built.read;
      rows[field.key] = built;
      if (field.control === "shortcut" && built.set) {
        form.shortcuts[field.key] = {
          label: field.label, read: built.read, set: built.set, warn: built.warn,
        };
      }
      // A control may own more than one setting — a bands track writes every cutoff and every
      // band toggle. Registering the extra readers here keeps saving a plain "read every key"
      // loop rather than something that knows which controls are special.
      Object.keys(built.extra || {}).forEach(function (key) {
        form.readers[key] = built.extra[key];
      });
      group = placeRow(container, built.node, field.section || "", group);
    });
    linkRequires(fields, rows);
    if (!nested) {
      forms.push(form);
    }
    return form;
  }

  /** Forget every form drawn so far (the page is about to draw another in its place). */
  function dropForms() {
    forms = [];
  }

  /**
   * Read every setting of `form`.
   * @param {!Object} form What `buildForm` returned.
   * @return {!Object<string, *>}
   */
  function formValues(form) {
    const values = {};
    Object.keys(form.readers).forEach(function (key) {
      values[key] = form.readers[key]();
    });
    return values;
  }

  /**
   * Put a recorded shortcut into the control for `key`: Python answers `capture-shortcut` here
   * once its recorder closes. Another shortcut in the same form with the same keys is named as
   * well — bound twice, Qt fires neither.
   * @param {string} key The field's key.
   * @param {{value: string, display: string, takenBy: !Array<string>}} captured
   */
  function setShortcut(key, captured) {
    forms.forEach(function (form) {
      if (form.shortcuts[key]) {
        form.shortcuts[key].set(captured);
        recheckShortcuts(form);
      }
    });
    // It arrived from Qt, with no event on the page to say a setting changed.
    pokeAll();
  }

  /**
   * Name, under each shortcut of `form`, the other shortcuts in it that hold the same keys. Run
   * after any of them changes — recorded or cleared — so a clash that is gone stops being
   * reported on the field it was reported on.
   * @param {!Object} form What `buildForm` returned.
   */
  function recheckShortcuts(form) {
    const shortcuts = form.shortcuts;
    Object.keys(shortcuts).forEach(function (key) {
      const value = shortcuts[key].read();
      shortcuts[key].warn(Object.keys(shortcuts).filter(function (other) {
        return other !== key && value && shortcuts[other].read() === value;
      }).map(function (other) { return shortcuts[other].label; }));
    });
  }

  // A click anywhere else closes an open dropdown, which is what a popup does — leaving the focus
  // on whatever was clicked.
  document.addEventListener("click", function (ev) {
    const drop = openDropdown();
    if (drop && !drop.contains(ev.target)) {
      closeOpenDropdown(true);
    }
  }, true);

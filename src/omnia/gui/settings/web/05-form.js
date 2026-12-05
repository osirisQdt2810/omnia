  /**
   * Settings form — the number, text and colour controls, the `CONTROLS` registry, the field
   * rows, and `buildForm`, which draws a feature's fields into a container and hands back a
   * reader per setting. Shared like 03-controls: the page that includes it owns where a form
   * goes and what saving it means.
   */

  /**
   * A stepper, for an exact number or one with an open end — a slider needs somewhere to stop:
   * the number, its unit inside the box, and − / + beside it. The arrow keys step it, Shift
   * ten at a time, as do Page Up / Page Down. Its range is said beside it.
   *
   * A number whose 0 means "never" (`offLabel`) is a switch with the stepper beside it while
   * on; off stores 0, exactly as typing 0 did, and says what that means ("Never").
   * @param {!Object} field The field payload.
   * @return {{node: !Element, read: function(): *}}
   */
  function numberControl(field) {
    const wrap = el("div", "omnia-number");
    const look = numberLook(field);
    const isInt = field.kind === "int";
    const step = Number(field.step) || (isInt ? 1 : 0.1);
    const low = field.min === null || field.min === undefined ? -Infinity : Number(field.min);
    const high = field.max === null || field.max === undefined ? Infinity : Number(field.max);
    const optional = !!field.offLabel;

    const box = el("div", "omnia-stepper");
    const input = document.createElement("input");
    input.type = "text";
    input.className = "omnia-stepper-num";
    input.setAttribute("inputmode", "decimal");
    input.setAttribute("aria-label", field.label);
    box.appendChild(input);
    if (look.unit) {
      box.appendChild(el("span", "omnia-unit", look.unit));
    }
    const less = el("button", "omnia-stepper-btn", "\u2212");
    less.type = "button";
    less.setAttribute("aria-label", t("Decrease", "Giảm"));
    const more = el("button", "omnia-stepper-btn", "+");
    more.type = "button";
    more.setAttribute("aria-label", t("Increase", "Tăng"));
    box.appendChild(less);
    box.appendChild(more);

    // CLAMPED, as the slider is: a bound the settings model enforces (`Field(ge=…, le=…)`)
    // would otherwise reject the saved section — the plugin unloadable AND its panel
    // unopenable, with nothing said.
    const clamp = function (value) {
      const n = isInt ? Math.round(value) : Number(value.toFixed(4));
      return Math.min(high, Math.max(optional ? Math.max(low, step) : low, n));
    };
    let value = Number(field.value);
    if (isNaN(value)) { value = 0; }
    let on = !optional || value !== 0;
    if (optional && !on) { value = clamp(Number(field.onValue) || step); }
    // As many decimals as a step has: 3.0 s on a tenths grid, 7 days on a whole one.
    const digits = isInt ? 0 : (String(look.shown(step)).split(".")[1] || "").length;
    const paint = function () { input.value = look.shown(value).toFixed(digits); };
    const nudge = function (by) {
      value = clamp(value + by * step);
      paint();
    };

    input.addEventListener("input", function () {
      const typed = parseFloat(input.value);
      if (!isNaN(typed)) {
        value = clamp(look.stored(typed));  // the box is tidied once editing ends
      }
    });
    input.addEventListener("blur", paint);
    input.addEventListener("keydown", function (ev) {
      const by = {ArrowUp: 1, ArrowDown: -1, PageUp: 10, PageDown: -10}[ev.key];
      if (by === undefined) {
        return;
      }
      ev.preventDefault();
      nudge(ev.shiftKey ? by * 10 : by);
    });
    less.addEventListener("click", function () { nudge(-1); });
    more.addEventListener("click", function () { nudge(1); });
    paint();

    if (Number.isFinite(low) && Number.isFinite(high)) {
      const from = optional ? Math.max(low, step) : low;
      wrap.appendChild(el("span", "omnia-range-hint",
        look.shown(from) + "\u2013" + look.shown(high)));
    }
    if (optional) {
      const never = el("span", "omnia-number-off", field.offLabel);
      const toggle = switchControl({value: on});
      toggle.node.querySelector("input").setAttribute("aria-label", field.label);
      const show = function () {
        box.hidden = !on;
        never.hidden = on;
        const hint = wrap.querySelector(".omnia-range-hint");
        if (hint) { hint.hidden = !on; }
      };
      toggle.node.addEventListener("change", function () {
        on = toggle.read();
        show();
      });
      wrap.appendChild(never);
      wrap.appendChild(box);
      wrap.appendChild(toggle.node);
      show();
    } else {
      wrap.appendChild(box);
    }
    return {node: wrap, read: function () { return on ? value : 0; }};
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

  /**
   * A model choice, in the shared two-source control (gui/web/model-source.js), compact so it
   * sits on the row's line: one select of Omnia's default (where the field offers it), the
   * builtin engines' models and the remote providers. The field stores the model; the provider
   * is the other half of the same choice, stored under `providerKey` and read through `extra`,
   * so the two are always saved together.
   * @param {!Object} field The field payload (`sources`, `labels`, `provider`, `providerKey`).
   * @return {{node: !Element, read: function(): *, extra: !Object}}
   */
  function modelSourceControl(field) {
    const picker = omniaModelSource(field.sources, {
      provider: String(field.provider || ""),
      model: String(field.value || ""),
    }, field.labels || {}, null, {compact: true});
    const extra = {};
    extra[field.providerKey] = function () { return picker.value().provider; };
    return {
      node: picker.element,
      read: function () { return picker.value().model; },
      extra: extra,
    };
  }

  /**
   * A feature's own model for one kind of AI work (`FeatureModels.place`), in the same compact
   * control. Not one of the form's settings: it has no reader, and each choice is stored at
   * once in the feature's AI choices (`save-ai-choice`, `[ai_presets]`), apart from the form
   * and its Undo. A refused choice is said, and the control goes back to what is stored.
   * @param {!Object} field The row payload (`owner`, `kind`, `value`, `sources`, `labels`).
   * @return {{node: !Element, read: null}}
   */
  function aiModelControl(field) {
    const wrap = el("div", "omnia-ai-model");
    const draw = function (value, sources) {
      wrap.textContent = "";
      const picker = omniaModelSource(sources, value, field.labels || {}, function (next) {
        // Remote with no endpoint yet is a blank pair too, and not a choice of Omnia's default.
        if (!next.provider && picker.source() !== "inherit") { return; }
        send("save-ai-choice", {
          id: field.owner, kind: field.kind, provider: next.provider, model: next.model,
        }, function (answer) {
          if (answer && answer.error) {
            const stored = ((answer.models && answer.models.needs) || []).filter(function (need) {
              return need.kind === field.kind;
            })[0];
            if (stored) { draw(stored.value, stored.sources); }
            toast(answer.error);
            return;
          }
          toast(t("Saved", "Đã lưu"));
        });
      }, {compact: true});
      wrap.appendChild(picker.element);
    };
    draw(field.value || {}, field.sources);
    return {node: wrap, read: null};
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
    model_source: modelSourceControl,
    ai_model: aiModelControl,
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
    // Choice cards need the row's width, as a slider does.
    if ((field.choiceHelp || []).some(function (line) { return !!line; })) {
      row.setAttribute("data-variant", "cards");
    }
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
    // A switch and a colour chip are small enough to sit on the label's line; a control that
    // needs the row's width goes under the label and its line of help; the rest sit to the
    // right of both.
    if (field.control === "switch" || field.control === "color") {
      head.appendChild(holder);
      row.appendChild(head);
      appendHelp(row, field.help || "");
    } else if (isWide(field) || row.hasAttribute("data-variant")) {
      row.appendChild(head);
      appendHelp(row, field.help || "");
      row.appendChild(holder);
    } else {
      row.appendChild(head);
      row.appendChild(holder);
      appendHelp(row, field.help || "");
    }
    // Only set when Python found the switch this field depends on (`linkRequires` drives it).
    // A row hidden rather than greyed while it is off (`requiresHides`) needs no reason.
    let reason = null;
    if (field.requires) {
      row.setAttribute("data-requires", field.requires);
    }
    if (field.requires && !field.requiresHides) {
      reason = el("div", "omnia-field-reason", field.requiresValue === undefined ? t(
        "Turn on \u201c{name}\u201d to use this.",
        "Bật \u201c{name}\u201d để dùng mục này.",
        {name: field.requiresLabel || ""}
      ) : t(
        "Choose \u201c{choice}\u201d in \u201c{name}\u201d to use this.",
        "Chọn \u201c{choice}\u201d ở \u201c{name}\u201d để dùng mục này.",
        {choice: field.requiresChoice || "", name: field.requiresLabel || ""}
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
      // says which switch brings it back. A row that `requiresHides` is hidden instead.
      setAvailable: function (on) {
        if (field.requiresHides) {
          hideRow(row, !on);
          return;
        }
        row.setAttribute("aria-disabled", String(!on));
        holder.inert = !on;
        if (reason) { reason.hidden = on; }
      },
    };
  }

  /**
   * Hide or show a dependent row. The last row of a group, hidden, would leave the row above it
   * open at its foot: that row closes the group's frame while it is.
   * @param {!Element} row
   * @param {boolean} hidden
   */
  function hideRow(row, hidden) {
    row.hidden = hidden;
    const siblings = row.parentNode ? row.parentNode.children : [];
    const index = Array.prototype.indexOf.call(siblings, row);
    const above = index > 0 ? siblings[index - 1] : null;
    if (above && index === siblings.length - 1 && above.classList.contains("omnia-field")) {
      above.classList.toggle("omnia-field-end", hidden);
    }
  }

  /**
   * Whether a field's control is drawn under its label at the row's full width (settings.css
   * says the same of these controls).
   * @param {!Object} field The field payload.
   * @return {boolean}
   */
  function isWide(field) {
    return ["slider", "bands", "text", "secret", "fields_picker", "note_type_map"]
      .indexOf(field.control) >= 0;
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
      // the switch's state, and the checkbox's change bubbles up to the row. A choice
      // (`requiresValue`) frees the field while that value is picked; its controls are
      // buttons, so a click or a key (the arrows move a card choice) is what changes it.
      const wanted = field.requiresValue;
      const follow = function () {
        const value = parent.read();
        rows[field.key].setAvailable(wanted === undefined ? !!value : String(value) === wanted);
      };
      ["change", "click", "keyup"].forEach(function (type) {
        parent.node.addEventListener(type, follow);
      });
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
      // The run of rows before a section ends here: framed at its foot like any last row.
      const before = container.lastChild;
      if (before && before.classList.contains("omnia-field")) {
        before.classList.add("omnia-field-end");
      }
      group = el("section", "omnia-section");
      group.setAttribute("data-section", name);
      group.appendChild(el("h3", "omnia-section-head", name));
      container.appendChild(group);
    }
    group.appendChild(row);
    return group;
  }

  /**
   * Render help text into `parent`: one line — its first sentence — then the rest behind a
   * toggle (UI_DESIGN §4.3).
   *
   * A row's help says what the setting does, in a line; anything longer is for someone who
   * wants to know more, and printing all of it under every row turns a form into an essay —
   * which is what the first draft of this panel looked like.
   *
   * @param {!Element} parent The field row.
   * @param {string} help The authored help text.
   */
  function appendHelp(parent, help) {
    const parts = splitHelp(help);
    if (!parts.first) {
      return;
    }
    const line = helpBlock(parts.first);
    parent.appendChild(line);
    const paragraphs = parts.rest.split(/\n\s*\n/).filter(function (p) { return p.trim(); });
    if (!paragraphs.length) {
      return;
    }
    const rest = el("div", "omnia-field-more");
    rest.hidden = true;
    paragraphs.forEach(function (text) { rest.appendChild(helpBlock(text.trim())); });
    const label = t("Show more", "Xem thêm");
    // At the end of the line it extends, so a row stays one line until it is asked for more.
    const toggle = el("button", "omnia-field-why", label);
    toggle.type = "button";
    toggle.setAttribute("aria-expanded", "false");
    toggle.addEventListener("click", function () {
      rest.hidden = !rest.hidden;
      toggle.textContent = rest.hidden ? label : t("Show less", "Thu gọn");
      toggle.setAttribute("aria-expanded", String(!rest.hidden));
    });
    line.appendChild(toggle);
    parent.appendChild(rest);
  }

  /**
   * Help text cut after its first sentence: `{first, rest}`.
   *
   * A sentence ends at `.`, `!` or `?` followed by a space and then a capital, a digit or an
   * opening quote or bracket — so "e.g. a hidden player" and "0.6" do not end one. A first
   * line with no such end is the first sentence whole; a help with no text has none.
   * @param {string} help
   * @return {{first: string, rest: string}}
   */
  function splitHelp(help) {
    const text = String(help || "").trim();
    const lineEnd = text.indexOf("\n");
    const line = lineEnd < 0 ? text : text.slice(0, lineEnd);
    let after = lineEnd < 0 ? "" : text.slice(lineEnd + 1);
    const end = /[.!?](?=\s+(\S))/g;
    let found = end.exec(line);
    while (found) {
      const next = found[1];
      if (next !== next.toLowerCase() || /[0-9\u201c"(]/.test(next)) {
        after = line.slice(found.index + 1).trim() + (after ? "\n" + after : "");
        return {first: line.slice(0, found.index + 1), rest: after};
      }
      found = end.exec(line);
    }
    return {first: line, rest: after};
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
      // A row with no reader (an AI feature's model) saves itself: not one of the form's values.
      if (built.read) {
        form.readers[field.key] = built.read;
      }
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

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
   *
   * `spin` (a tick box's number, `companion`) draws it small, to sit among words: stacked
   * arrows, the number, then its unit as text after the box; its range is the box's tooltip.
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
    if (look.unit && !field.spin) {
      box.appendChild(el("span", "omnia-unit", look.unit));
    }
    const less = el("button", "omnia-stepper-btn", field.spin ? "\u25be" : "\u2212");
    less.type = "button";
    less.setAttribute("aria-label", t("Decrease", "Giảm"));
    const more = el("button", "omnia-stepper-btn", field.spin ? "\u25b4" : "+");
    more.type = "button";
    more.setAttribute("aria-label", t("Increase", "Tăng"));
    if (field.spin) {
      wrap.classList.add("omnia-number--spin");
      const arrows = el("span", "omnia-spin-arrows");
      arrows.appendChild(more);
      arrows.appendChild(less);
      box.insertBefore(arrows, input);
    } else {
      box.appendChild(less);
      box.appendChild(more);
    }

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
      const range = look.shown(from) + "\u2013" + look.shown(high);
      if (field.spin) {
        box.title = range;
      } else {
        wrap.appendChild(el("span", "omnia-range-hint", range));
      }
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
    if (look.unit && field.spin) {
      wrap.appendChild(el("span", "omnia-unit", look.unit));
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
   * A setting only a note type or card has a value of (`scoped_only`), on the feature's own
   * page: the line saying where to set it, in place of a control. Saves nothing.
   * @param {!Object} field The field payload (`note`).
   * @return {{node: !Element, read: null}}
   */
  function scopeNoteControl(field) {
    return {node: el("div", "omnia-scope-note", field.note || ""), read: null};
  }

  /**
   * A model choice, in the shared two-source control (gui/shell/kit/web/model-source.js) as its cascading
   * menu, one button on the row's line: Omnia's default (where the field offers it), Builtin ▸
   * engine ▸ model, Remote ▸ provider ▸ model. The field stores the model; the provider
   * is the other half of the same choice, stored under `providerKey` and read through `extra`,
   * so the two are always saved together; where an endpoint runs it (CPU | GPU), when the field
   * keeps it, is the third, under `modeKey`; a sound model's voice the fourth, under `voiceKey`.
   * @param {!Object} field The field payload (`sources`, `labels`, `provider`, `providerKey`,
   *     `mode`?, `modeKey`?, `voice`?, `voiceKey`?).
   * @return {{node: !Element, read: function(): *, extra: !Object}}
   */
  function modelSourceControl(field) {
    const picker = omniaModelSource(field.sources, {
      provider: String(field.provider || ""),
      model: String(field.value || ""),
      mode: String(field.mode || ""),
      voice: String(field.voice || ""),
    }, field.labels || {}, null, {compact: true});
    const extra = {};
    extra[field.providerKey] = function () { return picker.value().provider; };
    if (field.modeKey) {
      extra[field.modeKey] = function () { return picker.value().mode || ""; };
    }
    if (field.voiceKey) {
      extra[field.voiceKey] = function () { return picker.value().voice || ""; };
    }
    return {
      node: picker.element,
      read: function () { return picker.value().model; },
      extra: extra,
    };
  }

  /**
   * A feature's own model for one kind of AI work (`FeatureModels.place`), in the same
   * cascading menu. Not one of the form's settings: it has no reader, and each choice is stored at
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
        const choice = {id: field.owner, kind: field.kind, provider: next.provider, model: next.model};
        if (next.mode) { choice.mode = next.mode; }
        if (next.voice) { choice.voice = next.voice; }
        send("save-ai-choice", choice, function (answer) {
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
    deck_picker: deckPickerControl,
    field_picker: fieldPickerControl,
    fields_picker: fieldsPickerControl,
    note_type_map: noteTypeMapControl,
    card_map: cardMapControl,
    model_source: modelSourceControl,
    item_sources: itemSourcesControl,
    ai_model: aiModelControl,
    scope_note: scopeNoteControl,
  };

  /** The most options a segmented control has beside its row's words; more go under them. */
  const MOST_BESIDE = 5;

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
    if (!field.tabs && (field.choiceHelp || []).some(function (line) { return !!line; })) {
      row.setAttribute("data-variant", "cards");
    } else if (field.control === "segmented" && (field.choices || []).length > MOST_BESIDE) {
      // Too many options to stand beside the words: they would squeeze them to a sliver.
      row.setAttribute("data-variant", "long");
    }
    if (field.lone) {
      // One note type's own entry: its settings are rows of this form like any other.
      row.setAttribute("data-variant", "entry");
    }
    // So a search result can point at its row.
    row.setAttribute("data-key", field.key);
    // The hover wash, on its own clipped layer so the row itself can let a dropdown out.
    row.appendChild(el("span", "omnia-field-wash"));
    const head = el("div", "omnia-field-head");
    const label = el("div", "omnia-field-label");
    label.appendChild(el("span", "omnia-field-name", field.label));
    // A setting whose help says more than its row's line: the rest is behind an ⓘ after its
    // name (gui/shell/kit/web/info-marker.js), so the row keeps one line of help.
    if (field.info) {
      label.appendChild(omniaInfoMarker(field.label, field.info, guideLink(field, label)));
    }
    head.appendChild(label);
    // A view switch (`views`): which rows below are shown. A way of looking, never saved, so
    // it registers no reader; the form opens on the first view.
    let views = null;
    if (field.views) {
      views = segmentedControl({
        value: field.views.options[0],
        choices: field.views.options,
        choiceLabels: field.views.labels,
      });
      views.node.classList.add("omnia-field-views");
      views.node.setAttribute("aria-label", field.label);
      head.appendChild(views.node);
    }
    const control = (CONTROLS[field.control] || textControl)(field, form);
    // Every control's root names its control, so one can be restyled without knowing how it
    // is built.
    control.node.classList.add("omnia-ctl", "omnia-ctl--" + field.control);
    const holder = el("div", "omnia-field-control");
    holder.appendChild(control.node);
    // A second number on this row (`inline_with`): the joiner, then its own input, saved under
    // its own key through `extra` like any control that owns more than one setting.
    const extra = Object.assign({}, control.extra || {});
    // A button under the control (`action_label`): the feature acts on the value on screen,
    // unsaved (a microphone's level check opens its own window).
    if (field.action) {
      const action = el("button", "omnia-btn omnia-field-action", field.action);
      action.type = "button";
      action.addEventListener("click", function () {
        send("field-action", {key: field.key, value: control.read ? control.read() : null}, null);
      });
      holder.appendChild(action);
    }
    const inlines = [];
    // A joined number may join a third the same way: one row of numbers. Each "joiner + input
    // + unit" is one group that never breaks, and the groups wrap onto the next line when the
    // row is narrow (page.css), rather than pushing over the row's title. A switch leading the
    // row keeps its place at the row's end: its numbers go before it.
    let lead = null;
    for (let member = field.inline; member; member = member.inline) {
      const next = numberControl(member);
      next.node.classList.add("omnia-ctl", "omnia-ctl--number");
      if (!lead) {
        holder.classList.add("omnia-field-control--inline");
        row.setAttribute("data-inline", "");
        lead = el("span", "omnia-inline-group");
        lead.appendChild(control.node);
        holder.insertBefore(lead, holder.firstChild);
      }
      const group = el("span", "omnia-inline-group");
      group.appendChild(el("span", "omnia-inline-joiner", member.joiner || ""));
      group.appendChild(next.node);
      holder.insertBefore(group, field.control === "switch" ? lead : null);
      extra[member.key] = next.read;
      // A number on this line with a switch of its own (`requires`): hidden while it is off.
      if (member.requires) {
        inlines.push({field: member, row: {
          node: group,
          read: next.read,
          setAvailable: function (on) { group.hidden = !on; },
        }});
      }
    }
    // A tick box on this switch's row (`companion`), just before the switch (on a wide row's
    // title line): its own words and
    // ⓘ (outside the box's label, so opening it ticks nothing), saved under its own key through
    // `extra`. Shown only while the switch is on: `linkRequires` follows it as it follows a
    // number on the line. Greyed, with a line under the row saying why, while it cannot act on
    // this computer now (`unavailable`); it can still be ticked, for where it can.
    let why = null;
    // A row drawn with no control of its own (a note-type-only list on the feature's page)
    // carries no tick box either.
    if (field.companion && control.read) {
      const companion = field.companion;
      const tick = tickControl(companion);
      tick.node.classList.add("omnia-ctl", "omnia-ctl--tick");
      const group = el("span", "omnia-inline-group omnia-companion");
      group.appendChild(tick.node);
      // Its own number (`inline`), after its words: shown while it is ticked.
      const number = companion.inline;
      if (number) {
        const spinner = numberControl(number);
        spinner.node.classList.add("omnia-ctl", "omnia-ctl--number");
        group.appendChild(spinner.node);
        extra[number.key] = spinner.read;
        inlines.push({field: number, row: {
          node: spinner.node,
          read: spinner.read,
          setAvailable: function (on) { spinner.node.hidden = !on; },
        }});
      }
      const about = companion.info || companion.help;
      if (about) {
        group.appendChild(omniaInfoMarker(companion.label, about, null));
      }
      if (isWide(field)) {
        // A row as wide as the form (a list of fields): on its title's line instead.
        head.appendChild(group);
      } else {
        holder.classList.add("omnia-field-control--inline");
        row.setAttribute("data-inline", "");
        holder.insertBefore(group, lead || control.node);
      }
      extra[companion.key] = tick.read;
      // A control that acts on its tick (a list of fields: what hiding them needs).
      if (control.companion) {
        control.companion(tick.read());
        tick.node.addEventListener("change", function () { control.companion(tick.read()); });
      }
      if (companion.unavailable) {
        group.setAttribute("data-unavailable", "");
        why = el("div", "omnia-field-status omnia-companion-why", companion.unavailable);
      }
      inlines.push({field: companion, row: {
        node: group,
        read: tick.read,
        setAvailable: function (on) {
          group.hidden = !on;
          if (why) {
            why.hidden = !on;
          }
        },
      }});
    }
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
    // What is true on this computer now (`status_from`): a muted line under the row's own. On
    // a switch it says why the switch cannot act here now: greyed, and it can still be
    // switched, for where it can.
    if (field.status) {
      row.appendChild(el("div", "omnia-field-status", field.status));
      if (field.control === "switch") {
        row.setAttribute("data-unavailable", "");
      }
    }
    if (why) {
      row.appendChild(why);
    }
    // On the feature's own page, a row under a note type's own switch says where it acts; so
    // does a number on its line (`inline`).
    for (let member = field; member; member = member.inline) {
      if (member.sharedNote) {
        row.appendChild(el("div", "omnia-field-shared", member.sharedNote));
      }
    }
    // Only set when Python found the switch this field depends on (`linkRequires` drives it).
    if (field.requires) {
      row.setAttribute("data-requires", field.requires);
    }
    // A child row, drawn under its parent indented with a connector (page.css): one a switch or
    // a choice above it frees (`requires`), and one shown only in a tab of the view switch
    // above it (`view`), so every row of a tab is drawn as the child it is. How deep it sits
    // (a grandchild one level deeper than its parent) is set once the whole form is drawn
    // (`markDepths`).
    if (field.requires || field.view) {
      row.setAttribute("data-child", "");
    }
    // `extra` forwarded, not swallowed: a control that owns more than one setting registers the
    // others through here, and a row that dropped them would save only part of what was set.
    return {
      node: row,
      read: control.read,
      extra: extra,
      // A control whose value can arrive from outside the page (a recorded shortcut), and
      // which can be told about a clash on the panel.
      set: control.set || null,
      warn: control.warn || null,
      // The row's view switch, when it carries one (`linkViews` follows it).
      views: views,
      // The numbers on its line with a switch of their own, and its tick box (`linkRequires`
      // follows them).
      inlines: inlines,
      // Hidden while its switch is off, never greyed (TODO 52); read on save either way, so
      // the value is kept as it is.
      setAvailable: function (on) {
        hideRow(row, !on);
      },
    };
  }

  /**
   * The link at the foot of a field's ⓘ to the guide heading it names (`guideLink`), drawn in
   * the pane the field is on; null for a field that names none.
   * @param {!Object} field The field payload.
   * @param {!Element} near An element of the field's row.
   * @return {?{label: string, open: function()}}
   */
  function guideLink(field, near) {
    const link = field.guideLink;
    if (!link) {
      return null;
    }
    return {label: link.label, open: function () {
      const pane = near.closest(".omnia-pane");
      if (pane && window.omniaSettings) {
        window.omniaSettings.showGuideLink(pane.getAttribute("data-pane"), link.path, link.href);
      }
    }};
  }

  /**
   * Hide or show a dependent row. A group's last rows, hidden, would leave the row above them open
   * at its foot: the last one still shown closes the group's frame meanwhile.
   * @param {!Element} row
   * @param {boolean} hidden
   */
  function hideRow(row, hidden) {
    row.hidden = hidden;
    const rows = Array.prototype.slice.call(row.parentNode ? row.parentNode.children : []).reverse();
    let foot = null;
    rows.some(function (each, below) {
      if (!each.classList.contains("omnia-field")) { return true; }
      const closes = !foot && !each.hidden;
      each.classList.toggle("omnia-field-end", closes && below > 0);
      foot = closes ? each : foot;
      return false;
    });
  }

  /**
   * Whether a field's control is drawn under its label at the row's full width (page.css
   * says the same of these controls).
   * @param {!Object} field The field payload.
   * @return {boolean}
   */
  function isWide(field) {
    return ["slider", "bands", "text", "secret", "fields_picker", "note_type_map", "card_map", "scope_note",
      "item_sources"].indexOf(field.control) >= 0;
  }

  /**
   * Indent each child row one level deeper than the row it depends on, however deep the chain
   * runs (grandparent → parent → child): its parent is the switch it `requires` when that is
   * drawn on this form, else the view switch whose tab it is shown in. The depth is a number on
   * the row (`data-depth`) and the CSS custom property page.css indents by (`--omnia-depth`).
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   */
  function markDepths(fields, rows) {
    const byKey = {};
    fields.forEach(function (field) { byKey[field.key] = field; });
    // A row whose switch is on another sub-tab of its view (`acrossTabs`) sits under the view
    // switch, as the first rows of its tab do: its switch is not drawn above it.
    const parentOf = function (field) {
      if (field.requires && rows[field.requires] && !acrossTabs(field, byKey)) {
        return field.requires;
      }
      return field.view && rows[field.view] ? field.view : null;
    };
    // A row of a group that is a switch's child sits at least one level under that group. The
    // switch's depth is measured afresh: the row's own chain may have passed through it already
    // (its `seen` would then read it as 0); only the row itself is barred, so no loop.
    const floorOf = function (field) {
      const key = field.sectionRequires;
      if (!key || !rows[key] || key === field.key) {
        return 0;
      }
      const fresh = {};
      fresh[field.key] = true;
      return depthOf(key, fresh) + 2;
    };
    const depthOf = function (key, seen) {
      const field = byKey[key];
      if (!field || seen[key]) {
        return 0;
      }
      seen[key] = true;
      const parent = parentOf(field);
      const own = parent ? depthOf(parent, seen) + 1 : 0;
      return Math.max(own, floorOf(field));
    };
    const mark = function (node, depth) {
      node.setAttribute("data-child", "");
      node.setAttribute("data-depth", String(depth));
      node.style.setProperty("--omnia-depth", String(depth));
    };
    fields.forEach(function (field) {
      const depth = depthOf(field.key, {});
      const row = rows[field.key];
      if (!depth || !row || !row.node) {
        return;
      }
      mark(row.node, depth);
      // The group a switch's child row sits in is drawn one level under that switch.
      const group = row.node.parentNode;
      if (field.sectionRequires && group && group.getAttribute &&
          group.getAttribute("data-requires") === field.sectionRequires &&
          !group.hasAttribute("data-depth")) {
        mark(group, Math.max(1, depth - 1));
      }
    });
  }

  /**
   * Draw a switch and the groups that act under it (`sectionRequires`: Grade spoken answers →
   * Spoken score, Grade bands) in one frame of its own, the switch as its first row and the
   * groups inside it, one level deeper (page.css colours a frame by how deep it sits). The
   * groups keep their place in the form's order; only their parent changes. A switch that is
   * itself a child (`data-depth`) gets a frame indented as deep as its row, and what the frame
   * holds is indented from the frame's edge, not again from the form's.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   */
  function frameSwitchGroups(fields, rows) {
    const keys = [];
    fields.forEach(function (field) {
      const key = field.sectionRequires;
      if (key && rows[key] && rows[key].node && keys.indexOf(key) < 0) {
        keys.push(key);
      }
    });
    const frames = [];
    keys.forEach(function (key) {
      const row = rows[key].node;
      const host = row.parentNode;
      if (!host || !host.children) {
        return;
      }
      // Only the switch's groups: a plain row that needs the switch carries `data-requires`
      // too, and stays where it is.
      const groups = Array.prototype.filter.call(host.children, function (child) {
        return child.classList && child.classList.contains("omnia-section") &&
          child.getAttribute("data-requires") === key;
      });
      if (!groups.length) {
        return;
      }
      const frame = el("div", "omnia-switch-frame");
      frame.setAttribute("data-switch", key);
      if (row.hasAttribute("data-depth")) {
        frame.setAttribute("data-depth", row.getAttribute("data-depth"));
      }
      host.insertBefore(frame, row);
      frame.appendChild(row);
      groups.forEach(function (group) { frame.appendChild(group); });
      frames.push(frame);
    });
    frames.forEach(indentInFrame);
  }

  /**
   * Indent a switch's frame and everything in it that has a depth, each by its depth under the
   * switch frame it sits in (the form's edge for an outermost frame): a nested switch's frame is
   * drawn at its row's level, and its rows are not indented twice.
   * @param {!Element} frame A switch's frame (frameSwitchGroups).
   */
  function indentInFrame(frame) {
    const depth = function (node) { return Number(node.getAttribute("data-depth") || 0); };
    const outer = function (node) {
      for (let up = node.parentNode; up; up = up.parentNode) {
        if (up.classList && up.classList.contains("omnia-switch-frame")) {
          return up;
        }
      }
      return null;
    };
    const nodes = [frame].concat(
      Array.prototype.slice.call(frame.querySelectorAll("[data-depth]")));
    nodes.forEach(function (node) {
      if (node.hasAttribute("data-depth")) {
        const around = outer(node);
        node.style.setProperty("--omnia-depth", String(depth(node) - (around ? depth(around) : 0)));
      }
    });
  }

  /**
   * The switch that keeps field `key` from acting now: the nearest one up its `requires` chain
   * that is off (or holds another value than the one it wants), or null when the whole chain
   * frees it. Its row's reader is the switch's state.
   * @param {string} key
   * @param {!Object<string, !Object>} byKey The field payloads, by key.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   * @param {!Object<string, boolean>=} seen The keys walked already (no loop).
   * @return {?string}
   */
  function blockerOf(key, byKey, rows, seen) {
    seen = seen || {};
    const field = byKey[key];
    if (!field || !field.requires || !rows[field.requires] || seen[key]) {
      return null;
    }
    seen[key] = true;
    const value = rows[field.requires].read();
    const wanted = field.requiresValue;
    // Several values are "a|b". `requiresNot`: freed by any value but `wanted`.
    const on = wanted === undefined ? !!value
      : (wanted.split("|").indexOf(String(value)) >= 0) !== !!field.requiresNot;
    return on ? blockerOf(field.requires, byKey, rows, seen) : field.requires;
  }

  /**
   * Hide each field whose switch is off (never grey it), and
   * follow the switches while the panel is open. A field whose switch is itself hidden is
   * hidden too, whatever that switch holds: nested dependents follow their whole chain. A
   * hidden field keeps its value and is still saved as it is.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   */
  function linkRequires(fields, rows) {
    // Python sends `requires` only when it names a switch on this panel. A choice
    // (`requiresValue`) frees the field while that value is picked; its controls are
    // buttons, so a click or a key (the arrows move a card choice) is what changes it. A row
    // whose switch is on another sub-tab is greyed instead (`linkSubtabs`), never hidden.
    const byKey = {};
    fields.forEach(function (field) { byKey[field.key] = field; });
    const dependents = fields.filter(function (field) {
      return field.requires && rows[field.requires] && !acrossTabs(field, byKey);
    });
    const available = function (key) { return blockerOf(key, byKey, rows) === null; };
    // The sub-groups a dependent row sits in: one whose every row is hidden goes with them.
    const groups = [];
    dependents.forEach(function (field) {
      const group = rows[field.key].node.parentNode;
      if (group && group.classList && group.classList.contains("omnia-section-nested") &&
          groups.indexOf(group) < 0) {
        groups.push(group);
      }
    });
    // The groups a switch's child rows sit in (`sectionRequires`): hidden while it is off.
    const switched = [];
    fields.forEach(function (field) {
      const key = field.sectionRequires;
      const row = rows[field.key];
      const group = row && row.node ? row.node.parentNode : null;
      if (key && rows[key] && group && group.getAttribute &&
          group.getAttribute("data-requires") === key &&
          !switched.some(function (s) { return s.node === group; })) {
        switched.push({node: group, key: key});
      }
    });
    const follow = function () {
      dependents.forEach(function (field) {
        rows[field.key].setAvailable(available(field.key));
      });
      const off = switched.filter(function (s) {
        return !(rows[s.key].read() && available(s.key));
      }).map(function (s) { return s.node; });
      groups.forEach(function (group) {
        group.hidden = off.indexOf(group) >= 0 ||
          !Array.prototype.some.call(group.children, function (child) {
            return child.classList.contains("omnia-field") && !child.hidden;
          });
      });
      switched.forEach(function (s) {
        if (groups.indexOf(s.node) < 0) {
          s.node.hidden = off.indexOf(s.node) >= 0;
        }
      });
    };
    const switches = {};
    dependents.forEach(function (field) { switches[field.requires] = rows[field.requires]; });
    switched.forEach(function (s) { switches[s.key] = rows[s.key]; });
    Object.keys(switches).forEach(function (key) {
      // `input`: a number switch (0 is off) follows its slider as it moves.
      ["change", "click", "keyup", "input"].forEach(function (type) {
        switches[key].node.addEventListener(type, follow);
      });
    });
    follow();
  }

  /**
   * Put a row in its form, inside its section. Fields that follow one another with the same
   * `section` share one group under one heading; a field with none sits in the form itself.
   * A group drawn inside its section (`within`) gives the section back to the rows after it
   * that name the section again, and the next group drawn inside the same section follows it
   * there.
   * @param {!Element} container The form's element.
   * @param {!Element} row The built row.
   * @param {!Object} field Its payload: `section` (the heading, or none), `collapsible` (a new
   *     group folds behind its header), `within` (the heading of the section a new group is
   *     drawn inside, when that section holds the previous row), `sectionHelp` (the line
   *     under a new group's heading) and `sectionInfo` (the explanation behind an ⓘ on it).
   * @param {?Element} open The group the previous row went into, if any.
   * @return {?Element} The group this row went into.
   */
  function placeRow(container, row, field, open) {
    const name = field.section || "";
    if (!name) {
      container.appendChild(row);
      return null;
    }
    let group = open;
    const parent = open && open.parentNode !== container ? open.parentNode : null;
    if (group && group.getAttribute("data-section") !== name && parent &&
        parent.getAttribute("data-section") === name) {
      group = parent;  // back in the section the nested group sat in
      sectionHelpOnce(group, field);
    } else if (!group || group.getAttribute("data-section") !== name) {
      const within = field.within || "";
      // The section the previous row is in: its group, or the section that group sits in.
      const outer = parent || open;
      let host =
        within && outer && outer.parentNode === container &&
        outer.getAttribute("data-section") === within
          ? outer
          : container;
      if (within && host === container) {
        // A nested group that opens its section (Grading's Answer match comes before the
        // section's own rows): the section is drawn first, its line added by its first row.
        endRun(container);
        host = el("section", "omnia-section");
        host.setAttribute("data-section", within);
        host.appendChild(el("h3", "omnia-section-head", within));
        container.appendChild(host);
      }
      // The run of rows before a section ends here: framed at its foot like any last row.
      endRun(host);
      group = el("section", "omnia-section");
      group.setAttribute("data-section", name);
      // A group that acts only under a switch (`Group.requires`): that switch's child, hidden
      // with it (linkRequires) and drawn one level under it (markDepths).
      if (field.sectionRequires) {
        group.setAttribute("data-requires", field.sectionRequires);
      }
      if (host !== container) {
        group.classList.add("omnia-section-nested");
      }
      group.appendChild(
        field.collapsible ? groupToggle(group, name) : el("h3", "omnia-section-head", name)
      );
      sectionHelpOnce(group, field);
      host.appendChild(group);
    }
    group.appendChild(row);
    return group;
  }

  /**
   * Frame the last row of a run at its foot: a section starts after it.
   * @param {!Element} host Where the run is.
   */
  function endRun(host) {
    const before = host.lastChild;
    if (before && before.classList && before.classList.contains("omnia-field")) {
      before.classList.add("omnia-field-end");
    }
  }

  /**
   * The line under a group's heading (`sectionHelp`, with its ⓘ `sectionInfo`), right under the
   * heading, once: a section drawn before its own first row gets it from that row.
   * @param {!Element} group The group's element.
   * @param {!Object} field The field payload of a row of it.
   */
  function sectionHelpOnce(group, field) {
    if (group.hasAttribute("data-help") || !(field.sectionHelp || field.sectionInfo)) {
      return;
    }
    const help = el("p", "omnia-section-help", field.sectionHelp || "");
    if (field.sectionInfo) {
      help.appendChild(omniaInfoMarker(field.section || "", field.sectionInfo));
    }
    const head = group.firstChild;
    group.insertBefore(help, head ? head.nextSibling : null);
    // Folded, a heading with a line under it keeps its gap to it (page.css).
    group.setAttribute("data-help", "");
  }

  // Where a collapsible group's open state is kept: this page's own storage, never config.
  const GROUP_OPEN_KEY = "omnia.settings.groupOpen";

  /**
   * The open groups, by heading, as stored in this viewer (none when storage is unavailable).
   * @return {!Object<string, boolean>}
   */
  function openGroups() {
    try {
      return JSON.parse(window.localStorage.getItem(GROUP_OPEN_KEY) || "{}") || {};
    } catch (e) {
      return {};
    }
  }

  /**
   * The header of a collapsible group ("Advanced ›"): a button that folds the group's rows away
   * and back. Collapsed until opened; the state is remembered per heading in this viewer.
   * @param {!Element} group The group's element.
   * @param {string} name Its heading.
   * @return {!Element}
   */
  function groupToggle(group, name) {
    const head = el("button", "omnia-section-head omnia-section-toggle");
    head.type = "button";
    head.appendChild(el("span", "omnia-section-name", name));
    head.appendChild(el("span", "omnia-section-chevron", "\u203A"));
    group.classList.add("omnia-section-collapsible");
    const show = function (open) {
      group.setAttribute("data-open", String(open));
      head.setAttribute("aria-expanded", String(open));
    };
    show(openGroups()[name] === true);
    head.addEventListener("click", function () {
      const open = group.getAttribute("data-open") !== "true";
      show(open);
      const stored = openGroups();
      stored[name] = open;
      try {
        window.localStorage.setItem(GROUP_OPEN_KEY, JSON.stringify(stored));
      } catch (e) {
        // Storage refused: the group still opens, only not remembered.
      }
    });
    return head;
  }

  /**
   * Render a row's line of help into `parent`: the help's first sentence, which Python cut
   * (form.HelpText); the whole explanation, when it says more, is behind the ⓘ after
   * the row's name (UI_DESIGN §4.3).
   *
   * A row's help says what the setting does, in a line; anything longer is for someone who
   * wants to know more, and printing all of it under every row turns a form into an essay —
   * which is what the first draft of this panel looked like.
   *
   * @param {!Element} parent The field row.
   * @param {string} help The row's line.
   */
  function appendHelp(parent, help) {
    if (String(help || "").trim()) {
      parent.appendChild(helpBlock(String(help).trim()));
    }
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
   * @return {{readers: !Object<string, function(): *>, shortcuts: !Object, views: !Object}} One
   *     reader per setting (a control that owns several settings registers each), the shortcut
   *     controls by key, and the view switches by key (05-views.js).
   */
  function buildForm(container, fields, nested) {
    // `views`: each view switch by its row's key (`linkViews`), to read and put back the view
    // on screen when the form is drawn again.
    const form = {readers: {}, shortcuts: {}, views: {}, container: container};
    const rows = {};
    // The numbers drawn on another row's line that a switch hides (`inline` with `requires`),
    // and the tick boxes drawn on a switch's row (`companion`).
    const switched = [];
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
      group = placeRow(container, built.node, field, group);
      built.inlines.forEach(function (inline) {
        switched.push(inline.field);
        rows[inline.field.key] = inline.row;
      });
    });
    linkRequires(fields.concat(switched), rows);
    linkViews(fields, rows, form);
    markDepths(fields, rows);
    frameSwitchGroups(fields, rows);
    toneFrames(container);
    // After the frames: a view's sub-tabs are drawn right under its switch's row, wherever
    // that row has gone.
    linkSubtabs(fields, rows);
    if (!nested) {
      // The form drawn here before, if any, went with its rows (one feature drawn again).
      forms = forms.filter(function (other) { return other.container !== container; });
      forms.push(form);
    }
    return form;
  }

  /**
   * Mark each frame in `container` with the tone of its level (`data-tone`, page.css): grey,
   * then white inside it, then grey again, at any depth, so frames of one level read alike and
   * a child stands apart from its parent. The level counts every frame around it, a form drawn
   * inside another's control included.
   * @param {!Element} container
   */
  function toneFrames(container) {
    const isFrame = function (node) {
      return !!node.classList && (node.classList.contains("omnia-section-nested") ||
        node.classList.contains("omnia-switch-frame"));
    };
    const frames = Array.prototype.slice.call(
      container.querySelectorAll(".omnia-section-nested")).concat(
      Array.prototype.slice.call(container.querySelectorAll(".omnia-switch-frame")));
    frames.forEach(function (frame) {
      let level = 0;
      for (let up = frame.parentNode; up; up = up.parentNode) {
        if (isFrame(up)) {
          level += 1;
        }
      }
      frame.setAttribute("data-tone", level % 2 ? "inner" : "outer");
    });
  }

  /** Forget every form drawn so far (the page is about to draw another in its place). */
  function dropForms() {
    forms = [];
  }

  /**
   * The key of the setting whose control has the focus in `container` ("" for none), to give
   * it back with `refocus` once the form is drawn again.
   * @param {!Element} container
   * @return {string}
   */
  function focusedKey(container) {
    const focused = document.activeElement;
    const row = focused && container.contains(focused) ? focused.closest("[data-key]") : null;
    return row ? row.getAttribute("data-key") || "" : "";
  }

  /**
   * Focus setting `key`'s control again in `container`, drawn anew ("" changes nothing).
   * @param {!Element} container
   * @param {string} key What `focusedKey` said before the redraw.
   */
  function refocus(container, key) {
    const row = Array.prototype.filter.call(container.querySelectorAll("[data-key]"),
      function (node) { return node.getAttribute("data-key") === key; })[0];
    const control = row && ["input", "select", "textarea", "button"].map(function (tag) {
      return row.querySelector(tag);
    }).filter(Boolean)[0];
    if (key && control) {
      control.focus();
    }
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
    if (openDropdown() && !inOpenDropdown(ev.target)) {
      closeOpenDropdown(true);
    }
  }, true);

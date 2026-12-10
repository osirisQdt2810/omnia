/**
 * @fileoverview Memory Stages' settings page (gui/reviewing/word_mastery/page.py).
 *
 * Drawn from `window.__MS`, what Python baked in (form.MemoryStagesForm.payload): the note
 * types Memory Stages manages and the settings every note type shares, in the learner's units.
 * Each note type is one block, asked for with `note_type` the first time it is shown: its
 * thresholds one line per kind (S and R side by side), its cue penalties, an Unlocking group
 * (its own Secure and notes-per-day lines, and the unlock settings every note type shares,
 * moved into whichever block is on screen), one row per card template (its answer field, its
 * options, its hint, its front and back swap lists, the template it opens after), its check line,
 * and its preview: a card template, a form and each side's pair chosen, then a random card of it
 * opened in Anki's own previewer, asked that way (`preview`). The check is asked for as the block
 * is changed (`checks`); a finding about one swap pair is shown under that pair, the rest at the
 * top of the block. A setting's name
 * opens its explanation in a panel of the page (`help`); the Terms button and the terms in an
 * explanation open guide pages (`guide-link`).
 *
 * It saves as it changes, like every other pane (gui/shell/kit/web/auto-save.js): a pick or a tick
 * at once, a number once the typing pauses. Each save sends the page's whole edit (`save`), so
 * a note type's thresholds and templates, one setup, are judged together: Python checks it,
 * keeps a setup that works (saying in the pane's callout what only looks wrong) and refuses one
 * that cannot work, which stays on screen and goes again with the next change. The settings
 * window's toast says what was saved and offers Undo, which has this page drawn anew from what
 * is stored (`omniaRestored` → `revert`).
 *
 * The page reports what the learner DID; whether that changes anything is Python's call.
 */
(function () {
  const P = window.__MS;
  const ui = P.ui;
  const root = document.getElementById("ms-page");

  /**
   * Post an op to Python through the shared sender (`omniaSend`, gui/shell/kit/web/bridge.js), which
   * waits for Anki's bridge.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("word_mastery", op, data, cb);
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  /**
   * A setting's name, as a link to its explanation.
   * @param {string} words
   * @param {string} key The setting key.
   * @return {!Element}
   */
  function helpLink(words, key) {
    const link = el("button", "ms-link", words + " ⓘ");  // i18n: keep (a symbol)
    link.type = "button";
    link.setAttribute("data-href", "setting:" + key);
    link.setAttribute("aria-label", words);
    return link;
  }

  /**
   * A drop-down of `options` ([{value, label}]) set to `value`; a stored value it lacks is
   * kept as its own entry, so it is never silently replaced.
   */
  function select(options, value, label, onChange) {
    const box = el("select", "ms-select");
    box.setAttribute("aria-label", label);
    const known = options.slice();
    if (value && !known.some(function (o) { return o.value === value; })) {
      known.push({value: value, label: value + ui.stale_suffix});
    }
    known.forEach(function (entry) {
      const option = el("option", null, entry.label);
      option.value = entry.value;
      box.appendChild(option);
    });
    box.value = value || "";
    box.addEventListener("change", function () { onChange(box.value); });
    return box;
  }

  /** A number box in the learner's units, holding the last number typed (clamped). */
  function numberBox(row, onChange) {
    const box = el("input", "ms-number");
    box.type = "number";
    box.min = String(row.min);
    box.max = String(row.max);
    box.step = "1";
    box.value = String(row.value);
    box.setAttribute("aria-label", row.label);
    let held = row.value;
    function read() {
      const value = parseFloat(box.value);
      if (!isNaN(value)) {
        const scale = Math.pow(10, row.decimals);
        held = Math.round(Math.min(row.max, Math.max(row.min, value)) * scale) / scale;
      }
      return held;
    }
    box.addEventListener("input", function () { onChange(read(), false); });
    box.addEventListener("blur", function () {
      box.value = String(read());
      onChange(read(), true);
    });
    return {node: box, read: read};
  }

  /** One labelled line: a setting's name, then its control(s). */
  function line(label, controls) {
    const row = el("div", "ms-row");
    row.appendChild(label);
    const box = el("span", "ms-control");
    controls.forEach(function (c) { box.appendChild(c); });
    row.appendChild(box);
    return row;
  }

  // --- the page's frame ------------------------------------------------------------------
  const head = el("header", "ms-head");
  const titles = el("div", "ms-titles");
  titles.appendChild(el("h1", "ms-title", ui.heading));
  titles.appendChild(el("p", "ms-intro", ui.intro));
  // How a save went, in a window of its own; in the settings window its toast and callout say it.
  const status = el("p", "ms-status");
  status.setAttribute("role", "status");
  status.hidden = true;
  titles.appendChild(status);
  head.appendChild(titles);
  const termsButton = el("button", "ms-btn", ui.terms_button);
  termsButton.type = "button";
  termsButton.addEventListener("click", function () { openTerm(P.terms.page); });
  head.appendChild(termsButton);
  root.appendChild(head);

  const types = el("section", "ms-types");
  const listCard = el("div", "ms-card ms-list-card");
  types.appendChild(listCard);
  const editorArea = el("div", "ms-editor-area");
  types.appendChild(editorArea);
  root.appendChild(types);

  // --- the note types --------------------------------------------------------------------
  // Each note type opened so far: its block (built once, kept while the page lives).
  const editors = {};
  // The unlock settings every note type shares (hold back, unlocked first): drawn once, and
  // moved into the Unlocking group of the block on screen.
  const sharedUnlock = el("div", "ms-shared-rows");
  const noteTypes = noteTypeList({
    collection: P.noteTypes.collection,
    chosen: P.noteTypes.chosen,
    missing: P.noteTypes.missing,
    texts: {
      title: ui.note_types, search: ui.note_types_search, add: ui.note_types_add,
      empty: ui.note_types_empty, remove: ui.note_types_remove,
      missingSuffix: ui.missing_suffix, missingTip: ui.note_types_missing_tip,
      hint: ui.note_types_hint,
    },
    onSelect: showEditor,
    onChange: function () { saver.now(); },
  });
  listCard.appendChild(noteTypes.node);

  /**
   * Show `name`'s block (asking Python for it the first time), or say none is selected.
   * @param {?string} name
   */
  function showEditor(name) {
    editorArea.textContent = "";
    if (!name) {
      editorArea.appendChild(el("p", "ms-empty", ui.no_note_type));
      return;
    }
    if (editors[name]) {
      attach(editors[name]);
      return;
    }
    send("note_type", {name: name}, function (data) {
      if (!data || !data.templates || editors[name]) { return; }
      editors[name] = buildEditor(data);
      if (noteTypes.selected() === name) {
        editorArea.textContent = "";
        attach(editors[name]);
      }
    });
  }

  /**
   * Put a note type's block on screen; its selected tab is scrolled into view only then (a
   * block not yet on the page has no layout to scroll or measure).
   * @param {!Object} editor
   */
  function attach(editor) {
    editor.globalSlot.appendChild(sharedUnlock);
    editorArea.appendChild(editor.node);
    editor.shown();
  }

  // Each tab and its panel name each other by id; the count keeps every id on the page unique.
  let tabIds = 0;

  // The card template on screen, per note type: kept across its block's redraws and handed
  // back after an Undo or a language switch draws the page anew.
  const chosenTabs = Object.assign({}, P.tabs || {});

  // --- one note type's block -------------------------------------------------------------
  /**
   * @param {!Object} data What Python sent (form.MemoryStagesForm.note_type).
   * @return {!Object} {node, state, initial, drawChecks, saved}
   */
  function buildEditor(data) {
    const state = {thresholds: {}, penalties: {}, templates: {}};
    // The check's findings about one swap pair, and each pair list's drawing of them.
    let pairFindings = [];
    const pairDrawers = {};
    const node = el("div", "ms-card ms-editor");
    const top = el("div", "ms-editor-head");
    top.appendChild(el("h2", "ms-card-title", data.name));
    const checks = el("ul", "ms-checks");
    checks.setAttribute("aria-label", ui.checks_title);
    top.appendChild(checks);
    node.appendChild(top);

    const fieldOptions = [{value: "", label: ui.field_none}].concat(
      data.fields.map(function (f) { return {value: f, label: f}; }));
    const names = data.templates.map(function (t) { return t.name; });

    // Shared thresholds, one line per kind; the cue penalties folded under them; then the
    // Unlocking group, where the unlock settings every note type shares are moved in.
    const shared = el("div", "ms-section");
    const unlocking = el("div", "ms-group");
    unlocking.appendChild(el("h3", "ms-group-title", ui.group_unlocking));
    const rowsByKey = {};
    data.thresholds.forEach(function (row) {
      rowsByKey[row.key] = row;
      state.thresholds[row.key] = row.value;
    });
    P.lines.forEach(function (spec) {
      const controls = [];
      spec.parts.forEach(function (part, i) {
        const row = rowsByKey[part.key];
        if (!row) { return; }
        if (i > 0) { controls.push(el("span", "ms-sep", "·")); }  // i18n: keep (a separator)
        // The line's name explains its first number; each later one's words explain it.
        if (part.prefix && i > 0) {
          const link = el("button", "ms-link ms-prefix", part.prefix);
          link.type = "button";
          link.setAttribute("data-href", "setting:" + part.key);
          link.setAttribute("aria-label", rowsByKey[part.key].label);
          controls.push(link);
        } else if (part.prefix) {
          controls.push(el("span", "ms-prefix", part.prefix));
        }
        const box = numberBox(row, function (value, now) {
          state.thresholds[row.key] = value;
          edited(now);
        });
        controls.push(box.node, el("span", "ms-suffix", row.suffix.trim()));
      });
      const first = spec.parts[0].key;
      const label = helpLink(spec.label, first);
      const node = line(label, controls);
      const target = spec.group === "unlocking" ? unlocking : shared;
      target.appendChild(node);
      if (spec.hint) { target.appendChild(el("p", "ms-hint ms-line-hint", spec.hint)); }
    });
    // The unlock settings every note type shares go here while this block is on screen.
    const globalSlot = el("div", "ms-global-slot");
    unlocking.appendChild(globalSlot);
    const penalties = el("details", "ms-penalties");
    const penaltiesTitle = el("summary", null);
    penaltiesTitle.appendChild(helpLink(t("Cue penalties", "Phạt cue"), "cue_penalties"));
    penalties.appendChild(penaltiesTitle);
    data.penalties.forEach(function (row) {
      state.penalties[row.key] = row.value;
      const box = numberBox({key: row.key, label: row.label, value: row.value, min: 0, max: 100,
        decimals: 1}, function (value, now) {
        state.penalties[row.key] = value;
        edited(now);
      });
      penalties.appendChild(line(el("span", "ms-label", row.label),
        [box.node, el("span", "ms-suffix", "%")]));  // i18n: keep (a unit)
    });
    shared.appendChild(penalties);
    node.appendChild(shared);
    node.appendChild(unlocking);

    // The card templates: one tab each (its name and a status icon), the selected tab's status
    // in words with its Preview button, and the selected template's settings in groups.
    const templatesArea = el("div", "ms-templates");
    if (!data.templates.length) {
      templatesArea.appendChild(el("p", "ms-empty", ui.no_templates));
    }
    const strip = el("div", "ms-tabs");
    const scroller = el("div", "ms-tabs-scroll");
    scroller.setAttribute("role", "tablist");
    scroller.setAttribute("aria-label", ui.templates_title);
    strip.appendChild(scroller);
    const tabHead = el("div", "ms-tab-head");
    const tabStatus = el("p", "ms-tab-status");
    const previewButton = el("button", "ms-btn ms-journey-open", ui.preview);
    previewButton.type = "button";
    previewButton.title = ui.preview_tip;
    tabHead.appendChild(tabStatus);
    tabHead.appendChild(previewButton);
    const said = el("p", "ms-journey-said");
    said.setAttribute("role", "status");
    said.hidden = true;
    if (data.templates.length) {
      templatesArea.appendChild(strip);
      templatesArea.appendChild(tabHead);
      templatesArea.appendChild(said);
    }
    const tabs = {};
    const panels = {};
    const counts = {};
    let blocked = {};
    let selected = null;

    data.templates.forEach(function (template) {
      const values = JSON.parse(JSON.stringify(template.values));
      state.templates[template.name] = values;
      counts[template.name] = template.cards || [0, 0];
      const tab = el("button", "ms-tab-chip");
      tab.type = "button";
      tab.setAttribute("role", "tab");
      tabIds += 1;
      tab.id = "ms-tab-" + tabIds;
      tab.appendChild(el("span", "ms-tab-icon"));
      tab.appendChild(el("span", "ms-template-name",
        template.stale ? template.name + ui.stale_suffix : template.name));
      tab.appendChild(el("span", "ms-tab-count"));
      const alert = el("span", "ms-tab-alert");
      alert.hidden = true;
      tab.appendChild(alert);
      tab.addEventListener("click", function () { selectTab(template.name); });
      tabs[template.name] = tab;
      scroller.appendChild(tab);
      const panel = el("div", "ms-template");
      panel.setAttribute("role", "tabpanel");
      panel.id = "ms-tabpanel-" + tabIds;
      panel.setAttribute("aria-labelledby", tab.id);
      tab.setAttribute("aria-controls", panel.id);
      panel.hidden = true;
      panels[template.name] = panel;
      templatesArea.appendChild(panel);

      function set(key, value) {
        values[key] = value;
        edited(true);
      }

      /**
       * A titled group of the template's settings, its rows indented under its title.
       * @param {string} title
       * @param {string=} cls
       * @return {{node: !Element, body: !Element}}
       */
      function group(title, cls) {
        const node = el("section", "ms-tgroup" + (cls ? " " + cls : ""));
        node.appendChild(el("h4", "ms-tgroup-title", title));
        const body = el("div", "ms-tgroup-body");
        node.appendChild(body);
        return {node: node, body: body};
      }

      /**
       * The swaps at the type level: the share, then the front's and the back's pair lists.
       * @return {!Element}
       */
      function swapsGroup() {
        const box = group(ui.swaps_title, "ms-swaps");
        const share = numberBox({key: "swap_share", label: ui.share, value: values.swap_share,
          min: 0, max: 100, decimals: 0}, function (v, now) {
          values.swap_share = v;
          edited(now);
        });
        box.body.appendChild(line(helpLink(t("Swap share", "Tỉ lệ đổi"), "swap_share"), [
          share.node, el("span", "ms-suffix", "%"),  // i18n: keep (a unit)
          el("span", "ms-note", ui.swaps_note),
        ]));
        const extra = [];
        if (values.answer_field) {
          const mask = el("input", "ms-check");
          mask.type = "checkbox";
          mask.checked = !!values.swap_mask;
          mask.setAttribute("aria-label", ui.mask);
          mask.addEventListener("change", function () { set("swap_mask", mask.checked); });
          const maskLabel = el("label", "ms-mask");
          maskLabel.appendChild(mask);
          maskLabel.appendChild(el("span", null, ui.mask));
          extra.push(maskLabel);
        }
        box.body.appendChild(pairList("front_swaps", t("Front: ask from", "Mặt trước: hỏi từ"),
          template.swaps.front, extra));
        box.body.appendChild(pairList("back_audio_swaps",
          t("Back: play audio", "Mặt sau: phát audio"), template.swaps.back, []));
        return box.node;
      }

      /**
       * One side's pairs: `[from ▾] → [to ▾] ✕` per pair, and "+ Add". The pickers offer only
       * what Python found valid for the side (`choices`, {from: [to]}), never the answer field.
       * @param {string} key The list's key in the template's values.
       * @param {string} words Its name.
       * @param {!Object<string, !Array<string>>} choices
       * @param {!Array<!Element>} extra Controls beside the name.
       * @return {!Element}
       */
      function pairList(key, words, choices, extra) {
        const wrap = el("div", "ms-pairs");
        const add = el("button", "ms-btn ms-add", ui.add_pair);
        add.type = "button";
        wrap.appendChild(line(helpLink(words, key), extra.concat([add])));
        const list = el("div", "ms-pair-list");
        wrap.appendChild(list);
        const pairs = values[key];
        function usable(name) { return name !== values.answer_field; }
        function options(names, value) {
          const out = [{value: "", label: ui.field_none}].concat(names.filter(usable)
            .map(function (n) { return {value: n, label: n}; }));
          if (value && data.fields.indexOf(value) >= 0 &&
              !out.some(function (o) { return o.value === value; })) {
            out.push({value: value, label: value});
          }
          return out;
        }
        // Under each pair, what the check found about it.
        let slots = [];
        function drawFindings() {
          slots.forEach(function (slot) {
            slot.node.textContent = "";
            pairFindings.forEach(function (item) {
              const p = item.pair;
              if (p.template === template.name && p.side === key && p.from === slot.pair.from &&
                  p.to === slot.pair.to) {
                slot.node.appendChild(el("li", item.blocks ? "ms-block" : "ms-warn", item.text));
              }
            });
            slot.node.hidden = !slot.node.children.length;
          });
        }
        pairDrawers[template.name + "\u001f" + key] = drawFindings;
        function draw() {
          list.textContent = "";
          slots = [];
          if (!pairs.length) { list.appendChild(el("p", "ms-empty ms-pairs-empty", ui.no_pairs)); }
          pairs.forEach(function (pair, i) {
            const row = el("div", "ms-pair");
            row.appendChild(select(options(Object.keys(choices), pair.from), pair.from, words,
              function (v) {
                pair.from = v;
                if ((choices[v] || []).indexOf(pair.to) < 0) { pair.to = ""; }
                draw();
                edited(true);
              }));
            row.appendChild(el("span", "ms-arrow", "→"));  // i18n: keep (an arrow)
            row.appendChild(select(options(choices[pair.from] || [], pair.to), pair.to, words,
              function (v) {
                pair.to = v;
                edited(true);
              }));
            const drop = el("button", "ms-btn ms-remove", "✕");  // i18n: keep (a symbol)
            drop.type = "button";
            drop.title = ui.remove_pair;
            drop.setAttribute("aria-label", ui.remove_pair);
            drop.addEventListener("click", function () {
              pairs.splice(i, 1);
              draw();
              edited(true);
            });
            row.appendChild(drop);
            list.appendChild(row);
            const found = el("ul", "ms-checks ms-pair-checks");
            list.appendChild(found);
            slots.push({pair: pair, node: found});
          });
          drawFindings();
        }
        add.disabled = !Object.keys(choices).some(usable);
        add.addEventListener("click", function () {
          pairs.push({from: "", to: ""});
          draw();
        });
        draw();
        return wrap;
      }

      // Asking; Swaps at the Type level; Unlocking; Advanced (collapsed), each a titled group.
      function drawPanel() {
        panel.textContent = "";
        const asking = group(ui.group_asking);
        asking.body.appendChild(line(helpLink(t("Answer field", "Field câu trả lời"),
          "answer_field"), [
          select(fieldOptions, values.answer_field, template.name, function (v) {
            values.answer_field = v;
            drawPanel();
            edited(true);
          }),
        ]));
        if (values.answer_field) {
          const choices = [{value: "", label: ui.choices_auto}].concat(fieldOptions.slice(1));
          asking.body.appendChild(line(helpLink(t("Choices from", "Lựa chọn lấy từ"),
            "choices_field"), [
            select(choices, values.choices_field, template.name,
              function (v) { set("choices_field", v); }),
          ]));
          asking.body.appendChild(line(helpLink(t("Hint", "Gợi ý"), "cue_style"), [
            select(P.styles, values.cue_style, template.name,
              function (v) { set("cue_style", v); }),
          ]));
        }
        panel.appendChild(asking.node);
        panel.appendChild(swapsGroup());
        const unlocking = group(ui.group_unlocking);
        const after = [{value: "", label: "(" + ui.always_open.replace(/^●\s*/, "") + ")"}]
          .concat(names.filter(function (n) { return n !== template.name; })
            .map(function (n) { return {value: n, label: n}; }));
        unlocking.body.appendChild(line(helpLink(t("Opens after", "Mở sau"), "unlocks_after"), [
          select(after, values.unlocks_after, template.name, function (v) {
            values.unlocks_after = v;
            drawStatus();
            edited(true);
          }),
        ]));
        panel.appendChild(unlocking.node);
        if (values.answer_field) {
          const advanced = el("details", "ms-tgroup ms-advanced");
          advanced.appendChild(el("summary", "ms-tgroup-title", ui.advanced));
          const body = el("div", "ms-tgroup-body");
          body.appendChild(line(helpLink(t("Group options by", "Nhóm lựa chọn theo"),
            "group_field"), [select(fieldOptions, values.group_field, template.name,
            function (v) { set("group_field", v); })]));
          body.appendChild(line(helpLink(t("Keep options apart by", "Tách lựa chọn theo"),
            "distinct_field"), [select(fieldOptions, values.distinct_field, template.name,
            function (v) { set("distinct_field", v); })]));
          advanced.appendChild(body);
          panel.appendChild(advanced);
        }
      }
      drawPanel();
    });
    node.appendChild(templatesArea);

    /**
     * A template's status: always open (●), open in some notes (🔓, with how many), or waiting
     * for the template it opens after (🔒). Its icon on its tab, the whole sentence in the
     * tab's tooltip and, for the selected tab, on the line under the strip.
     * @param {string} name
     * @return {{icon: string, count: string, words: string}}
     */
    function statusOf(name) {
      const after = state.templates[name].unlocks_after;
      if (!after) { return {icon: "●", count: "", words: ui.status_open}; }  // i18n: keep
      const open = counts[name][0];
      const all = counts[name][1];
      const words = ui.status_waits.replace("{template}", after);
      if (!open) { return {icon: "🔒", count: "", words: words}; }  // i18n: keep (a symbol)
      return {
        icon: "🔓",  // i18n: keep (a symbol)
        count: open + "/" + all,  // i18n: keep (a count)
        words: words + " · " + ui.status_open_count.replace("{open}", open)
          .replace("{total}", all),
      };
    }

    /**
     * The chain the template is in, first to last ("word2mean → mean2word → wordweb"), or ""
     * when it is in none: back through what it opens after, on through what opens after it.
     * @param {string} name
     * @return {string}
     */
    function chain(name) {
      const seen = [name];
      for (let at = state.templates[name].unlocks_after; at && state.templates[at] &&
          seen.indexOf(at) < 0; at = state.templates[at].unlocks_after) {
        seen.unshift(at);
      }
      for (let at = name; ;) {
        const next = names.filter(function (n) {
          return state.templates[n].unlocks_after === at && seen.indexOf(n) < 0;
        })[0];
        if (!next) { break; }
        seen.push(next);
        at = next;
      }
      return seen.length > 1 ? seen.join(" → ") : "";  // i18n: keep (an arrow)
    }

    function drawStatus() {
      names.forEach(function (name) {
        const shown = statusOf(name);
        const tab = tabs[name];
        const icon = tab.querySelector(".ms-tab-icon");
        icon.textContent = shown.icon;
        icon.className = "ms-tab-icon" + (shown.icon === "●" ? "" : " ms-tab-icon--gated");
        tab.querySelector(".ms-tab-count").textContent = shown.count;
        tab.title = name + " — " + shown.words;  // i18n: keep (a name and its status)
        tab.querySelector(".ms-tab-alert").hidden = !blocked[name];
      });
      tabStatus.textContent = "";
      if (!selected) { return; }
      tabStatus.appendChild(el("span", "ms-tab-said", statusOf(selected).words));
      const links = chain(selected);
      if (links) { tabStatus.appendChild(el("span", "ms-tab-chain", links)); }
    }

    /** Show `name`'s settings, its tab selected (remembered for this note type). */
    function selectTab(name) {
      if (!tabs[name]) { return; }
      selected = name;
      chosenTabs[data.name] = name;
      names.forEach(function (n) {
        tabs[n].setAttribute("aria-selected", String(n === name));
        tabs[n].tabIndex = n === name ? 0 : -1;
        panels[n].hidden = n !== name;
      });
      reveal();
      said.hidden = true;
      drawStatus();
    }

    /** Scroll the selected tab into the strip's view, and fade the edges with more beyond. */
    function reveal() {
      if (selected && tabs[selected].scrollIntoView) {
        tabs[selected].scrollIntoView({block: "nearest", inline: "nearest"});
      }
      drawFades();
    }

    // The strip scrolls sideways when its tabs do not fit; an edge with more beyond it fades.
    function drawFades() {
      const left = scroller.scrollLeft > 1;
      const right = scroller.scrollLeft + scroller.clientWidth < scroller.scrollWidth - 1;
      strip.classList.toggle("ms-fade-left", left);
      strip.classList.toggle("ms-fade-right", right);
    }
    scroller.addEventListener("scroll", drawFades);
    window.addEventListener("resize", drawFades);
    scroller.addEventListener("keydown", function (ev) {
      const step = {ArrowRight: 1, ArrowLeft: -1}[ev.key];
      if (!step || !selected) { return; }
      ev.preventDefault();
      const next = names[(names.indexOf(selected) + step + names.length) % names.length];
      selectTab(next);
      if (tabs[next].focus) { tabs[next].focus(); }
    });

    // Preview: the selected template's journey, over the window, on the block's current edit.
    previewButton.addEventListener("click", function () {
      said.hidden = true;
      send("journey", {name: data.name, template: selected, state: state}, function (out) {
        if (out && out.error) {
          said.textContent = out.error;
          said.hidden = false;
        }
      });
    });

    if (names.length) {
      selectTab(names.indexOf(chosenTabs[data.name]) >= 0 ? chosenTabs[data.name] : names[0]);
    }

    /**
     * The check: a finding about one swap pair under that pair, the rest at the top; a tab
     * whose setup has a blocking finding is marked.
     * @param {!Array<{text: string, blocks: boolean, pair: ?Object, template: string}>} found
     */
    function drawChecks(found) {
      checks.textContent = "";
      pairFindings = found.filter(function (item) { return !!item.pair; });
      Object.keys(pairDrawers).forEach(function (key) { pairDrawers[key](); });
      blocked = {};
      found.forEach(function (item) {
        const name = item.template || (item.pair && item.pair.template);
        if (item.blocks && name) { blocked[name] = true; }
      });
      if (!found.length) {
        checks.appendChild(el("li", "ms-ok", ui.checks_none));
      }
      found.forEach(function (item) {
        if (!item.pair) {
          checks.appendChild(el("li", item.blocks ? "ms-block" : "ms-warn", item.text));
        }
      });
      if (names.length) { drawStatus(); }
    }
    drawChecks(data.checks || []);

    const editor = {node: node, state: state, initial: JSON.stringify(state),
      drawChecks: drawChecks, timer: null, saved: false, globalSlot: globalSlot,
      select: selectTab, shown: reveal};
    function edited(now) {
      if (now) { saver.now(); } else { saver.later(); }
      window.clearTimeout(editor.timer);
      editor.timer = window.setTimeout(function () {
        send("checks", {name: data.name, state: state}, function (found) {
          if (Array.isArray(found)) { drawChecks(found); }
        });
      }, 250);
    }
    return editor;
  }

  // --- the settings every note type shares -------------------------------------------------
  // Those of the Unlocking group (`group` "unlocking") go into the block on screen, marked as
  // shared; the rest stay in a card of their own below the note types.
  const globalCard = el("section", "ms-card ms-global");
  const readers = {};
  P.global.forEach(function (row) {
    const shared = row.group === "unlocking";
    const label = helpLink(row.label, row.key);
    let controls;
    if (row.unit === "switch") {
      const box = el("input", "ms-check");
      box.type = "checkbox";
      box.checked = !!row.value;
      box.setAttribute("aria-label", row.label);
      box.addEventListener("change", function () { saver.now(); });
      readers[row.key] = function () { return box.checked; };
      controls = [box];
    } else {
      const box = numberBox(row, function (_value, now) {
        if (now) { saver.flush(); } else { saver.later(); }
      });
      readers[row.key] = box.read;
      controls = [box.node, el("span", "ms-suffix", row.suffix.trim())];
    }
    if (shared) {
      const name = el("span", "ms-label-group");
      name.appendChild(label);
      name.appendChild(el("span", "ms-shared-tag", ui.all_note_types));
      sharedUnlock.appendChild(line(name, controls));
    } else {
      globalCard.appendChild(line(label, controls));
    }
  });
  root.appendChild(globalCard);

  function readGlobal() {
    const values = {};
    Object.keys(readers).forEach(function (key) { values[key] = readers[key](); });
    return values;
  }

  // --- the explanations ------------------------------------------------------------------
  const help = el("aside", "ms-help");
  help.hidden = true;
  help.setAttribute("aria-label", ui.help_window);
  const helpBar = el("div", "ms-help-bar");
  const helpBack = el("button", "ms-btn", "← " + ui.back);  // i18n: keep (an arrow)
  helpBack.type = "button";
  const helpClose = el("button", "ms-btn ms-help-close", "×");  // i18n: keep (a symbol)
  helpClose.type = "button";
  helpClose.setAttribute("aria-label", t("Close", "Đóng"));
  helpBar.appendChild(helpBack);
  helpBar.appendChild(helpClose);
  const helpBody = el("div", "ms-md ms-help-body");
  help.appendChild(helpBar);
  help.appendChild(helpBody);
  root.appendChild(help);
  const history = [];

  function openHelp(target) {
    const last = history[history.length - 1];
    if (last !== target) { history.push(target); }
    drawHelp();
  }

  /**
   * The value a setting shows now: the open note type's block for its own numbers, else the
   * settings every note type shares.
   * @param {string} target The setting key.
   * @return {*}
   */
  function shownFor(target) {
    const editor = editors[noteTypes.selected()];
    if (editor && target in editor.state.thresholds) { return editor.state.thresholds[target]; }
    return readers[target] ? readers[target]() : null;
  }

  function drawHelp() {
    const target = history[history.length - 1];
    send("help", {kind: "setting", target: target, shown: shownFor(target)},
      function (res) {
        if (!res || !res.html) { return; }
        // Python drew it from the explanation's Markdown, every word escaped.
        helpBody.innerHTML = res.html;
        helpBack.disabled = history.length < 2;
        help.hidden = false;
        helpBody.scrollTop = 0;
      });
  }

  helpBack.addEventListener("click", function () {
    if (history.length > 1) {
      history.pop();
      drawHelp();
    }
  });
  helpClose.addEventListener("click", function () { help.hidden = true; });

  /** Open the guide page `href` points at: Python opens it in the guide viewer. */
  function openTerm(href) {
    send("guide-link", {href: href}, null);
  }

  // A link to an explanation, wherever it is: a setting's name, a term in a text.
  document.addEventListener("click", function (ev) {
    const target = ev.target && ev.target.closest ? ev.target : null;
    const link = target ? target.closest(".ms-link") || target.closest(".omnia-guide-link") : null;
    if (!link || link.disabled) { return; }
    ev.preventDefault();
    const href = link.getAttribute("data-href") || "";
    if (href.indexOf("setting:") === 0) {
      openHelp(href.slice("setting:".length));
    } else if (href) {
      openTerm(href);
    }
  });

  // --- saving ----------------------------------------------------------------------------
  /**
   * What the learner did, as each save sends it. A note type's block goes with it while it
   * differs from what it opened on, and for good once a save kept it.
   * @return {!Object}
   */
  function edit() {
    const opened = {};
    Object.keys(editors).forEach(function (name) {
      const editor = editors[name];
      if (editor.saved || JSON.stringify(editor.state) !== editor.initial) {
        opened[name] = editor.state;
      }
    });
    return {chosen: noteTypes.ordered(), global: readGlobal(), noteTypes: opened};
  }

  // Each global setting's name, for the toast.
  const labels = {};
  P.global.forEach(function (row) { labels[row.key] = row.label; });

  /** What the toast says a save changed: one name when it was one thing, else "Saved". */
  function summary(before, after) {
    const changed = [];
    Object.keys(after.global).forEach(function (key) {
      if (before.global[key] !== after.global[key]) { changed.push(labels[key]); }
    });
    after.chosen.concat(before.chosen).forEach(function (name) {
      const moved = (before.chosen.indexOf(name) < 0) !== (after.chosen.indexOf(name) < 0);
      if (moved && changed.indexOf(name) < 0) { changed.push(name); }
    });
    Object.keys(after.noteTypes).forEach(function (name) {
      const was = name in before.noteTypes ?
        JSON.stringify(before.noteTypes[name]) : editors[name].initial;
      if (was !== JSON.stringify(after.noteTypes[name]) && changed.indexOf(name) < 0) {
        changed.push(name);
      }
    });
    return changed.length === 1 ?
      t("{setting} — saved", "{setting} — đã lưu", {setting: changed[0]}) :
      t("Saved", "Đã lưu");
  }

  const saver = omniaAutoSave({
    read: function () { return JSON.parse(JSON.stringify(edit())); },
    send: function (data, done) {
      send("save", {edit: data}, function (answer) {
        if (answer && answer.saved) {
          Object.keys(data.noteTypes).forEach(function (name) { editors[name].saved = true; });
        }
        done(answer);
      });
    },
    summary: summary,
    status: status,
  });

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key).toLowerCase() === "s") {
      ev.preventDefault();
      saver.flush();
    } else if (ev.key === "Escape" && !help.hidden) {
      help.hidden = true;
    }
  });

  // Drawn anew after an Undo: on the note type that was on screen (P.shown), the first one only
  // when it is no longer in the list.
  const listed = noteTypes.ordered();
  noteTypes.select(listed.indexOf(P.shown) >= 0 ? P.shown : (listed.length ? listed[0] : null));
  // The settings window's Note types button (this feature keeps its note types here, ADR-090):
  // the list is brought into view, its search box ready to add one.
  window.omniaOpenNoteTypes = function () {
    if (listCard.scrollIntoView) { listCard.scrollIntoView({block: "start", behavior: "smooth"}); }
    const search = listCard.querySelector("input");
    if (search && search.focus) { search.focus(); }
  };
  // Asked by the settings window before it closes or switches the language: what still waits
  // to be saved is saved, then `then` runs.
  window.omniaFlush = saver.flush;
  // The settings window's Undo put back what a save of this page replaced: drawn anew from what
  // is stored, on the note type on screen.
  window.omniaRestored = function () {
    send("revert", {note_type: noteTypes.selected() || "", tabs: chosenTabs}, null);
  };
  // A language switch draws the page anew: each note type's card template on screen is kept.
  window.omniaPlace = function () { return {tabs: chosenTabs}; };
  window.omniaRestorePlace = function (place) {
    if (!place || !place.tabs) { return; }
    Object.assign(chosenTabs, place.tabs);
    Object.keys(editors).forEach(function (name) { editors[name].select(chosenTabs[name]); });
  };
})();

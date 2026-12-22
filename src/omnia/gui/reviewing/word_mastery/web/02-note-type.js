
  /*
   * Memory Stages' settings page, part 2 of 5 (a middle piece of the IIFE): one note type's block.
   *
   * Its thresholds in a folding group (one line per kind, S and R side by side, the cue score
   * penalties folded under them), its Unlocking group (its own Secure and notes-per-day lines,
   * its card order: what each card template opens after, and the unlock settings every note
   * type shares, moved into whichever block is on screen), one tab per card template (its
   * panel: part 3), the check line, and the card template's journey preview. The check is asked
   * for as the block is changed (`checks`); a finding about one swap pair is shown under that
   * pair, the rest at the top of the block. "Copy this setup to…" copies the block's stored
   * setup onto another note type of the collection (`copy`, after what waits to be saved is
   * saved); one managed already is replaced only after "Replace?", and the page is drawn anew on
   * the note type copied to.
   */

  /**
   * "Copy this setup to…": a pick of the collection's other note types, and the question asked
   * when the one picked is managed already.
   * @param {string} name The note type of the block.
   * @return {!Element}
   */
  function copyControl(name) {
    const box = el("div", "ms-copy");
    const others = (P.noteTypes.collection || []).filter(function (n) { return n !== name; });
    const ask = el("div", "ms-copy-ask");
    ask.setAttribute("role", "alert");
    ask.hidden = true;
    const pick = select(
      [{value: "", label: t("Copy this setup to…", "Sao chép thiết lập này sang…")}].concat(
        others.map(function (n) { return {value: n, label: n}; })),
      "", t("Copy this setup to", "Sao chép thiết lập này sang"),
      function (target) { if (target) { copy(target, false); } }
    );
    box.appendChild(pick);
    box.appendChild(ask);

    /**
     * @param {string} target
     * @param {boolean} replace The learner said Replace.
     */
    function copy(target, replace) {
      ask.hidden = true;
      saver.flush(function (kept) {
        // A change the save refused is still on screen, and said: copying the stored setup
        // now would quietly drop it when the page is drawn on the target.
        if (!kept) {
          pick.value = "";
          return;
        }
        send("copy", {from: name, to: target, replace: replace}, function (res) {
          pick.value = "";
          const host = window.omniaHost;
          if (!res) { return; }
          if (res.error) {
            if (host) { host.refused(res.error); } else { say(res.error); }
            return;
          }
          if (res.exists) {
            question(target);
            return;
          }
          const done = t("Memory Stages setup copied to {name}",
            "Đã sao chép thiết lập Memory Stages sang {name}", {name: res.copied});
          if (host) { host.saved(done, res.warning || ""); }
          // A window of its own says it in its status line, once drawn on the target.
          const notice = host ? "" : [done, res.warning || ""].filter(Boolean).join(" · ");
          send("revert", {note_type: target, tabs: chosenTabs, notice: notice}, null);
        });
      });
    }

    /** @param {string} target A note type managed already: replace its setup? */
    function question(target) {
      ask.textContent = "";
      ask.appendChild(el("span", "ms-copy-question", t(
        "{name} already has its own Memory Stages setup. Replace it?",
        "{name} đã có thiết lập Memory Stages riêng. Thay thế nó?", {name: target})));
      const yes = el("button", "ms-btn ms-copy-replace", t("Replace", "Thay thế"));
      yes.type = "button";
      yes.addEventListener("click", function () { copy(target, true); });
      const no = el("button", "ms-btn ms-copy-cancel", t("Cancel", "Hủy"));
      no.type = "button";
      no.addEventListener("click", function () { ask.hidden = true; });
      ask.appendChild(yes);
      ask.appendChild(no);
      ask.hidden = false;
    }

    /** @param {string} words Said in the block when no settings window is around it. */
    function say(words) {
      ask.textContent = words;
      ask.hidden = false;
    }

    return box;
  }

  /**
   * @param {!Object} data What Python sent (form.MemoryStagesForm.note_type).
   * @return {!Object} {node, state, initial, drawChecks, saved, globalSlot, select, shown}
   */
  function buildEditor(data) {
    const state = {thresholds: {}, penalties: {}, templates: {}};
    // Who follows the thresholds as they are edited (a template's swaps linked to Type).
    const onThresholds = [];
    // The check's findings about one swap pair, and each pair list's drawing of them.
    const findings = {pairs: []};
    const pairDrawers = {};
    const node = el("div", "ms-card ms-editor");
    const top = el("div", "ms-editor-head");
    top.appendChild(el("h2", "ms-card-title", data.name));
    top.appendChild(copyControl(data.name));
    const checks = el("ul", "ms-checks");
    checks.setAttribute("aria-label", ui.checks_title);
    top.appendChild(checks);
    node.appendChild(top);

    const fieldOptions = [{value: "", label: ui.field_none}].concat(
      data.fields.map(function (f) { return {value: f, label: f}; }));
    const names = data.templates.map(function (t) { return t.name; });

    // When each form is asked: one line per kind; the cue score penalties folded under them.
    const forms = group(data.name + "\u001fforms", ui.group_forms_asked);
    const unlocking = group(data.name + "\u001funlocking", ui.group_unlocking);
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
          controls.push(prefixLink(part.prefix, part.key, rowsByKey[part.key].label));
        } else if (part.prefix) {
          controls.push(el("span", "ms-prefix", part.prefix));
        }
        const box = numberBox(row, function (value, now) {
          state.thresholds[row.key] = value;
          onThresholds.forEach(function (listen) { listen(); });
          edited(now);
        });
        controls.push(box.node, el("span", "ms-suffix", row.suffix.trim()));
      });
      const first = spec.parts[0].key;
      const target = spec.group === "unlocking" ? unlocking.body : forms.body;
      target.appendChild(line(helpLink(spec.label, first), controls));
      if (spec.hint) { target.appendChild(el("p", "ms-hint ms-line-hint", spec.hint)); }
    });
    // The group is the setting: its ⓘ on the title, its four styles straight under it.
    const penalties = group(data.name + "\u001fpenalties", ui.cue_penalties_title,
      {folded: true, cls: "ms-penalties", help: "cue_penalties"});
    data.penalties.forEach(function (row) {
      state.penalties[row.key] = row.value;
      const box = numberBox({key: row.key, label: row.label, value: row.value, min: 0, max: 100,
        decimals: 1}, function (value, now) {
        state.penalties[row.key] = value;
        edited(now);
      });
      penalties.body.appendChild(line(el("span", "ms-label", row.label),
        [box.node, el("span", "ms-suffix", "%")]));  // i18n: keep (a unit)
    });
    forms.body.appendChild(penalties.node);
    node.appendChild(forms.node);

    // The card order: what each card template opens after (each template's `unlocks_after`).
    data.templates.forEach(function (template) {
      state.templates[template.name] = JSON.parse(JSON.stringify(template.values));
    });
    const order = group(data.name + "\u001forder", ui.card_order);
    order.body.appendChild(el("p", "ms-hint", ui.card_order_hint));
    data.templates.forEach(function (template) {
      const values = state.templates[template.name];
      const after = [{value: "", label: ui.always_open_choice}].concat(
        names.filter(function (n) { return n !== template.name; })
          .map(function (n) { return {value: n, label: ui.opens_after.replace("{template}", n)}; }));
      order.body.appendChild(line(helpLink(template.name, "unlocks_after"), [
        select(after, values.unlocks_after, template.name, function (v) {
          values.unlocks_after = v;
          drawStatus();
          edited(true);
        }),
      ]));
    });
    unlocking.body.appendChild(order.node);
    // The unlock settings every note type shares go here while this block is on screen.
    const globalSlot = el("div", "ms-global-slot");
    unlocking.body.appendChild(globalSlot);
    node.appendChild(unlocking.node);

    // The card templates: one tab each (its name and a status icon), the selected tab's status
    // in words with its Preview button, and the selected template's panel (part 3).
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
    const env = {data: data, state: state, fieldOptions: fieldOptions, names: names,
      edited: function (now) { edited(now); }, findings: findings, pairDrawers: pairDrawers,
      onThresholds: onThresholds};

    data.templates.forEach(function (template) {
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
      const panel = templatePanel(env, template);
      panel.setAttribute("role", "tabpanel");
      panel.id = "ms-tabpanel-" + tabIds;
      panel.setAttribute("aria-labelledby", tab.id);
      tab.setAttribute("aria-controls", panel.id);
      panel.hidden = true;
      panels[template.name] = panel;
      templatesArea.appendChild(panel);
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
      findings.pairs = found.filter(function (item) { return !!item.pair; });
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

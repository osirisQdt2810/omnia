
  /*
   * Memory Stages' settings page, part 3 of 5 (a middle piece of the IIFE): one card template's
   * panel, its two answer levels as tabs ([Level 1 | Level 2], one segmented control), and Level
   * 1: its answer field, the forms it allows (each ticked, with its own option beside it: a
   * choice's options, a cue's hint), its swaps at the type level, and how a choice's options are
   * grouped (folded). Level 2 is part 4.
   */

  /**
   * @param {!Object} env The note type's block: data, state, fieldOptions, names, edited,
   *     findings, pairDrawers.
   * @param {!Object} template What Python sent of the template.
   * @return {!Element}
   */
  function templatePanel(env, template) {
    const panel = el("div", "ms-template");
    const values = env.state.templates[template.name];
    const levelKey = env.data.name + "\u001f" + template.name;
    const levelOne = el("div", "ms-level ms-level-one");
    const levelTwo = el("div", "ms-level ms-level-two");
    const levels = segmented(
      [{value: "1", label: ui.level_one}, {value: "2", label: ui.level_two}],
      chosenLevels[levelKey] || "1",
      ui.answer_levels,
      function (value) {
        chosenLevels[levelKey] = value;
        showLevel();
      });
    const levelsRow = el("div", "ms-levels-row");
    levelsRow.appendChild(helpLink(ui.answer_levels, "answer_levels"));
    levelsRow.appendChild(levels);
    panel.appendChild(levelsRow);
    panel.appendChild(levelOne);
    panel.appendChild(levelTwo);
    const second = levelTwoPanel(env, template, values);
    levelTwo.appendChild(second.node);

    function showLevel() {
      const two = (chosenLevels[levelKey] || "1") === "2";
      levelOne.hidden = two;
      levelTwo.hidden = !two;
      if (two) { second.shown(); }
    }

    function set(key, value) {
      values[key] = value;
      env.edited(true);
    }

    function drawLevelOne() {
      levelOne.textContent = "";
      const answer = group(levelKey + "\u001fanswer", ui.group_answer);
      answer.body.appendChild(line(helpLink(ui.answer_field_label, "answer_field"), [
        select(env.fieldOptions, values.answer_field, template.name, function (v) {
          values.answer_field = v;
          drawLevelOne();
          env.edited(true);
        }),
      ]));
      levelOne.appendChild(answer.node);
      levelOne.appendChild(formsGroup());
      levelOne.appendChild(swapsGroup());
      if (values.answer_field) {
        const advanced = group(levelKey + "\u001fadvanced", ui.advanced, {folded: true});
        advanced.body.appendChild(line(helpLink(ui.group_options_by, "group_field"), [
          select(env.fieldOptions, values.group_field, template.name,
            function (v) { set("group_field", v); })]));
        advanced.body.appendChild(line(helpLink(ui.keep_options_apart_by, "distinct_field"), [
          select(env.fieldOptions, values.distinct_field, template.name,
            function (v) { set("distinct_field", v); })]));
        levelOne.appendChild(advanced.node);
      }
    }

    /**
     * The forms the template allows: a tick each, with the form's own option beside it (a
     * choice's options, a cue's hint). The ticks hold at both levels.
     * @return {!Element}
     */
    function formsGroup() {
      const box = group(levelKey + "\u001fticks", ui.group_forms);
      box.body.appendChild(el("p", "ms-hint", ui.forms_hint));
      const ticks = values.forms;
      const rows = [
        {form: "choice", label: ui.form_choice, extra: function () {
          if (!values.answer_field) { return []; }
          const choices = [{value: "", label: ui.choices_auto}]
            .concat(env.fieldOptions.slice(1));
          return [prefixLink(ui.choices_from, "choices_field", ui.choices_from), select(choices,
            values.choices_field, template.name, function (v) { set("choices_field", v); })];
        }},
        {form: "cue", label: ui.form_cue, extra: function () {
          return [prefixLink(ui.hint_style, "cue_style", ui.hint_style), select(P.styles, values.cue_style,
            template.name, function (v) { set("cue_style", v); })];
        }},
        {form: "type", label: ui.form_type, extra: function () { return []; }},
      ];
      rows.forEach(function (row) {
        const name = el("span", "ms-tick-label");
        name.appendChild(tick(ticks[row.form] !== false, row.label, function (on) {
          ticks[row.form] = on;
          env.edited(true);
        }));
        name.appendChild(helpLink(row.label, "forms_" + row.form));
        box.body.appendChild(line(name, row.extra()));
      });
      return box.node;
    }

    /**
     * The swaps at the type level: the share, then the front's and the back's pair lists.
     * @return {!Element}
     */
    function swapsGroup() {
      const box = group(levelKey + "\u001fswaps", ui.swaps_title, {cls: "ms-swaps"});
      const share = numberBox({key: "swap_share", label: ui.share, value: values.swap_share,
        min: 0, max: 100, decimals: 0}, function (v, now) {
        values.swap_share = v;
        env.edited(now);
      });
      box.body.appendChild(line(helpLink(ui.swap_share_label, "swap_share"), [
        share.node, el("span", "ms-suffix", "%"),  // i18n: keep (a unit)
        el("span", "ms-note", ui.swaps_note),
      ]));
      const extra = [];
      if (values.answer_field) {
        const maskLabel = el("label", "ms-mask");
        maskLabel.appendChild(tick(values.swap_mask, ui.mask,
          function (on) { set("swap_mask", on); }));
        maskLabel.appendChild(el("span", null, ui.mask));
        extra.push(maskLabel);
      }
      box.body.appendChild(pairList("front_swaps", ui.front_ask_from, template.swaps.front,
        extra));
      box.body.appendChild(pairList("back_audio_swaps", ui.back_play_audio,
        template.swaps.back, []));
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
        if (value && env.data.fields.indexOf(value) >= 0 &&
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
          env.findings.pairs.forEach(function (item) {
            const p = item.pair;
            if (p.template === template.name && p.side === key && p.from === slot.pair.from &&
                p.to === slot.pair.to) {
              slot.node.appendChild(el("li", item.blocks ? "ms-block" : "ms-warn", item.text));
            }
          });
          slot.node.hidden = !slot.node.children.length;
        });
      }
      env.pairDrawers[template.name + "\u001f" + key] = drawFindings;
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
              env.edited(true);
            }));
          row.appendChild(el("span", "ms-arrow", "→"));  // i18n: keep (an arrow)
          row.appendChild(select(options(choices[pair.from] || [], pair.to), pair.to, words,
            function (v) {
              pair.to = v;
              env.edited(true);
            }));
          const drop = el("button", "ms-btn ms-remove", "✕");  // i18n: keep (a symbol)
          drop.type = "button";
          drop.title = ui.remove_pair;
          drop.setAttribute("aria-label", ui.remove_pair);
          drop.addEventListener("click", function () {
            pairs.splice(i, 1);
            draw();
            env.edited(true);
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

    drawLevelOne();
    showLevel();
    return panel;
  }

  /**
   * Settings form — the marks "Hide" needs in the card templates: a line under a list of fields
   * (`item_sources`, 04-item-sources) for each field a card of the scope shows with no mark, as
   * that field cannot be hidden there. Where Omnia can write the mark, a button does, once the
   * learner has read which templates it changes; where it cannot, the line says it is done by
   * hand. Asked and written with the `note-type` op (`item-marks`, `item-mark`); a write is
   * answered later, by Python calling `omniaSettings.templateMarked`.
   */

  // Hears a finished write: the list on screen (the last one drawn).
  let templateMarkHeard = null;

  /** @param {!Object} out {id, noteType, card, key, field, cards} or, not written, {…, error}. */
  function templateMarked(out) {
    if (templateMarkHeard) { templateMarkHeard(out); }
  }

  /**
   * The lines about missing marks of one list of fields; empty until turned on.
   * @param {!Object} asked What each message names: {id, noteType, card, key}.
   * @param {function(): !Array<string>} names The fields on screen.
   * @return {{node: !Element, turn: function(boolean), refresh: function()}}
   */
  function templateMarkLines(asked, names) {
    const node = el("div", "omnia-marks");
    node.hidden = true;
    let on = false;
    // The question asked last: an answer to an older one is dropped.
    let turn = 0;

    function message(action, more) {
      return Object.assign({action: action}, asked, more);
    }

    function clear() {
      while (node.firstChild) { node.removeChild(node.firstChild); }
      node.hidden = true;
    }

    function refresh() {
      turn += 1;
      const mine = turn;
      const fields = names().filter(function (name) { return !!name; });
      if (!on || !fields.length) {
        clear();
        return;
      }
      send("note-type", message("item-marks", {fields: fields}), function (out) {
        if (mine !== turn) { return; }
        clear();
        ((out && out.fields) || []).forEach(function (one) {
          if (one.markable.length) { node.appendChild(line(one, one.markable, out.cards, true)); }
          if (one.byHand.length) { node.appendChild(line(one, one.byHand, out.cards, false)); }
        });
        node.hidden = !node.firstChild;
      });
    }

    /**
     * One field's line.
     * @param {!Object} one {field}.
     * @param {!Array<string>} cards The cards it is about; named when the scope has others.
     * @param {number} covered How many cards the scope has.
     * @param {boolean} markable Whether the button can mark it.
     * @return {!Element}
     */
    function line(one, cards, covered, markable) {
      const row = el("div", "omnia-marks-line");
      const words = {field: one.field, cards: cards.join(", ")};
      const said = covered > 1 ?
        t("{field} is not marked in the card template of {cards}, so it stays shown there.",
          "{field} chưa được đánh dấu trong card template của {cards} nên vẫn hiện ở đó.", words) :
        t("{field} is not marked in the card template, so it stays shown.",
          "{field} chưa được đánh dấu trong card template nên vẫn hiện.", words);
      if (!markable) {
        row.appendChild(el("span", "omnia-marks-words", t(
          "{warning} The template shows it through its front side or a script, so it can only be marked by hand.",
          "{warning} Template hiện field này qua mặt trước hoặc một script nên chỉ có thể tự đánh dấu bằng tay.",
          {warning: said})));
        return row;
      }
      const text = row.appendChild(el("span", "omnia-marks-words", said));
      const open = row.appendChild(button(t("Mark it in the template", "Đánh dấu trong template")));
      const yes = button(t("Mark it", "Đánh dấu"));
      const no = button(t("Cancel", "Hủy"));
      open.addEventListener("click", function () {
        text.textContent = t("This changes the back template of {cards}: it only adds the mark.",
          "Việc này sửa template mặt sau của {cards}: chỉ thêm dấu.", words);
        row.removeChild(open);
        row.appendChild(yes);
        row.appendChild(no);
      });
      no.addEventListener("click", function () {
        text.textContent = said;
        row.removeChild(yes);
        row.removeChild(no);
        row.appendChild(open);
      });
      yes.addEventListener("click", function () {
        yes.disabled = no.disabled = true;
        send("note-type", message("item-mark", {field: one.field, cards: cards}), function (out) {
          if (out && out.error) { failed(out.error); }
        });
      });
      return row;
    }

    function button(words) {
      const made = el("button", "omnia-btn omnia-marks-btn", words);
      made.type = "button";
      return made;
    }

    function failed(why) {
      toast(why);
      refresh();
    }

    templateMarkHeard = function (out) {
      if (["id", "noteType", "card", "key"].some(function (k) { return out[k] !== asked[k]; })) {
        return;
      }
      if (out.error) {
        failed(out.error);
        return;
      }
      if (out.cards.length) {
        toast(t("{field} is marked in {cards}. Anki's Edit → Undo takes it back.",
          "Đã đánh dấu {field} trong {cards}. Hoàn tác bằng Edit → Undo của Anki.",
          {field: out.field, cards: out.cards.join(", ")}));
      }
      refresh();
    };

    return {
      node: node,
      turn: function (now) {
        on = now;
        refresh();
      },
      refresh: refresh,
    };
  }

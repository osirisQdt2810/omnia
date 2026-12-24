  /**
   * Settings form — what "Hide" cannot hide: under a list of fields (`item_sources`,
   * 04-item-sources), one line for each field a card of the scope shows out of Omnia's reach
   * (through a script or its front side). Everything else is marked in the card templates by the
   * feature itself, and nothing is said. Asked with the `note-type` op (`item-marks`).
   */

  /**
   * The lines about one list of fields; empty until turned on.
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
      send("note-type", Object.assign({action: "item-marks", fields: fields}, asked),
        function (out) {
          if (mine !== turn) { return; }
          clear();
          ((out && out.fields) || []).forEach(function (one) {
            node.appendChild(line(one, out.cards));
          });
          node.hidden = !node.firstChild;
        });
    }

    /**
     * One field's line; its cards are named when the scope has others.
     * @param {!Object} one {field, cards}.
     * @param {number} covered How many cards the scope has.
     * @return {!Element}
     */
    function line(one, covered) {
      const words = {field: one.field, cards: one.cards.join(", ")};
      const said = covered > 1 ?
        t("{field} cannot be hidden on {cards}: a script or the front side shows it there.",
          "Không ẩn được {field} trên {cards}: ở đó nó do một script hoặc mặt trước hiện ra.",
          words) :
        t("{field} cannot be hidden: a script or the front side of the card shows it.",
          "Không ẩn được {field}: nó do một script hoặc mặt trước của thẻ hiện ra.", words);
      const row = el("div", "omnia-marks-line");
      row.appendChild(el("span", "omnia-marks-words", said));
      return row;
    }

    return {
      node: node,
      turn: function (now) {
        on = now;
        refresh();
      },
      refresh: refresh,
    };
  }

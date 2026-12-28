/** @fileoverview The first step: the decks, one on each line of the notebook, and what is in one. */
class DeckView {
  constructor(maker) {
    this.maker = maker;
    this.room = new TapeRoom();
    this.wanted = "";
  }

  mount(body) {
    this.head = omniaEl("h1", {"data-first": true, tabIndex: -1, text: t("Which deck?", "Deck nào?")});
    this.search = omniaEl("input.search", {
      type: "search", value: "", placeholder: t("Find a deck", "Tìm deck"), autocomplete: "off", spellcheck: "false",
      "aria-label": t("Find a deck", "Tìm deck"),
      oninput: () => this.drawDecks(), onkeydown: (event) => this.keyed(event),
    });
    this.list = omniaEl("div.decks", {
      role: "listbox", tabIndex: 0, "aria-label": t("Decks", "Các deck"),
      onkeydown: (event) => this.keyed(event),
    });
    this.under = omniaEl("div.book-under");
    this.room.says(t(
      "Notes with a sound and its lettered lines (A, B, C…) become tapes to write down. The notes you have stay as they are.",
      "Các note có âm thanh và các câu đánh chữ cái (A, B, C…) trở thành băng để chép chính tả. Các note bạn có vẫn giữ nguyên."));
    omniaPut(body, [this.room.element, omniaEl("div.book", {}, [
      omniaEl("div.book-head", {}, [this.head, this.search]), this.list, this.under])]);
  }

  update(state) {
    const first = !this.state;
    this.state = state;
    this.search.hidden = state.decks.length < 8;
    this.drawDecks();
    if (first) {
      this.reveal();
    }
    const name = state.chosen.split("::").pop();
    this.room.label(name.length > 15 ? name.slice(0, 14) + "…" : name);
    this.room.turns(state.looking);
    this.room.shows(state.looking
      ? [["…", t("looking", "đang xem")]]
      : [[state.new, t("to make", "sẽ tạo")], [state.made, t("made", "đã tạo")]]);
    omniaFill(this.under, [
      state.codec ? this.codec(state) : null,
      omniaSay(state.say),
      omniaEl("p.who", {}, [state.who + " ", omniaEl("button.mk-link", {
        type: "button", onclick: () => this.maker.send("settings"), text: t("Change…", "Đổi…"),
      })]),
    ]);
    this.maker.setFoot({
      said: omniaBold(state.found, {deck: state.target}),
      buttons: [{
        name: "make", text: t("Make the tapes", "Tạo băng"), main: true, off: !state.ready,
        press: () => this.maker.send("make"),
      }],
    });
    if (state.found) {
      this.maker.announce(t("{new} to make, {made} made already", "{new} sẽ tạo, {made} đã tạo", state));
    }
  }

  codec(state) {
    return omniaEl("div.sticky", {}, [
      omniaEl("p", {text: state.codec_said}),
      state.codec === "installing" ? omniaEl("div.mk-bar", {}, omniaEl("b")) : omniaEl("button.mk-other", {
        type: "button", onclick: () => this.maker.send("install"), text: t("Install", "Cài"),
      }),
    ]);
  }

  /** The decks whose name has what is typed; a deck in another is set in under it. */
  drawDecks() {
    const wanted = this.search.value.trim().toLowerCase();
    const drawn = JSON.stringify([this.state.decks, wanted]);
    if (drawn !== this.drawn) {
      this.drawn = drawn;
      this.shown = this.state.decks.filter((name) => name.toLowerCase().indexOf(wanted) >= 0);
      this.rows = this.shown.map((name, number) => {
        const parts = name.split("::");
        return omniaEl("div.deck-row", {
          role: "option", id: "deck-" + number, title: name,
          style: "--in:" + (wanted ? 0 : Math.min(5, parts.length - 1)),
          onclick: () => this.choose(name),
        }, omniaEl("span", {text: wanted ? parts.join(" › ") : parts[parts.length - 1]}));
      });
      omniaFill(this.list, this.rows.length ? this.rows : omniaEl("p.none", {
        text: t("No deck has that in its name.", "Không có deck nào có tên như vậy."),
      }));
    }
    this.rows.forEach((row, number) => {
      const on = this.shown[number] === this.state.chosen;
      row.setAttribute("aria-selected", on ? "true" : "false");
      if (on) {
        this.list.setAttribute("aria-activedescendant", row.id);
      }
    });
  }

  choose(name) {
    if (name && name !== this.state.chosen) {
      this.state.chosen = name;
      this.drawDecks();
      this.reveal();
      this.maker.send("deck", {name: name});
    }
  }

  reveal() {
    const row = this.rows[this.shown.indexOf(this.state.chosen)];
    if (row && row.scrollIntoView) {
      row.scrollIntoView({block: "nearest"});
    }
  }

  /** The arrows go from deck to deck, also while a name is typed. */
  keyed(event) {
    const at = this.shown.indexOf(this.state.chosen), last = this.shown.length - 1;
    const inList = event.target === this.list;
    const to = {
      ArrowDown: at + 1, ArrowUp: at < 0 ? 0 : at - 1,
      Home: inList ? 0 : undefined, End: inList ? last : undefined,
    }[event.key];
    if (to !== undefined) {
      event.preventDefault();
      this.choose(this.shown[Math.max(0, Math.min(last, to))]);
    }
  }
}

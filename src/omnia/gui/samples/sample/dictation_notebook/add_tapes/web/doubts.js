/** @fileoverview The last step: the lines that differ from the sound, each held against it. */
class DoubtView {
  constructor(maker) {
    this.maker = maker;
    this.room = new TapeRoom();
    this.rows = [];
    this.adding = false;
    this.said = "";
    this.timer = 0;
  }

  mount(body) {
    this.head = omniaEl("h1", {"data-first": true, tabIndex: -1});
    this.all = omniaEl("div.all", {}, [true, false].map((on) => omniaEl("button.mk-link", {
      type: "button", onclick: () => this.maker.send("tick_all", {on: on}),
      text: on ? t("Tick all", "Chọn hết") : t("Tick none", "Bỏ chọn hết"),
    })));
    this.list = omniaEl("ol.doubts");
    this.notes = omniaEl("div.stickies");
    omniaPut(body, [this.room.element, omniaEl("div.book", {}, [
      omniaEl("div.book-head", {}, [this.head, this.all]),
      omniaEl("div.page", {}, [this.notes, this.list]),
    ])]);
  }

  leave() {
    window.clearTimeout(this.timer);
  }

  update(state) {
    this.state = state;
    this.taken = state.taken;
    this.said = state.say;
    this.head.textContent = state.head;
    this.all.hidden = !state.doubts.length;
    omniaFill(this.notes, state.notes.length
      ? omniaEl("div.sticky", {}, state.notes.map((text) => omniaEl("p", {text: text}))) : null);
    this.room.says(state.doubts.length
      ? t("A ticked line takes the sound's words. Play one to be sure.",
        "Câu được chọn sẽ lấy lời của âm thanh. Hãy phát thử để chắc chắn.")
      : t("Every line says what is heard. Nothing to correct.",
        "Mọi câu đều đúng như âm thanh. Không có gì phải sửa."));
    this.rows = state.doubts.map((doubt) => this.row(doubt));
    omniaFill(this.list, state.doubts.length
      ? this.rows.map((row) => row.element) : state.tapes.map((tape) => this.tape(tape)));
    this.at = 0;
    this.point(0);
    this.ticked();
  }

  row(doubt) {
    const tick = omniaEl("input", {
      type: "checkbox", "aria-label": t("Take the sound's words", "Lấy lời của âm thanh"),
      onchange: (event) => this.maker.send("tick", {number: doubt.number, on: event.target.checked}),
    });
    const hear = omniaEl("button.hear", {
      type: "button", onclick: () => this.play(doubt.number), text: "▶",
      title: t("Play the line", "Phát câu này"), "aria-label": t("Play the line", "Phát câu này"),
    });
    const said = (name, pieces, kind) => omniaEl("div.said-" + kind, {}, [
      omniaEl("small", {text: name}),
      omniaEl("p", {lang: "en"}, pieces.map((piece, number) => [
        number ? " " : "", piece[1] ? omniaEl(kind === "note" ? "s" : "mark", {text: piece[0]}) : piece[0],
      ]).reduce((all, two) => all.concat(two), [])),
    ]);
    const element = omniaEl("li.doubt", {onclick: () => this.point(doubt.number)}, [
      omniaEl("div.doubt-side", {}, [omniaEl("span.letter", {text: doubt.letter}), hear]),
      omniaEl("div.doubt-in", {}, [
        omniaEl("small.doubt-name", {text: doubt.name}),
        omniaEl("div.both", {}, [
          said(t("Your note says", "Note của bạn viết"), doubt.note, "note"),
          said(t("The sound says", "Âm thanh nói"), doubt.sound, "sound"),
        ]),
        omniaEl("label.take", {}, [tick, omniaEl("span", {
          text: t("Take the sound's words", "Lấy lời của âm thanh"),
        })]),
      ]),
    ]);
    return {element: element, tick: tick, doubt: doubt};
  }

  tape(tape) {
    return omniaEl("li.tape-ready", {}, [
      omniaEl("span.stamp", {text: "✓"}),
      omniaEl("span", {}, [omniaEl("b", {text: tape.name}),
        omniaEl("small", {text: (tape.title ? tape.title + " · " : "") +
          t("lines: {count}", "số câu: {count}", {count: tape.lines})})]),
    ]);
  }

  /** The line on the player. */
  point(number) {
    this.at = number;
    const row = this.rows[number];
    this.rows.forEach((one) => one.element.classList.toggle("at", one === row));
    this.room.label(row ? row.doubt.label || row.doubt.name : t("Ready", "Sẵn sàng"));
    this.room.shows(row
      ? [[row.doubt.letter, t("line", "câu")], [row.doubt.at, t("on the tape", "trên băng")]]
      : [[this.state.tapes.length, t("tapes", "băng")]]);
    omniaFill(this.room.keys, row ? omniaEl("button.key", {
      type: "button", onclick: () => this.play(number),
      text: "▶ " + t("Play the line", "Phát câu này"),
    }) : null);
  }

  play(number) {
    this.point(number);
    this.maker.send("play", {number: number});
  }

  ticked() {
    this.rows.forEach((row) => {
      const on = this.taken.indexOf(row.doubt.number) >= 0;
      row.tick.checked = on;
      row.element.classList.toggle("taken", on);
    });
    this.foot();
  }

  foot() {
    this.maker.setFoot({
      said: [omniaSay(this.said) || (this.state.doubts.length
        ? t("{taken} of {all} lines corrected", "Sửa {taken}/{all} câu",
          {taken: this.taken.length, all: this.state.doubts.length}) : "")],
      buttons: [{
        name: "back", text: t("Back", "Quay lại"), off: this.adding, press: () => this.maker.send("back"),
      }, {
        name: "add", text: this.adding ? t("Adding…", "Đang thêm…") : this.state.add, main: true,
        off: this.adding || !this.state.ready, press: () => this.maker.send("add"),
      }],
    });
  }

  heard(topic, what) {
    if (topic === "ticks") {
      this.taken = what.taken;
      this.ticked();
    } else if (topic === "playing") {
      // Anki plays it: the reels turn for as long as the line lasts.
      window.clearTimeout(this.timer);
      this.room.turns(true);
      this.timer = window.setTimeout(() => this.room.turns(false), what.seconds * 1000);
    } else if (topic === "adding") {
      this.adding = what.on;
      this.said = what.say;
      this.foot();
    }
  }
}

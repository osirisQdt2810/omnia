/**
 * @fileoverview The strip of the film with two handles for the part that is made: `FilmStrip`.
 *
 * Python keeps the part and writes its times; while a handle moves the strip follows the pointer by
 * itself, so that it never waits.
 */
class FilmStrip {
  /**
   * @param {!FilmPictures} pictures What there is to see.
   * @param {function(!Object)} say Tells Python: `{end, at}`, `{end, typed}` or `{what}`.
   */
  constructor(pictures, say) {
    this.pictures = pictures;
    this.say = say;
    this.part = null;
    this.held = "";
    this.film = omniaEl("div.strip-film");
    this.before = omniaEl("div.strip-out.strip-before");
    this.after = omniaEl("div.strip-out.strip-after");
    this.frame = omniaEl("div.strip-in");
    this.handles = {from: this.handle("from"), to: this.handle("to")};
    this.strip = omniaEl("div.strip", {},
      [this.film, this.before, this.after, this.frame, this.handles.from, this.handles.to]);
    this.times = {from: this.time("from"), to: this.time("to")};
    this.said = omniaEl("span.part-said");
    this.other = omniaEl("button.mk-link", {type: "button", onclick: () => {
      this.say({what: this.part.whole ? "try" : "all"});
    }});
    this.element = omniaEl("div.part", {}, [
      this.strip,
      omniaEl("div.part-row", {}, [
        omniaEl("div.part-times", {}, [this.times.from, "–", this.times.to, this.said]),
        this.other,
      ]),
    ]);
  }

  handle(end) {
    const node = omniaEl("div.strip-hold.strip-" + end, {
      role: "slider", tabIndex: 0, "aria-valuemin": 0,
      "aria-label": end === "from" ? t("Start of the part", "Đầu đoạn") : t("End of the part", "Cuối đoạn"),
      onkeydown: (event) => this.keyed(end, event),
      onpointerdown: (event) => {
        event.preventDefault();
        this.held = end;
        node.setPointerCapture(event.pointerId);
        node.focus();
      },
      onpointermove: (event) => {
        if (this.held === end) {
          this.drag(end, event.clientX);
        }
      },
      onpointerup: () => this.drop(),
      onpointercancel: () => this.drop(),
    });
    return node;
  }

  time(end) {
    const node = omniaEl("input.part-time", {
      type: "text", autocomplete: "off", spellcheck: "false", "data-end": end,
      "aria-label": end === "from"
        ? t("From, like 12:30", "Từ, như 12:30") : t("To, like 17:30", "Đến, như 17:30"),
      onchange: () => this.say({end: end, typed: node.value}),
      onkeydown: (event) => {
        if (event.key === "Enter") {
          node.blur();
        }
      },
    });
    return node;
  }

  /** The pointer is at `x`: the handle goes there, no nearer to the other than a second. */
  drag(end, x) {
    const box = this.strip.getBoundingClientRect();
    const at = Math.round((x - box.left) / Math.max(1, box.width) * this.part.duration);
    this.move(end, at);
  }

  drop() {
    this.held = "";
    this.draw(this.part);
  }

  move(end, at) {
    const part = this.part;
    const least = end === "from" ? 0 : part.start + 1;
    const most = end === "from" ? part.end - 1 : part.duration;
    part[end === "from" ? "start" : "end"] = Math.max(least, Math.min(most, at));
    this.place();
    this.say({end: end, at: end === "from" ? part.start : part.end});
  }

  /** Arrows move ten seconds, with Shift a minute; Home and End go to the film's own. */
  keyed(end, event) {
    const now = end === "from" ? this.part.start : this.part.end;
    const step = event.shiftKey ? 60 : 10;
    const to = {
      ArrowLeft: now - step, ArrowDown: now - step, ArrowRight: now + step, ArrowUp: now + step,
      Home: 0, End: this.part.duration,
    }[event.key];
    if (to !== undefined) {
      event.preventDefault();
      this.move(end, to);
    }
  }

  draw(part) {
    // A handle under the pointer is where the pointer is, not where Python last heard it was.
    this.part = this.held
      ? Object.assign({}, part, {start: this.part.start, end: this.part.end}) : Object.assign({}, part);
    ["from", "to"].forEach((end) => {
      const field = this.times[end], wrong = part.wrong.indexOf(end) >= 0;
      if (document.activeElement !== field) {
        field.value = part[end];
      }
      field.style.width = Math.max(4, String(field.value).length) + 1 + "ch";
      field.setAttribute("aria-invalid", wrong ? "true" : "false");
      const handle = this.handles[end];
      handle.setAttribute("aria-valuemax", Math.round(part.duration));
      handle.setAttribute("aria-valuenow", Math.round(end === "from" ? part.start : part.end));
      handle.setAttribute("aria-valuetext", part[end]);
    });
    this.said.textContent = part.said;
    this.other.textContent = part.whole
      ? t("Try 5 minutes first", "Thử trước 5 phút") : t("Take all of it", "Lấy toàn bộ");
    this.other.hidden = part.whole && !part.can_try;
    this.place();
  }

  place() {
    const share = (at) => Math.max(0, Math.min(100, at / Math.max(1, this.part.duration) * 100));
    const from = share(this.part.start), to = share(this.part.end);
    this.before.style.width = from + "%";
    this.after.style.width = 100 - to + "%";
    this.frame.style.left = this.handles.from.style.left = from + "%";
    this.frame.style.right = 100 - to + "%";
    this.handles.to.style.left = to + "%";
  }

  /** Draw what there is to see now; a still not here yet leaves its place dark. */
  look(talk) {
    if (talk) {
      omniaFill(this.film, omniaWave(this.pictures.wave, 96));
      return;
    }
    const shown = [];
    for (let number = 0; number < 8; number += 1) {
      const src = this.pictures.stills[number];
      shown.push(src ? omniaEl("img", {src: src, alt: "", draggable: "false"}) : omniaEl("span"));
    }
    omniaFill(this.film, shown);
  }
}

/**
 * @fileoverview The last step: every scene on a sheet, ticked or not, and the one that is pressed
 * on the screen (`SceneView`).
 */
class SheetView {
  constructor(maker) {
    this.maker = maker;
    this.pictures = maker.store;
    this.only = false;
    this.kept = [];
    this.cells = {};
    this.scene = new SceneView(this);
    this.adding = false;
    this.said = "";
    this.escape = (event) => {
      if (event.key === "Escape" && this.scene.open) {
        // The scene closes, not the window.
        event.preventDefault();
        event.stopPropagation();
        this.close();
      }
    };
  }

  mount(body) {
    this.head = omniaEl("h1", {"data-first": true, tabIndex: -1});
    this.filter = omniaEl("div.filter", {role: "group", "aria-label": t("Show", "Hiện")},
      [false, true].map((only) => omniaEl("button", {
        type: "button", onclick: () => this.show(only),
        text: only ? t("To look at", "Cần xem lại") : t("All", "Tất cả"),
      })));
    this.remarks = omniaEl("div.remarks");
    this.grid = omniaEl("ul.sheet", {onkeydown: (event) => this.keyed(event)});
    this.page = omniaEl("div.sheet-page", {}, [
      omniaEl("div.sheet-head", {}, [this.head, this.filter]), this.remarks, this.grid]);
    omniaPut(body, [this.page, this.scene.element]);
    window.addEventListener("keydown", this.escape, true);
  }

  leave() {
    window.removeEventListener("keydown", this.escape, true);
    this.scene.close();
  }

  update(state) {
    this.state = state;
    this.kept = state.kept;
    this.add = state.add;
    this.said = state.say;
    this.head.textContent = state.head;
    this.filter.hidden = !state.look || state.look === state.scenes.length;
    omniaFill(this.remarks, state.remarks.map((text) => omniaEl("p", {text: text})));
    this.cells = {};
    omniaFill(this.grid, state.scenes.map((scene) => this.cell(scene)));
    this.show(this.only && !this.filter.hidden);
    this.ticked();
  }

  cell(scene) {
    const picture = omniaEl("span.cell-picture", {}, this.pictures.scene(scene.number));
    const tick = omniaEl("button.tick", {
      type: "button", role: "checkbox", onclick: () => this.tick(scene.number),
      "aria-label": t("Add {name}", "Thêm {name}", {name: scene.title}),
    });
    const cell = omniaEl(scene.look ? "li.cell.cell-look" : "li.cell", {}, [
      omniaEl("button.cell-open", {type: "button", onclick: () => this.open(scene.number)}, [
        picture,
        omniaEl("b", {text: scene.title, title: scene.title}),
        omniaEl("small", {}, [scene.at + " · " + scene.length,
          scene.why ? omniaEl("span.cell-why", {text: scene.why}) : null]),
      ]),
      tick,
    ]);
    this.cells[scene.number] = {cell: cell, picture: picture, tick: tick, scene: scene};
    return cell;
  }

  /** Show all the scenes, or those to look at. */
  show(only) {
    this.only = only;
    [false, true].forEach((which, number) => {
      this.filter.children[number].setAttribute("aria-pressed", which === only ? "true" : "false");
    });
    this.shown = this.state.scenes.filter((scene) => !only || scene.look);
    this.state.scenes.forEach((scene) => {
      this.cells[scene.number].cell.hidden = only && !scene.look;
    });
  }

  keeps(number) {
    return this.kept.indexOf(number) >= 0;
  }

  tick(number) {
    this.maker.send("tick", {number: number, on: !this.keeps(number)});
  }

  /** The ticks as Python has them, on the sheet, in the scene on screen and on the button. */
  ticked() {
    this.state.scenes.forEach((scene) => {
      const drawn = this.cells[scene.number], kept = this.keeps(scene.number);
      drawn.cell.classList.toggle("cell-out", !kept);
      drawn.tick.setAttribute("aria-checked", kept ? "true" : "false");
      drawn.tick.textContent = kept ? (scene.look ? "!" : "✓") : "";
      drawn.tick.title = kept
        ? t("Will be added: press to leave it out", "Sẽ được thêm: bấm để bỏ ra")
        : t("Left out: press to add it", "Đang bỏ ra: bấm để thêm");
    });
    this.scene.ticked();
    this.foot();
  }

  foot() {
    const add = {
      name: "add", text: this.adding ? t("Adding…", "Đang thêm…") : this.add, main: true,
      off: this.adding || !this.kept.length, press: () => this.maker.send("add"),
    };
    // From a scene the way back is the sheet: Back on the sheet throws the scenes away.
    const back = this.scene.open
      ? {name: "sheet", text: t("All of them", "Xem tất cả"), press: () => this.close()}
      : {name: "back", text: t("Back", "Quay lại"), off: this.adding, press: () => this.maker.send("back")};
    this.maker.setFoot({
      said: [omniaSay(this.said) || (this.scene.open ? "" : this.state.press)],
      buttons: [back, add],
    });
  }

  open(number) {
    this.scene.show(this.state.scenes.find((scene) => scene.number === number));
    this.page.hidden = true;
    this.foot();
  }

  /** Put the scene on screen away; the keyboard is where it was on the sheet. */
  close() {
    const number = this.scene.open && this.scene.open.number;
    this.scene.close();
    this.page.hidden = false;
    this.foot();
    const cell = this.cells[number];
    if (cell) {
      cell.cell.children[0].focus();
    }
  }

  /** The arrows go from scene to scene, as they lie. */
  keyed(event) {
    const cells = this.shown.map((scene) => this.cells[scene.number].cell.children[0]);
    const at = cells.indexOf(document.activeElement);
    if (at < 0) {
      return;
    }
    const top = cells[0].getBoundingClientRect().top;
    const across = Math.max(1, cells.filter((cell) => cell.getBoundingClientRect().top === top).length);
    const by = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across}[event.key];
    if (by && cells[at + by]) {
      event.preventDefault();
      cells[at + by].focus();
    }
  }

  heard(topic, what) {
    if (topic === "scenes") {
      this.state.scenes.forEach((scene) => {
        omniaFill(this.cells[scene.number].picture, this.pictures.scene(scene.number));
      });
    } else if (topic === "ticks") {
      this.kept = what.kept;
      this.add = what.add;
      this.ticked();
    } else if (topic === "clip") {
      this.scene.play(what);
    } else if (topic === "adding") {
      this.adding = what.on;
      this.said = what.say;
      this.foot();
    }
  }
}

/** @fileoverview Complete older scenes: a small cinema, everything it says is on its screen. */
class ScreenView {
  constructor(maker) {
    this.maker = maker;
  }

  mount(body) {
    this.screen = omniaEl("div.screen");
    body.appendChild(omniaEl("div.curtain", {}, this.screen));
  }

  /** The screen's heading: where a new step begins for the keyboard and a screen reader. */
  head(text) {
    return omniaEl("h1", {"data-first": true, tabIndex: -1, text: text});
  }

  foot(said, main) {
    this.maker.setFoot({
      said: [said],
      buttons: [{
        name: "close", text: t("Close", "Đóng"), press: () => this.maker.send("close"),
      }].concat(main || []),
    });
  }
}

/** The scenes are being read. */
class LookingView extends ScreenView {
  update() {
    omniaFill(this.screen, [
      this.head(t("Looking at your scenes…", "Đang xem các cảnh của bạn…")),
      omniaEl("div.mk-bar.reading", {}, omniaEl("b")),
    ]);
    this.foot("");
  }
}

/** What is missing, and which of it is wanted. */
class AskingView extends ScreenView {
  update(state) {
    // The ticks are drawn once: a checkbox under the pointer, or with the focus, stays.
    if (!this.ticks) {
      this.ticks = state.ticks.map((tick) => omniaEl("input", {
        type: "checkbox", disabled: tick.off,
        onchange: (event) => this.maker.send("tick", {name: tick.name, on: event.target.checked}),
      }));
      omniaFill(this.screen, [this.head(state.head)].concat(
        state.ticks.map((tick, number) => omniaEl(tick.off ? "label.ticket.ticket-off" : "label.ticket", {}, [
          this.ticks[number],
          omniaEl("span", {}, [omniaEl("b", {text: tick.title}), omniaEl("small", {text: tick.hint})]),
        ])), omniaSay(state.problem)));
    }
    state.ticks.forEach((tick, number) => {
      this.ticks[number].checked = tick.on;
    });
    this.foot(state.note, state.ticks.length ? [{
      name: "start", text: t("Start", "Bắt đầu"), main: true, off: !state.ready,
      press: () => this.maker.send("start"),
    }] : []);
  }
}

/** It is being written. */
class WritingView extends ScreenView {
  mount(body) {
    super.mount(body);
    this.work = new OmniaWork(this.maker, {element: null});
    this.work.mount(this.screen);
  }

  update(state) {
    this.work.update(state);
  }
}

/** How it went. */
class DoneView extends ScreenView {
  update(state) {
    omniaFill(this.screen, [this.head(state.said[0])].concat(
      state.said.slice(1).map((text) => omniaSay(text))));
    this.foot("");
  }
}

const omniaMaker = new OmniaMaker("scene_quiz", {
  look: (maker) => new LookingView(maker),
  ask: (maker) => new AskingView(maker),
  work: (maker) => new WritingView(maker),
  done: (maker) => new DoneView(maker),
});

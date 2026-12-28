/**
 * @fileoverview The work under way: `OmniaWork`, what every maker window shows while it makes.
 *
 * The look draws what stands over the sentence (`scene`: a still, a turning cassette); the sentence,
 * the bar and the steps are the same in all of them.
 */
class OmniaWork {
  /**
   * @param {!OmniaMaker} maker The page.
   * @param {{element: !Element, update: function(!Object), heard: function(string, *)}} scene What
   *     the look draws; its element is taken in, the two functions are optional.
   */
  constructor(maker, scene) {
    this.maker = maker;
    this.scene = scene;
  }

  mount(body) {
    this.said = omniaEl("h1", {"data-first": true, tabIndex: -1});
    this.done = omniaEl("i");
    this.seeking = omniaEl("b");
    this.bar = omniaEl("div.mk-bar", {role: "progressbar", "aria-valuemin": 0, "aria-valuemax": 100},
      [this.done, this.seeking]);
    this.steps = omniaEl("ol.mk-steps");
    this.box = omniaEl("div.mk-work", {}, [this.scene.element, this.said, this.bar, this.steps]);
    body.appendChild(this.box);
  }

  update(state) {
    const work = state.work, share = Math.round(work.share * 100);
    this.said.textContent = work.said;
    this.done.style.width = share + "%";
    this.seeking.hidden = !work.moving;
    this.bar.setAttribute("aria-label", work.said);
    if (work.moving) {
      this.bar.removeAttribute("aria-valuenow");
    } else {
      this.bar.setAttribute("aria-valuenow", share);
    }
    const names = {done: t("done", "xong"), now: t("in progress", "đang làm"), later: t("to come", "chưa làm")};
    const drawn = JSON.stringify(work.steps);
    if (drawn !== this.drawn) {
      this.drawn = drawn;
      omniaFill(this.steps, work.steps.map(function (step) {
        return omniaEl("li.mk-" + step.state, {
          "aria-label": step.name + ", " + names[step.state],
          "aria-current": step.state === "now" ? "step" : null,
          text: step.name,
        });
      }));
    }
    if (this.scene.update) {
      this.scene.update(state);
    }
    this.maker.setFoot({
      said: [state.stopping || state.meanwhile],
      buttons: [{
        name: "stop", text: t("Stop", "Dừng"), off: !!state.stopping,
        press: () => this.maker.send("stop"),
      }],
    });
  }

  heard(topic, what) {
    if (this.scene.heard) {
      this.scene.heard(topic, what);
    }
  }
}

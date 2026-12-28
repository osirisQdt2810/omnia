/** @fileoverview The second step: the film chosen, and how its scenes are to be made. */
class ChoosingView {
  constructor(maker) {
    this.maker = maker;
    this.pictures = maker.store;
    this.drawn = "";
  }

  mount(body) {
    this.large = omniaEl("div.hero-film");
    this.name = omniaEl("input.name", {
      type: "text", "aria-label": t("Name", "Tên"), autocomplete: "off", spellcheck: "false",
      oninput: () => this.maker.send("name", {name: this.name.value}),
    });
    this.told = omniaEl("p.hero-told");
    this.strip = new FilmStrip(this.pictures, (what) => this.maker.send("part", what));
    this.partSaid = omniaEl("div.part-problem");
    this.rows = omniaEl("div.rows");
    this.said = omniaEl("div.said");
    this.hero = omniaEl("div.hero", {"data-first": true, tabIndex: -1}, [
      this.large, omniaEl("div.hero-words", {}, [this.name, this.told])]);
    omniaPut(body, [this.hero, this.strip.element, this.partSaid, this.rows, this.said]);
  }

  update(state) {
    const talk = state.talk;
    if (this.talk !== talk) {
      this.talk = talk;
      this.hero.classList.toggle("hero-talk", talk);
      this.look();
    }
    // Never while it is typed in: an input method would lose the letter it is putting together.
    if (document.activeElement !== this.name || !this.named) {
      this.name.value = state.name;
      this.named = true;
    }
    this.told.textContent = state.told;
    this.strip.draw(state.part);
    const problem = state.problem, inPart = problem && (problem.row === "part" || problem.row === "name");
    omniaFill(this.partSaid, inPart ? omniaSay(problem.text) : null);
    this.drawRows(state);
    omniaFill(this.said, [
      problem && !problem.row ? omniaSay(problem.text) : null, omniaSay(state.say)]);
    this.maker.setFoot({
      said: state.about ? [
        omniaEl("div", {}, omniaBold(state.about, {deck: state.deck})),
        state.known ? omniaEl("small", {text: state.known}) : null,
      ] : [],
      buttons: [
        {name: "another", text: state.other, press: () => this.maker.send("another")},
        {name: "make", text: state.make, main: true, off: !state.ready,
          press: () => this.maker.send("make")},
      ],
    });
  }

  /** The rows of choices, drawn anew only when they changed; the focus stays where it was. */
  drawRows(state) {
    const now = JSON.stringify([state.rows, state.problem]);
    if (now === this.drawn) {
      return;
    }
    this.drawn = now;
    const active = document.activeElement;
    const on = active && this.rows.contains(active) ? active.getAttribute("data-at") : null;
    omniaFill(this.rows, state.rows.map((row) => this.row(row, state.problem)).concat(
      omniaEl("button.mk-link.rows-models", {
        type: "button", "data-at": "models", onclick: () => this.maker.send("settings"),
        text: t("Change the models…", "Đổi model…"),
      })));
    const again = on && this.rows.querySelector('[data-at="' + on + '"]');
    if (again) {
      again.focus({preventScroll: true});
    }
  }

  row(row, problem) {
    const label = "row-" + row.name;
    const about = problem && problem.row === row.name ? problem : null;
    return omniaEl("div.row", {role: "radiogroup", "aria-labelledby": label}, [
      omniaEl("b", {id: label, text: row.title}),
      omniaEl("div.row-in", {}, [
        omniaEl("div.choices", {}, row.options.map((option) => this.option(row, option)).concat(
          row.pick ? omniaEl("button.choice", {
            type: "button", "data-at": row.name + "-pick",
            onclick: () => this.maker.send("pick_lines", {row: row.name}),
          }, this.words(row.pick)) : null)),
        row.tick ? this.tick(row.tick) : null,
        about ? omniaSay(about.text, about.help ? omniaEl("button.mk-link", {
          type: "button", "data-at": row.name + "-help", onclick: () => this.maker.send("settings"),
          text: t("Choose a model…", "Chọn model…"),
        }) : null) : null,
      ]),
    ]);
  }

  option(row, option) {
    return omniaEl(option.key === row.chosen ? "label.choice.on" : "label.choice", {}, [
      omniaEl("input", {
        type: "radio", name: "row-" + row.name, value: option.key, checked: option.key === row.chosen,
        "data-at": row.name + "-" + option.key.replace(/[^\w-]/g, "_"),
        onchange: () => this.maker.send("choose", {row: row.name, key: option.key}),
      }),
      omniaEl("i"),
      ...this.words(option),
    ]);
  }

  words(option) {
    return [
      omniaEl("span.choice-name", {text: option.name}),
      option.hint ? omniaEl("small", {title: option.hint, text: option.hint}) : null,
    ].filter(Boolean);
  }

  tick(tick) {
    return omniaEl("label.compare", {title: tick.why || null}, [
      omniaEl("input", {
        type: "checkbox", checked: tick.on, disabled: tick.off, "data-at": "compare",
        onchange: (event) => this.maker.send("compare", {on: event.target.checked}),
      }),
      omniaEl("span", {text: tick.text}),
    ]);
  }

  look() {
    this.strip.look(this.talk);
    if (this.talk) {
      omniaFill(this.large, omniaWave(this.pictures.wave, 96));
    } else {
      omniaFill(this.large, this.pictures.large
        ? omniaEl("img", {src: this.pictures.large, alt: ""}) : null);
    }
  }

  heard(topic, what) {
    if (topic === "over") {
      this.hero.classList.toggle("over", what);
    } else if (["film", "still", "large", "wave"].indexOf(topic) >= 0) {
      this.look();
    }
  }
}

/** What stands over the work under way: the still of the scene at hand, or the episode's wave. */
class HandView {
  constructor(maker) {
    this.pictures = maker.store;
    this.element = omniaEl("div.reel");
  }

  update(state) {
    this.talk = state.talk;
    this.share = state.work.share;
    if (!this.drawn || this.talk) {
      this.look();
    }
  }

  look() {
    this.drawn = true;
    if (this.talk) {
      const wave = omniaWave(this.pictures.wave, 96), bars = wave.children;
      for (let n = 0; n < bars.length * this.share; n += 1) {
        bars[n].className = "past";
      }
      omniaFill(this.element, wave);
      return;
    }
    const src = this.pictures.hand || this.pictures.large;
    omniaFill(this.element, src ? omniaEl("img", {src: src, alt: ""}) : null);
  }

  heard(topic) {
    if (topic === "hand" || topic === "large") {
      this.look();
    }
  }
}

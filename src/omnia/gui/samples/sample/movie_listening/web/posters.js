/** @fileoverview My films: posters on a shelf. A press on one goes straight to its deck. */

/** Keeps the pictures: they come one by one, and the shelf may be drawn again meanwhile. */
class Posters {
  constructor() {
    this.of = {};
  }

  heard(topic, what) {
    if (topic === "cover") {
      this.of[what.name] = what;
    }
  }

  /** What stands on the poster of `name`: its still, its wave, or its first letter until then. */
  picture(name) {
    const got = this.of[name];
    if (got && got.src) {
      return omniaEl("img", {src: got.src, alt: ""});
    }
    if (got && got.wave) {
      return omniaEl("span.poster-wave", {"aria-hidden": "true"}, got.wave.map(function (level) {
        return omniaEl("i", {style: "height:" + Math.max(6, level) + "%"});
      }));
    }
    return omniaEl("span.poster-letter", {"aria-hidden": "true", text: name.trim().charAt(0).toUpperCase()});
  }
}

/** The films are being read. */
class LookingView {
  mount(body) {
    body.appendChild(omniaEl("div.curtain", {}, omniaEl("div.screen", {}, [
      omniaEl("h1", {"data-first": true, tabIndex: -1, text: t("Looking for your films…", "Đang tìm phim của bạn…")}),
      omniaEl("div.mk-bar.reading", {}, omniaEl("b")),
    ])));
  }

  update() {}
}

/** The shelf; or, with nothing on it, the empty screen. */
class ShelfView {
  constructor(maker) {
    this.maker = maker;
  }

  mount(body) {
    this.body = body;
  }

  update(state) {
    const none = !state.films.length && !state.waiting.length;
    omniaFill(this.body, none ? this.empty(state) : this.shelf(state));
    this.maker.setFoot({
      said: [none ? "" : t("Press a film to go to its deck.", "Bấm vào phim để vào deck của nó.")],
      buttons: [{
        name: "add", text: t("Add a film…", "Thêm phim…"), main: none, press: () => this.maker.send("add"),
      }],
    });
  }

  empty(state) {
    return omniaEl("div.curtain", {}, omniaEl("div.screen", {}, [
      omniaEl("h1", {"data-first": true, tabIndex: -1, text: t("No film yet", "Chưa có phim nào")}),
      omniaSay(state.say) || omniaEl("p", {
        text: t("The films and podcasts you add stand here.", "Phim và podcast bạn thêm sẽ nằm ở đây."),
      }),
    ]));
  }

  shelf(state) {
    this.pictures = {};
    return omniaEl("div.shelf-page", {}, [
      omniaEl("h1", {"data-first": true, tabIndex: -1, text: t("My films", "Phim của tôi")}),
      omniaSay(state.say),
      omniaEl("ul.shelf", {}, state.waiting.map((film) => this.waits(film)).concat(
        state.films.map((film) => this.poster(film)))),
    ]);
  }

  poster(film) {
    const picture = this.pictures[film.name] = omniaEl("span.poster-picture", {}, this.maker.store.picture(film.name));
    return omniaEl("li.poster", {}, omniaEl("button.poster-open", {
      type: "button", title: film.deck, onclick: () => this.maker.send("open", {name: film.name}),
    }, [
      picture,
      omniaEl("b", {text: film.name}),
      omniaEl("small", {text: film.size}),
      omniaEl("span.poster-bar", {"aria-hidden": "true"}, omniaEl("i", {style: "width:" + film.share * 100 + "%"})),
      omniaEl("small", {text: film.studied}),
    ]));
  }

  /** A film whose scenes are made and not added: it goes on where it was left. */
  waits(film) {
    return omniaEl("li.poster.poster-waits", {}, [
      omniaEl("button.poster-open", {
        type: "button", onclick: () => this.maker.send("go_on", {name: film.name}),
      }, [
        omniaEl("span.poster-picture", {}, omniaEl("span.poster-more", {text: t("Look and add", "Xem và thêm")})),
        omniaEl("b", {text: film.name}),
        omniaEl("small", {text: film.said}),
      ]),
      omniaEl("button.mk-link", {
        type: "button", onclick: () => this.maker.send("drop", {name: film.name}),
        "aria-label": t("Throw {name} away", "Bỏ {name}", {name: film.name}), text: t("Throw away", "Bỏ đi"),
      }),
    ]);
  }

  heard(topic, what) {
    const picture = topic === "cover" && this.pictures && this.pictures[what.name];
    if (picture) {
      omniaFill(picture, this.maker.store.picture(what.name));
    }
  }
}

const omniaMaker = new OmniaMaker("film_shelf", {
  look: () => new LookingView(),
  shelf: (maker) => new ShelfView(maker),
}, new Posters());

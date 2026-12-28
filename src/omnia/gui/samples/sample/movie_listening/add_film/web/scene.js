/** @fileoverview One scene of the sheet on the screen: its clip, its lines, and whether it stays. */
class SceneView {
  /** @param {!SheetView} sheet The sheet it is on. */
  constructor(sheet) {
    this.sheet = sheet;
    this.open = null;
    this.clip = new OmniaClip(() => this.broken());
    this.element = omniaEl("div.scene", {hidden: true});
  }

  show(scene) {
    this.clip.drop();
    this.open = scene;
    this.screen = omniaEl("div.scene-screen", {}, this.sheet.pictures.scene(scene.number));
    this.keep = omniaEl("input", {type: "checkbox", onchange: () => this.sheet.tick(scene.number)});
    this.title = omniaEl("h1", {tabIndex: -1, text: scene.title});
    const shown = this.sheet.shown, at = shown.indexOf(scene);
    const step = (by, sign, name) => omniaEl("button.mk-other.step", {
      type: "button", disabled: !shown[at + by], "aria-label": name, title: name,
      onclick: () => this.sheet.open(shown[at + by].number), text: sign,
    });
    omniaFill(this.element, [
      omniaEl("div.scene-side", {}, [
        this.screen,
        omniaEl("div.scene-under", {}, [
          omniaEl("label.keep", {}, [this.keep, omniaEl("span", {text: t("Add this one", "Thêm đoạn này")})]),
          omniaEl("span.scene-steps", {}, [
            step(-1, "‹", t("The one before", "Đoạn trước")),
            omniaEl("span", {text: at + 1 + " / " + shown.length}),
            step(1, "›", t("The next one", "Đoạn sau")),
          ]),
        ]),
        this.title,
        omniaEl("p.scene-when", {text: scene.at + " · " + scene.length}),
        scene.about ? omniaEl("p.scene-about", {text: scene.about}) : null,
        ...scene.reasons.map((reason) => omniaSay(reason)),
      ]),
      omniaEl("div.scene-text", {},
        omniaEl("ol.lines", {}, scene.lines.map((line) => this.line(line)))),
    ]);
    this.element.hidden = false;
    this.ticked();
    this.title.focus();
    this.sheet.maker.send("clip", {number: scene.number});
  }

  /** A line plays from where it begins. */
  line(line) {
    return omniaEl(line.why ? "li.line-look" : "li", {},
      omniaEl("button", {type: "button", onclick: () => this.clip.from(line.from)}, [
        omniaEl("span.line-at", {text: line.at}),
        omniaEl("span.line-words", {}, [
          omniaEl("span.line-en", {lang: "en", text: line.text}),
          line.vi ? omniaEl("span.line-vi", {lang: "vi", text: line.vi}) : null,
          line.why ? omniaEl("span.line-why", {text: line.why}) : null,
        ]),
      ]));
  }

  ticked() {
    if (this.open) {
      this.keep.checked = this.sheet.keeps(this.open.number);
    }
  }

  /** The clip asked for is here; another scene may be on screen by now. */
  play(what) {
    if (!this.open || what.number !== this.open.number) {
      return;
    }
    if (!what.src) {
      this.broken();
      return;
    }
    const media = this.clip.take(what.src, {controls: true, playsinline: true});
    if (this.open.sound) {
      // The wave stays: a sound has nothing else to look at.
      omniaPut(this.screen, media);
      media.addEventListener("timeupdate", () => this.follow(media));
    } else {
      omniaFill(this.screen, media);
    }
  }

  /** The wave fills as the sound goes on. */
  follow(media) {
    const wave = this.screen.children[0], share = media.currentTime / (media.duration || 1);
    [].forEach.call(wave.children, (bar, number) => {
      bar.className = number < wave.children.length * share ? "past" : "";
    });
  }

  /** This web view cannot play it: the computer's own player can. */
  broken() {
    const number = this.open && this.open.number;
    if (!number) {
      return;
    }
    this.clip.drop();
    omniaFill(this.screen, [
      this.sheet.pictures.scene(number),
      omniaSay(t("It cannot be played here.", "Không phát được ở đây."), omniaEl("button.mk-link", {
        type: "button", onclick: () => this.sheet.maker.send("play_outside", {number: number}),
        text: t("Play it in your own player", "Phát bằng trình phát của máy"),
      })),
    ]);
  }

  close() {
    this.clip.drop();
    this.open = null;
    this.element.hidden = true;
    this.element.textContent = "";
  }
}

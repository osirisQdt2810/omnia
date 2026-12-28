/** @fileoverview The first step: the curtain, and the screen a film is dropped on. */
class OpeningView {
  constructor(maker) {
    this.maker = maker;
  }

  mount(body) {
    this.screen = omniaEl("div.screen");
    this.curtain = omniaEl("div.curtain", {}, this.screen);
    body.appendChild(this.curtain);
  }

  update(state) {
    const title = state.reading
      ? t("Reading {name}…", "Đang đọc {name}…", {name: state.asked})
      : state.asked || t("Drop a film or a podcast here", "Thả phim hoặc podcast vào đây");
    const choose = omniaEl("button", {
      type: "button", disabled: state.reading, onclick: () => this.maker.send("pick_film"),
      text: state.asked ? t("Choose another file", "Chọn file khác") : t("Choose a file", "Chọn file"),
    });
    choose.className = state.asked ? "mk-link" : "mk-go";
    omniaFill(this.screen, [
      omniaEl("h1", {"data-first": true, tabIndex: -1, text: title}),
      state.reading ? omniaEl("div.mk-bar.reading", {}, omniaEl("b")) : null,
      state.codec ? this.codec(state) : null,
      omniaSay(state.say),
      choose,
      state.asked ? null : omniaEl("small", {text: state.kinds}),
    ]);
    if (state.reading || state.codec === "installing") {
      this.maker.announce(state.reading ? title : state.codec_said);
    }
    this.maker.setFoot({
      said: [t(
        "Omnia cuts it into short scenes with English, Vietnamese and sound. You see them all before anything is added.",
        "Omnia cắt nó thành các cảnh ngắn có tiếng Anh, tiếng Việt và âm thanh. Bạn xem hết rồi mới thêm.")],
      buttons: [{
        name: "shelf", text: t("My films", "Phim của tôi"), press: () => this.maker.send("shelf"),
      }],
    });
  }

  /** What a film is read with is not installed yet: said, with its button. */
  codec(state) {
    const busy = state.codec === "installing";
    return omniaEl("div.codec", {}, [
      omniaEl("p", {text: state.codec_said}),
      busy ? omniaEl("div.mk-bar.reading", {}, omniaEl("b")) : omniaEl("button.mk-go", {
        type: "button", onclick: () => this.maker.send("install"), text: t("Install", "Cài"),
      }),
    ]);
  }

  heard(topic, what) {
    if (topic === "over") {
      this.screen.classList.toggle("over", what);
    }
  }
}

/** @fileoverview The window's steps: the player on the left goes with each of them. */

/** The tapes being made: the player turns, and the page says where the work is. */
class MakingView {
  constructor(maker) {
    this.room = new TapeRoom();
    this.work = new OmniaWork(maker, {element: null});
  }

  mount(body) {
    const book = omniaEl("div.book");
    omniaPut(body, [this.room.element, book]);
    this.work.mount(book);
    this.room.turns(true);
  }

  update(state) {
    this.room.says(t(
      "The player listens to each tape, line by line.", "Máy đang nghe từng băng, từng câu một."));
    this.room.label(state.label);
    this.room.shows([[(state.at || "…") + " / " + state.count, t("tapes", "băng")]]);
    this.work.update(state);
  }
}

const omniaMaker = new OmniaMaker("add_tapes", {
  choose: (maker) => new DeckView(maker),
  work: (maker) => new MakingView(maker),
  review: (maker) => new DoubtView(maker),
});

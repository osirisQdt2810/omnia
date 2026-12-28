/** @fileoverview The window's steps, put in the frame. */
const omniaMaker = new OmniaMaker("add_film", {
  open: (maker) => new OpeningView(maker),
  choose: (maker) => new ChoosingView(maker),
  work: (maker) => new OmniaWork(maker, new HandView(maker)),
  review: (maker) => new SheetView(maker),
}, new FilmPictures());

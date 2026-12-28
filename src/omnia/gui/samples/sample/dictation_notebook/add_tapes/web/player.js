/**
 * @fileoverview The left side: the wall with a framed note, and the cassette player that says what
 * goes on (`TapeRoom`). The cassette and the plant are the cards' own drawing.
 */
const TAPE_REEL = '<circle r="13.5" fill="#fffaf0"></circle><g fill="none" stroke="#3b2a20" ' +
  'stroke-width="3.6" stroke-linecap="round"><path d="M0-1V-8M1 1l6 4M-1 1l-6 4"></path></g>' +
  '<circle r="3" fill="#3b2a20"></circle>';
const TAPE_CASSETTE = '<svg viewBox="0 0 192 136" aria-hidden="true">' +
  '<rect x="3" y="3" width="186" height="130" rx="13" class="shell"></rect>' +
  '<rect x="17" y="16" width="158" height="104" rx="7" class="inlay"></rect>' +
  '<rect x="24" y="23" width="144" height="29" rx="4" class="label"></rect>' +
  '<text x="96" y="43.5" text-anchor="middle" class="label-text"></text>' +
  '<rect x="33" y="62" width="126" height="50" rx="23" class="window"></rect>' +
  '<circle class="wound" cx="64" cy="87" r="24"></circle><circle class="wound" cx="128" cy="87" r="17"></circle>' +
  '<g transform="translate(64 87)"><g class="turn">' + TAPE_REEL + '</g></g>' +
  '<g transform="translate(128 87)"><g class="turn">' + TAPE_REEL + '</g></g>' +
  '<path d="M80 121l3-8h26l3 8z" class="window"></path></svg>';
const TAPE_PLANT = '<svg viewBox="0 0 70 78" aria-hidden="true"><path class="stem" d="M35 52V30"></path>' +
  ["M35 46q-20 2-26-12 20-5 26 12z", "M35 42q20 0 26-14-20-3-26 14z",
    "M35 34q-18-3-20-18 18 0 20 18z", "M35 32q16-4 18-19-17 2-18 19z"].map(function (leaf) {
    return '<path class="leaf" d="' + leaf + '"></path>';
  }).join("") +
  '<path class="pot" d="M19 51h32l-4 24H23z"></path><path class="rim" d="M16 48h38v8H16z"></path></svg>';

class TapeRoom {
  constructor() {
    this.note = omniaEl("div.frame-in");
    this.cassette = omniaEl("div.cassette");
    this.cassette.innerHTML = TAPE_CASSETTE;
    this.display = omniaEl("div.display");
    this.keys = omniaEl("div.keys");
    this.player = omniaEl("div.player", {}, omniaEl("div.panel", {}, [
      this.cassette, omniaEl("div.panel-side", {}, [this.display, this.keys])]));
    const plant = omniaEl("div.plant");
    plant.innerHTML = TAPE_PLANT;
    this.element = omniaEl("div.room", {}, omniaEl("div.wall", {}, [
      omniaEl("div.hang", {}, omniaEl("div.frame", {}, this.note)),
      omniaEl("div.deck", {}, [plant, this.player]),
    ]));
  }

  /** What the framed note says. */
  says(text) {
    this.note.textContent = text;
  }

  /** What stands on the cassette. */
  label(text) {
    const label = this.cassette.querySelector(".label-text");
    if (label) {
      label.textContent = text;
    }
  }

  /** Whether the reels turn. */
  turns(on) {
    this.player.classList.toggle("playing", on);
  }

  /** The display: cells of a big word over a small one. */
  shows(cells) {
    omniaFill(this.display, cells.map((cell) => omniaEl("div.cell", {}, [
      omniaEl("b", {text: String(cell[0])}), omniaEl("small", {text: cell[1]})])));
  }
}

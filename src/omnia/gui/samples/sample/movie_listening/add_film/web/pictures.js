/**
 * @fileoverview What there is to see of a film and its scenes: `FilmPictures` keeps it for every
 * step, and `omniaWave` draws a sound where there is no picture.
 */

/**
 * A sound as bars.
 * @param {?Array<number>} levels How loud each is, 0 to 100; null: not known yet, a flat line.
 * @param {number=} bars How many flat ones stand there until then.
 * @return {!Element}
 */
function omniaWave(levels, bars) {
  const known = levels && levels.length;
  const heights = known ? levels : new Array(bars || 32).fill(0);
  return omniaEl("div.wave" + (known ? "" : ".wave-flat"), {"aria-hidden": "true"},
    heights.map(function (level) {
      return omniaEl("i", {style: "height:" + Math.max(6, level) + "%"});
    }));
}

/** Keeps what Python hands over beside the state. */
class FilmPictures {
  constructor() {
    this.clear();
  }

  clear() {
    this.stills = [];
    this.large = "";
    this.wave = null;
    this.hand = "";
    this.of = {stills: {}, waves: {}};
  }

  heard(topic, what) {
    if (topic === "film") {
      this.clear();
    } else if (topic === "still") {
      this.stills[what.number] = what.src;
    } else if (topic === "scenes") {
      this.of = {stills: what.stills || this.of.stills, waves: what.waves || this.of.waves};
    } else if (topic === "large" || topic === "wave" || topic === "hand") {
      this[topic] = what;
    }
  }

  /** The picture of scene `number`: its still, or the wave of its sound. */
  scene(number) {
    const src = this.of.stills[number];
    return src ? omniaEl("img", {src: src, alt: ""}) : omniaWave(this.of.waves[number]);
  }
}

/**
 * @fileoverview A clip played in the window: `OmniaClip`.
 *
 * A page is not let near the files of the computer, so Python hands the clip over as a data address;
 * it is kept as a blob, which can be moved about in, and let go of when another takes its place.
 */
class OmniaClip {
  /**
   * @param {function()} broken Called when this web view cannot play it.
   */
  constructor(broken) {
    this.broken = broken;
    this.media = null;
    this.url = "";
  }

  /**
   * Take the clip at data address `src`; the element that plays it comes back at once.
   * @param {string} src Its data address.
   * @param {!Object} attrs Attributes for the element, as `omniaEl` takes them.
   * @return {!Element} A video, or an audio for a sound.
   */
  take(src, attrs) {
    this.drop();
    const media = omniaEl(src.indexOf("data:audio") === 0 ? "audio" : "video", attrs);
    this.media = media;
    media.addEventListener("error", () => {
      if (this.media === media) {
        this.broken();
      }
    });
    fetch(src).then((answer) => answer.blob()).then((blob) => {
      if (this.media !== media) {
        return;
      }
      this.url = URL.createObjectURL(blob);
      media.src = this.url;
      this.play();
    });
    return media;
  }

  play() {
    const started = this.media && this.media.play && this.media.play();
    // Not let start by itself: its own button does.
    if (started && started.catch) {
      started.catch(function () {});
    }
  }

  /** Play from `seconds` on. */
  from(seconds) {
    if (this.media) {
      this.media.currentTime = Math.max(0, seconds);
      this.play();
    }
  }

  /** Stop it and let go of it. */
  drop() {
    if (this.media && this.media.pause) {
      this.media.pause();
    }
    if (this.url) {
      URL.revokeObjectURL(this.url);
    }
    this.media = null;
    this.url = "";
  }
}

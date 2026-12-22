/**
 * @fileoverview Answer-side answer-grading probe injected into the reviewer. Measures Anki's
 * typed-answer comparison markup (.typeGood/.typeBad/.typeMissed), polling briefly for
 * late-rendered markup, then ALWAYS reports a `rated` result — including the empty/no-markup
 * case (ratio 0). Non-type-answer cards (no #typeans) report nothing.
 *
 * Spaces, hyphens and apostrophes only join or split words ("pom-pom", "pom pom", "pompom";
 * "lobster pot", "lobsterpot"), so they are not counted on either side: a word typed joined or
 * apart is not a wrong letter.
 *
 * Anki's comparison is case-sensitive. The result also carries `caseless`, the same measure
 * with every stretch that differs from the key only by case counted right; Python grades by it
 * where the card's settings say case does not count (`case_sensitive`).
 */

(function () {
  /**
   * Post a fire-and-forget Omnia op (best-effort).
   * @param {string} op The op name.
   * @param {!Object} data The op payload.
   */
  function send(op, data) {
    try {
      pycmd("omnia:" + JSON.stringify({plugin: "answer_grading", op: op, data: data}));
    } catch (e) {}
  }

  // What joins or splits words: whitespace, hyphens and dashes, apostrophes.
  const JOINERS = /[\s\-‐-―'’]/g;

  /**
   * An element's text without the characters that only join or split words (`JOINERS`).
   * @param {!Element} node
   * @return {string}
   */
  function letters(node) {
    return (node.textContent || "").replace(JOINERS, "");
  }

  /**
   * Sum the text length of every element matching `selector` under `root`, without the
   * characters that only join or split words (`JOINERS`).
   * @param {!Element} root The root element to search.
   * @param {string} selector The CSS selector.
   * @return {number}
   */
  function textLen(root, selector) {
    let n = 0;
    const els = root.querySelectorAll(selector);
    for (let i = 0; i < els.length; i++) {
      n += letters(els[i]).length;
    }
    return n;
  }

  /**
   * The result to report for these character counts.
   * @param {number} good
   * @param {number} bad
   * @param {number} miss
   * @return {{ratio: number, hasGood: boolean, hasBad: boolean, hasMiss: boolean}}
   */
  function measure(good, bad, miss) {
    const denom = good + bad + miss;
    // A mark over a joiner alone ("pom pom" for "pom-pom") is no mistake.
    return {
      ratio: denom ? good / denom : 0.0,
      hasGood: good > 0,
      hasBad: bad > 0,
      hasMiss: miss > 0,
    };
  }

  /**
   * One line of Anki's comparison cut at its right stretches: the marked letters between two
   * of them, with how many are wrong (typed) and how many missing.
   * @param {!Array<!Element>} nodes The line's elements, in order.
   * @return {!Array<{text: string, bad: number, miss: number}>}
   */
  function gaps(nodes) {
    const found = [{text: "", bad: 0, miss: 0}];
    nodes.forEach(function (node) {
      const gap = found[found.length - 1];
      const text = letters(node);
      if (node.classList.contains("typeGood")) {
        found.push({text: "", bad: 0, miss: 0});
      } else if (node.classList.contains("typeBad")) {
        gap.text += text;
        gap.bad += text.length;
      } else if (node.classList.contains("typeMissed")) {
        gap.text += text;
        gap.miss += text.length;
      }
    });
    return found;
  }

  /**
   * The measure with every stretch that differs from the key only by case counted right.
   *
   * Anki writes what was typed, an arrow (#typearrow), then the key; a right stretch is the
   * same on both lines, so the k-th stretch between right ones on one line faces the k-th on
   * the other. Lines that do not cut the same way (or one line: the answer was right) leave
   * the measure as it is.
   * @param {!Element} box The #typeans element.
   * @param {number} good
   * @param {number} bad
   * @param {number} miss
   * @return {{ratio: number, hasGood: boolean, hasBad: boolean, hasMiss: boolean}}
   */
  function caseless(box, good, bad, miss) {
    const nodes = Array.prototype.slice.call(box.children);
    const arrow = nodes.findIndex(function (node) { return node.id === "typearrow"; });
    if (arrow < 0) {
      return measure(good, bad, miss);
    }
    const typed = gaps(nodes.slice(0, arrow));
    const key = gaps(nodes.slice(arrow + 1));
    if (typed.length !== key.length) {
      return measure(good, bad, miss);
    }
    typed.forEach(function (gap, k) {
      const other = key[k];
      if (gap.text && gap.text.toLowerCase() === other.text.toLowerCase()) {
        good += gap.bad + gap.miss + other.bad + other.miss;
        bad -= gap.bad + other.bad;
        miss -= gap.miss + other.miss;
      }
    });
    return measure(good, bad, miss);
  }

  let tries = 0;

  /** Probe the typed-answer markup, polling for late renders, then report the result. */
  function run() {
    tries++;
    const el = document.getElementById("typeans");
    if (!el) {
      return; // not a type-answer card
    }

    const hadMarkup = [".typeGood", ".typeBad", ".typeMissed"].some(function (selector) {
      return el.querySelector(selector) != null;
    });

    if (hadMarkup) {
      const goodLen = textLen(el, ".typeGood");
      const badLen = textLen(el, ".typeBad");
      const missLen = textLen(el, ".typeMissed");
      const result = measure(goodLen, badLen, missLen);
      result.caseless = caseless(el, goodLen, badLen, missLen);
      send("rated", result);
      return;
    }

    if (tries < 40) {
      setTimeout(run, 50);
      return;
    }

    // No markup after polling: an empty typed answer. ratio 0 forces Hard.
    send("rated", {ratio: 0.0, hasGood: false, hasBad: false, hasMiss: false});
  }

  run();
})();

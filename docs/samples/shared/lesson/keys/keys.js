/* The keyboard of a lesson card. Written in docs/samples/shared/lesson/keys/keys.js: edit it there;
   it comes before LessonCard, whose lesson it answers for.
   A question that is asked takes every key: a number picks, Enter and Space are its main button, R
   plays it again, and with a box on screen any other sign is typed there, wherever the keyboard
   was. Anki has keys of its own for most of them and takes them before the page: told(on) has
   them held while a question is asked, a box has the keyboard or holds words, or something is open
   over the card, on either side; and only while the page has the keyboard: after a press in Anki's
   own bars, Space and Enter are Anki's again.
   of(o) -> the keys of one lesson. o: root; lesson; back; written, paragraphs, keyed:
     LessonCard's; field(): its answer box; asking(): a question is on screen, not answered; plays(): R has something to
     play there; press(), hide(), pick(k), draw(key), move(step): what keys do; told(on).
   keys: hold() (what is asked changed), own(box) (the text box on screen), clear() (none is),
     wrote() (it holds words), refocus() (what was over the card is closed). */
window.LessonKeys = (function () {
  /* One key listener for the page's life; it answers for the lesson on screen. */
  function listen(keys, o) {
    window.__lessonKeys = {root: o.root, run: keys.run, hold: keys.hold, over: function () { return !!o.lesson.over; }};
    if (window.__lessonKeysBound) return;
    window.__lessonKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var on = window.__lessonKeys, joined = ev.ctrlKey || ev.metaKey;
      if (!on || !on.root.isConnected || ev.altKey || joined && ev.key !== "Enter" || ev.isComposing) return;
      var over = on.over(), took = on.run(ev.key, ev.target, joined, ev.shiftKey);
      if (!took) return;
      if (took !== "typed") ev.preventDefault();
      /* What is read over the card takes its key alone: Esc closes it, and never the microphone. */
      if (over && ev.stopImmediatePropagation) ev.stopImmediatePropagation();
      else ev.stopPropagation();
    }, true);
    ["focus", "blur"].forEach(function (type) {
      if (window.addEventListener) window.addEventListener(type, function () { if (window.__lessonKeys.root.isConnected) window.__lessonKeys.hold(); });
    });
  }

  function of(o) {
    var keys = {}, lesson = o.lesson, box = null, held = false;
    keys.wrote = function () { return !!box && !!String(box.value || "").trim(); };
    keys.hold = function () {
      var on = document.activeElement, opener = !!on && !!on.classList && on.classList.contains("lc-opener") && o.root.contains(on);
      var want = !!lesson.over || opener || !!box && on === box || keys.wrote() || !o.back && o.asking();
      if (document.hasFocus && !document.hasFocus()) want = false;
      if (want === held || o.told(want) === false) return;
      held = want;
    };
    keys.clear = function () { box = null; };
    keys.own = function (one) {
      box = one;
      ["focus", "blur"].forEach(function (type) { one.addEventListener(type, keys.hold); });
    };
    keys.refocus = function () {
      var to = box || o.root.querySelector(".lc-body .lc-wide");
      if (to && typeof pycmd === "function") to.focus({preventScroll: true});
      keys.hold();
    };
    /* Whether the card used the key; "typed": it goes into the box, which has the keyboard now. */
    keys.run = function (key, target, joined, shifted) {
      var tag = target && target.tagName || "", button = tag === "BUTTON" && o.root.contains(target), go = key === "Enter" || key === " ";
      if (joined && !o.written) return false;
      if (lesson.over) {
        if (key === "Escape") lesson.over();
        return key === "Escape" || go && tag !== "BUTTON";
      }
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
        if (key === "Escape") target.blur();
        else if (key === "Enter" && target === o.field() && (joined || !o.paragraphs && !(shifted && o.written))) o.press();
        else return false;
        return true;
      }
      if (key === "Escape") {
        o.hide();
        return true;
      }
      if (joined || go && (o.back || button)) return false;
      /* Space goes on with words begun, and never hands them in. */
      if (box && key.length === 1 && o.asking() && (keys.wrote() || key !== " " && !(/^r$/i.test(key) && o.plays()))) {
        box.focus({preventScroll: true});
        return "typed";
      }
      if (go) {
        if (target && target.classList && target.classList.contains("lc-choose")) target.click();
        else o.press();
        return true;
      }
      if (o.asking() && o.draw(key)) return true;
      if (/^[1-9]$/.test(key)) return o.keyed !== false && o.asking() && o.pick(key - 1);
      return key === "ArrowLeft" || key === "ArrowRight" ? o.move(key === "ArrowRight" ? 1 : -1) : false;
    };
    ["focusin", "focusout"].forEach(function (type) { o.root.addEventListener(type, function () { setTimeout(keys.hold, 0); }); });
    listen(keys, o);
    return keys;
  }
  return {of: of};
})();

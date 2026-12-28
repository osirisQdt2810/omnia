// Shortcuts: the key that submits an answer typed on a card. Run on each side shown, in the
// reviewer's page; ``plugins/reviewing/settings/answer_key/__init__.py`` puts the key in
// ``__KEY__`` ({key, command, alt, shift}, or null for Enter alone).
//
// One listener on the window, in the capture phase, hears a key before the box it is typed in.
// In a box that takes an answer (Anki's ``#typeans``, or one marked ``data-omnia-answer-box``)
// the chosen key becomes the Enter that box already understands, and a real Enter goes nowhere.
// With Enter alone every key is left alone. Keys of an input method still composing (Vietnamese,
// Japanese) are the input method's.
(function (key) {
  var known = window.omniaAnswerKey !== undefined;
  window.omniaAnswerKey = key;
  if (known) {
    return;  // it listens already, and reads the key at each press
  }

  function box(node) {
    return node && node.tagName === "INPUT" &&
      (node.id === "typeans" || node.hasAttribute("data-omnia-answer-box"));
  }

  function chosen(event) {
    var wanted = window.omniaAnswerKey;
    // "!" is Shift and a digit on one keyboard, a key of its own on another: only the sign counts.
    var sign = wanted.key.length === 1 && !/[a-z ]/i.test(wanted.key);
    return event.key.toLowerCase() === wanted.key.toLowerCase() &&
      !!(event.ctrlKey || event.metaKey) === wanted.command && !!event.altKey === wanted.alt &&
      (sign || !!event.shiftKey === wanted.shift);
  }

  // What a pressed Enter sends: Anki's box answers to the second, Omnia's to the first.
  function enter(node) {
    ["keydown", "keypress"].every(function (type) {
      return node.dispatchEvent(new KeyboardEvent(type,
        {key: "Enter", code: "Enter", bubbles: true, cancelable: true}));  // i18n: keep (a key's name)
    });
  }

  window.addEventListener("keydown", function (event) {
    var ours = !event.isTrusted;  // the Enter sent below
    if (ours || !window.omniaAnswerKey || event.isComposing || !box(event.target)) {
      return;
    }
    var submits = chosen(event);
    if (!submits && event.key !== "Enter") {
      return;
    }
    event.preventDefault();
    event.stopImmediatePropagation();
    if (submits && !event.repeat) {
      enter(event.target);
    }
  }, true);
})(__KEY__);

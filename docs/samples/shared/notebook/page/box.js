/* ----- the box: one input for the whole tape, laid over the blank at work, so that a phone keeps its
   keyboard from word to word ----- */
var field = null, fresher = -1, touched = false;
function makeBox() {
  field = el(root.querySelector(".dn-page"), "input", "dn-field dn-hand");
  field.type = "text";
  ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) { field.setAttribute(name, "off"); });
  field.setAttribute("spellcheck", "false");
  field.setAttribute("enterkeyhint", "next");
  field.setAttribute("aria-label", "Write the word");
  field.addEventListener("input", typed);
  field.addEventListener("focus", function () { steps.keyboard(true); });
  field.addEventListener("blur", function () { steps.keyboard(false); });
  field.addEventListener("click", function (ev) { if (ev && ev.stopPropagation) ev.stopPropagation(); });
}
/* Over the blank at work, or out of sight, the keyboard kept. */
function place() {
  var here = root.querySelector(".dn-blank.dn-here"), page = root.querySelector(".dn-page");
  field.classList.toggle("dn-away", !here);
  if (!here || !here.getBoundingClientRect || !page.getBoundingClientRect) return;
  var a = here.getBoundingClientRect(), b = page.getBoundingClientRect();
  field.style.left = a.left - b.left - 1 + "px";
  field.style.top = a.top - b.top - 1 + "px";
  field.style.width = a.width + "px";
  field.style.height = a.height + "px";
}
/* The keyboard is the box's at once on a computer; a phone's opens when the learner touches it. */
function focusBox(asked) {
  if (asked) touched = true;
  if (BACK || finished || reading || !LIVE && !touched) return;
  field.focus({preventScroll: true});
}
function select() { if (field.select) field.select(); }
/* The blank grows with what is written in it. */
function grow() {
  var here = root.querySelector(".dn-blank.dn-here");
  if (here) {
    empty(here);
    el(here, "span", "dn-fit", field.value);
    here.classList.remove("dn-bad");
  }
  place();
}

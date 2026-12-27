/* A card asked in steps, and Omnia: what the page says and hears, Voice and Auto, and Auto's own
   count where there is no Omnia. For any card that defines its steps itself (a film's lines, a
   lesson's ideas); how it looks is the card's. scripts/dev/sample_blocks.py copies this block: edit
   it here, never in a sample.
   With Omnia the feature lesson_walk ("Idea by Idea") lets Voice Answer and Auto Flip do for a step
   what they do for a card. The page says begin, away, ask, answer, shown, typing, focus, reading,
   switch …; it hears window.omniaLesson.take({type: …}). Every pycmd call is behind typeof pycmd.
   var steps = SampleSteps({auto: where this device remembers Auto, switched(): Voice or Auto
   changed, left(n): the seconds left, null for none, idle(): the count waits}).
   begin(data, heard) starts an exercise; tell(op, data, reply) says something once Omnia has
   answered; keyboard(on) while a box has it; turn("voice" | "auto") presses a switch, then(); count(n,
   done) counts for the page alone; hear(run) hands every message to run. */
function SampleSteps(options) {
  "use strict";
  var o = options || {}, facts = window.omniaCard, card = facts && facts.card_id ? facts.card_id : null;
  var steps = {omnia: null, voice: false, auto: false, live: true}, typing = false, timer = 0;
  function to(plugin, op, data, reply) {
    if (typeof pycmd !== "function" || !card) return;
    data.card_id = card;
    pycmd("omnia:" + JSON.stringify({plugin: plugin, op: op, data: data}), reply || function () { /* nothing to do */ });
  }
  function post(op, data, reply) { to("lesson_walk", op, data, reply); }
  function keep(value) {
    try {
      if (value === undefined) return window.localStorage.getItem(o.auto) === "1";
      window.localStorage.setItem(o.auto, value ? "1" : "0");
    } catch (e) { /* this card only */ }
    return !!value;
  }
  function take(reply) {
    steps.voice = !!reply.voice;
    steps.auto = !!reply.auto;
    if (!steps.auto) steps.left(null);
    if (o.switched) o.switched();
  }
  steps.post = post;
  steps.to = to;   /* another feature of Omnia, by its id */
  steps.tell = function (op, data, reply) { if (steps.omnia) post(op, data || {}, reply); };
  /* Without Omnia Auto is this device's own. */
  steps.alone = function () { take({auto: keep()}); };
  steps.begin = function (data, heard) {
    post("begin", data, function (r) {
      if (!r || !r.ok || !steps.live || heard && heard(r) === false) return;
      steps.omnia = r;
      if (typing) steps.tell("focus", {held: true});   /* a box had the keyboard before Omnia answered */
      take(r);
      if (o.begun) o.begun(r);
    });
  };
  steps.keyboard = function (on) {
    if (on === typing) return;
    typing = on;
    steps.tell("focus", {held: on});
  };
  steps.typing = function () { return typing; };
  steps.turn = function (what, then) {
    var on = !steps[what];
    if (!steps.omnia) {
      take({auto: keep(on)});
      then();
      return;
    }
    steps.tell("switch", {what: what, on: on}, function (r) {
      if (!r || !steps.live) return;
      take(r);
      then();
    });
  };
  steps.left = function (n) {
    clearTimeout(timer);
    if (o.left) o.left(n);
  };
  steps.count = function (n, done) {
    steps.left(null);
    if (steps.omnia || !steps.auto) return;
    steps.left(n);
    timer = setTimeout(function () {
      if (!steps.live) return;
      if (o.idle && o.idle()) steps.count(n, done);
      else if (n > 1) steps.count(n - 1, done);
      else done();
    }, 1000);
  };
  steps.hear = function (run) {
    window.omniaLesson = {take: function (message) { if (steps.live) run(message || {}); }};
  };
  steps.stop = function () {
    steps.left(null);
    steps.live = false;
  };
  return steps;
}

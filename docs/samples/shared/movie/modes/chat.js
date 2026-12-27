/* ----- Chat: talking about the scene ----- */
/* With Omnia the Assistant's panel opens beside the card (omnia:scene_chat) and the lines stay here to
   look at. Alone, the card shows its question, to answer aloud. */
var OPENING = parts(rows("talk")[0] || ""), CHATS = !BACK && LIVE && !!facts, chatting = false, begins = false;
if (!OPENING[0] || setting("chat", "starts", "") === "learner") OPENING = ["What happens in this scene? Tell it in your own words."];
TASKS.chat = CHATS ? "Talk about the scene in English." : "Answer aloud, in two or three sentences.";
function openChat() {
  hold();
  light(at);
  list.scrollTop = 0;   /* the question first */
  if (CHATS) toChat("open");
}
function toChat(op) { steps.to("scene_chat", op, {}, function (r) { if (r && r.error) sayChat(r.error); }); }
function leaveChat() { if (mode === "chat" && CHATS) toChat("close"); }
/* The panel is open, or no more. */
function hearChat(d) {
  if (d.act === "line") { touched = 0; go(at); return; }
  chatting = !!d.on;
  if (mode !== "chat") return;
  drawList();
  if (!chatting) list.scrollTop = 0;
}
function sayChat(text) {
  var said_ = list.querySelector(".mv-chat p");
  if (said_) said_.textContent = text;
}
/* Above the lines: the question, and how to begin or where the panel is. */
function drawChat() {
  if (chatting) return;
  var box = el(list, "div", "mv-chat");
  el(box, "small", "", "To talk about");
  el(box, "h2", "", OPENING[0]);
  el(box, "p", "", begins ? "You can begin: \u201c" + OPENING[1] + "\u201d" : "");
  var acts = el(box, "div", "mv-acts");
  if (OPENING[1] && !begins) {
    icon(button(acts, "mv-go mv-quiet", "How to begin", function () { begins = true; drawList(); list.scrollTop = 0; }), "bulb", true);
  }
  if (CHATS) icon(button(acts, "mv-go mv-wide", "Open the chat", openChat), "chat", true);
}

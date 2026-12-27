/* ----- the cassette and the plant ----- */
var REEL = '<circle r="13.5" fill="#fffaf0"></circle><g fill="none" stroke="#3b2a20" stroke-width="3.6" stroke-linecap="round"><path d="M0-1V-8M1 1l6 4M-1 1l-6 4"></path></g><circle r="3" fill="#3b2a20"></circle>';
var CASSETTE = '<svg class="dn-cassette" viewBox="0 0 192 136" aria-hidden="true"><rect x="3" y="3" width="186" height="130" rx="13" class="dn-shell"></rect><rect x="17" y="16" width="158" height="104" rx="7" class="dn-inlay"></rect>'
  + '<rect x="24" y="23" width="144" height="29" rx="4" class="dn-label"></rect><text x="96" y="43.5" text-anchor="middle" class="dn-label-text"></text><rect x="33" y="62" width="126" height="50" rx="23" class="dn-window"></rect>'
  + '<circle class="dn-wound" cx="64" cy="87" r="24"></circle><circle class="dn-wound" cx="128" cy="87" r="17"></circle><g transform="translate(64 87)"><g class="dn-reel">' + REEL + '</g></g><g transform="translate(128 87)"><g class="dn-reel">' + REEL + '</g></g>'
  + '<path d="M80 121l3-8h26l3 8z" class="dn-window"></path></svg>';
var LEAVES = ["M35 46q-20 2-26-12 20-5 26 12z", "M35 42q20 0 26-14-20-3-26 14z", "M35 34q-18-3-20-18 18 0 20 18z", "M35 32q16-4 18-19-17 2-18 19z"];
/* A leaf for each line that is all the learner's own, a flower for a whole tape. */
var PLANT = '<svg class="dn-plant" viewBox="0 0 70 78" aria-hidden="true"><path class="dn-stem" d="M35 52V30"></path>'
  + LEAVES.map(function (d) { return '<g class="dn-leaf"><path d="' + d + '"></path></g>'; }).join("")
  + '<g class="dn-flower"><path class="dn-stem" d="M35 32V14"></path><g transform="translate(35 12)">' + [0, 72, 144, 216, 288].map(function (a) { return '<ellipse cy="-6" rx="4.4" ry="6" transform="rotate(' + a + ')"></ellipse>'; }).join("") + '<circle r="3.6"></circle></g></g>'
  + '<path class="dn-pot" d="M19 51h32l-4 24H23z"></path><path class="dn-rim" d="M16 48h38v8H16z"></path></svg>';
/* A tape of more than four lines shares the leaves out among them. */
function drawPlant() {
  var right = lines.filter(function (_, i) { return state.done[i] && tally(i).share === 1; }).length;
  var leaves = lines.length ? Math.floor(right / lines.length * 4) : 0;
  [].forEach.call(root.querySelectorAll(".dn-leaf"), function (leaf, i) { leaf.classList.toggle("dn-out", i < leaves); });
  [].forEach.call(root.querySelectorAll(".dn-flower"), function (flower) { flower.classList.toggle("dn-out", over() && tally().share === 1); });
}

/* Which written words are one word, for the cards of the samples: British or American, short or
   long, digits or letters, one word or two. Not counted: capitals, marks around a word,
   apostrophes, hyphens, accents. The twin of core/language/spelling, held to it by a test that runs
   one table of cases on both; change the two together. scripts/dev/sample_blocks.py copies this
   block: edit it here, never in a sample.
   SampleWords.forms(word) -> every way of writing it, without spaces ([]: a mark nobody says);
   same(asked, given); compare(words, given) -> {ok: [true | false | null for a mark], extra}. */
var SampleWords = (function () {
  "use strict";
  /* [British, American], applied in order. */
  var RULES = [
    ["^axe$", "ax"],
    ["^jewellery$", "jewelry"],
    ["^omelette(?=s?$)", "omelet"],
    ["^programme(?=s?$)", "program"],
    ["^speciality$", "specialty"],
    ["^specialities$", "specialties"],
    ["^tyre(?=s?$)", "tire"],
    ["^whisky$", "whiskey"],
    ["^disc(?=s?$)", "disk"],
    ["^kerb(?=s?$)", "curb"],
    ["^appal(?=s?$)", "appall"],
    ["^acknowledgement", "acknowledgment"],
    ["^ageing", "aging"],
    ["^aluminium", "aluminum"],
    ["^artefact", "artifact"],
    ["^cheque", "check"],
    ["^cos(?=(y|ier|iest|ily|iness)$)", "coz"],
    ["^doughnut", "donut"],
    ["^draught", "draft"],
    ["^(distil|enrol|enthral|fulfil|instil)(?!l)", "$1l"],
    ["^grey", "gray"],
    ["^instalment", "installment"],
    ["^judgement", "judgment"],
    ["^(def|off|pret)ence", "$1ense"],
    ["^licence", "license"],
    ["^mould(?=(s|ed|ing|ings|er|ers|y|ier)?$)", "mold"],
    ["^moult(?=(s|ed|ing)?$)", "molt"],
    ["^moustache", "mustache"],
    ["^plough", "plow"],
    ["^practis(?=(e|es|ed|ing)$)", "practic"],
    ["^pyjama", "pajama"],
    ["^sceptic", "skeptic"],
    ["^(sk|w)ilful", "$1illful"],
    ["^smoulder", "smolder"],
    ["^sulph", "sulf"],
    ["^tranquillity", "tranquility"],
    ["^woollen", "woolen"],
    ["^yoghurt", "yogurt"],
    ["^(an|gyn|leuk)ae(?=m|sth|c)", "$1e"],
    ["^(arch|orthop|encyclop|p)ae(?=olog|d)", "$1e"],
    ["^haem", "hem"],
    ["^aesthet", "esthet"],
    ["^mediaeval", "medieval"],
    ["^diarrhoea", "diarrhea"],
    ["^foet(?=(us|uses|al)$)", "fet"],
    ["^oe(?=strogen|sophag)", "e"],
    ["^manoeuvre(?=s?$)", "maneuver"],
    ["^manoeuvred$", "maneuvered"],
    ["^manoeuvring$", "maneuvering"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)re(?=s?$)", "$1er"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)red$", "$1ered"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)ring$", "$1ering"],
    ["^(ana|cata|dia|mono|pro|epi|trave|homo)logue(?=s?$)", "$1log"],
    ["^(cata|dia)logu(?=(ed|er|ers|ing)$)", "$1log"],
    ["([aeiouy][a-z]*)our(?=(s|ed|ing|er|ers|able|ably|al|ally|ful|fully|less|ite|ites|hood|hoods|ist|ists|y|ly)?$)", "$1or"],
    ["([aeiouy][a-z]*[^aeiouy])is(?=(e|es|ed|er|ers|ing|able|ation|ations)$)", "$1iz"],
    ["([aeiouy][a-z]*l)ys(?=(e|es|ed|er|ers|ing)$)", "$1yz"],
    ["([aeiouy][a-z]*[aeo]|penci|stenci|counci|devi|tranqui)ll(?=(ed|ing|ings|er|ers|or|ors|ist|ists|ous|ously)$)", "$1l"]
  ];
  var KEPT = " amour amours analyses devour devours devoured ";
  var SHORT = {"can't": "can not", "dr": "doctor", "gonna": "going to", "gotta": "got to", "let's": "let us", "mr": "mister",
    "ok": "okay", "shan't": "shall not", "wanna": "want to", "won't": "will not"};
  var ENDINGS = [["n't", ["not"]], ["'re", ["are"]], ["'ve", ["have"]], ["'ll", ["will"]], ["'m", ["am"]],
    ["'d", ["would", "had"]], ["'s", ["is", "has"]]];
  var ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
  var TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split(" ");
  /* How many words each side may give up for one another: "he's" for "he is", "lamp post" for
     "lamppost". */
  var SPANS = [[1, 1], [1, 2], [2, 1], [1, 3]];
  var known = {};

  function american(word) {
    if (KEPT.indexOf(" " + word + " ") >= 0) return word;
    return RULES.reduce(function (w, rule) { return w.replace(rule.made || (rule.made = new RegExp(rule[0], "g")), rule[1]); }, word);
  }
  function name(part) {
    if (!/^[0-9]{1,2}$/.test(part)) return part;
    var n = Number(part);
    return n < 20 ? ONES[n] : TENS[Math.floor(n / 10)] + (n % 10 ? ONES[n % 10] : "");
  }
  function joined(text) {
    return text.split(/[^a-z0-9']+/).filter(Boolean).map(function (part) { return american(name(part).replace(/'/g, "")); }).join("");
  }
  function forms(word) {
    var key = " " + word;
    if (known[key]) return known[key];
    var bare = String(word).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[\u2018\u2019\u02bc`]/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, "");
    var found = [joined(bare)];
    if (Object.prototype.hasOwnProperty.call(SHORT, bare)) found.push(joined(SHORT[bare]));
    else ENDINGS.some(function (ending) {
      var at = bare.length - ending[0].length;
      if (at <= 0 || bare.slice(at) !== ending[0]) return false;
      ending[1].forEach(function (full) { found.push(joined(bare.slice(0, at)) + full); });
      return true;
    });
    known[key] = found.filter(Boolean);
    return known[key];
  }
  /* Every form of words said one after another. */
  function run(words) {
    return words.reduce(function (runs, word) {
      return [].concat.apply([], runs.map(function (r) { return forms(word).map(function (f) { return r + f; }); }));
    }, [""]);
  }
  function meet(asked, i, a, said, j, b) {
    if (i + a > asked.length || j + b > said.length) return false;
    var given = run(said.slice(j, j + b));
    return run(asked.slice(i, i + a)).some(function (f) { return given.indexOf(f) >= 0; });
  }
  function compare(words, given) {
    var at = [], i, j, best = [], used = 0;
    var ok = words.map(function (word, n) { if (!forms(word).length) return null; at.push(n); return false; });
    var asked = at.map(function (n) { return words[n]; });
    var said = String(given || "").split(/\s+/).filter(function (w) { return forms(w).length; });
    for (i = asked.length; i >= 0; i--) {
      best[i] = [];
      for (j = said.length; j >= 0; j--) {
        if (i === asked.length || j === said.length) { best[i][j] = 0; continue; }
        best[i][j] = SPANS.reduce(function (most, s) {
          return meet(asked, i, s[0], said, j, s[1]) ? Math.max(most, s[0] + best[i + s[0]][j + s[1]]) : most;
        }, Math.max(best[i + 1][j], best[i][j + 1]));
      }
    }
    for (i = j = 0; i < asked.length && j < said.length;) {
      var span = SPANS.filter(function (s) {
        return meet(asked, i, s[0], said, j, s[1]) && s[0] + best[i + s[0]][j + s[1]] === best[i][j];
      })[0];
      if (span) {
        for (var n = 0; n < span[0]; n++) ok[at[i + n]] = true;
        used += span[1];
        i += span[0];
        j += span[1];
      } else if (best[i][j + 1] >= best[i + 1][j]) j++;
      else i++;
    }
    return {ok: ok, extra: used < said.length};
  }
  function same(asked, given) {
    return forms(asked).some(function (f) { return forms(given).indexOf(f) >= 0; });
  }
  return {RULES: RULES.map(function (r) { return [r[0], r[1]]; }), SHORT: SHORT, ENDINGS: ENDINGS, forms: forms, same: same, compare: compare};
})();

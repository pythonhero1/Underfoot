// Cuts a contract into sentences and remembers where each one came from. The same code prepares the training data and runs in the browser.
const ABBR = /(?:\b(?:Inc|Corp|Co|Ltd|LLC|L\.L\.C|No|Nos|Sec|Art|Mr|Mrs|Ms|Dr|St|vs|v|e\.g|i\.e|etc|U\.S|U\.K|N\.A|L\.P|a\.m|p\.m|Ex|approx|cf)|\b[A-Z]|(?:^|\s)\(?[\divxlc]{1,4}(?:\.\d+)*)\.$/;
const MAX = 700;
export function split(text) {
  const out = [], push = (a, b) => { while (a < b && /\s/.test(text[a])) a++; while (b > a && /\s/.test(text[b - 1])) b--; if (b > a) out.push([a, b]); };
  // paragraphs: blank lines, or a line break before something that looks numbered
  const para = /\n[ \t]*\n+|\n(?=[ \t]*(?:\(?(?:\d{1,2}(?:\.\d+)*|[a-z]|[ivx]{1,4})[.)][ \t]|(?:ARTICLE|SECTION|Section|Article|EXHIBIT|SCHEDULE)\b|[A-Z][A-Z ,&-]{6,}\n))/g;
  let at = 0; const ps = []; for (const m of text.matchAll(para)) { ps.push([at, m.index]); at = m.index + m[0].length; } ps.push([at, text.length]);
  for (const [a, b] of ps) {
    let s = a; const p = text.slice(a, b);
    for (const m of p.matchAll(/[.;?!]["”’)]*(?=\s+["“‘(]*[A-Z\d(]|\s*$)|;(?=\s)/g)) { const e = a + m.index + m[0].length, bit = text.slice(s, e); if (m[0][0] === '.' && ABBR.test(text.slice(Math.max(s, e - 12), a + m.index + 1))) continue; if (bit.trim().length < 40 && e < b - 1) continue; push(s, e); s = e; }
    if (s < b) push(s, b);
  }
  // very long sentences are cut at a comma, and tiny leftovers join what follows
  const cut = []; for (let [a, b] of out) { while (b - a > MAX) { const w = text.slice(a, a + MAX), i = Math.max(w.lastIndexOf('; '), w.lastIndexOf(', '), w.lastIndexOf('\n')), j = i > 250 ? i + 1 : w.lastIndexOf(' ') > 250 ? w.lastIndexOf(' ') : MAX; cut.push([a, a + j]); a += j; } cut.push([a, b]); }
  return cut.filter(([a, b]) => /[A-Za-z]{2}/.test(text.slice(a, b)));
}
const tidy = s => s.replace(/\s+/g, ' ').trim(), HEAD = /^(?:(?:ARTICLE|SECTION|Section|Article)\s+)?[\dIVXivx.()a-zA-Z]{0,8}[.)]?\s*([A-Z][^.;:]{2,70})[.:]?$/;
// What the model reads for each sentence: the nearest heading and the end of the sentence before, then the sentence itself.
export function units(text) {
  let head = '', prev = ''; return split(text).map(([a, b]) => { const t = tidy(text.slice(a, b)), h = t.length < 80 && !/\b(shall|will|is|are|may|must)\b/.test(t) && HEAD.test(t); if (h) head = t; const u = { a, b, h, text: t, before: tidy(`${h ? '' : head} | ${prev.slice(-140)}`) }; if (!/^\W*\d*\s*Source:/.test(t)) prev = t; return u; });
}

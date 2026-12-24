// Turns text into the numbers the model reads (WordPiece, the same scheme the base model was trained with).
export class Tokens {
  constructor(vocab) { this.v = new Map(vocab.split('\n').map((w, i) => [w, i])); this.seen = new Map(); }
  word(w) { let r = this.seen.get(w); if (r) return r; r = []; if (w.length > 100) r = [100]; else { let s = 0; while (s < w.length) { let e = w.length, id; for (; e > s; e--) { id = this.v.get((s ? '##' : '') + w.slice(s, e)); if (id !== undefined) break; } if (id === undefined) { r = [100]; break; } r.push(id); s = e; } } this.seen.set(w, r); return r; }
  ids(text) { const t = text.replace(/[\u0000\ufffd]|[\p{Cc}\p{Cf}]/gu, c => /[\t\n\r]/.test(c) ? ' ' : '').toLowerCase().normalize('NFD').replace(/\p{Mn}/gu, ''); return (t.match(/[!-/:-@[-`{-~\p{P}]|[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]|[^\s!-/:-@[-`{-~\p{P}\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]+/gu) || []).flatMap(w => this.word(w)); }
  pair(before, text, ctx = 48, max = 176) { const a = this.ids(before).slice(-ctx), b = this.ids(text).slice(0, max - 3 - a.length); return { ids: [101, ...a, 102, ...b, 102], from: a.length + 2 }; }
}

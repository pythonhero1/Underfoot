// Runs the model over a contract and gathers the sentences into clauses. Used by the browser and by the accuracy test.
import { units } from './split.js';
export async function spot(ort, session, tokens, model, text, step = () => {}) {
  const us = units(text), enc = us.map((u, i) => ({ i, ...tokens.pair(u.before, u.text) })), order = [...enc].sort((a, b) => a.ids.length - b.ids.length), P = new Array(us.length), n = model.labels.length, size = 16, groups = []; for (let i = 0; i < order.length; i += size) groups.push(order.slice(i, i + size));
  groups.sort((a, b) => Math.min(...a.map(x => x.i)) - Math.min(...b.map(x => x.i))); // roughly top to bottom, so people can watch it read
  let done = 0; for (const g of groups) { const w = Math.max(...g.map(x => x.ids.length)), k = g.length, ids = new BigInt64Array(k * w), mask = new BigInt64Array(k * w), type = new BigInt64Array(k * w); g.forEach((x, r) => x.ids.forEach((t, c) => { ids[r * w + c] = BigInt(t); mask[r * w + c] = 1n; if (c >= x.from) type[r * w + c] = 1n; }));
    const T = d => new ort.Tensor('int64', d, [k, w]), o = (await session.run({ input_ids: T(ids), attention_mask: T(mask), token_type_ids: T(type) })).scores.data; g.forEach((x, r) => { P[x.i] = o.slice(r * n, r * n + n); }); done += k; step(done / us.length, g.map(x => ({ ...us[x.i], i: x.i, hits: hits(P[x.i], model) })), us.length); }
  return { units: us, P, clauses: gather(us, P, model) };
}
const hits = (p, m) => m.kinds.filter(k => p[k.at] >= k.min).map(k => ({ k: k.id, p: p[k.at] }));
export function gather(us, P, m) { // neighbouring sentences about the same thing become one clause, unless a new clause number starts; headings don't count
  const out = []; for (const k of m.kinds) { let c = null; us.forEach((u, i) => { const p = P[i][k.at]; if (p < k.min || u.h) return; if (c && i - c.last === 1 && !/^\(?(?:\d{1,2}(?:\.\d+)*|[a-z])[.)]?\s/.test(u.text) && u.b - c.a < 1500) { c.b = u.b; c.last = i; c.p = Math.max(c.p, p); } else out.push(c = { k: k.id, a: u.a, b: u.b, p, last: i }); }); }
  return out.sort((x, y) => x.a - y.a).map(({ last, ...c }) => ({ ...c, p: Math.round(c.p * 1000) / 1000 }));
}

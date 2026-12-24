// Turns CUAD (510 contracts, CC BY 4.0) into sentences with labels: node scripts/prepare.mjs <folder with CUADv1.json and test.json> <out folder>
import fs from 'fs'; import { units } from '../public/split.js';
const [, , D, O] = process.argv, all = JSON.parse(fs.readFileSync(`${D}/CUADv1.json`)).data, test = new Set(JSON.parse(fs.readFileSync(`${D}/test.json`)).data.map(d => d.title));
const skip = new Set(['Document Name', 'Parties', 'Agreement Date', 'Effective Date']); let labels = [], n = 0, lost = 0, tot = 0; const rows = { train: [], test: [] };
for (const d of all) { const p = d.paragraphs[0], t = p.context, us = units(t), truth = {}; us.forEach(u => u.y = []);
  for (const q of p.qas) { const k = q.question.match(/related to "(.+?)"/)[1]; if (skip.has(k)) continue; if (!labels.includes(k)) labels.push(k); truth[k] = q.answers.map(a => [a.answer_start, a.answer_start + a.text.length]);
    for (const [a, b] of truth[k]) { tot++; let hit = 0; for (const u of us) { const o = Math.min(b, u.b) - Math.max(a, u.a); if (o > 0 && (o >= .35 * (u.b - u.a) || o >= .6 * (b - a))) { hit++; if (!u.y.includes(k)) u.y.push(k); } } if (!hit) lost++; } }
  rows[test.has(d.title) ? 'test' : 'train'].push({ title: d.title, length: t.length, truth, units: us }); n += us.length; }
fs.writeFileSync(`${O}/labels.json`, JSON.stringify(labels)); for (const k of ['train', 'test']) fs.writeFileSync(`${O}/${k}.json`, JSON.stringify(rows[k]));
const L = rows.train.flatMap(c => c.units.map(u => u.b - u.a)).sort((a, b) => a - b); console.log(labels.length, 'kinds', n, 'sentences; marked passages', tot, 'lost', lost, 'positives', rows.train.flatMap(c => c.units).filter(u => u.y.length).length, 'len', L[L.length >> 1], L[Math.floor(L.length * .95)], L.at(-1)); if (process.argv[4]) rows.train[+process.argv[4]].units.slice(20, 60).forEach(u => console.log(u.y.join(), '·', u.before, '»', u.text.slice(0, 200)));

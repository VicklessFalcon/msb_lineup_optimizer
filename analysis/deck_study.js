// What on-deck walks change for Bowser teams. usage: node deck_study.js <model> <lineups> <out> <n> <offset>
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, out, N, off] = process.argv, P = S.prep(JSON.parse(fs.readFileSync(mf)));
const all = JSON.parse(fs.readFileSync(lf)).filter(g => g.lu.includes('Bowser') && g.lu.every(l => P.L[l])), step = Math.floor(all.length / N), R = [], o = { eps: 1e-5, starts: 1 };
const nx = l => l[(l.indexOf('Bowser') + 1) % 9];
for (let i = +off; R.length < N && i < all.length; i += step) { const lu = all[i].lu, a = S.optimize(P, lu, o), b = S.optimize(P, lu, { ...o, deck: false });
  const swap = {}; for (const h of lu) { if (h === 'Bowser') continue; const r = a.order.filter(x => x !== h), k = r.indexOf('Bowser') + 1, l = r.slice(); l.splice(k, 0, h); swap[h] = S.expected(P, l, o) - a.runs; }
  R.push({ real: nx(lu), a: nx(a.order), b: nx(b.order), slotA: a.order.indexOf('Bowser') + 1, slotB: b.order.indexOf('Bowser') + 1, cost: a.runs - S.expected(P, b.order, o), gain: a.runs - S.expected(P, lu, o), swap }); }
fs.writeFileSync(out, JSON.stringify(R));

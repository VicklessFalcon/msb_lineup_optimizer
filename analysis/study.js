// Step 5. Lineup rules: optimise real teams, record best slot per character, what each slot costs, effect of chemistry and stadium.
// usage: node study.js <model.json> <lineups.json> <out.json> <n> [start offset]
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, out, N, off] = process.argv;
const P = S.prep(JSON.parse(fs.readFileSync(mf))), all = JSON.parse(fs.readFileSync(lf)).filter(g => g.lu.every(l => P.L[l])), step = Math.max(1, Math.floor(all.length / N)), R = [];
const o = { eps: 1e-5 };
for (let i = +(off || 0); i < all.length && R.length < N; i += step) { const lu = all[i].lu;
  const b = S.optimize(P, lu, { ...o, starts: 1 }), nc = S.optimize(P, lu, { ...o, starts: 1, chem: false }), pg = S.optimize(P, lu, { ...o, starts: 1, park: 4 }), dk = S.optimize(P, lu, { ...o, starts: 1, park: 5 });
  const slot = b.order.map((h, q) => { const r = b.order.slice(); r.splice(q, 1); return [0, 1, 2, 3, 4, 5, 6, 7, 8].map(s => { const l = r.slice(); l.splice(s, 0, h); return +(S.expected(P, l, o) - b.runs).toFixed(3); }); });
  R.push({ real: lu, best: b.order, slot, realV: S.expected(P, lu, o), bestV: b.runs, ncOrderV: S.expected(P, nc.order, o), ncOwn: nc.runs, allAtPG: S.expected(P, b.order, { ...o, park: 4 }), pg: pg.runs, allAtDK: S.expected(P, b.order, { ...o, park: 5 }), dk: dk.runs, pgOrder: pg.order }); }
fs.writeFileSync(out, JSON.stringify(R));

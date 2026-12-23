// How much does ignoring stars cost? usage: node star_study.js <model with stars> <lineups.json> <n teams> <part> <parts> <out>
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, n, part, parts, out] = process.argv; const P = S.prep(JSON.parse(fs.readFileSync(mf)));
const all = JSON.parse(fs.readFileSync(lf)).filter(g => g.lu.every(l => P.L[l])), st = Math.floor(all.length / n), R = [];
const o = { eps: 1e-4 }, s = { ...o, stars: 1 };
for (let k = +part; k < n; k += +parts) { const g = all[k * st], b = S.optimize(P, g.lu, { ...o, starts: 2 }).order; let cur = b, cv = S.expected(P, b, s); const v0 = cv, real = S.expected(P, g.lu, s); let go = true;
  while (go) { go = false; for (let i = 0; i < 9; i++) for (let j = i + 1; j < 9; j++) { const x = cur.slice();[x[i], x[j]] = [x[j], x[i]]; const v = S.expected(P, x, s); if (v > cv + 1e-6) { cv = v; cur = x; go = true; } } }
  R.push({ real, base: v0, star: cv, lu: g.lu, b, cur }); }
fs.writeFileSync(out, JSON.stringify(R));

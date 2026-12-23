// Star sharing test. usage: node validate_stars.js <model with stars> <lineups.json> <out.json> <part> <parts>
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, out, part, parts] = process.argv;
const P = S.prep(JSON.parse(fs.readFileSync(mf))), L = JSON.parse(fs.readFileSync(lf)), R = [];
let seed = 7 + +part; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
L.forEach((g, i) => { if (i % parts != part || !g.lu.every(l => P.L[l])) return;
  const a = g.lu.slice(); for (let i = 8; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  const o = { eps: 1e-4, park: g.stad }, s = { ...o, stars: 1 };
  R.push([g.i, ...[S.expected(P, g.lu, o), S.expected(P, a, o), S.expected(P, g.lu, s), S.expected(P, a, s)].map(x => +x.toFixed(4))]); });
fs.writeFileSync(out, JSON.stringify(R));

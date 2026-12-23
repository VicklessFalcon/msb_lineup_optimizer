// Step 3. Score real lineups with the model fitted on the OTHER half of the games. usage: node validate.js <model> <lineups.json> <out.json> <part> <parts>
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, out, part, parts] = process.argv;
const P = S.prep(JSON.parse(fs.readFileSync(mf))), L = JSON.parse(fs.readFileSync(lf)), R = [];
let seed = 7 + +part; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; const o = { eps: 1e-5 };
L.forEach((g, i) => { if (i % parts != part || !g.lu.every(l => P.L[l])) return;
  const sh = () => { const a = g.lu.slice(); for (let i = 8; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const pk = { ...o, park: g.stad }, nc = { ...o, park: g.stad, chem: false }, a = sh(), b = sh();
  R.push([g.i, S.expected(P, g.lu, o), S.expected(P, g.lu, pk), S.expected(P, g.lu, nc), (S.expected(P, a, pk) + S.expected(P, b, pk)) / 2, S.expected(P, g.lu, { ...pk, deck: false })]); });
fs.writeFileSync(out, JSON.stringify(R));

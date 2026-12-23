// Is the on-deck effect only real for hitters pitchers walk on purpose? usage: node deck_split.js <model> <lineups> <out> <part> <parts>
const S = require('../sim.js'), fs = require('fs'); const [, , mf, lf, out, part, parts] = process.argv;
const M = JSON.parse(fs.readFileSync(mf)), H = new Set(['Bowser', 'Bowser (capt)', 'Petey', 'Bro(H)', 'Bro(B)', 'Bro(F)', 'DK', 'DK (capt)']);
const M1 = { ...M, labels: {} }; for (const l in M.labels) M1.labels[l] = l.startsWith('Bowser') && !l.startsWith('Bowser Jr') ? M.labels[l] : { ...M.labels[l], deck: {} };
const M2 = { ...M, labels: {} }; for (const l in M.labels) M2.labels[l] = H.has(l) ? M.labels[l] : { ...M.labels[l], deck: {} };
const A = S.prep(M1), B = S.prep(M2), R = []; JSON.parse(fs.readFileSync(lf)).forEach((g, i) => { if (i % parts != part || !g.lu.every(l => A.L[l])) return; const o = { eps: 1e-5, park: g.stad };
  R.push([g.i, S.expected(A, g.lu, o), S.expected(B, g.lu, o)]); });
fs.writeFileSync(out, JSON.stringify(R));

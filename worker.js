const VER = new URLSearchParams(self.location.search).get('v') || '1';
importScripts('sim.js?v=' + VER);
const S = LineupSim, models = {};
const load = (m) => models[m] || (models[m] = fetch(`model_${m}.json?v=${VER}`).then(r => { if (!r.ok) throw new Error('model ' + r.status); return r.json(); }).then(S.prep).catch(e => { delete models[m]; throw e; }));
// scale: real runs / model runs for that mode and stadium (same for every order, so it never changes which order is best)
const score = (P, l, o) => { const k = P.M.scale ? P.M.scale[o.park < 0 ? 'all' : o.park] : 1, d = S.expected(P, l, { ...o, detail: true }), n = P.M.starB ? 0 : S.expected(P, l, { ...o, chem: false });
  if (P.M.starB) { const o2 = { ...o, stars: true, eps: 1e-4 }, r = S.expected(P, l, o2), n2 = S.expected(P, l, { ...o2, chem: false }); return { runs: r * k, chem: (r - n2) * k, share: d.pa.map((p, i) => d.chemPa[i] / p), k }; }
  return { runs: d.runs * k, chem: (d.runs - n) * k, share: d.pa.map((p, i) => d.chemPa[i] / p), k }; };
onmessage = async (e) => {
  const { id, kind, mode, lineup, park } = e.data;
  try {
    const P = await load(mode), o = { park };
    if (kind === 'labels') { const partners = {}; for (const l in P.L) partners[l] = [...P.C[l]]; postMessage({ id, kind, mode, partners }); return; }
    const mine = score(P, lineup, o);
    if (kind === 'eval') { postMessage({ id, kind, mine }); return; }
    const r = S.optimize(P, lineup, { park, eps: 1e-5, starts: 4, stars: true, progress: (a, b) => postMessage({ id, kind: 'status', text: `Searching orders… ${Math.round(a / b * 90)}%` }) });
    const best = score(P, r.order, o);
    const grid = r.order.map((h, q) => { const rest = r.order.slice(); rest.splice(q, 1);
      return [...Array(9).keys()].map(s => { const l = rest.slice(); l.splice(s, 0, h); return S.expected(P, l, { ...o, stars: true, eps: P.M.starB ? 1e-4 : 1e-7 }) * best.k; }); });
    postMessage({ id, kind: 'done', mine, best, order: r.order, grid, evaluated: r.evaluated });
  } catch (err) { postMessage({ id, kind: 'error', text: 'Could not load the numbers. Reload the page to try again.' }); }
};

// Lineup simulator v2: exact expected runs with chemistry on base. Node (module.exports) and browser (LineupSim).
// The state is outs + WHICH hitter is on each base, so each batter knows how many 90+ chemistry partners are on.
(function (root) {
  function prep(M) {
    const cum = (o) => { const r = {}; for (const k in o) { let s = 0; for (const x of o[k]) s += x[0]; r[k] = { rows: o[k], tot: s }; } return r; };
    const L = M.labels, C = {};
    for (const l in L) C[l] = new Set(M.chem90[l] || []);
    return { M, codes: M.codes, cg: M.cg, L, C, full: cum(M.T.full), lead: cum(M.T.lead), occ: cum(M.T.occ), S: cum(M.S), S2: cum(M.S2), pre: {}, plA: {} };
  }
  const pack = (acc) => { const n = acc.size, p = new Float64Array(n), o = new Uint8Array(n), a = new Uint8Array(n), b = new Uint8Array(n), c = new Uint8Array(n), r = new Uint8Array(n), h = new Uint8Array(n);
    let i = 0; for (const [kk, q] of acc) { const k = kk % 100000; h[i] = kk >= 100000 ? 1 : 0; p[i] = q; o[i] = Math.floor(k / 10000); a[i] = Math.floor(k / 1000) % 10; b[i] = Math.floor(k / 100) % 10; c[i] = Math.floor(k / 10) % 10; r[i] = k % 10; i++; } return { n, p, o, a, b, c, r, h }; };
  // steals / caught stealing during the PA: source base (1-3) that ends up on each base
  function preT(P, o0, sp) {
    const key = o0 + '|' + sp[0] + '|' + sp[1] + '|' + sp[2]; if (P.pre[key]) return P.pre[key];
    const occ = (sp[0] ? 1 : 0) + (sp[1] ? 2 : 0) + (sp[2] ? 4 : 0), t = P.S[key] || P.S2[o0 + '|' + occ], acc = new Map();
    if (!t) acc.set(o0 * 10000 + (sp[0] ? 1000 : 0) + (sp[1] ? 200 : 0) + (sp[2] ? 30 : 0), 1);
    else for (const v of t.rows) { const nb = [0, 0, 0]; let gone = 0;
      for (let j = 0; j < 3; j++) { if (!sp[j]) continue; const m = v[1 + j]; if (m >= 1 && m <= 3) nb[m - 1] = j + 1; else gone++; }
      const k = Math.min(3, o0 + v[4]) * 10000 + nb[0] * 1000 + nb[1] * 100 + nb[2] * 10 + Math.max(0, gone - v[4]); acc.set(k, (acc.get(k) || 0) + v[0] / t.tot); }
    return (P.pre[key] = pack(acc));
  }
  const alias = (x) => x === 'Bowser (capt)' ? 'Bowser' : x; // captain Bowser is pooled with Bowser in the model
  function rates(P, l, occ, outs, c, park, next, sc) {
    const L = P.L[l], q = L.p[occ][outs], f = c ? L.chem[c - 1] : null, g = park >= 0 ? L.park[park] : null, k = next && L.deck ? L.deck[next] : null, sf = sc >= 0 ? L.star.F[sc] : null; let s = 0;
    const r = q.map((x, i) => { const y = x * (f ? f[P.cg[i]] : 1) * (g ? g[P.cg[i]] : 1) * (k ? k[P.cg[i]] : 1) * (sf ? sf[P.cg[i]] : 1); s += y; return y; }); return r.map(x => x / s);
  }
  const REACH = new Set([2, 3, 7, 8, 9, 10, 11, 12]);
  // the PA itself: source (1-3 = runner from that base, 4 = batter) that ends up on each base
  function plateT(P, l, o, sp, c, park, next, sc) {
        const b = sp.map((x, i) => x ? i + 1 : 0), occ = (b[0] ? 1 : 0) + (b[1] ? 2 : 0) + (b[2] ? 4 : 0), pr = rates(P, l, occ, o, c, park, next, sc), acc = new Map(); let rf = 0;
    const add = (outs, nb, r, p) => { const k = Math.min(3, outs) * 10000 + (outs >= 3 ? 0 : nb[0] * 1000 + nb[1] * 100 + nb[2] * 10) + r + rf; acc.set(k, (acc.get(k) || 0) + p); };
    for (let ci = 0; ci < pr.length; ci++) { const code = P.codes[ci], q = pr[ci]; if (q <= 0) continue; if (sc >= 0) rf = REACH.has(code) ? 100000 : 0;
      const on = (b[0] ? 1 : 0) + (b[1] ? 1 : 0) + (b[2] ? 1 : 0);
      if (code === 10) { add(o, [0, 0, 0], 1 + on, q); continue; }
      if (code === 2 || code === 3) { const nb = b.slice(); let r = 0; if (nb[0]) { if (nb[1]) { if (nb[2]) r++; nb[2] = nb[1]; } nb[1] = nb[0]; } nb[0] = 4; add(o, nb, r, q); continue; }
      const pre = code + '|' + o + '|' + occ, t = P.full[pre + '|' + sp.join('|')] || P.lead[pre + '|' + (sp[2] || sp[1] || sp[0])] || P.occ[pre] || P.occ['6|' + o + '|' + occ];
      for (const v of t.rows) { const nb = [0, 0, 0]; let r = 0;
        const put = (base, w) => { while (base <= 3 && nb[base - 1]) base++; if (base > 3) r++; else nb[base - 1] = w; };
        for (let i = 2; i >= 0; i--) { if (!b[i]) continue; const m = v[2 + i]; if (m === 4) r++; else if (m >= 1 && m <= 3) put(Math.max(m, i + 1), b[i]); }
        let bm = v[1]; if (bm === 0 && code >= 7 && code <= 9) bm = code - 6;
        if (bm === 4) r++; else if (bm >= 1 && bm <= 3) { if (nb[bm - 1]) { let k = bm; const ch = []; while (k <= 3 && nb[k - 1]) { ch.push(nb[k - 1]); k++; }
          for (let x = ch.length - 1; x >= 0; x--) { const tb = bm + x + 1; if (tb > 3) r++; else nb[tb - 1] = ch[x]; } } nb[bm - 1] = 4; }
        add(o + v[5], nb, r, q * v[0] / t.tot); } }
    return pack(acc);
  }
  // opts: {park: 0-5 or -1 (all parks), chem: true/false, deck: true/false (on-deck hitter changes walks), innings: 9, detail: true for per-slot PAs with chemistry on}
  function run(P, lineup, opts) {
    opts = opts || {}; const park = opts.park === undefined ? -1 : opts.park, useC = opts.chem !== false, INN = opts.innings || 9;
    const spd = [0, ...lineup.map(l => P.L[l].spd)], EPS = opts.eps || 1e-7;
    const preA = P.preA || (P.preA = new Array(375)), deckN = lineup.map((l, i) => { const m = alias(lineup[(i + 1) % 9]); return opts.deck !== false && P.L[l].deck && P.L[l].deck[m] ? m : ''; });
    const plA = lineup.map((l, i) => { const k = l + '|' + park + "|" + deckN[i]; return P.plA[k] || (P.plA[k] = new Array(1125)); });
    const ch = lineup.map(l => [0, ...lineup.map(m => useC && P.C[l].has(m) ? 1 : 0)]);
    const er = new Float64Array(9), nxt = [], pa = [], cp = [];
    let cur = new Float64Array(3000), nw = new Float64Array(3000), mid = new Float64Array(3000);
    for (let i0 = 0; i0 < 9; i0++) {
      const nx = new Float64Array(9), sPa = new Float64Array(9), sC = new Float64Array(9); let act = [0]; cur[0] = 1; let e = 0;
      for (let k = 0; k < 60 && act.length; k++) {
        const j = (i0 + k) % 9, jn = (j + 1) % 9, mact = [];
        for (const st of act) { const m = cur[st]; cur[st] = 0; const o = (st / 1000) | 0, a = ((st / 100) | 0) % 10, b = ((st / 10) | 0) % 10, c = st % 10;
          if (!(a || b || c)) { if (!mid[st]) mact.push(st); mid[st] += m; continue; }
          const pk = o * 125 + spd[a] * 25 + spd[b] * 5 + spd[c], T = preA[pk] || (preA[pk] = preT(P, o, [spd[a], spd[b], spd[c]])), w = [0, a, b, c];
          for (let x = 0; x < T.n; x++) { const q = m * T.p[x]; e += q * T.r[x]; if (T.o[x] >= 3) { nx[j] += q; continue; }
            const s = T.o[x] * 1000 + w[T.a[x]] * 100 + w[T.b[x]] * 10 + w[T.c[x]]; if (!mid[s]) mact.push(s); mid[s] += q; } }
        const nact = [];
        for (const st of mact) { const m = mid[st]; mid[st] = 0; if (m < EPS) { nx[jn] += m; continue; }
          const o = (st / 1000) | 0, a = ((st / 100) | 0) % 10, b = ((st / 10) | 0) % 10, c = st % 10, cl = Math.min(2, ch[j][a] + ch[j][b] + ch[j][c]);
          const pk = (o * 125 + spd[a] * 25 + spd[b] * 5 + spd[c]) * 3 + cl; let T = plA[j][pk]; if (!T) T = plA[j][pk] = plateT(P, lineup[j], o, [spd[a], spd[b], spd[c]], cl, park, deckN[j]);
          sPa[j] += m; if (cl) sC[j] += m;
          const w = [0, a, b, c, j + 1];
          for (let x = 0; x < T.n; x++) { const q = m * T.p[x]; e += q * T.r[x]; if (T.o[x] >= 3) { nx[jn] += q; continue; }
            const s = T.o[x] * 1000 + w[T.a[x]] * 100 + w[T.b[x]] * 10 + w[T.c[x]]; if (!nw[s]) nact.push(s); nw[s] += q; } }
        const t = cur; cur = nw; nw = t; act = nact;
      }
      for (const st of act) cur[st] = 0;
      er[i0] = e; nxt.push(nx); pa.push(sPa); cp.push(sC);
    }
    let d = new Float64Array(9); d[0] = 1; let tot = 0; const PA = new Float64Array(9), CP = new Float64Array(9);
    for (let k = 0; k < INN; k++) { const nd = new Float64Array(9);
      for (let i = 0; i < 9; i++) { if (!d[i]) continue; tot += d[i] * er[i]; let s = 0; for (let j = 0; j < 9; j++) s += nxt[i][j];
        for (let j = 0; j < 9; j++) { nd[j] += d[i] * nxt[i][j] / s; PA[j] += d[i] * pa[i][j]; CP[j] += d[i] * cp[i][j]; } } d = nd; }
    return opts.detail ? { runs: tot, pa: [...PA], chemPa: [...CP] } : tot;
  }
  // Same chain with the team's stars (0-5) in the state: they start the game by captain, every hitter spends and earns his own way
  // (star.D), they grow a little while the team is in the field (starB), and each hitter's rates depend on them (star.F, classes 0 / 1 / 2-3 / 4-5).
  const SC = [0, 1, 2, 2, 3, 3];
  function runStar(P, lineup, opts) {
    opts = opts || {}; const park = opts.park === undefined ? -1 : opts.park, useC = opts.chem !== false, INN = opts.innings || 9, EPS = opts.eps || 1e-7;
    const spd = [0, ...lineup.map(l => P.L[l].spd)], preA = P.preA || (P.preA = new Array(375)), plS = P.plS || (P.plS = {});
    const deckN = lineup.map((l, i) => { const m = alias(lineup[(i + 1) % 9]); return opts.deck !== false && P.L[l].deck && P.L[l].deck[m] ? m : ''; });
    const plA = lineup.map((l, i) => { const k = l + '|' + park + '|' + deckN[i]; return plS[k] || (plS[k] = new Array(1125)); });
    const DF = lineup.map(l => { const s = P.L[l].star; return s.flat || (s.flat = Float64Array.from(s.D.flat(3))); }), BB = P.M.starB;
    const ch = lineup.map(l => [0, ...lineup.map(m => useC && P.C[l].has(m) ? 1 : 0)]);
    const cap = lineup.find(l => / \(capt\)$/.test(l)), init = P.M.starInit[cap ? cap.replace(' (capt)', '') : ''] || P.M.starInit[''];
    const W = P.W6 || (P.W6 = [0, 1, 2].map(() => new Float64Array(18000))); let [cur, nw, mid] = W; const has = new Uint8Array(3000), U = new Float64Array(48);
    // one half-inning led off by i0 with star vector v0 (sums to 1): expected runs and who leads off next with how many stars
    const half = (i0, v0, slotStars) => {
      const nx = new Float64Array(54); let act = [0], e = 0; for (let s = 0; s < 6; s++) cur[s] = v0[s];
      for (let k = 0; k < 60 && act.length; k++) {
        const j = (i0 + k) % 9, jn = (j + 1) % 9, mact = [], D = DF[j];
        for (const st of act) { const o = (st / 1000) | 0, a = ((st / 100) | 0) % 10, b = ((st / 10) | 0) % 10, c = st % 10, f = st * 6;
          if (!(a || b || c)) { if (!has[st]) { has[st] = 1; mact.push(st); } for (let s = 0; s < 6; s++) { mid[f + s] += cur[f + s]; cur[f + s] = 0; } continue; }
          const pk = o * 125 + spd[a] * 25 + spd[b] * 5 + spd[c], T = preA[pk] || (preA[pk] = preT(P, o, [spd[a], spd[b], spd[c]])), w = [0, a, b, c]; let m = 0; for (let s = 0; s < 6; s++) m += cur[f + s];
          for (let x = 0; x < T.n; x++) { const p = T.p[x]; e += m * p * T.r[x]; if (T.o[x] >= 3) { for (let s = 0; s < 6; s++) nx[j * 6 + s] += cur[f + s] * p; continue; }
            const t = T.o[x] * 1000 + w[T.a[x]] * 100 + w[T.b[x]] * 10 + w[T.c[x]], g = t * 6; if (!has[t]) { has[t] = 1; mact.push(t); } for (let s = 0; s < 6; s++) mid[g + s] += cur[f + s] * p; }
          for (let s = 0; s < 6; s++) cur[f + s] = 0; }
        const nact = []; for (const st of mact) has[st] = 0;
        for (const st of mact) { const f = st * 6; let m = 0; for (let s = 0; s < 6; s++) m += mid[f + s];
          if (m < EPS) { for (let s = 0; s < 6; s++) { nx[jn * 6 + s] += mid[f + s]; mid[f + s] = 0; } continue; }
          const o = (st / 1000) | 0, a = ((st / 100) | 0) % 10, b = ((st / 10) | 0) % 10, c = st % 10, cl = Math.min(2, ch[j][a] + ch[j][b] + ch[j][c]);
          const pk = (o * 125 + spd[a] * 25 + spd[b] * 5 + spd[c]) * 3 + cl; let T = plA[j][pk];
          if (!T) { T = plateT(P, lineup[j], o, [spd[a], spd[b], spd[c]], cl, park, deckN[j], 0); T.q = [T.p]; for (let z = 1; z < 4; z++) T.q.push(plateT(P, lineup[j], o, [spd[a], spd[b], spd[c]], cl, park, deckN[j], z).p); plA[j][pk] = T; }
          // U[class][reached][stars after] = weight of the PAs that start with that star class and end with those stars
          U.fill(0); const ty = a || b || c ? (b || c ? 2 : 1) : 0; const cm = [0, 0, 0, 0];
          for (let s = 0; s < 6; s++) { const v = mid[f + s]; mid[f + s] = 0; if (!v) continue; if (slotStars) slotStars[j * 6 + s] += v; const z = SC[s]; cm[z] += v; const d0 = (ty * 2) * 36 + s * 6, d1 = d0 + 36; for (let t = 0; t < 6; t++) { U[z * 12 + t] += v * D[d0 + t]; U[z * 12 + 6 + t] += v * D[d1 + t]; } }
          const w = [0, a, b, c, j + 1], [q0, q1, q2, q3] = T.q;
          for (let x = 0; x < T.n; x++) { const p0 = q0[x], p1 = q1[x], p2 = q2[x], p3 = q3[x], h = T.h[x] * 6; e += (p0 * cm[0] + p1 * cm[1] + p2 * cm[2] + p3 * cm[3]) * T.r[x]; let A = nx, g = jn * 6;
            if (T.o[x] < 3) { const t = T.o[x] * 1000 + w[T.a[x]] * 100 + w[T.b[x]] * 10 + w[T.c[x]]; A = nw; g = t * 6; if (!has[t]) { has[t] = 1; nact.push(t); } }
            for (let t = 0; t < 6; t++) A[g + t] += p0 * U[h + t] + p1 * U[12 + h + t] + p2 * U[24 + h + t] + p3 * U[36 + h + t]; } }
        for (const st of nact) has[st] = 0; const t = cur; cur = nw; nw = t; act = nact;
      }
      for (const st of act) for (let s = 0; s < 6; s++) cur[st * 6 + s] = 0;
      return { e, nx };
    };
    const field = (d) => { const r = new Float64Array(54); for (let j = 0; j < 9; j++) for (let s = 0; s < 6; s++) { const v = d[j * 6 + s]; if (v) for (let t = 0; t < 6; t++) r[j * 6 + t] += v * BB[s][t]; } return r; };
    // every inning exactly (exact: true), or about 4 times faster:
    let d = new Float64Array(54), tot = 0; for (let s = 0; s < 6; s++) d[s] = init[s]; const SL = opts.detail ? new Float64Array(54) : null;
    const step = (d) => { const nd = new Float64Array(54); let r = 0; for (let i = 0; i < 9; i++) { let m = 0; for (let s = 0; s < 6; s++) m += d[i * 6 + s]; if (m < 1e-4) continue; const sl = SL && new Float64Array(54), h = half(i, d.slice(i * 6, i * 6 + 6).map(x => x / m), sl); r += m * h.e; let z = 0; for (const x of h.nx) z += x; for (let x = 0; x < 54; x++) { nd[x] += m * h.nx[x] / z; if (sl) SL[x] += m * sl[x]; } } return [r, field(nd)]; };
    if (opts.exact || opts.detail) { for (let k = 0; k < INN; k++) { const [r, n] = step(d); tot += r; d = n; } return opts.detail ? { runs: tot, stars: SL } : tot; }
    // innings 2+: solve every leadoff spot once for a star-poor and once for a star-rich team, and mix the two by the team's average stars
    const [r1, d1] = step(d); tot = r1; const V = [[.42, .28, .15, .09, .05, .01], [.06, .12, .2, .27, .24, .11]], mean = (v, o) => { let z = 0; for (let s = 0; s < 6; s++) z += s * v[o + s]; return z; }, M0 = mean(V[0], 0), M1 = mean(V[1], 0);
    const hs = V.map(v => lineup.map((_, i) => { const h = half(i, v); let z = 0; for (const x of h.nx) z += x; const n = field(h.nx.map(x => x / z)), q = [], m = []; for (let j = 0; j < 9; j++) { let y = 0; for (let s = 0; s < 6; s++) y += n[j * 6 + s]; q.push(y); m.push(mean(n, j * 6)); } return { e: h.e, q, m }; }));
    let q = [], m = []; for (let i = 0; i < 9; i++) { let y = 0; for (let s = 0; s < 6; s++) y += d1[i * 6 + s]; q.push(y); m.push(mean(d1, i * 6)); } // chance each hitter leads off, and that chance x team stars
    for (let k = 1; k < INN; k++) { const nq = new Array(9).fill(0), nm = new Array(9).fill(0);
      for (let i = 0; i < 9; i++) { const hi = (m[i] - M0 * q[i]) / (M1 - M0), lo = q[i] - hi; tot += lo * hs[0][i].e + hi * hs[1][i].e; for (let j = 0; j < 9; j++) { nq[j] += lo * hs[0][i].q[j] + hi * hs[1][i].q[j]; nm[j] += lo * hs[0][i].m[j] + hi * hs[1][i].m[j]; } } q = nq; m = nm; }
    return tot;
  }
  const expected = (P, l, o) => o && o.stars && P.M.starB ? runStar(P, l, o) : run(P, l, o);
  // hill climb on swaps, then single moves, from several starting orders
  function optimize(P, chars, opts) {
    opts = opts || {}; const memo = new Map();
    const val = (o) => { const k = o.join('#'); let v = memo.get(k); if (v === undefined) { v = run(P, o, opts); memo.set(k, v); } return v; };
    let seed = 99; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const starts = [chars.slice()]; for (let s = 0; s < (opts.starts || 3); s++) { const a = chars.slice(); for (let i = 8; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } starts.push(a); }
    let best = null, bv = -1;
    starts.forEach((st, si) => { let cur = st.slice(), cv = val(cur), go = true;
      while (go) { go = false;
        for (let i = 0; i < 9; i++) for (let j = i + 1; j < 9; j++) { const o = cur.slice(); [o[i], o[j]] = [o[j], o[i]]; const v = val(o); if (v > cv + 1e-9) { cur = o; cv = v; go = true; } }
        if (!go) for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) { if (i === j) continue; const o = cur.slice(); const [x] = o.splice(i, 1); o.splice(j, 0, x); const v = val(o); if (v > cv + 1e-9) { cur = o; cv = v; go = true; } } }
      if (cv > bv) { bv = cv; best = cur; } if (opts.progress) opts.progress(si + 1, starts.length); });
    // stars change the best order only slightly, so they are added at the end: keep improving the winner with star sharing on
    if (opts.stars && P.M.starB) { const so = { ...opts, eps: 1e-4 }, m2 = new Map(), vs = (o) => { const k = o.join('#'); let v = m2.get(k); if (v === undefined) { v = runStar(P, o, so); m2.set(k, v); } return v; };
      let cv = vs(best), go = true; while (go) { go = false;
        for (let i = 0; i < 9; i++) for (let j = i + 1; j < 9; j++) { const o = best.slice(); [o[i], o[j]] = [o[j], o[i]]; const v = vs(o); if (v > cv + 1e-6) { best = o; cv = v; go = true; } }
        if (!go) for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) { if (i === j) continue; const o = best.slice(), [x] = o.splice(i, 1); o.splice(j, 0, x); const v = vs(o); if (v > cv + 1e-6) { best = o; cv = v; go = true; } } }
      return { order: best, runs: cv, evaluated: memo.size + m2.size }; }
    return { order: best, runs: bv, evaluated: memo.size };
  }
  const api = { prep, expected, optimize, rates };
  if (typeof module !== 'undefined') module.exports = api; else root.LineupSim = api;
})(this);

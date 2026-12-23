# Step 2. Fit one mode -> model_<mode><suffix>.json for sim.js
# usage: python fit.py <mode> <dir with pa_*.parquet> <speed/chars dir> <out.json> [0|1]   (0/1 = fit on that half of the games only, for testing on the other half)
import os, sys, json, duckdb, numpy as np, pandas as pd
mode, D, RC, OUT = sys.argv[1:5]; TRAIN = len(sys.argv) > 5; PART = sys.argv[5] if TRAIN else ''
con = duckdb.connect(); chem = json.load(open(D + '/chem90.json'))
spd = con.sql(f"select char, speed from '{RC}/chars.parquet'").df().set_index('char').speed
half = f'and hash(game_id)%2={PART}' if TRAIN else ''
CODES = list(range(1, 17)); G = ['K', 'BB', '1B', 'XB', 'HR', 'OUT']
GRP = {1: 0, 2: 1, 3: 1, 7: 2, 8: 3, 9: 3, 10: 4}; cg = np.array([GRP.get(c, 5) for c in CODES])
sb = lambda c: f"(case when {c} is null then 0 else (select case when speed<=20 then 1 when speed<=40 then 2 when speed<=60 then 3 else 4 end from ch where char={c}) end)"
con.sql(f"create table ch as select * from '{RC}/chars.parquet'")
def load(m):
    ss = '' if m == 'stars_off' else 'and superstar'
    lb = "replace(lbl,' (capt)','')" if mode == 'big_balla' and m == mode else "replace(lbl,'Bowser (capt)','Bowser')"  # captain Bowser hits the same, pool him
    return con.sql(f"""select * replace ({lb} as lbl), (c1 is not null)::int+2*(c2 is not null)::int+4*(c3 is not null)::int occ, least(links,2) c,
      case code when 1 then 0 when 2 then 1 when 3 then 1 when 7 then 2 when 8 then 3 when 9 then 3 when 10 then 4 else 5 end g
      from '{D}/pa_{m}.parquet' where code between 1 and 16 and outs<3 {ss} {half}""")
def counts(m):
    r = load(m)
    return con.sql("select lbl,occ,outs,c,code,count(*) n from r group by all").df()
# ---------- matched (Mantel-Haenszel) log odds ratios: exposed vs not within strata
def mh(df, strata, expo, by):
    """df rows: strata cols, expo (0/1), g, n. returns logOR, se per (by, g)"""
    p = df.pivot_table(index=strata, columns=[expo, 'g'], values='n', aggfunc='sum', fill_value=0, observed=True)
    for e in (0, 1):
        for g in range(6):
            if (e, g) not in p.columns: p[(e, g)] = 0
    n1 = sum(p[(1, g)] for g in range(6)).values.astype(float); n0 = sum(p[(0, g)] for g in range(6)).values.astype(float)
    ok = (n1 > 0) & (n0 > 0); keys = p.index.get_level_values(by).values[ok] if by else np.zeros(ok.sum(), int)
    N = (n1 + n0)[ok]; out = {}
    for g in range(6):
        a = p[(1, g)].values[ok].astype(float); b = n1[ok] - a; c = p[(0, g)].values[ok].astype(float); d = n0[ok] - c
        R, S, P, Q = a * d / N, b * c / N, (a + d) / N, (b + c) / N
        x = pd.DataFrame(dict(k=keys, R=R, S=S, PR=P * R, X=P * S + Q * R, QS=Q * S)).groupby('k').sum()
        lo = np.log((x.R + .5) / (x.S + .5)); v = x.PR / (2 * (x.R + .5) ** 2) + x.X / (2 * (x.R + .5) * (x.S + .5)) + x.QS / (2 * (x.S + .5) ** 2)
        for k in x.index: out[(k, g)] = (lo[k], max(np.sqrt(v[k]), 1e-3), x.R[k] + x.S[k])
    return out
def shrink(est, lg, keys):
    """DerSimonian-Laird shrink of per-key estimates to the league effect, per group"""
    out = {k: [0.] * 6 for k in keys}; taus = []
    for g in range(6):
        e = [(k, *est[(k, g)]) for k in keys if (k, g) in est and est[(k, g)][1] < 1.5 and est[(k, g)][2] > 3]
        if not e:
            for k in keys: out[k][g] = lg[g]
            taus.append(0); continue
        y = np.array([x[1] for x in e]); s2 = np.array([x[2] ** 2 for x in e]); w = 1 / s2; mu = (w * y).sum() / w.sum()
        t2 = max(0, ((w * (y - mu) ** 2).sum() - (len(y) - 1)) / (w.sum() - (w ** 2).sum() / w.sum())) if len(y) > 2 else 0
        taus.append(round(t2 ** .5, 3)); post = {x[0]: (t2 * x[1] + x[2] ** 2 * lg[g]) / (t2 + x[2] ** 2) for x in e}
        for k in keys: out[k][g] = post.get(k, lg[g])
    return out, taus
def dist_tilt(p, lo):  # p over groups ; lo one-vs-rest log OR ; returns multiplicative factor per group
    p = np.clip(p, 1e-6, 1 - 1e-6); q = p / (1 - p) * np.exp(lo); q = q / (1 + q); q /= q.sum(); return q / p
r = load(mode)
cnt = counts(mode); tot = cnt.groupby('lbl').n.sum(); MINPA = 1500 if mode == 'stars_off' else 400
labs = [l for l in tot.index if tot[l] >= (MINPA / 2 if TRAIN else MINPA)]
S = ['lbl', 'bat_user', 'occ', 'outs']
base = con.sql("select lbl,bat_user,occ,outs,c,g,count(*) n from r where occ>0 group by all").df()
one = base[base.c < 2].assign(x=lambda d: d.c)
two = base[(base.c != 1)].assign(x=lambda d: (d.c > 0).astype(int))
lg1 = mh(one, S, 'x', None); lg2 = mh(two, S, 'x', None); by1 = mh(one, S, 'x', 'lbl')
L1 = np.array([lg1[(0, g)][0] for g in range(6)]); L2 = np.array([lg2[(0, g)][0] for g in range(6)])
if mode == 'stars_off' and TRAIN: pass
elif mode == 'stars_off': json.dump((L2 - L1).tolist(), open(D + '/l2inc.json', 'w'))
else: L2 = L1 + np.array(json.load(open(D + '/l2inc.json')))  # 2+ links are too rare here: use the Stars Off step from 1 to 2
eff, tau = shrink(by1, L1, labs)
print(mode, 'PAs', int(tot.sum()), 'labels', len(labs))
print('league chem logOR 1 link', dict(zip(G, map(float, L1.round(3)))), 'se', [round(lg1[(0, g)][1], 3) for g in range(6)])
print('league chem logOR 2+    ', dict(zip(G, map(float, L2.round(3)))), 'se', [round(lg2[(0, g)][1], 3) for g in range(6)], 'tau', tau)
# ---------- stadium
st = con.sql("select lbl,bat_user,stad,(occ>0)::int occ,outs,g,count(*) n from r group by all").df()
park = {}; lgp = {}
share = st.groupby('stad').n.sum() / st.n.sum()
for s in range(6):
    z = st.assign(x=(st.stad == s).astype(int)); a = mh(z, S, 'x', None); lgv = np.array([a[(0, g)][0] for g in range(6)])
    e, tp = shrink(mh(z, S, 'x', 'lbl'), lgv, labs); park[s] = {l: (np.array(e[l]) * (1 - share[s])) for l in labs}
    print('park', s, dict(zip(G, lgv.round(2))), 'tau', tp)
# ---------- who was batting: put every hitter on an average player, so a character isn't good only because good players pick it
def useradj(m):
    r = load(m); d = con.sql("select lbl,bat_user,g,count(*) n from r group by all").df()
    li, ln = pd.factorize(d.lbl); ui, un = pd.factorize(d.bat_user); O = np.zeros((len(ln) * len(un), 6)); np.add.at(O, (li * len(un) + ui, d.g), d.n)
    k = np.nonzero(O.sum(1))[0]; O = O[k]; l, u = k // len(un), k % len(un); N = O.sum(1); pg = O.sum(0) / O.sum()
    agg = lambda ix, X, n: np.stack([np.bincount(ix, X[:, g], n) for g in range(6)], 1)
    oL, oU = agg(l, O, len(ln)), agg(u, O, len(un)); raw = (oL + 50 * pg) / (oL.sum(1, keepdims=True) + 50); q = raw.copy(); f = np.ones((len(un), 6))
    for _ in range(40):
        W = lambda: N / (q[l] * f[u]).sum(1)
        f = (oU + 200 * pg) / (agg(u, q[l] * W()[:, None], len(un)) + 200 * pg); f /= (agg(u, O, len(un)).sum(1)[:, None] * f).sum(0) / N.sum()
        q = (oL + 50 * pg) / (agg(l, f[u] * W()[:, None], len(ln)) + 50); q /= q.sum(1, keepdims=True)
    return {a: q[i] / raw[i] for i, a in enumerate(ln)}
def apply_adj(a, labels, adj):  # a: (label, occ, outs, chem, code)
    for i, l in enumerate(labels):
        t = a[i].sum(-1, keepdims=True); x = a[i] * adj[l][cg]; a[i] = x * t / np.maximum(x.sum(-1, keepdims=True), 1e-9)
    return a
# ---------- on-deck hitter: pitchers walk or attack a hitter depending on who bats next. per hitter x next hitter, shrunk to 0
def ondeck():
    lb = (lambda x: f"replace({x},' (capt)','')") if mode == 'big_balla' else (lambda x: f"replace({x},'Bowser (capt)','Bowser')")
    d = con.sql(f"""select r.lbl, {lb('l.lu[(r.slot+1)%9+1]')} nx, bat_user, pit_user, occ, outs, least(c,1) c, g, count(*) n from r
      join '{D}/lu_{mode}.parquet' l on l.game_id=r.game_id and l.team_id=r.half_inning where nx <> r.lbl group by all""").df()
    out, log = {}, []
    for l, z in d.groupby('lbl'):
        if l not in labs: continue
        N = z.n.sum(); sz = z.groupby('nx').n.sum(); ns = sz.index[sz >= 150]; est = {}
        for x in ns:
            w = z.assign(x=(z.nx == x).astype(int)); sh = 1 - sz[x] / N
            a = mh(w, ['pit_user', 'occ', 'outs', 'c'], 'x', None); b = mh(w, ['bat_user', 'occ', 'outs', 'c'], 'x', None)
            # walks are the pitcher's choice, so compare within the same pitcher; contact results depend on who is batting
            for g in range(6): e = (a if g < 2 else b)[(0, g)]; est[(x, g)] = (e[0] * sh, e[1], e[2])
            log.append((l, x, int(sz[x]), a[(0, 1)][0], b[(0, 1)][0], a[(0, 1)][1]))
        if len(ns) < 3: continue
        f, tau = shrink(est, np.zeros(6), list(ns))
        # only walks are used: contact shifts by next hitter mostly pick up who plays which lineup, and the optimizer would chase them
        out[l] = ({k: [0, v[1], 0, 0, 0, 0] for k, v in f.items()}, tau, int(N))
    return out, log
OD, odlog = ondeck()
pd.DataFrame(odlog, columns=['h', 'next', 'n', 'bb_pit', 'bb_bat', 'se']).to_csv(D + f'/od_{mode}{PART if TRAIN else ""}.csv', index=False)
print('on-deck spread (tau) in walk log odds, largest:', sorted([(l, float(t[1]), n) for l, (f, t, n) in OD.items()], key=lambda x: -x[1])[:15])
if 'Bowser' in OD: print('Bowser walk shift by next hitter', sorted([(x, round(float(v[1]), 2), round(float(v[4]), 2)) for x, v in OD['Bowser'][0].items()], key=lambda x: x[1]))
# ---------- base rates p(code | label, occ, outs) with chemistry taken out
def cube(df, labels):
    a = np.zeros((len(labels), 8, 3, 3, 16)); ix = {l: i for i, l in enumerate(labels)}
    d = df[df.lbl.isin(ix)]; a[d.lbl.map(ix), d.occ, d.outs, d.c, d.code - 1] = d.n; return a
SIT = np.array([[0, 0, 0], [1, 1, 2], [2, 2, 2], [1, 1, 2], [2, 2, 2], [1, 1, 2], [2, 2, 2], [1, 1, 2]])  # occ x outs -> coarse situation
def coarse(a): # (...,8,3,16) -> (...,3,16)
    return np.stack([sum(a[..., o, u, :] for o in range(8) for u in range(3) if SIT[o, u] == s) for s in range(3)], -2)
adj = useradj(mode); A = apply_adj(cube(cnt, labs), labs, adj); allc = cube(cnt, sorted(tot.index)).sum(0)
Lcell = allc.sum(2); Lco = coarse(Lcell); Lco_p = Lco / Lco.sum(-1, keepdims=True); Lcell_p = (Lcell + 1e-3) / (Lcell + 1e-3).sum(-1, keepdims=True)
if mode != 'stars_off':
    so = counts('stars_off'); sl = sorted(so.lbl.unique()); B = coarse(apply_adj(cube(so, sl), sl, useradj('stars_off')).sum(3)); Bl = B.sum(0); Bp = (Bl + 1e-3) / (Bl + 1e-3).sum(-1, keepdims=True)
    sop = {l: (B[i] + 150 * Bp) / (B[i].sum(-1, keepdims=True) + 150) for i, l in enumerate(sl)}
labels = {}; chemf = {}; parkf = {}
fam = con.sql("select lbl, any_value(bat_char) ch from r group by 1").df().set_index('lbl').ch
bk = lambda c: int(1 if spd[c] <= 20 else 2 if spd[c] <= 40 else 3 if spd[c] <= 60 else 4)
Kc, Kcell = (150, 250) if mode == 'stars_off' else (300, 250)
def gsum(p): return np.array([p[cg == g].sum() for g in range(6)])
for i, l in enumerate(labs):
    n = A[i]  # occ, outs, c, code
    ov = coarse(n.sum(2)); gp = gsum(ov[1:].sum(0) / ov[1:].sum())
    e1 = np.array(eff[l]); e2 = e1 + (L2 - L1)
    F = np.stack([np.ones(6), dist_tilt(gp, e1), dist_tilt(gp, e2)])
    pri = Lco_p
    if mode != 'stars_off' and l in sop: pri = sop[l] * Lco_p / Bp; pri = pri / pri.sum(-1, keepdims=True)
    co = (ov + Kc * pri) / (ov.sum(-1, keepdims=True) + Kc)
    gp0 = gsum(ov.sum(0) / ov.sum()); p = np.zeros((8, 3, 16))
    for o in range(8):
        for u in range(3):
            s = SIT[o, u]; q = co[s] * Lcell_p[o, u] / np.maximum(Lco_p[s], 1e-9); q[Lcell[o, u] == 0] = 0; q /= q.sum()
            x = q.copy(); nc = n[o, u]
            for _ in range(8):  # MLE of the no-chem rates given the chem tilts
                Z = (F[:, cg] * x).sum(1); den = (nc.sum(1)[:, None] * F[:, cg] / Z[:, None]).sum(0); x = (nc.sum(0) + Kcell * q) / (den + Kcell); x /= x.sum()
            p[o, u] = x
    labels[l] = dict(pa=int(tot[l]), spd=bk(fam[l]), ch='Magikoopa(B)' if l == 'Magikoopa' else fam[l], p=(p * 1e5).round().astype(int).tolist(),
                     chem=[F[1].round(4).tolist(), F[2].round(4).tolist()], deck={x: dist_tilt(gp0, np.array(v)).round(4).tolist() for x, v in OD[l][0].items() if np.abs(v).max() > .01} if l in OD else {},
                     park=[dist_tilt(gsum(ov.sum(0) / ov.sum()), park[s][l]).round(4).tolist() for s in range(6)])
# ---------- joint runner outcomes and in-PA movement (steals), Stars Off as a light prior in the small modes
def runner_tables(m, scale=None):
    r = load(m); con.sql("drop table if exists t"); f = lambda x: f"(case when {x} is null then -1 when {x}=255 then 9 else {x} end)::int"
    con.sql(f"""create table t as select code,r.outs,occ,{sb('c1')} b1,{sb('c2')} b2,{sb('c3')} b3,{f('b_res')} vb,
      case when c1 is null then -1 else {f('x1')} end v1, case when c2 is null then -1 else {f('x2')} end v2, case when c3 is null then -1 else {f('x3')} end v3, coalesce(nout,0)::int vo,
      s_outs, {sb('sc1')} s1,{sb('sc2')} s2,{sb('sc3')} s3, r.outs-s_outs mo,
      {','.join(f"case when sc{i} is null then -1 when sc{i}=c1 then 1 when sc{i}=c2 then 2 when sc{i}=c3 then 3 else 9 end m{i}" for i in (1, 2, 3))} from r""")
    q = lambda k, v, w='true': con.sql(f"select {k}, {v}, count(*)::double n from t where {w} group by all").df()
    lead = "(case when b3>0 then b3 when b2>0 then b2 else b1 end) ld"; v = 'vb,v1,v2,v3,vo'
    return [(q('code,outs,occ,b1,b2,b3', v), 6), (q('code,outs,occ,' + lead, v), 4), (q('code,outs,occ', v), 3),
            (q('s_outs,s1,s2,s3', 'm1,m2,m3,mo', 's1+s2+s3>0'), 4), (q('s_outs,(s1>0)::int+2*(s2>0)::int+4*(s3>0)::int so', 'm1,m2,m3,mo', 's1+s2+s3>0'), 2)]
own = runner_tables(mode); pri = runner_tables('stars_off') if mode != 'stars_off' else [(None, 0)] * 5
MIN = [25, 25, 1, 30, 1]; out = []
for (d, nk), (p0, _), mn in zip(own, pri, MIN):
    ks = list(d.columns[:nk]); vs = list(d.columns[nk:-1])
    if p0 is not None:
        t = p0.groupby(ks).n.transform('sum'); p0 = p0.assign(n=p0.n * np.minimum(1, 100 / t)); d = pd.concat([d, p0]).groupby(ks + vs, as_index=False).n.sum()
    d = d[d.groupby(ks).n.transform('sum') >= mn]; o = {}
    for row in d.itertuples(index=False): o.setdefault('|'.join(str(int(x)) for x in row[:nk]), []).append([round(row[-1], 1)] + [int(x) for x in row[nk:-1]])
    out.append(o)
if mode != 'big_balla': labels['Bowser (capt)'] = labels['Bowser']; labs = labs + ['Bowser (capt)']  # listed so he can be picked as captain
C90 = {l: [k for k in labs if k != l and labels[k]['ch'] in chem[labels[l]['ch']]] for l in labs}
json.dump(dict(mode=mode, codes=CODES, cg=cg.tolist(), labels=labels, chem90=C90, T=dict(full=out[0], lead=out[1], occ=out[2]), S=out[3], S2=out[4]), open(OUT, 'w'), separators=(',', ':'))
if not TRAIN:
    print('user adjustment on HR / 1B rate:', sorted([(l, round(float(adj[l][4]), 2), round(float(adj[l][2]), 2)) for l in labs if l in adj], key=lambda x: x[1]))
    rows = []
    for l in labs[:-1] if mode != 'big_balla' else labs:
        if (l, 4) in by1: rows.append((l, int(tot[l]), *[round(eff[l][g], 2) for g in range(6)], round(by1[(l, 4)][0], 2), round(by1[(l, 4)][1], 2)))
    pd.DataFrame(rows, columns=['lbl', 'pa'] + G + ['HRraw', 'HRse']).to_csv(D + f'/chem_effects_{mode}.csv', index=False)
    # placebo: 80-89 chemistry runners, no 90+ link
    ct = con.sql(f"select * from '{os.environ.get('RIO_DATA', 'rio_data')}/chemistry_table.parquet' order by id").df().iloc[:, 1:].values
    ci = con.sql("select char, chemistry_table_id-1 i from ch").df().set_index('char').i
    con.register('pl', pd.DataFrame([(a, b) for a in ci.index for b in ci.index if a != b and 80 <= ct[ci[a], ci[b]] < 90], columns=['a', 'b']))
    z = con.sql("""select lbl,bat_user,occ,outs,g,(exists(select 1 from pl where a=bat_char and b in (c1,c2,c3)))::int x,count(*) n from r where occ>0 and c=0 group by all""").df()
    m = mh(z, S, 'x', None); print('PLACEBO 80-89', {G[g]: (round(m[(0, g)][0], 3), round(m[(0, g)][1], 3)) for g in range(6)})

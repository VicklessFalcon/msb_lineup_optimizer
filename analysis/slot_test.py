# Do hitters do better in certain lineup spots, beyond situation, player and skill? Learn it on half the games, check it on the other half.
# usage: python slot_test.py <mode>   (run from the folder with pa_/lu_ parquet and v3/val_<mode>.pkl, v3/vo*)
import duckdb, sys, numpy as np, pandas as pd, json, glob
m = sys.argv[1]; q = duckdb.sql; ss = '' if m == 'stars_off' else 'and superstar'
q(f"""create table a as select game_id,half_inning hi,inning,event_num,slot,replace(lbl,'Bowser (capt)','Bowser') lbl,bat_user bu,pit_user pu,outs,code,(c1 is not null)::int+2*(c2 is not null)::int+4*(c3 is not null)::int occ,
 case when code=10 then 1+(c1 is not null)::int+(c2 is not null)::int+(c3 is not null)::int when code in (2,3) then (c1 is not null and c2 is not null and c3 is not null)::int
 else coalesce((b_res=4)::int,0)+coalesce((x1=4)::int,0)+coalesce((x2=4)::int,0)+coalesce((x3=4)::int,0) end r, hash(game_id)%2 h from 'pa_{m}.parquet' where code between 1 and 16 and outs<3 {ss}""")
q("create table b as select *, sum(r) over (partition by game_id,hi,inning order by event_num rows between current row and unbounded following) rest from a")
# value of a PA result = average runs in the rest of the inning after it, minus the average before it, by bases and outs
q("create table w as select occ,outs,code,avg(rest) v from b group by all"); q("create table e as select occ,outs,avg(rest) re from b group by all")
d = q("select b.* exclude(rest,r), v-re y from b join w using(occ,outs,code) join e using(occ,outs)").df()
print(m, len(d), 'PAs')
d['slot'] = d.slot.astype(int) % 9; d['cell'] = d.lbl + '|' + d.occ.astype(str) + d.outs.astype(str)
def resid(z, fes):
    y = z.y.values.astype(float).copy(); y -= y.mean(); ix = [pd.factorize(z[f])[0] for f in fes]
    for _ in range(15):
        for i in ix: n = np.bincount(i); y -= (np.bincount(i, y) / (n + 5))[i]
    return y
d['ul'] = d.bu + '|' + d.lbl; est = {}
for nm, fes in {'player + pitcher': ['cell', 'bu', 'pu', 'slot'], 'same player with same character': ['cell', 'ul', 'pu', 'slot']}.items():
    R = []
    for h in (0, 1):
        z = d[d.h == h].copy(); z['e'] = resid(z, fes); g = z.groupby(['lbl', 'slot']).e.agg(['mean', 'count', 'var']); R.append(g[g['count'] >= 60])
    j = R[0].join(R[1], lsuffix='0', rsuffix='1', how='inner'); s0, s1 = j.var0 / j.count0, j.var1 / j.count1; W = 1 / (s0 + s1)
    cov = np.average((j.mean0 - np.average(j.mean0, weights=W)) * (j.mean1 - np.average(j.mean1, weights=W)), weights=W); t2 = max(cov, 1e-9)
    out = []
    for a, b, sa, sb in ((j.mean0, j.mean1, s0, s1), (j.mean1, j.mean0, s1, s0)):
        p = a * t2 / (t2 + sa); w = 1 / (sb + t2); out.append(((w * p * b).sum() / (w * p * p).sum(), (1 / (w * p * p).sum()) ** .5))
    print(f"{nm}: true spread of character x spot effects ~{100*np.sqrt(max(cov,0)):.1f} runs/100 PA; correlation between halves {np.corrcoef(j.mean0,j.mean1)[0,1]:.2f}; slope {out[0][0]:.2f} ± {out[0][1]:.2f}, {out[1][0]:.2f} ± {out[1][1]:.2f}")
    j['both'] = (j.mean0 * j.count0 + j.mean1 * j.count1) / (j.count0 + j.count1); s = 1 / (1 / s0 + 1 / s1); j['shr'] = 100 * j.both * t2 / (t2 + s); j['h0'] = 100 * j.mean0; j['h1'] = 100 * j.mean1; j['n'] = j.count0 + j.count1
    k = j[['n', 'h0', 'h1', 'shr']].sort_values('shr'); print(pd.concat([k.tail(8)[::-1], k.head(6)]).round(1).to_string())
    for h in (0, 1): g = R[h]; est[(nm, h)] = (100 * 0 + g['mean'] * t2 / (t2 + g['var'] / g['count'])).to_dict()
# whole lineups: does adding the spot effects learned on the other half explain real runs better?
r = []
for f in glob.glob(f'v3/vo?_{m}_?.json'): r += json.load(open(f))
v = pd.read_pickle(f'v3/val_{m}.pkl').set_index('i').join(pd.DataFrame(r).set_index(0)[[2]].rename(columns={2: 'model'}), how='inner')
oth = v.game_id.map(q('select game_id,any_value(h) h from a group by 1').df().set_index('game_id').h); v = v[oth.notna().values]; oth = 1 - oth.dropna().astype(int).values
al = lambda l: 'Bowser' if l == 'Bowser (capt)' else l; PA = np.linspace(4.93, 4.05, 9)
v['y'] = v.runs / v.halves * 9; v['w'] = v.halves.astype(float)
for nm in ('player + pitcher', 'same player with same character'):
    v['spot'] = [sum(PA[i] * est[(nm, o)].get((al(l), i), 0) for i, l in enumerate(lu)) for lu, o in zip(v.lu, oth)]
    Z = v[['y', 'model', 'spot']].astype(float).copy(); w = v.w.values
    for _ in range(12):
        for fe in ('usr', 'opp', 'stad'):
            k = v[fe].values; s = pd.Series(w).groupby(k).sum()
            for c in Z: mu = pd.Series(Z[c].values * w).groupby(k).sum() / s; Z[c] = Z[c].values - mu.reindex(k).values
    X = Z[['model', 'spot']].values; I = np.linalg.inv((X * w[:, None]).T @ X); b = I @ (X * w[:, None]).T @ Z.y.values; e = Z.y.values - X @ b
    g = pd.DataFrame(X * (w * e)[:, None]).groupby(v.usr.values).sum().values; se = np.sqrt(np.diag(I @ (g.T @ g) @ I))
    print(f'real games, spot effects from the other half ({nm}): model slope {b[0]:.2f}, spot slope {b[1]:.2f} ± {se[1]:.2f} (sd {Z.spot.std():.3f} runs)')
if len(sys.argv) > 2:  # detail for one character: raw by spot, then against the same players' other spots
    for nm, fes in {'player + pitcher': ['cell', 'bu', 'pu', 'slot'], 'same player with same character': ['cell', 'ul', 'pu', 'slot']}.items():
        z = d.copy(); z['e'] = 100 * resid(z, fes); z = z[z.lbl == sys.argv[2]]; g = z.groupby('slot').e.agg(['count', 'mean', 'std']); g['se'] = g['std'] / g['count'] ** .5; print(sys.argv[2], nm); print(g[['count', 'mean', 'se']].round(1).T.to_string())

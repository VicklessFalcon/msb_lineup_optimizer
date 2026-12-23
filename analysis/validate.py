# Step 4. Do the predictions match real runs? Weighted regression of real runs/9 with hitter-user, opponent and stadium effects taken out.
import pandas as pd, numpy as np, json, glob, sys
def go(m):
    d = pd.read_pickle(f'val_{m}.pkl').set_index('i'); r = []
    for f in glob.glob(f'vo?_{m}_?.json'): r += json.load(open(f))
    r = pd.DataFrame(r, columns=['i', 'all', 'park', 'nochem', 'shuf', 'nodeck']).set_index('i'); d = d.join(r, how='inner')
    d['y'] = d.runs / d.halves * 9; d['w'] = d.halves
    print(f"\n{m}: {len(d)} real lineups. real {np.average(d.y, weights=d.w):.2f} runs/9, model {np.average(d.park, weights=d.w):.2f} (no chem {np.average(d.nochem, weights=d.w):.2f})")
    print(d.groupby('stad').apply(lambda x: pd.Series(dict(real=np.average(x.y, weights=x.w), model=np.average(x.park, weights=x.w)))).round(2).T.to_string())
    d['chemgain'] = d.park - d.nochem; d['ordergain'] = d.park - d.shuf; d['deckgain'] = d.park - d.nodeck; d['parkgain'] = d.park - d['all']
    def reg(cols):
        Z = d[['y'] + cols].astype(float).copy(); w = d.w.values.astype(float)
        for _ in range(12):
            for fe in ('usr', 'opp', 'stad'):
                k = d[fe].values; s = pd.Series(w).groupby(k).sum()
                for c in Z: mu = pd.Series(Z[c].values * w).groupby(k).sum() / s; Z[c] = Z[c].values - mu.reindex(k).values
        X = Z[cols].values; XtX = np.linalg.inv((X * w[:, None]).T @ X); b = XtX @ (X * w[:, None]).T @ Z.y.values; e = Z.y.values - X @ b
        g = pd.DataFrame(X * (w * e)[:, None]).groupby(d.usr.values).sum().values; se = np.sqrt(np.diag(XtX @ (g.T @ g) @ XtX))
        print('  ', ' | '.join(f'{c}: slope {x:.2f} ± {s:.2f} (sd {Z[c].std():.3f})' for c, x, s in zip(cols, b, se)))
    reg(['park']); reg(['nochem', 'chemgain']); reg(['shuf', 'ordergain']); reg(['nodeck', 'deckgain'])
for m in sys.argv[1:]: go(m)

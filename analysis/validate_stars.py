# Does tracking team stars predict real runs better? run from the folder with val_<mode>.pkl and vs?_<mode>_?.json
import pandas as pd, numpy as np, json, glob, sys
def reg(d, cols):
    Z = d[['y'] + cols].astype(float).copy(); w = d.w.values.astype(float)
    for _ in range(12):
        for fe in ('usr', 'opp', 'stad'):
            k = d[fe].values; s = pd.Series(w).groupby(k).sum()
            for c in Z: mu = pd.Series(Z[c].values * w).groupby(k).sum() / s; Z[c] = Z[c].values - mu.reindex(k).values
    X = Z[cols].values; I = np.linalg.inv((X * w[:, None]).T @ X); b = I @ (X * w[:, None]).T @ Z.y.values; e = Z.y.values - X @ b
    g = pd.DataFrame(X * (w * e)[:, None]).groupby(d.usr.values).sum().values; se = np.sqrt(np.diag(I @ (g.T @ g) @ I))
    print('  ', ' | '.join(f'{c}: {x:.2f} ± {s:.2f} (sd {Z[c].std():.3f})' for c, x, s in zip(cols, b, se)), f'  R2 {1 - (w * e * e).sum() / (w * Z.y.values**2).sum():.5f}')
for m in sys.argv[1:]:
    r = []
    for f in glob.glob(f'vs?_{m}_?.json'): r += json.load(open(f))
    d = pd.read_pickle(f'val_{m}.pkl').set_index('i').join(pd.DataFrame(r, columns=['i', 'b', 'bs', 's', 'ss']).set_index('i'), how='inner')
    d['y'] = d.runs / d.halves * 9; d['w'] = d.halves; print(m, len(d), 'real', round(np.average(d.y, weights=d.w), 2), 'base', round(np.average(d.b, weights=d.w), 2), 'stars', round(np.average(d.s, weights=d.w), 2))
    d['team_star'] = d.ss - d.bs; d['order_base'] = d.b - d.bs; d['order_star'] = d.s - d.ss; d['order_extra'] = d.order_star - d.order_base; d['extra'] = d.s - d.b
    print('  corr of the two order gains', round(np.corrcoef(d.order_base, d.order_star)[0, 1], 3))
    for c in (['b'], ['s'], ['b', 'extra'], ['bs', 'order_base'], ['ss', 'order_star'], ['bs', 'team_star', 'order_base', 'order_extra']): reg(d, c)

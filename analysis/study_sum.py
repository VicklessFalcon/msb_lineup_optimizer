# Summarise study.js output. usage: python study_sum.py <mode> <files...>
import sys, json, numpy as np, pandas as pd
m = sys.argv[1]; R = sum((json.load(open(f)) for f in sys.argv[2:]), [])
A = lambda f: np.mean([f(r) for r in R])
print(f"\n=== {m}: {len(R)} teams | best vs real order +{A(lambda r: r['bestV']-r['realV']):.3f} (90th pct {np.percentile([r['bestV']-r['realV'] for r in R],90):.2f}) | ignoring chem when ordering costs {A(lambda r: r['bestV']-r['ncOrderV']):.3f} | total chem value {A(lambda r: r['bestV']-r['ncOwn']):.3f}")
print(f"any-stadium order used at Peach Garden costs {A(lambda r: r['pg']-r['allAtPG']):.3f}, at DK Jungle {A(lambda r: r['dk']-r['allAtDK']):.3f}; real order there vs best gain {A(lambda r: r['bestV']-r['realV']):.3f}")
rows = []
for r in R:
    for q, h in enumerate(r['best']): rows.append((h, q + 1, r['real'].index(h) + 1, r['pgOrder'].index(h) + 1, *r['slot'][q]))
d = pd.DataFrame(rows, columns=['h', 'best', 'real', 'pg'] + list(range(1, 10))); g = d.groupby('h').mean(); g['n'] = d.groupby('h').size(); g = g[g.n >= 10]
s = g[list(range(1, 10))]; g['bestslot'] = s.idxmax(axis=1); g = g.sort_values('best')
print(g[['n', 'real', 'best', 'pg', 'bestslot'] + list(range(1, 10))].round(2).to_string())

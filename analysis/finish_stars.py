# Step 8. Put the star model on the page (Stars Off) with its own real/model scale. usage: python finish_stars.py <star model> <dir with val_/vs files> <mode> <site dir>
import sys, json, glob, pandas as pd
MF, V, m, SITE = sys.argv[1:5]; r = []
for f in glob.glob(f'{V}/vs?_{m}_*.json'): r += json.load(open(f))
d = pd.read_pickle(f'{V}/val_{m}.pkl').set_index('i').join(pd.DataFrame(r, columns=['i', 'b', 'bs', 's', 'ss']).set_index('i'), how='inner')
f = lambda x: round(float(x.runs.sum() / (x.halves / 9 * x.s).sum()), 3)
M = json.load(open(MF)); M['scale'] = {'all': f(d), **{str(s): f(x) for s, x in d.groupby('stad') if s < 6}}; print(len(d), M['scale'])
json.dump(M, open(f'{SITE}/model_{m}.json', 'w'), separators=(',', ':'))

# Step 6. Add the real/model scale per stadium and copy models to the page. usage: python finish.py <dir with models> <dir with vo files>
import os, sys, json, glob, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D, V = sys.argv[1:3]
for m in ('stars_off', 'stars_on', 'big_balla'):
    d = pd.read_pickle(f'{V}/val_{m}.pkl').set_index('i'); r = []
    for f in glob.glob(f'{V}/vo?_{m}_?.json'): r += json.load(open(f))
    d = d.join(pd.DataFrame(r, columns=['i', 'all', 'park', 'nochem', 'shuf', 'nodeck']).set_index('i'), how='inner')
    f = lambda x, c: round(float(x.runs.sum() / (x.halves / 9 * x[c]).sum()), 3)
    sc = {'all': f(d, 'all'), **{str(s): f(x, 'park') for s, x in d.groupby('stad') if s < 6}}; print(m, len(d), sc)
    M = json.load(open(f'{D}/model_{m}.json')); M['scale'] = sc
    # on-deck walks: Stars Off only, and only hitters pitchers walk on purpose (the other modes and hitters showed nothing reliable)
    for l, x in M['labels'].items():
        if m != 'stars_off' or l not in ('Bowser', 'Bowser (capt)', 'DK', 'DK (capt)', 'Petey', 'Bro(H)', 'Bro(B)', 'Bro(F)'): x.pop('deck', None)
    json.dump(M, open(f'{D}/live_{m}.json', 'w'), separators=(',', ':')); json.dump(M, open(os.path.join(ROOT, f'model_{m}.json'), 'w'), separators=(',', ':'))

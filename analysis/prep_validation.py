# Real lineups for the split-half test. usage (in the work dir): python prep_validation.py
import duckdb, json
for m in ('stars_off', 'stars_on', 'big_balla'):
    ss = '' if m == 'stars_off' else 'where nss=9'  # only all-superstar teams
    d = duckdb.sql(f"select *, hash(game_id)%2 h from 'lu_{m}.parquet' {ss} order by game_id,team_id").df().reset_index(names='i')
    if m == 'big_balla': d['lu'] = d.lu.map(lambda x: [a.replace(' (capt)', '') for a in x])
    d.drop(columns=['ch']).to_pickle(f'val_{m}.pkl')
    for h in (0, 1): json.dump([dict(i=int(r.i), lu=list(r.lu), stad=int(r.stad)) for r in d[d.h == 1 - h].itertuples()], open(f'vl{h}_{m}.json', 'w'))

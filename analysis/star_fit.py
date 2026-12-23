# Star model: adds 'star' to each label of a fitted model. usage: python star_fit.py <mode> <dir with pa_*.parquet> <rio_clean dir> <model.json> <out.json> [0|1 = half of the games]
#   F[class][group]: how the hitter's rates change with team stars 0 / 1 / 2-3 / 4-5 (matched within player x bases x outs)
#   D[situation][reached][stars][next stars]: how team stars move during the PA (empty / 1st only / scoring position)
#   B[stars][next]: stars earned while in the field ; init: stars at the first PA by captain
import sys, json, re, duckdb, numpy as np, pandas as pd, importlib.util, os
mode, D, RC, MF, OUT = sys.argv[1:6]; half = f'and hash(game_id)%2={sys.argv[6]}' if len(sys.argv) > 6 else ''
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fit.py')).read()
exec(src[src.index('def mh('):src.index('r = load(mode)')])  # mh, shrink, dist_tilt
q = duckdb.sql; M = json.load(open(MF)); labs = [l for l in M['labels'] if l != 'Bowser (capt)']; ss = '' if mode == 'stars_off' else 'and p.superstar'
q(f"""create table st as select game_id, max(event_num) event_num, arg_min(bat_stars,event_num) bs from (select game_id,event_num,bat_stars,half_inning,inning,coalesce(sum(pa_end::int) over (partition by game_id order by event_num rows between unbounded preceding and 1 preceding),0) k from '{RC}/events.parquet' where mode='{mode}') group by game_id,k""")  # stars when the PA began
q(f"""create table s as select p.* replace (replace(p.lbl,'Bowser (capt)','Bowser') as lbl), p.lbl lbl0, e.bs s0, (p.c1 is not null)::int+2*(p.c2 is not null)::int+4*(p.c3 is not null)::int occ,
  case code when 1 then 0 when 2 then 1 when 3 then 1 when 7 then 2 when 8 then 3 when 9 then 3 when 10 then 4 else 5 end g, (code in (2,3,7,8,9,10,11,12))::int reach
  from (select * from '{D}/pa_{mode}.parquet' where outs<3 and code between 1 and 16 {half}) p join st e using(game_id,event_num) where e.bs between 0 and 5 {ss}""")
q("create table t as select *, lead(s0) over w s1, lead(inning) over w i1, row_number() over w k, case when occ=0 then 0 when occ=1 then 1 else 2 end typ, case when s0<2 then s0 when s0<4 then 2 else 3 end cl from s window w as (partition by game_id,half_inning order by event_num)")
d = q("select lbl,bat_user,occ,outs,cl,g,count(*) n from t group by all").df(); S = ['lbl', 'bat_user', 'occ', 'outs']; est = {}; lg = {}
for c in (0, 1, 3):
    z = d[d.cl.isin([2, c])].assign(x=lambda a: (a.cl == c).astype(int)); a = mh(z, S, 'x', None); L = np.array([a[(0, g)][0] for g in range(6)])
    est[c], tau = shrink(mh(z, S, 'x', 'lbl'), L, labs); lg[c] = L; print(mode, 'stars', ['0', '1', '', '4-5'][c], 'vs 2-3, log odds K BB 1B XB HR OUT', L.round(3), 'tau', tau)
gp = d.pivot_table(index='lbl', columns='g', values='n', aggfunc='sum', fill_value=0).reindex(columns=range(6), fill_value=0); gp = (gp + 1).div((gp + 1).sum(axis=1), axis=0)
cw = d.pivot_table(index='lbl', columns='cl', values='n', aggfunc='sum', fill_value=0); cw = cw.div(cw.sum(axis=1), axis=0)
u = q("select lbl,lbl0,typ,reach,s0,greatest(0,least(5,s1)) s1,count(*) n from t where i1=inning and s1 is not null group by all").df()
CT = ('Mario','Luigi','Peach','Daisy','Yoshi','Birdo','Wario','Waluigi','DK','Diddy','Bowser','Bowser Jr')
kind = lambda l: 'cap' if l.endswith('(capt)') else 'ct' if l in CT else 'oth'
def cube(x): a = np.zeros((3, 2, 6, 6)); np.add.at(a, (x.typ, x.reach, x.s0, x.s1.astype(int)), x.n); return a
KD = {k: cube(u[u.lbl.map(kind) == k]) for k in ('cap', 'ct', 'oth')}
pr = {k: (a + .5 * np.eye(6)) / (a + .5 * np.eye(6)).sum(-1, keepdims=True) for k, a in KD.items()}
for l in labs:
    F = np.ones((4, 6)); g = gp.loc[l].values
    for c in (0, 1, 3): F[c] = dist_tilt(g, np.array(est[c][l]))
    F /= (cw.loc[l].values[:, None] * F).sum(0)  # the pooled rates stay the average over the stars he really had
    a = cube(u[u.lbl == l]) + 80 * pr[kind(l)]; a /= a.sum(-1, keepdims=True)
    M['labels'][l]['star'] = dict(F=F.round(4).tolist(), D=a.round(4).tolist())
if 'Bowser (capt)' in M['labels']: M['labels']['Bowser (capt)'] = M['labels']['Bowser']
b = q("select s0,least(5,greatest(s0,s1)) s1,count(*) n from t where i1<>inning and reach=0 and typ>0 group by all").df()  # no star chance possible, drops = missed star swings already in D
B = np.zeros((6, 6)); np.add.at(B, (b.s0, b.s1.astype(int)), b.n); M['starB'] = (B / B.sum(1, keepdims=True)).round(4).tolist()
f = q(f"""select x.char, t.s0, count(*) n from t join (select game_id, team_id, any_value(char) char from '{RC}/box.parquet' where captain group by all) x on x.game_id=t.game_id and x.team_id=t.half_inning where k=1 group by all""").df()
I = np.zeros(6); np.add.at(I, f.s0, f.n); I /= I.sum(); M['starInit'] = {'': I.round(4).tolist()}
for c, z in f.groupby('char'): a = 40 * I; np.add.at(a, z.s0, z.n); M['starInit'][str(c)] = (a / a.sum()).round(4).tolist()
print('B up', [round(1 - M['starB'][i][i], 2) for i in range(6)], 'mean start stars', {c: round(float(np.dot(range(6), v)), 1) for c, v in M['starInit'].items()})
json.dump(M, open(OUT, 'w'), separators=(',', ':'))
rows = [(l, *[round(M['labels'][l]['star']['F'][c][4], 2) for c in (0, 1, 2, 3)], *[round(M['labels'][l]['star']['F'][c][5], 2) for c in (0, 1, 2, 3)]) for l in labs]
print(pd.DataFrame(rows, columns=['h', 'HR0', 'HR1', 'HR23', 'HR45', 'OUT0', 'OUT1', 'OUT23', 'OUT45']).sort_values('OUT0', ascending=False).head(18).to_string())

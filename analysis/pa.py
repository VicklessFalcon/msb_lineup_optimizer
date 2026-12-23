# Step 1. One row per plate appearance for all 3 modes -> pa_<mode>.parquet (scratch dir)
# usage: python pa.py <cleaned tables dir (with rio.py)> <out dir> <raw tables dir, ending in />
import sys; sys.path.insert(0, sys.argv[1]); import rio
OUT = sys.argv[2]
CAPT = "('Mario','Luigi','Peach','Daisy','Yoshi','Birdo','Wario','Waluigi','DK','Diddy','Bowser','Bowser Jr')"
def lbl(ch, cap, left):
    return f"""case when {ch} like 'Magikoopa%' then 'Magikoopa' when {ch} in {CAPT} then {ch} || case when {cap} then ' (capt)' else '' end
 when {ch}='Pianta(R)' then 'Pianta(R) ' || case when {left} then 'lefty' else 'righty' end else {ch} end"""
rio.con.sql(f"""create temp table pe as
select e.game_id, e.mode, e.event_num, e.inning, e.half_inning, e.outs, e.pa_end, e.result_of_ab code, e.result_num_of_outs nout,
 {lbl('e.bat_char','e.bat_captain','e.bat_lefty')} lbl, e.bat_char, e.bat_id, e.bat_user, e.pit_user, e.runner_0, e.runner_1, e.runner_2, e.runner_3, e.chem_links_ob links,
 coalesce(sum(e.pa_end::int) over (partition by e.game_id, e.inning, e.half_inning order by e.event_num
   rows between unbounded preceding and 1 preceding),0) pa_no
from events e where e.mode in ('stars_off','stars_on','big_balla') and e.kind in ('ranked','tourney') and e.complete and e.pitch""")
rio.con.sql("""create temp table d as
with f as (select game_id, inning, half_inning, pa_no, arg_min(struct_pack(outs, r1:=runner_1, r2:=runner_2, r3:=runner_3), event_num) s from pe group by all)
select l.game_id, l.mode, l.inning, l.half_inning, l.pa_no, l.event_num, l.lbl, l.bat_char, l.bat_user, l.pit_user, l.code, l.outs, l.nout, l.links, g.stadium_id stad, x.roster_loc slot,
 b.result_base b_res, r1.char c1, r1.result_base x1, r2.char c2, r2.result_base x2, r3.char c3, r3.result_base x3,
 f.s.outs s_outs, s1.char sc1, s2.char sc2, s3.char sc3, sb.superstar
from pe l join f using(game_id, inning, half_inning, pa_no) join games g on g.game_id=l.game_id
left join box x on x.cgs_id=l.bat_id left join box sb on sb.cgs_id=l.bat_id
left join runners b on b.runner_id=l.runner_0 left join runners r1 on r1.runner_id=l.runner_1
left join runners r2 on r2.runner_id=l.runner_2 left join runners r3 on r3.runner_id=l.runner_3
left join runners s1 on s1.runner_id=f.s.r1 left join runners s2 on s2.runner_id=f.s.r2 left join runners s3 on s3.runner_id=f.s.r3
where l.pa_end""")
for m in ('stars_off','stars_on','big_balla'):
    rio.con.sql(f"copy (select * from d where mode='{m}') to '{OUT}/pa_{m}.parquet' (format parquet)")
    rio.con.sql(f"""copy (select b.game_id, b.team_id, g.date, g.stadium_id stad, any_value(b.user) usr, any_value(b.opp) opp,
      list({lbl('b.char','b.captain','b.lefty_bat')} order by b.roster_loc) lu, list(b.char order by b.roster_loc) ch, sum(b.superstar::int) nss,
      any_value(case when b.team_id=0 then g.away_score else g.home_score end) runs, any_value(h.halves) halves, any_value(h.pa) pa
      from box b join games g using(game_id) join (select game_id, half_inning team_id, count(distinct inning) halves, sum(pa_end::int) pa from pe group by all) h on h.game_id=b.game_id and h.team_id=b.team_id
      where g.mode='{m}' and g.kind in ('ranked','tourney') and g.complete group by b.game_id,b.team_id,g.date,g.stadium_id having count(*)=9)
      to '{OUT}/lu_{m}.parquet' (format parquet)""")
print(rio.q("select mode,count(*) n,avg((links>0)::int) chem,avg((links>1)::int) chem2,avg((links>0)::int) filter(c1 is not null or c2 is not null or c3 is not null) chem_ro from d group by 1"))
for m in ('stars_on','big_balla','stars_off'):
    print(m, rio.q(f"select nss,count(*) n,min(date) a,max(date) b,avg(runs/halves) r from '{OUT}/lu_{m}.parquet' group by 1 order by 1").to_string())
print(rio.q("select code,count(*) n from d group by 1 order by 1").T.to_string())
# chem table check: do Magikoopa colours differ, is it symmetric, long form
import json
t=rio.q(f"select * from '{sys.argv[3] if len(sys.argv)>3 else 'rio_data/'}chemistry_table.parquet' order by id"); ch=rio.q("select char,family,chemistry_table_id i from chars order by char_id")
A=t.iloc[:,1:].values; print('sym',(A==A.T).all(), A.shape)
import itertools
C={r.char:r.i-1 for r in ch.itertuples()}
print({c:i for c,i in C.items()})
bad=[(a,b,int(A[C[a],C[b]])) for a,b in itertools.combinations(C,2)]
fam=dict(zip(ch.char,ch.family)); from collections import defaultdict
v=defaultdict(set)
for a,b,x in bad: v[tuple(sorted((fam[a],fam[b])))].add(x>=90)
print('families whose variants disagree on 90+:',[k for k,s in v.items() if len(s)>1 and k[0]!=k[1]])
json.dump({a:[b for b in C if b!=a and A[C[a],C[b]]>=90] for a in C}, open(OUT+'/chem90.json','w'))

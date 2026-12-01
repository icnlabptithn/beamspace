"""Case-level descriptive statistics; unresolved states never counted as infeasible or zero penalty."""
import argparse,csv,json
from pathlib import Path
from collections import Counter
p=argparse.ArgumentParser();p.add_argument('csv',type=Path);a=p.parse_args()
with a.csv.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
if len({r['case_id'] for r in rows})!=len(rows): raise ValueError('duplicate cases')
def stats(rs):
    joint=[r for r in rs if r['joint_full_state']=='F']; closed=[r for r in joint if r['delta_lb'] and r['delta_lb']==r['delta_ub']]; delta=[int(r['delta_lb']) for r in closed]
    unions=[r for r in joint if r['all_union_count'] and int(r['all_union_count'])>0 and r['all_union_unknown']=='0' and r['all_union_task_unknown']=='0']
    margins=[r for r in joint if r.get('joint_full_margin_lb') not in (None,'')]
    bins={}
    for threshold in (.01,.05,.10,.20):
        q=[r for r in margins if float(r['joint_full_margin_lb'])>=threshold]; bins[str(threshold)]=dict(n=len(q),positive_certified=sum(bool(r['delta_lb']) and int(r['delta_lb'])>0 for r in q),zero_certified=sum(r['delta_lb']==r['delta_ub']=='0' for r in q))
    return dict(n=len(rs),joint_states=dict(Counter(r['joint_full_state'] for r in rs)),separate_F_joint_I=sum(r['comm_full_state']==r['sense_full_state']=='F' and r['joint_full_state']=='I' for r in rs),closed_penalty=len(delta),positive_closed=sum(d>0 for d in delta),mean_closed=sum(delta)/len(delta) if delta else None,distribution=dict(Counter(delta)),complete_union_cases=len(unions),all_unions_fail=sum(r['all_union_F']=='0' for r in unions),margin_bins=bins)
result={'all':stats(rows),'by_users':{u:stats([r for r in rows if r['U']==u]) for u in sorted({r['U'] for r in rows})},'by_sensing_fraction':{v:stats([r for r in rows if r['sensing_fraction']==v]) for v in sorted({r['sensing_fraction'] for r in rows})}}
(a.csv.parent/'analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result['all'],indent=2))

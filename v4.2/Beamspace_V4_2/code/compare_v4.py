"""Compare scientific fields on matched cases; don't compare runtime or arbitrary optimal support ties."""
import argparse,csv,json,math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);a=p.parse_args()
def load(f):
    with f.open(encoding='utf-8-sig',newline='') as h:
        rows=list(csv.DictReader(h))
    out={r['case_id']:r for r in rows}
    if len(out)!=len(rows): raise ValueError(f'Duplicate case ID in {f}')
    return out
old,new=load(a.old),load(a.new); keys=sorted(old.keys()&new.keys()); diffs=[]
fields=['seed','M','Nt','U','channel','sinr_db','sensing_fraction','threshold_profile','eta']
for k in keys:
    x,y=old[k],new[k]
    for f in fields:
        try: equal=math.isclose(float(x[f]),float(y[f]),rel_tol=1e-10,abs_tol=1e-12)
        except (ValueError,TypeError): equal=x[f]==y[f]
        if not equal: diffs.append([k,f,x[f],y[f]])
    for m in ['comm','sense','joint']:
        if {x[m+'_full_state'],y[m+'_full_state']}=={'F','I'}: diffs.append([k,m+'_state',x[m+'_full_state'],y[m+'_full_state']])
        vals=[x[m+'_lb'],x[m+'_ub'],y[m+'_lb'],y[m+'_ub']]
        if all(v!='' for v in vals):
            l,u,ll,uu=map(int,vals)
            if max(l,ll)>min(u,uu): diffs.append([k,m+'_interval',vals[:2],vals[2:]])
    if all(x.get(f) not in ('',None) and y.get(f) not in ('',None) for f in ('delta_lb','delta_ub')):
        if max(int(x['delta_lb']),int(y['delta_lb']))>min(int(x['delta_ub']),int(y['delta_ub'])): diffs.append([k,'delta',x['delta_lb'],y['delta_lb']])
    if all(r.get('all_union_task_unknown')=='0' and r.get('all_union_unknown')=='0' and r.get('all_union_count') not in ('',None) for r in (x,y)):
        for f in ('all_union_count','all_union_F','all_union_I'):
            if x[f]!=y[f]: diffs.append([k,f,x[f],y[f]])
report=dict(old=len(old),new=len(new),matched=len(keys),missing_old_cases=sorted(old.keys()-new.keys()),differences=diffs)
print(json.dumps(report,indent=2)); (a.new.parent/'regression_compare.json').write_text(json.dumps(report,indent=2))
if diffs or not keys: raise SystemExit(1)

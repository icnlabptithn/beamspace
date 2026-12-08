"""Seed-cluster bootstrap; paired architecture results and interval-aware penalty."""
import argparse,csv,json,numpy as np
p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='paired_stats.json');a=p.parse_args(); rows=list(csv.DictReader(open(a.csv))); rng=np.random.default_rng(421); groups={}
def number(r,k):
    try:return float(r[k])
    except (ValueError,KeyError,TypeError):return None
for r in rows:groups.setdefault(r['seed'],[]).append(r)
def stat(rs):
    joint=[r for r in rs if r['joint_full_state']=='F' and number(r,'delta_lb') is not None]; shared=[r for r in rs if r.get('shared_full_state')=='F' and number(r,'shared_delta_lb') is not None]; shared_ids={r['case_id'] for r in shared}; pair=[r for r in joint if r['case_id'] in shared_ids]; exact=[r for r in pair if r['joint_lb']==r['joint_ub'] and r['shared_lb']==r['shared_ub']]
    return {'dedicated_positive_lower':sum(number(r,'delta_lb')>0 for r in joint)/len(joint) if joint else None,'shared_positive_lower':sum(number(r,'shared_delta_lb')>0 for r in shared)/len(shared) if shared else None,'shared_zero_certified':sum(number(r,'shared_delta_ub')==0 for r in shared)/len(shared) if shared else None,'paired_exact_dimension_reduction':float(np.mean([number(r,'joint_ub')-number(r,'shared_ub') for r in exact])) if exact else None}
point=stat(rows); boots={k:[] for k in point}; keys=list(groups)
for _ in range(1000):
    v=stat([r for key in rng.choice(keys,len(keys),replace=True) for r in groups[key]])
    for k,x in v.items():
        if x is not None:boots[k].append(x)
result=dict(n_rows=len(rows),n_seed=len(keys),point=point,ci95={k:np.quantile(v,[.025,.975]).tolist() if v and len(keys)>1 else None for k,v in boots.items()},states={m:{s:sum(r.get(m+'_full_state')==s for r in rows) for s in ['F','I','?']} for m in ['joint','shared']});open(a.out,'w').write(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

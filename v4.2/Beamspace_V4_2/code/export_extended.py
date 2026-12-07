"""Export completed case rows even during an interrupted run."""
import argparse,csv,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);a=p.parse_args(); rows=[]
with sqlite3.connect(a.folder/'checkpoint.sqlite') as db:
    for (payload,) in db.execute('SELECT payload FROM cases ORDER BY case_id'):
        r=json.loads(payload); x={k:r.get(k) for k in ['case_id','seed','M','Nt','U','channel','sinr_db','sensing_fraction','threshold_profile','eta','elapsed']}
        for m,v in r['results'].items():
            for k in ('lb','ub','full_state','status','energy_top','new_calls','seconds','unknown','full_margin_lb'): x[m+'_'+k]=v.get(k)
        delta=r['penalty_interval']; x.update(delta_lb=delta[0] if delta else None,delta_ub=delta[1] if delta else None)
        for k in ('size','state','both_task_sizes_closed'): x['union_'+k]=(r['union'] or {}).get(k)
        for k in ('count','F','I','unknown','task_unknown'): x['all_union_'+k]=(r['all_unions'] or {}).get(k)
        for k in ('per_ap_topk','logdet'): x[k]=(r['baselines'].get(k) or {}).get('size')
        for k in ('lb','ub','full_state','unknown'): x['shared_'+k]=(r['shared'] or {}).get(k)
        sh=r['shared'] or {}; C=r['results']['comm']; S=r['results']['sense']
        if sh.get('ub') is not None and all(v.get(k) is not None for v in (C,S) for k in ('lb','ub')):
            x['shared_delta_lb']=max(0,sh['lb']-max(C['ub'],S['ub'])); x['shared_delta_ub']=sh['ub']-max(C['lb'],S['lb'])
        else: x['shared_delta_lb']=x['shared_delta_ub']=None
        rows.append(x)
if rows:
    with (a.folder/'extended.csv').open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('completed cases',len(rows))

"""Export completed cases from SQLite; safe to run while a stage is incomplete."""
import argparse,csv,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('folder',type=Path);a=p.parse_args(); db=sqlite3.connect(a.folder/'checkpoint.sqlite'); rows=[]
for (s,) in db.execute('SELECT payload FROM cases ORDER BY case_id'):
    r=json.loads(s); common={k:r[k] for k in ('case_id','seed','M','Nt','U','channel','sinr_db','sensing_fraction','eta')}; penalty=r['penalty_interval']; common.update(delta_lb=penalty[0] if penalty else None,delta_ub=penalty[1] if penalty else None)
    for m,v in r['results'].items():rows.append(dict(common,mode=m,**{k:v.get(k) for k in ('lb','ub','full_state','status','energy_top','unknown','evaluated','new_calls','seconds')}))
if rows:
    with (a.folder/'summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('completed rows:',len(rows)); db.close()

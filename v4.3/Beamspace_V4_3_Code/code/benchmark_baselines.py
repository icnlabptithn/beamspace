"""Cold baseline timing: same geometry, same oracle, independent caches per method."""
import argparse,csv,json,sqlite3,time,hashlib,platform
from pathlib import Path
import numpy as np
import scipy
from run import generate,eval_support,solve_case
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--input',default='historical_csv/runs/cp5/extended.csv');p.add_argument('--backend',default='clarabel',choices=['clarabel','scipy']);p.add_argument('--max-cases',type=int,default=64);p.add_argument('--case-list',default=None);p.add_argument('--limit',type=int,default=100);a=p.parse_args();o=Path(a.out);o.mkdir(parents=True,exist_ok=True)
raw=Path(a.input).read_bytes(); rows=list(csv.DictReader(raw.decode().splitlines())); rows=[r for r in rows if r['joint_full_state']=='F']; # deterministic stratified-by-config subset, first feasible seed
by={};
for r in rows:by.setdefault(r['case_id'].split('-')[0],r)
rows=list(by.values())[:a.max_cases] if not a.case_list else [r for r in rows if r['case_id'] in {q['case_id'] for q in csv.DictReader(open(a.case_list))}]; cfg={'input_sha256':hashlib.sha256(raw).hexdigest(),'backend':a.backend,'limit':a.limit,'cases':[r['case_id'] for r in rows],'python':platform.python_version(),'numpy':np.__version__,'code':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in Path(__file__).parent.glob('*.py')}};mf=o/'manifest.json'
if a.backend=='clarabel':
    import cvxpy,clarabel
    cfg.update(cvxpy=cvxpy.__version__,clarabel=clarabel.__version__)
cfg.update(scipy=scipy.__version__)
if a.case_list:
    assert {r['case_id'] for r in rows}=={q['case_id'] for q in csv.DictReader(open(a.case_list))},'case-list mismatch'

if mf.exists() and json.loads(mf.read_text())!=cfg:raise SystemExit('manifest mismatch')
if not mf.exists():mf.write_text(json.dumps(cfg,indent=2))
db=sqlite3.connect(o/'checkpoint.sqlite');db.execute('CREATE TABLE IF NOT EXISTS timing (case_id TEXT, method TEXT, payload TEXT, PRIMARY KEY(case_id,method))')
for r in rows:
    data=generate(int(r['seed']),int(r['M']),int(r['Nt']),int(r['U']),r['channel'],float(r['sinr_db']),float(r['sensing_fraction']));H,a0,ap,P,*_=data;N=len(a0);E=np.sum(abs(H)**2,axis=0)+abs(a0)**2
    for method in ['energy','per_ap','logdet','proposed']:
        if db.execute('SELECT 1 FROM timing WHERE case_id=? AND method=?',(r['case_id'],method)).fetchone():continue
        t=time.perf_counter();calls=0;unknown=0;size=None;s=[];G=np.vstack([H/np.maximum(np.linalg.norm(H,axis=1,keepdims=True),1e-15),a0[None,:]/np.linalg.norm(a0)]);R=np.eye(len(G),dtype=complex);order=np.argsort(-E,kind='stable');K=int(max(np.bincount(ap))) if method=='per_ap' else N
        if method=='proposed':
            with sqlite3.connect(':memory:') as cold:
                cold.execute('CREATE TABLE supports(case_id TEXT,mode TEXT,backend TEXT,support TEXT,payload TEXT,PRIMARY KEY(case_id,mode,backend,support))')
                result=solve_case(data,cold,r['case_id'],'joint',a.backend,'cuts',a.limit)
            size=result['ub'];calls=result['new_calls'];unknown=result['unknown']
        for k in (range(1,K+1) if method!='proposed' else []):
            if method=='energy':s=list(order[:k])
            elif method=='per_ap':s=sorted(i for m in range(len(P)) for i in np.flatnonzero(ap==m)[np.argsort(-E[ap==m],kind='stable')[:k]])
            else:
                inv=np.linalg.inv(R);i=max((i for i in range(N) if i not in s),key=lambda i:float(np.real(G[:,i].conj()@inv@G[:,i])));s.append(i);R+=np.outer(G[:,i],G[:,i].conj())
            ans=eval_support(data,tuple(sorted(s)),'joint',a.backend);calls+=1;unknown+=ans['state']=='?'
            if ans['state']=='F':size=len(s);break
        rec=dict(case_id=r['case_id'],method=method,size=size,calls=calls,unknown=unknown,seconds=time.perf_counter()-t);db.execute('INSERT INTO timing VALUES(?,?,?)',(r['case_id'],method,json.dumps(rec)));db.commit();print(rec,flush=True)
        allrows=[json.loads(x[0]) for x in db.execute('SELECT payload FROM timing ORDER BY case_id,method')];tmp=o/'baseline_timing.tmp'
        with tmp.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=allrows[0]);w.writeheader();w.writerows(allrows)
        tmp.replace(o/'baseline_timing.csv')

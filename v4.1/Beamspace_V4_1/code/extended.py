"""V4 experiments. Dedicated model unchanged; shared illumination is a separate sensitivity model.
All support decisions cached transactionally; unknown is never treated as infeasible.
"""
import argparse, itertools, json, hashlib, sqlite3, time, os, csv, platform
from pathlib import Path
import numpy as np
import scipy
from run import generate, eval_support, solve_case, MODES, TOL, GUARD

def shared(data,S,backend,dedicated):
    H,a,ap,P,gamma,noise,eta,_=data; U=len(H); S=np.asarray(S,int); J=U+1
    if not len(S): return {'state':'I','reason':'empty'}
    # A dedicated feasible witness is also feasible for total illumination.
    if dedicated['state']=='F':
        W=np.array(dedicated['w_real'])+1j*np.array(dedicated['w_imag']); return {'state':'F','source':'dedicated','gain':float(np.sum(abs(a[S].conj()@W)**2)), 'w_real':W.real.tolist(),'w_imag':W.imag.tolist()}
    if backend!='clarabel': return {'state':'?','reason':'shared covariance relaxation requires CVXPY'}
    import cvxpy as cp
    d=len(S); Q=[cp.Variable((d,d),hermitian=True) for _ in range(J)]; R=sum(Q); cons=[q>>0 for q in Q]
    for m,p in enumerate(P):
        ix=np.flatnonzero(ap[S]==m)
        if len(ix): cons.append(cp.sum(cp.real(cp.diag(R))[ix])<=p)
    for u in range(U):
        h=H[u,S]; G=np.outer(h,h.conj()); sig=cp.real(cp.trace(G@Q[u])); tot=cp.real(cp.trace(G@R)); cons.append(sig>=gamma[u]*(tot-sig+noise[u]))
    A=np.outer(a[S],a[S].conj()); prob=cp.Problem(cp.Maximize(cp.real(cp.trace(A@R))),cons)
    try: prob.solve(solver='CLARABEL')
    except cp.error.SolverError as e: return {'state':'?','reason':str(e)}
    r={'state':'?','relaxation_value':float(prob.value) if prob.value is not None and np.isfinite(prob.value) else None,'solver':prob.status}
    # A solver objective alone is NOT a certified upper bound. Extract candidate vectors only.
    if any(q.value is None for q in Q): return r
    for trial in range(33):
        rng=np.random.default_rng(1700+trial); cols=[]
        for q in Q:
            vals,V=np.linalg.eigh((q.value+q.value.conj().T)/2); vals=np.maximum(vals,0)
            cols.append(V[:,-1]*np.sqrt(vals[-1]) if trial==0 else V@(np.sqrt(vals)*(rng.normal(size=d)+1j*rng.normal(size=d))/np.sqrt(2)))
        W=np.column_stack(cols); powers=[np.sum(abs(W[ap[S]==m])**2) for m in range(len(P))]; W*=min([1.]+[np.sqrt(p/max(v,1e-30)) for p,v in zip(P,powers)])
        Y=H[:,S].conj()@W; sinr=np.array([abs(Y[u,u])**2/(np.sum(abs(Y[u])**2)-abs(Y[u,u])**2+noise[u]) for u in range(U)]); gain=float(np.sum(abs(a[S].conj()@W)**2))
        if np.all(sinr>=gamma*(1-TOL)) and gain>=eta*(1-TOL): return dict(r,state='F',source='covariance_candidate',gain=gain,w_real=W.real.tolist(),w_imag=W.imag.tolist())
    return r

def run_case(data,db,key,backend,method,limit,do_shared):
    H,a,ap,P,gamma,noise,eta,_=data; N=len(a)
    def query(S,mode):
        S=tuple(sorted(map(int,S))); s=','.join(map(str,S)); row=db.execute('SELECT payload FROM supports WHERE case_id=? AND mode=? AND backend=? AND support=?',(key,mode,backend,s)).fetchone()
        if row: return json.loads(row[0])
        if mode=='shared': r=shared(data,S,backend,query(S,'joint'))
        else: r=eval_support(data,S,mode,backend)
        db.execute('INSERT INTO supports VALUES(?,?,?,?,?)',(key,mode,backend,s,json.dumps(r))); db.commit(); return r
    results={m:solve_case(data,db,key,m,backend,method,limit) for m in MODES}
    C,S,J=[results[m] for m in MODES]; union=None
    if C.get('support') is not None and S.get('support') is not None:
        un=sorted(set(C['support'])|set(S['support'])); union={'support':un,'size':len(un),'state':query(un,'joint')['state'],'both_task_sizes_closed':C['lb']==C['ub'] and S['lb']==S['ub']}
    # Exhaustively check ALL minimum task-specific supports on small arrays, not just chosen pair.
    all_unions=None
    if N<=8 and all(r['ub'] is not None and r['lb']==r['ub'] for r in (C,S)):
        sets={}; unknown=0
        for mode,r in [('comm',C),('sense',S)]:
            sets[mode]=[]
            for s in itertools.combinations(range(N),r['ub']):
                state=query(s,mode)['state']; unknown+=state=='?'
                if state=='F': sets[mode].append(s)
        unions={tuple(sorted(set(c)|set(s))) for c in sets['comm'] for s in sets['sense']}; states=[query(s,'joint')['state'] for s in sorted(unions)]
        all_unions=dict(count=len(states),F=states.count('F'),I=states.count('I'),unknown=states.count('?'),task_unknown=unknown)
    energy=np.sum(abs(H)**2,axis=0)+abs(a)**2; baseline={}
    # Fixed equal top-K per AP (same energy score as global baseline).
    for k in (range(1,max(np.bincount(ap))+1) if J['full_state']!='I' else []):
        s=sorted(i for m in range(len(P)) for i in np.flatnonzero(ap==m)[np.argsort(-energy[ap==m],kind='stable')[:k]])
        if query(s,'joint')['state']=='F': baseline['per_ap_topk']={'size':len(s),'support':list(map(int,s))}; break
    # Regularized log-det channel diversity + normalized sensing energy, nested greedy.
    G=np.vstack([H/np.maximum(np.linalg.norm(H,axis=1,keepdims=True),1e-15),a[None,:]/np.linalg.norm(a)])
    s=[]; R=np.eye(len(G),dtype=complex)
    for k in (range(N) if J['full_state']!='I' else []):
        inv=np.linalg.inv(R); i=max((i for i in range(N) if i not in s),key=lambda i:float(np.real(G[:,i].conj()@inv@G[:,i]))); s.append(i); R+=np.outer(G[:,i],G[:,i].conj())
        if query(s,'joint')['state']=='F': baseline['logdet']={'size':len(s),'support':sorted(s)}; break
    shared_result=None
    if do_shared and (C['full_state']=='I' or S['full_state']=='I'):
        shared_result=dict(lb=None,ub=None,support=None,full_state='I',unknown=0,reason='separate_task_full_infeasible')
    elif do_shared:
        # For large N evaluate full and dedicated incumbent only. For N<=8 search all smaller supports.
        candidates=[tuple(range(N))];
        if J.get('support') is not None: candidates.append(tuple(J['support']))
        best=None; unknown=0; full=query(range(N),'shared')['state']
        for s in candidates:
            if query(s,'shared')['state']=='F' and (best is None or len(s)<len(best)): best=s
        if N<=8:
            for k in range(1,len(best) if best is not None else N+1):
                found=False
                for s in itertools.combinations(range(N),k):
                    r=query(s,'shared'); unknown+=r['state']=='?'
                    if r['state']=='F': best=s; found=True; break
                if found: break
        # Any shared-illumination witness implies separate communication & sensing feasibility
        # (sensing-only can consolidate the total illumination under the same AP budgets).
        lb=max(C['lb'] or 1,S['lb'] or 1); shared_result=dict(lb=lb,ub=None if best is None else len(best),support=None if best is None else list(best),full_state=full,unknown=unknown)
        if best is not None and len(best)<lb: raise RuntimeError('shared lower bound contradiction')
    low=[r['lb'] for r in (C,S,J)]; high=[r['ub'] for r in (C,S,J)]; penalty=None if None in low+high else [max(0,low[2]-max(high[:2])),high[2]-max(low[:2])]
    return dict(results=results,penalty_interval=penalty,union=union,all_unions=all_unions,baselines=baseline,shared=shared_result)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--stage',choices=['pilot','slack','small','scale','holdout','shared','absolute'],default='pilot'); p.add_argument('--backend',choices=['scipy','clarabel'],default='clarabel'); p.add_argument('--method',choices=['enumerate','cuts','noglobal'],default='cuts'); p.add_argument('--out',type=Path,required=True); p.add_argument('--seeds',type=int,default=1); p.add_argument('--case',action='append',help='Run only specified case ID(s); same manifest as full stage'); p.add_argument('--limit',type=int,default=100); args=p.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    if args.stage=='pilot': configs=[(2,2,2,'half',0,.4),(2,2,1,'grid',0,.3)]
    elif args.stage=='slack': configs=list(itertools.product([2],[3],[1,2],['half','mixed'],[0,6],[.1,.25,.4,.55,.7]))
    elif args.stage=='absolute': configs=[(*c,'absolute') for c in itertools.product([2,4],[4,8],[2],['half','mixed'],[0,6],[.2,.4])]
    elif args.stage in ('small','shared'): configs=list(itertools.product([2],[3,4],[1,2],['grid','half','mixed'],[0,6],[.2,.6]))
    else: configs=list(itertools.product([2,4],[8,16],[2,4],['half','mixed'],[0,6],[.2,.6]))
    if args.seeds<1 or args.limit<1: p.error('seeds and limit must be positive')
    if args.method=='enumerate' and max(c[0]*c[1] for c in configs)>12: p.error('enumeration limited to N<=12')
    if args.backend=='clarabel': import cvxpy,clarabel
    start=100000 if args.stage=='holdout' else 1000
    cfg=dict(stage=args.stage,backend=args.backend,method=args.method,configs=configs,seeds=args.seeds,seed_offset=start,limit=args.limit,tol=TOL,guard=GUARD,numpy=np.__version__,scipy=scipy.__version__,python=platform.python_version(),hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path(__file__).parent.glob('*.py'))})
    if args.backend=='clarabel': cfg.update(cvxpy=cvxpy.__version__,clarabel=clarabel.__version__)
    sig=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest(); mf=args.out/'manifest.json'
    if mf.exists() and json.loads(mf.read_text())['signature']!=sig: raise SystemExit('Manifest mismatch; use new directory')
    if not mf.exists(): mf.write_text(json.dumps(dict(cfg,signature=sig),indent=2))
    db=sqlite3.connect(args.out/'checkpoint.sqlite'); db.execute('PRAGMA journal_mode=WAL'); db.execute('PRAGMA synchronous=FULL'); db.execute('CREATE TABLE IF NOT EXISTS supports(case_id TEXT,mode TEXT,backend TEXT,support TEXT,payload TEXT,PRIMARY KEY(case_id,mode,backend,support))'); db.execute('CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY,payload TEXT)'); db.commit()
    for ci,c in enumerate(configs):
        for seed in range(start,start+args.seeds):
            key=f'{ci:04d}-{seed}'
            if args.case and key not in args.case: continue
            if db.execute('SELECT 1 FROM cases WHERE case_id=?',(key,)).fetchone(): continue
            data=generate(seed,*c); t=time.perf_counter(); r=run_case(data,db,key,args.backend,args.method,args.limit,args.stage=='shared'); record=dict(case_id=key,seed=seed,M=c[0],Nt=c[1],U=c[2],channel=c[3],sinr_db=c[4],sensing_fraction=c[5] if len(c)==6 else None,threshold_profile=c[6] if len(c)>6 else 'relative',eta=data[6],geometry=data[7],elapsed=time.perf_counter()-t,**r); db.execute('INSERT INTO cases VALUES(?,?)',(key,json.dumps(record))); db.commit(); print(key,r['penalty_interval'],r['union'],flush=True)
    rows=[json.loads(x[0]) for x in db.execute('SELECT payload FROM cases ORDER BY case_id')]; tmp=args.out/'summary.tmp'; tmp.write_text(json.dumps(rows,indent=2)); os.replace(tmp,args.out/'summary.json'); db.close()
if __name__=='__main__': main()

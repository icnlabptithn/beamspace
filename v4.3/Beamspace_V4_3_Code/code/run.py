"""V3: dedicated sensing, perfect CSI, per-AP coherent transmission.
SciPy primal/dual candidates; optional CVXPY/Clarabel primal. All decisions rechecked.
SQLite stores every evaluated support and witnesses. No solver status alone proves infeasibility.
"""
import argparse, hashlib, itertools, json, math, sqlite3, time, os, sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize, milp, Bounds, LinearConstraint
import scipy

MODES=('comm','sense','joint'); TOL=2e-7; GUARD=2e-6

def generate(seed,M,N,U,offset,load,frac,profile='relative'):
    rng=np.random.default_rng(seed); apxy=np.c_[np.linspace(-40,40,M),np.zeros(M)]
    users=np.c_[rng.uniform(-45,45,U),rng.uniform(25,90,U)]; target=np.array([rng.uniform(-45,45),rng.uniform(25,90)])
    D=np.exp(2j*np.pi*np.outer(np.arange(N),np.arange(N))/N)/np.sqrt(N)
    def channel(p,random):
        blocks=[]
        for loc in apxy:
            r=p-loc; dist=np.linalg.norm(r); f=.5*r[0]/dist
            if offset=='grid': f=np.round(f*N)/N
            if offset=='half': f=(np.round(f*N)+.5)/N
            steer=np.exp(2j*np.pi*np.arange(N)*f)/np.sqrt(N)
            phase=np.exp(-2j*np.pi*dist/.1)
            b=phase*(40/dist)**1.2*steer
            if random: b=b+0.15*(40/dist)**1.2*(rng.normal(size=N)+1j*rng.normal(size=N))/np.sqrt(2*N)
            blocks.append(D.conj().T@b)
        return np.concatenate(blocks)
    H=np.array([channel(p,offset=='mixed') for p in users]); a=channel(target,False)
    if profile=='shadowed':
        srng=np.random.default_rng(seed+900000)
        H*=np.repeat(10**(srng.normal(0,4,(U,M))/20),N,axis=1)
        a*=np.repeat(10**(srng.normal(0,4,M)/20),N)
    a/=np.linalg.norm(a)
    P=np.ones(M)/M; ap=np.repeat(np.arange(M),N); gamma=np.full(U,10**(load/10)); noise=np.full(U,.025)
    # Fixed fraction of sensing-only ceiling (not joint ceiling); infeasible instances retained.
    ceiling=sum(np.sqrt(P[m])*np.linalg.norm(a[ap==m]) for m in range(M))**2
    return H,a,ap,P,gamma,noise,float(frac*ceiling if profile!='absolute' else frac),dict(users=users.tolist(),target=target.tolist(),aps=apxy.tolist(),ceiling=ceiling)

def pack(x): return np.r_[x.real.ravel(),x.imag.ravel()]
def unpack(x,d,J): return x[:d*J].reshape(d,J)+1j*x[d*J:].reshape(d,J)
def layout(H,mode): return (0,1) if mode=='sense' else (len(H),len(H)+(mode=='joint'))
def verify(H,a,ap,P,gamma,noise,eta,S,mode,W):
    U,J=layout(H,mode); X=np.zeros((len(a),J),complex); X[list(S),:]=W
    power=np.array([np.sum(abs(X[ap==m])**2) for m in range(len(P))]); Y=H.conj()@X
    sinr=np.array([abs(Y[u,u])**2/(sum(abs(Y[u,j])**2 for j in range(J) if j!=u)+noise[u]) for u in range(U)])
    gain=float(abs(a.conj()@X[:,-1])**2) if mode!='comm' else None
    margins=list(1-power/P)+list(sinr/gamma[:U]-1)
    if gain is not None: margins.append(gain/eta-1)
    return min(margins)>=-TOL,dict(power=power.tolist(),sinr=sinr.tolist(),gain=gain,min_margin=float(min(margins)))

def primal(data,S,mode,backend):
    H,a,ap,P,gamma,noise,eta,_=data; U,J=layout(H,mode); d=len(S); S=np.array(S,int)
    h=H[:,S]; aa=a[S]; aa_ap=ap[S]; start=time.perf_counter()
    if backend=='clarabel':
        import cvxpy as cp
        W=cp.Variable((d,J),complex=True); t=cp.Variable(); constraints=[]
        for m,p in enumerate(P):
            ix=np.flatnonzero(aa_ap==m)
            if len(ix): constraints.append(cp.norm(W[ix,:],'fro')<=np.sqrt(p)*(1-t))
        for u in range(U):
            y=h[u].conj()@W; constraints += [cp.imag(y[u])==0,cp.norm(cp.hstack([y[j] for j in range(J) if j!=u]+[np.sqrt(noise[u])]))+t*np.sqrt(noise[u])<=cp.real(y[u])/np.sqrt(gamma[u])]
        if mode!='comm': constraints.append(cp.real(aa.conj()@W[:,-1])>=np.sqrt(eta)*(1+t))
        prob=cp.Problem(cp.Maximize(t),constraints)
        try: prob.solve(solver='CLARABEL')
        except cp.error.SolverError as exc: return None,{},str(exc),time.perf_counter()-start
        candidate=W.value; status=prob.status
    else:
        def residual(x):
            W=unpack(x[:-1],d,J); t=x[-1]; Y=h.conj()@W
            r=[np.sqrt(p)*(1-t)-np.linalg.norm(W[aa_ap==m]) for m,p in enumerate(P)]
            r += [Y[u,u].real/np.sqrt(gamma[u])-np.sqrt(noise[u]+sum(abs(Y[u,j])**2 for j in range(J) if j!=u))-t*np.sqrt(noise[u]) for u in range(U)]
            if mode!='comm': r.append((aa.conj()@W[:,-1]).real-np.sqrt(eta)*(1+t))
            return np.array(r)
        def phase(x): return np.diag(h.conj()@unpack(x[:-1],d,J))[:U].imag
        init=np.zeros((d,J),complex)
        for u in range(U): init[:,u]=h[u]
        if mode!='comm': init[:,-1]=aa
        init*=.2/max(np.linalg.norm(init),1e-12)
        cons=[{'type':'ineq','fun':residual}]
        if U: cons.append({'type':'eq','fun':phase})
        res=minimize(lambda x:-x[-1],np.r_[pack(init),-2.],method='SLSQP',constraints=cons,options={'ftol':1e-9,'maxiter':250}); candidate=unpack(res.x[:-1],d,J); status=str(res.message)
    if candidate is None or not np.all(np.isfinite(candidate)): return None,{},status,time.perf_counter()-start
    ok,metrics=verify(H,a,ap,P,gamma,noise,eta,S,mode,candidate)
    return candidate if ok else None,metrics,status,time.perf_counter()-start

def certificate(data,S,mode):
    # SOC dual separation using arbitrary valid multipliers; independent of primal solver.
    H,a,ap,P,gamma,noise,eta,_=data; U,J=layout(H,mode); N=len(a); S=np.asarray(S,int); sense=mode!='comm'; L=U+int(sense); pairs=[(u,j) for u in range(U) for j in range(J) if j!=u]; Q=len(pairs)
    def decode(x,repair=False):
        lam=x[:L].copy(); beta=x[L:L+U].copy(); v=x[L+U:L+U+Q]+1j*x[L+U+Q:]
        if repair:
            lam=np.maximum(lam,0); beta=np.maximum(beta,0)
            for u in range(U):
                ids=[k for k,(i,j) in enumerate(pairs) if i==u]; norm=np.sqrt(beta[u]**2+np.sum(abs(v[ids])**2)); fac=min(1.,lam[u]/max(norm,1e-30)); beta[u]*=fac; v[ids]*=fac
        C=np.zeros((N,J),complex)
        for u in range(U): C[:,u]+=lam[u]*H[u]/np.sqrt(gamma[u])
        for k,(u,j) in enumerate(pairs): C[:,j]-=v[k]*H[u]
        if sense: C[:,-1]+=lam[-1]*a
        b=float(beta@np.sqrt(noise[:U])+(lam[-1]*np.sqrt(eta) if sense else 0.))
        return lam,beta,v,C,b
    def gap(x,repair=False):
        _,_,_,C,b=decode(x,repair); return b-sum(np.sqrt(p)*np.linalg.norm(C[S[ap[S]==m],:]) for m,p in enumerate(P))
    def cone(x):
        l,b,v,_,_=decode(x); return np.array([l[u]-np.sqrt(b[u]**2+sum(abs(v[k])**2 for k,(i,j) in enumerate(pairs) if i==u)) for u in range(U)])
    x=np.r_[np.ones(L)/L,np.ones(U)/L,np.zeros(2*Q)]; cons=[{'type':'eq','fun':lambda x:sum(x[:L])-1}]
    if U: cons.append({'type':'ineq','fun':cone})
    res=minimize(lambda x:-gap(x),x,method='SLSQP',bounds=[(0,1)]*(L+U)+[(-1,1)]*(2*Q),constraints=cons,options={'ftol':1e-9,'maxiter':150})
    g=gap(res.x,True); l,beta,v,C,b=decode(res.x,True)
    # Repair enforces cone constraints, shrink slightly toward interior for roundoff.
    if g<=GUARD: return None,float(g)
    # Valid global tangent cut: sum sqrt(P_m sum_i c_i z_i)>=b.
    c=np.sum(abs(C)**2,axis=1); tau=np.array([max(np.sqrt(sum(c[S[ap[S]==m]])/p),1e-3) for m,p in enumerate(P)])
    coeff=c/tau[ap]; rhs=2*b-tau@P-2*GUARD
    return dict(gap=float(g),coeff=coeff.tolist(),rhs=float(rhs),lambda_=l.tolist(),beta=beta.tolist(),v_real=v.real.tolist(),v_imag=v.imag.tolist()),float(g)

def eval_support(data,S,mode,backend):
    if not S: return dict(state='I',reason='empty',cut=None,seconds=0.)
    W,metrics,status,sec=primal(data,S,mode,backend)
    if W is not None: return dict(state='F',metrics=metrics,solver=status,seconds=sec,w_real=W.real.tolist(),w_imag=W.imag.tolist(),cut=None)
    st=time.perf_counter(); cert,gap=certificate(data,S,mode)
    return dict(state='I' if cert else '?',metrics=metrics,solver=status,seconds=sec+time.perf_counter()-st,dual_gap=gap,cut=cert)

def solve_case(data,db,key,mode,backend,method,limit):
    H,a,ap,P,gamma,noise,eta,_=data; N=len(a); count=0; t0=time.perf_counter();
    def query(S):
        nonlocal count
        s=','.join(map(str,sorted(S))); row=db.execute('SELECT payload FROM supports WHERE case_id=? AND mode=? AND backend=? AND support=?',(key,mode,backend,s)).fetchone()
        if row: return json.loads(row[0])
        r=eval_support(data,tuple(sorted(S)),mode,backend); db.execute('INSERT INTO supports VALUES(?,?,?,?,?)',(key,mode,backend,s,json.dumps(r))); db.commit(); count+=1; return r
    full=query(range(N)); base={'full_state':full['state'],'N':N,'backend':backend,'method':method,'full_margin_lb':full.get('metrics',{}).get('min_margin') if full['state']=='F' else None}
    if full['state']=='I': return dict(base,lb=None,ub=None,status='full_infeasible',support=None,energy_top=None,unknown=0,evaluated=0,new_calls=count,seconds=time.perf_counter()-t0,full_margin_lb=None)
    incumbent=tuple(range(N)) if full['state']=='F' else None
    # Energy ranking baseline, also gives a physical upper bound.
    energy=(np.sum(abs(H)**2,axis=0) if mode!='sense' else 0)+(abs(a)**2 if mode!='comm' else 0)
    order=np.argsort(-energy,kind='stable'); top=None
    for k in range(1,N+1):
        if query(order[:k])['state']=='F': top=k; incumbent=tuple(sorted(order[:k])); break
    if incumbent:
        for i in sorted(incumbent,key=lambda i:energy[i]):
            cand=tuple(j for j in incumbent if j!=i)
            if query(cand)['state']=='F': incumbent=cand
    ub=len(incumbent) if incumbent is not None else None; lb=1; unknown=0; cuts=[]; evaluated=0
    if method=='enumerate':
        for k in range(1,(ub if ub is not None else N+1)):
            complete=True
            for S in itertools.combinations(range(N),k):
                if evaluated>=limit: complete=False; break
                r=query(S); evaluated+=1
                if r['state']=='F': incumbent=S; ub=k; complete=False; break
                if r['state']=='?': unknown+=1; complete=False
            if complete and lb==k: lb=k+1
            if ub==k or evaluated>=limit: break
    else:
        # All stored dual cuts are globally valid; downward exclusion for certified I.
        # Unknown supports are never excluded from the lower-bound master.
        for row in db.execute('SELECT support,payload FROM supports WHERE case_id=? AND mode=? AND backend=?',(key,mode,backend)):
            ss,pay=row; r=json.loads(pay)
            if r['state']=='I':
                support=set(map(int,ss.split(','))) if ss else set(); cuts.append((np.array([float(i not in support) for i in range(N)]),1.))
                if method!='noglobal' and r.get('cut'): cuts.append((np.asarray(r['cut']['coeff']),r['cut']['rhs']))
        unresolved=[]
        for _ in range(limit):
            A=np.vstack([np.ones(N)]+[x[0] for x in cuts]); b=np.array([1.]+[x[1] for x in cuts]);
            res=milp(np.ones(N),integrality=np.ones(N),bounds=Bounds(0,1),constraints=LinearConstraint(A,b,np.inf),options={'time_limit':30,'mip_rel_gap':0.})
            if res.status==2 and ub is not None and not unresolved: raise RuntimeError("Master excludes known feasible support")
            if res.status!=0: break
            S=tuple(np.flatnonzero(res.x>.5)); lb=max(lb,min([len(S)]+unresolved));
            if ub is not None and len(S)>=ub: break
            r=query(S); evaluated+=1
            if r['state']=='F': incumbent=S; ub=len(S); break
            if r['state']=='?':
                unknown+=1; unresolved.append(len(S))
                # Exact no-good cut only for search; unresolved sizes cap certified LB.
                cuts.append((np.array([1. if i not in S else -1. for i in range(N)]),1.-len(S)))
                continue
            cuts.append((np.array([float(i not in S) for i in range(N)]),1.))
            if method!='noglobal' and r.get('cut'): cuts.append((np.asarray(r['cut']['coeff']),r['cut']['rhs']))
    if incumbent is not None: base['full_state']='F' # feasibility is upward-closed
    if ub is not None and lb>ub: raise RuntimeError('inconsistent bounds')
    return dict(base,lb=lb,ub=ub,status='numerically_closed' if lb==ub else 'open',energy_top=top,support=list(map(int,incumbent)) if incumbent is not None else None,unknown=unknown,evaluated=evaluated,new_calls=count,seconds=time.perf_counter()-t0)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--stage',choices=['smoke','small','scale','holdout'],default='smoke'); p.add_argument('--backend',choices=['scipy','clarabel'],default='scipy'); p.add_argument('--method',choices=['enumerate','cuts'],default='cuts'); p.add_argument('--out',type=Path,required=True); p.add_argument('--seeds',type=int,default=None); p.add_argument('--limit',type=int,default=100); args=p.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    if args.stage=='smoke': configs=[(2,2,2,'half',0,.4),(2,2,1,'grid',0,.3)] ; ns=1
    elif args.stage=='small': configs=list(itertools.product([2],[3,4],[1,2],['grid','half','mixed'],[0,6],[.2,.6])); ns=5
    else: configs=list(itertools.product([2,4],[8,16],[2,4],['grid','half','mixed'],[0,6],[.2,.6])); ns=30 if args.stage=='scale' else 50
    ns=args.seeds or ns; offset=100000 if args.stage=='holdout' else 1000; cfg=dict(stage=args.stage,backend=args.backend,method=args.method,configs=configs,seeds=ns,seed_offset=offset,limit=args.limit,tol=TOL,guard=GUARD,code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),numpy=np.__version__,scipy=scipy.__version__)
    signature=hashlib.sha256(json.dumps(cfg,sort_keys=True).encode()).hexdigest(); mf=args.out/'manifest.json'
    if mf.exists() and json.loads(mf.read_text())['signature']!=signature: raise SystemExit('Manifest differs; use a new output directory.')
    if not mf.exists(): mf.write_text(json.dumps(dict(cfg,signature=signature),indent=2))
    db=sqlite3.connect(args.out/'checkpoint.sqlite'); db.execute('PRAGMA journal_mode=WAL'); db.execute('PRAGMA synchronous=FULL'); db.execute('CREATE TABLE IF NOT EXISTS supports(case_id TEXT,mode TEXT,backend TEXT,support TEXT,payload TEXT,PRIMARY KEY(case_id,mode,backend,support))'); db.execute('CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY,payload TEXT)'); db.commit()
    for ci,c in enumerate(configs):
        for j in range(ns):
            seed=offset+j; key=f'{ci:04d}-{seed}';
            if db.execute('SELECT 1 FROM cases WHERE case_id=?',(key,)).fetchone(): continue
            data=generate(seed,*c); r={m:solve_case(data,db,key,m,args.backend,args.method,args.limit) for m in MODES};
            dl=[r[m]['lb'] for m in MODES]; du=[r[m]['ub'] for m in MODES]
            penalty=None if any(x is None for x in dl+du) else [max(0,dl[2]-max(du[:2])),du[2]-max(dl[:2])]
            record=dict(case_id=key,seed=seed,M=c[0],Nt=c[1],U=c[2],channel=c[3],sinr_db=c[4],sensing_fraction=c[5],eta=data[6],penalty_interval=penalty,results=r,geometry=data[7]); db.execute('INSERT INTO cases VALUES(?,?)',(key,json.dumps(record))); db.commit(); print(key,[(m,r[m]['lb'],r[m]['ub'],r[m]['status']) for m in MODES],penalty,flush=True)
    records=[json.loads(x[0]) for x in db.execute('SELECT payload FROM cases ORDER BY case_id')]; temp=args.out/'summary.tmp'; temp.write_text(json.dumps(records,indent=2)); os.replace(temp,args.out/'summary.json'); db.close()
if __name__=='__main__': main()

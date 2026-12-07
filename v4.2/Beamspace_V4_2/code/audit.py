"""Recompute physical witnesses, dual cones, separation gaps, and cut validity.
For N <= 12, test every stored cut against every stored feasible support.
This is a floating-point audit, not interval-arithmetic proof.
"""
import argparse,json,sqlite3,itertools,csv
from pathlib import Path
import numpy as np
from run import generate,verify,layout,TOL,GUARD

def audit(folder):
    f=Path(folder); cfg=json.loads((f/'manifest.json').read_text()); db=sqlite3.connect(f/'checkpoint.sqlite')
    rows=list(db.execute('SELECT case_id,mode,backend,support,payload FROM supports')); grouped={}; counts={'F':0,'I':0,'?':0}; checks=0
    for key,mode,backend,ss,p in rows:
        S=tuple(map(int,ss.split(','))) if ss else (); r=json.loads(p); counts[r['state']]+=1
        ci,seed=map(int,key.split('-')); data=generate(seed,*cfg['configs'][ci]); H,a,ap,P,gamma,noise,eta,_=data
        if mode=='shared':
            grouped.setdefault((key,mode,backend),[]).append((S,r))
            if r['state']=='F':
                W=np.array(r['w_real'])+1j*np.array(r['w_imag']); ids=np.array(S,int); Y=H[:,ids].conj()@W
                power=np.array([np.sum(abs(W[ap[ids]==m])**2) for m in range(len(P))]); sinr=np.array([abs(Y[u,u])**2/(sum(abs(Y[u,j])**2 for j in range(W.shape[1]) if j!=u)+noise[u]) for u in range(len(H))]); gain=np.sum(abs(a[ids].conj()@W)**2)
                assert np.all(power<=P*(1+TOL)) and np.all(sinr>=gamma*(1-TOL)) and gain>=eta*(1-TOL),(key,S,'shared witness')
            elif r['state']=='I' and S:
                from shared_exact import dual_bound
                c=r['dual']; z=dual_bound(data,S,c['lam'],c['mu'],c['beta'],repair=False)
                assert z is not None and z['upper']<1-GUARD,(key,S,'shared dual')
            continue
        U,J=layout(H,mode); grouped.setdefault((key,mode,backend),[]).append((S,r))
        if r['state']=='F':
            W=np.array(r['w_real'])+1j*np.array(r['w_imag']); ok,_=verify(H,a,ap,P,gamma,noise,eta,S,mode,W); assert ok,(key,mode,S,'primal')
        if r['state']=='I' and S:
            c=r['cut']; assert c is not None; lam=np.array(c['lambda_']); beta=np.array(c['beta']); v=np.array(c['v_real'])+1j*np.array(c['v_imag']); pairs=[(u,j) for u in range(U) for j in range(J) if j!=u]; C=np.zeros((len(a),J),complex)
            assert np.min(lam)>=0 and np.all(beta>=0)
            for u in range(U):
                assert np.sqrt(beta[u]**2+sum(abs(v[k])**2 for k,(i,j) in enumerate(pairs) if i==u))<=lam[u]+1e-12
                C[:,u]+=lam[u]*H[u]/np.sqrt(gamma[u])
            for k,(u,j) in enumerate(pairs): C[:,j]-=v[k]*H[u]
            if mode!='comm': C[:,-1]+=lam[-1]*a
            b=float(beta@np.sqrt(noise[:U])+(lam[-1]*np.sqrt(eta) if mode!='comm' else 0.)); ids=np.array(S,int); g=b-sum(np.sqrt(p)*np.linalg.norm(C[ids[ap[ids]==m],:]) for m,p in enumerate(P)); assert g>GUARD and abs(g-c['gap'])<1e-9,(key,mode,S,g)
            power=np.sum(abs(C)**2,axis=1); tau=np.array([max(np.sqrt(sum(power[ids[ap[ids]==m]])/p),1e-3) for m,p in enumerate(P)]); assert np.allclose(power/tau[ap],c['coeff']); assert abs(2*b-tau@P-2*GUARD-c['rhs'])<1e-9
    for key,items in grouped.items():
        for S,r in items:
            if r['state']!='F': continue
            for T,t in items:
                if t['state']!='I': continue
                assert not set(S).issubset(T),(key,S,T,'monotonicity')
                if t.get('cut'): assert sum(t['cut']['coeff'][i] for i in S)>=t['cut']['rhs']-1e-6,(key,S,T,'cut')
                checks+=1
    print(folder,counts,'feasible/infeasible pairs checked',checks); db.close(); return dict(counts=counts,pairs=checks)

def compare(a,b):
    aa={r['case_id']:r for r in json.loads((Path(a)/'summary.json').read_text())}; bb={r['case_id']:r for r in json.loads((Path(b)/'summary.json').read_text())}; assert set(aa)==set(bb); n=0
    for k in aa:
        for m in ('comm','sense','joint'):
            x,y=aa[k]['results'][m],bb[k]['results'][m]; assert not ({x['full_state'],y['full_state']}=={'F','I'}),(k,m)
            if None not in (x['lb'],x['ub'],y['lb'],y['ub']):
                assert max(x['lb'],y['lb'])<=min(x['ub'],y['ub']),(k,m,x,y)
                n+=int(x['lb']==x['ub']==y['lb']==y['ub'])
    print('Matching closed dimensions:',n,'/',3*len(aa))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folders',nargs='+'); args=p.parse_args()
    for f in args.folders:audit(f)
    if len(args.folders)==2:compare(*args.folders)

"""Exact single-user on-grid benchmark; no SDP needed. Output paired cardinalities."""
import csv,itertools,argparse
from pathlib import Path
import numpy as np

def ceilings(a,S,P,q,gamma):
    if 0 not in S or q>P:return None,None
    x=abs(a[0]); y=np.linalg.norm(a[[i for i in S if i!=0]]); energy=x*x+y*y
    dedicated=(P-q)*(y*y+x*x/(1+gamma))
    if energy==0:shared=0.
    elif P*x*x>=q*energy:shared=P*energy
    else:shared=(x*np.sqrt(q)+y*np.sqrt(P-q))**2
    return dedicated,shared

def cardinalities(a,P,q,gamma,eta):
    N=len(a); c=1 if q<=P else None; sense=None; ded=None; sh=None
    for k in range(1,N+1):
        for S in itertools.combinations(range(N),k):
            if sense is None and P*np.sum(abs(a[list(S)])**2)>=eta-1e-12:sense=k
            x,y=ceilings(a,S,P,q,gamma)
            if x is not None and ded is None and x>=eta-1e-12:ded=k
            if y is not None and sh is None and y>=eta-1e-12:sh=k
        if None not in (sense,ded,sh):break
    return c,sense,ded,sh

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',default='validation/analytic_shared.csv');args=p.parse_args();rows=[]
    for N in (3,4,5,7,9,13):
        a=np.r_[0.,np.ones(N-1)/np.sqrt(N-1)]; q=1-1/(N-1);eta=1/(N-1)
        ds=cardinalities(a,1,q,1,eta);assert ds==(1,1,N,N),ds
        rows.append(dict(family='orthogonal',N=N,offset='',q=q,eta=eta,dC=1,dS=1,dD=N,dShared=N))
    for N,offset,q,frac in itertools.product((4,8,12),(.25,.5,1.5,2.5),(.2,.5,.8,.9),(.3,.7,.95)):
        D=np.exp(2j*np.pi*np.outer(np.arange(N),np.arange(N))/N)/np.sqrt(N);a=D.conj().T@(np.exp(2j*np.pi*np.arange(N)*offset/N)/np.sqrt(N));eta=frac*ceilings(a,tuple(range(N)),1,q,1)[1]; ds=cardinalities(a,1,q,1,eta)
        assert ds[3] is not None and (ds[2] is None or ds[3]<=ds[2]); rows.append(dict(family='ULA',N=N,offset=offset,q=q,eta=eta,dC=ds[0],dS=ds[1],dD=ds[2],dShared=ds[3]))
    path=Path(args.out);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('Analytical paired cases:',len(rows),'shared positive:',sum(r['dShared']>max(r['dC'],r['dS']) for r in rows),'dedicated infeasible:',sum(r['dD'] is None for r in rows))
if __name__=='__main__':main()

"""Budgeted large-support search. Downward exclusions from I only; unknown no-goods are search-only."""
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint

def search(data,query,C,S,J,limit):
    H,a,ap,P,*_=data;N=len(a);lb=max(C.get('lb') or 1,S.get('lb') or 1);best=None;cache={}; unknown=[];cuts=[];full='?'
    def ask(s):
        s=tuple(sorted(map(int,s)))
        if s in cache:return cache[s]
        if len(cache)>=limit:return None
        r=query(s,'shared');state=r['state'];cache[s]=state
        if state=='I':cuts.append((np.array([float(i not in s) for i in range(N)]),1.))
        if state=='?':
            unknown.append(len(s));cuts.append((np.array([1. if i not in s else -1. for i in range(N)]),1.-len(s)))
        return state
    # A dedicated witness is also a shared witness; avoid an unnecessary full SDP.
    if J.get('support') is not None:
        s=tuple(J['support'])
        if ask(s)=='F':best=s;full='F'
    if best is None:
        full=ask(range(N)) or '?'
        if full=='F':best=tuple(range(N))
        if full=='I':return dict(lb=None,ub=None,support=None,full_state='I',unknown=len(unknown),evaluated=len(cache))
    # Try union and energy-ranked prefixes, then prune. Limit covers distinct shared queries.
    energy=np.sum(abs(H)**2,axis=0)+abs(a)**2;order=np.argsort(-energy,kind='stable')
    if C.get('support') is not None and S.get('support') is not None:
        u=tuple(sorted(set(C['support'])|set(S['support'])))
        if (best is None or len(u)<len(best)) and ask(u)=='F':best=u
    for k in range(lb,len(best) if best is not None else N+1):
        if len(cache)>=limit:break
        s=tuple(sorted(order[:k]))
        if ask(s)=='F':best=s;break
    if best is not None:
        for i in sorted(best,key=lambda i:energy[i]):
            if len(cache)>=limit or len(best)<=lb:break
            s=tuple(j for j in best if j!=i)
            if ask(s)=='F':best=s
    # Lower bound master with certified downward exclusions. Search-only no-goods
    # for unknowns never raise the bound above the smallest unresolved cardinality.
    while len(cache)<limit and (best is None or lb<len(best)):
        A=np.vstack([np.ones(N)]+[c[0] for c in cuts]); b=np.array([lb]+[c[1] for c in cuts]);res=milp(np.ones(N),integrality=np.ones(N),bounds=Bounds(0,1),constraints=LinearConstraint(A,b,np.inf),options={'time_limit':30,'mip_rel_gap':0.})
        if res.status!=0:break
        s=tuple(np.flatnonzero(res.x>.5));lb=max(lb,min([len(s)]+unknown))
        if best is not None and len(s)>=len(best):break
        if s in cache:break
        state=ask(s)
        if state=='F':best=s;break
    if best is not None:full='F'
    if best is not None and lb>len(best):raise RuntimeError('shared bound contradiction')
    return dict(lb=lb,ub=None if best is None else len(best),support=None if best is None else list(map(int,best)),full_state=full,unknown=len(unknown),evaluated=len(cache))

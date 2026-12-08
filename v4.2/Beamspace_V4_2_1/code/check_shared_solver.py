"""Required Clarabel integration test, independent analytic ceilings."""
import numpy as np
from analytic_shared import ceilings
from shared_exact import shared,dual_bound
for q in (.2,.6,.85):
    H=np.array([[1,0,0]],complex); a=np.array([.4,.6,.5],complex); a/=np.linalg.norm(a); P=np.array([1.]); ap=np.zeros(3,int); gamma=np.array([1.]); noise=np.array([q]); S=(0,1,2)
    _,cap=ceilings(a,S,1,q,1)
    for factor in (.95,1.05):
        data=(H,a,ap,P,gamma,noise,cap*factor,{})
        r=shared(data,S,'clarabel',{'state':'?'})
        assert r['state']==('F' if factor<1 else 'I'),r
        if r['state']=='I':
            c=r['dual']; assert dual_bound(data,S,c['lam'],c['mu'],c['beta'],False)['upper']<1
        print(q,factor,r['state'],flush=True)
print('PASS 6 Clarabel cases')

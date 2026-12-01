import itertools, csv
import numpy as np
from pathlib import Path
OUT=Path(__file__).parent

def exact(h,a,gamma,noise,P,eta):
    # h=e_0, a arbitrary. Dedicated sensing stream, single AP.
    q=gamma*noise
    n=len(a); best=[None]*3
    for k in range(1,n+1):
        for S in itertools.combinations(range(n),k):
            A=sum(abs(a[i])**2 for i in S)
            c=0 in S and q<=P+1e-12
            s=P*A>=eta-1e-12
            j=c and (P-q)*(A-abs(a[0])**2*gamma/(1+gamma))>=eta-1e-12
            for i,ok in enumerate((c,s,j)):
                if ok and best[i] is None: best[i]=(k,S)
        if all(x is not None for x in best): break
    return [x[0] if x else None for x in best]
rows=[]
for r in [2,3,4,6,8,12]:
    a=np.r_[0,np.ones(r)/np.sqrt(r)]
    d=exact(None,a,1,1-1/r,1,1/r)
    assert d==[1,1,r+1], (r,d)
    rows.append(dict(case='orthogonal_flat',N=r+1,offset='',q=1-1/r,eta=1/r,dC=d[0],dS=d[1],dJ=d[2],penalty=d[2]-max(d[:2])))
# Physical ULA: one on-grid user, off-grid target; DFT normalized.
for n in [4,8,12]:
    U=np.exp(2j*np.pi*np.outer(np.arange(n),np.arange(n))/n)/np.sqrt(n)
    for offset in [0.25,0.5,1.5,2.5]:
        a=U.conj().T@(np.exp(2j*np.pi*np.arange(n)*offset/n)/np.sqrt(n))
        for q in [.2,.5,.8,.9]:
            for frac in [.3,.7,.95]:
                gamma=1; eta=frac*(1-q)*(1-abs(a[0])**2*gamma/(1+gamma))
                d=exact(None,a,gamma,q,1,eta)
                assert all(x is not None for x in d)
                rows.append(dict(case='ULA_DFT',N=n,offset=offset,q=q,eta=eta,dC=d[0],dS=d[1],dJ=d[2],penalty=d[2]-max(d[:2])))
with open(OUT/'results.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
from collections import Counter
print('analytic family:',[r for r in rows if r['case']=='orthogonal_flat'])
print('ULA grid:',Counter(r['penalty'] for r in rows if r['case']=='ULA_DFT'))
print('max ULA:',max((r for r in rows if r['case']=='ULA_DFT'),key=lambda r:r['penalty']))

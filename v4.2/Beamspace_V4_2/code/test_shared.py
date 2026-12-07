import numpy as np
from shared_exact import recover,dual_bound,metrics
from run import generate
rng=np.random.default_rng(42)
for i in range(100):
    H,a,ap,P,gamma,noise,eta,g=generate(i,2,4,2,'mixed',0,.2); Q=[]
    for _ in range(3):
        B=rng.normal(size=(8,8))+1j*rng.normal(size=(8,8)); Q.append(B@B.conj().T)
    W=recover(Q,H,a); R=sum(Q); Rw=W@W.conj().T
    assert np.linalg.eigvalsh(R-Rw).min()>-1e-8
    assert np.allclose([abs(H[u].conj()@W[:,u])**2 for u in range(2)],[np.real(H[u].conj()@Q[u]@H[u]) for u in range(2)])
    assert np.allclose(a.conj()@Rw@a,a.conj()@R@a)
    data=(H,a,ap,P,gamma,noise,eta,g); c=dual_bound(data,range(8),[0,0],[0,0],1)
    assert c and c['upper']>=0 and dual_bound(data,range(8),c['lam'],c['mu'],c['beta'],False)
print('PASS: 100 random PSD recovery and repaired dual tests')

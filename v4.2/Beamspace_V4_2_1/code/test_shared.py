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

# CP6.2 regression: real solver covariance with complex channel, including d=1.
for d in (1,2,4,8):
    for kind in ("real", "mixed", "zero_sensing"):
        for rep in range(10):
            H=rng.normal(size=(2,d))+1j*rng.normal(size=(2,d))
            a=rng.normal(size=d)+1j*rng.normal(size=d)
            Q=[]
            for j in range(3):
                B=rng.normal(size=(d,d))
                if kind=="mixed" and j==0: B=B+1j*rng.normal(size=(d,d))
                Q.append(B@B.conj().T)
            if kind=="zero_sensing": Q[-1]=np.zeros((d,d),float)
            W=recover(Q,H,a); R=sum(Q); Rw=W@W.conj().T
            assert W.dtype==np.complex128 and np.isfinite(W).all()
            assert np.linalg.eigvalsh(R-Rw).min()>-1e-8
            assert np.allclose([abs(H[u].conj()@W[:,u])**2 for u in range(2)],[np.real(H[u].conj()@Q[u]@H[u]) for u in range(2)])
            assert np.allclose(a.conj()@Rw@a,a.conj()@R@a)
print("PASS: 120 mixed/real covariance recovery regressions (d=1,2,4,8)")
# Exact dtype pattern in the reported failure, one user and singleton support.
H,a,*_=generate(1000,2,3,1,'grid',0,.2)
Q=[np.array([[0.4]],dtype=float),np.array([[0.2]],dtype=float)]
W=recover(Q,H[:,[0]],a[[0]])
assert W.shape==(1,2) and W.dtype==np.complex128 and np.isfinite(W).all()
print("PASS: 0000-1000 support [0] dtype reproduction (synthetic covariances)")

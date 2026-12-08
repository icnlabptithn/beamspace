"""Single-target shared illumination: exact covariance rank reduction and guarded dual bound.
No solver status alone implies infeasibility. All certificates are numerical.
"""
import numpy as np
from run import TOL,GUARD

def recover(Q,H,a):
    """PSD covariance inputs; preserve user desired powers, total target gain,
    and weakly reduce interference and per-AP power. U user streams + one sensing stream."""
    # CVXPY can return real covariance values even for Hermitian variables (notably d=1).
    # Promote every input before forming residuals; never discard imaginary parts.
    Q=[np.asarray(q,dtype=np.complex128) for q in Q]
    H=np.asarray(H,dtype=np.complex128); a=np.asarray(a,dtype=np.complex128)
    Q=[(q+q.conj().T)/2 for q in Q]
    clean=[]
    for q in Q:
        e,V=np.linalg.eigh(q); clean.append((V*np.maximum(e,0))@V.conj().T)
    Q=clean; R=np.array(Q[-1],dtype=np.complex128,copy=True); cols=[]
    for q,h in zip(Q[:-1],H):
        v=q@h; d=float(np.real(h.conj()@v)); w=v/np.sqrt(d) if d>1e-30 else np.zeros_like(h)
        cols.append(w); R+=q-np.outer(w,w.conj())
    R=(R+R.conj().T)/2; v=R@a; d=float(np.real(a.conj()@v)); cols.append(v/np.sqrt(d) if d>1e-30 else np.zeros_like(a))
    return np.column_stack(cols)

def metrics(data,S,W):
    H,a,ap,P,gamma,noise,eta,_=data; S=np.asarray(S,int); Y=H[:,S].conj()@W
    power=np.array([np.sum(abs(W[ap[S]==m])**2) for m in range(len(P))]); sinr=np.array([abs(Y[u,u])**2/(sum(abs(Y[u,j])**2 for j in range(W.shape[1]) if j!=u)+noise[u]) for u in range(len(H))]); gain=float(np.sum(abs(a[S].conj()@W)**2)); slack=min(np.min(1-power/P),np.min(sinr/gamma-1),gain/eta-1)
    return dict(power=power.tolist(),sinr=sinr.tolist(),gain=gain,min_margin=float(slack))

def dual_bound(data,S,lam,mu,beta,repair=True):
    H,a,ap,P,gamma,noise,eta,_=data; S=np.asarray(S,int); h=H[:,S]; aa=a[S]; U=len(H)
    lam=np.maximum(np.asarray(lam,float),0); mu=np.maximum(np.asarray(mu,float),0); beta=max(float(beta),0)
    norm=float(mu@(gamma*noise)+beta*eta)
    if not np.isfinite(norm) or norm<=1e-30: return None
    lam=lam/norm; mu=mu/norm; beta=beta/norm
    G=[np.outer(x,x.conj()) for x in h]; A=np.outer(aa,aa.conj()); B=np.diag(lam[ap[S]]).astype(complex)+sum(mu[u]*gamma[u]*G[u] for u in range(U))-beta*A
    mats=[B-(1+gamma[u])*mu[u]*G[u] for u in range(U)]+[B]
    e=min(float(np.linalg.eigvalsh((x+x.conj().T)/2)[0]) for x in mats)
    if repair:
        scale=max(1.,max(np.linalg.norm(x,2) for x in mats)); shift=max(0.,-e)+1e-9*scale; lam+=shift; e+=shift
    if e < -1e-10: return None
    return dict(lam=lam.tolist(),mu=mu.tolist(),beta=beta,upper=float(lam@P),min_eigenvalue=e)

def shared(data,S,backend,dedicated):
    H,a,ap,P,gamma,noise,eta,_=data; S=np.asarray(S,int); U=len(H); J=U+1
    if not len(S): return {'state':'I','reason':'empty'}
    if dedicated['state']=='F':
        W=np.array(dedicated['w_real'])+1j*np.array(dedicated['w_imag']); met=metrics(data,S,W)
        if met['min_margin']>=-TOL: return dict(state='F',source='dedicated',metrics=met,w_real=W.real.tolist(),w_imag=W.imag.tolist())
    if backend!='clarabel': return {'state':'?','reason':'shared SDP requires CVXPY/Clarabel'}
    import cvxpy as cp
    d=len(S); Q=[cp.Variable((d,d),hermitian=True) for _ in range(J)]; R=sum(Q); t=cp.Variable(); cons=[q>>0 for q in Q]; pc=[]; uc=[]
    for m,p in enumerate(P):
        ix=np.flatnonzero(ap[S]==m); c=(cp.sum(cp.real(cp.diag(R))[ix])<=p) if len(ix) else (cp.Constant(0)<=p); pc.append(c); cons.append(c)
    for u in range(U):
        h=H[u,S]; G=np.outer(h,h.conj()); sig=cp.real(cp.trace(G@Q[u])); tot=cp.real(cp.trace(G@R)); c=( (1+gamma[u])*sig-gamma[u]*tot>=t*gamma[u]*noise[u]); uc.append(c); cons.append(c)
    A=np.outer(a[S],a[S].conj()); sc=cp.real(cp.trace(A@R))>=t*eta; cons.append(sc); prob=cp.Problem(cp.Maximize(t),cons)
    try: prob.solve(solver='CLARABEL',tol_gap_abs=1e-9,tol_feas=1e-9,tol_gap_rel=1e-9)
    except (cp.error.SolverError,ValueError) as e: return {'state':'?','reason':str(e)}
    r=dict(state='?',solver=prob.status,relaxation_value=float(prob.value) if prob.value is not None and np.isfinite(prob.value) else None)
    if all(q.value is not None and np.all(np.isfinite(q.value)) for q in Q):
        W=recover([q.value for q in Q],H[:,S],a[S]); powers=np.array([np.sum(abs(W[ap[S]==m])**2) for m in range(len(P))]); W*=min(1.,float(np.min(np.sqrt(P/np.maximum(powers,1e-30)))))
        met=metrics(data,S,W); r['metrics']=met
        if met['min_margin']>=-TOL: return dict(r,state='F',source='exact_rank_reduction',w_real=W.real.tolist(),w_imag=W.imag.tolist())
    if all(c.dual_value is not None for c in pc+uc+[sc]):
        cert=dual_bound(data,S,[float(np.asarray(c.dual_value).item()) for c in pc],[float(np.asarray(c.dual_value).item()) for c in uc],float(np.asarray(sc.dual_value).item()))
        if cert: r['dual']=cert
        if cert and cert['upper']<1-GUARD: r['state']='I'
    return r

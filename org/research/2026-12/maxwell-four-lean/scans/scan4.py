# Numerical scan: four point charges in space, any sign pattern. Multi-start Newton in 3D.
# Search only: can miss roots; counts are lower estimates of the number of balance points.
import numpy as np, sys, json
seed = int(sys.argv[1]); NDRAW = int(sys.argv[2]); signs = np.array(json.loads(sys.argv[3]), float)
NS = int(sys.argv[4]) if len(sys.argv)>4 else 2500
rng = np.random.default_rng(seed)
n = len(signs)

def FJ(X, P, q):
    D = X[:,None,:]-P[None,:,:]
    r2 = (D**2).sum(-1); r = np.sqrt(r2)
    w = q[None,:]/(r2*r)
    F = (w[:,:,None]*D).sum(1)
    w5 = 3*q[None,:]/(r2*r2*r)
    J = np.einsum('mi,jk->mjk', w.sum(1,keepdims=True), np.eye(3)).reshape(-1,3,3) if False else None
    J = w.sum(1)[:,None,None]*np.eye(3)[None] - np.einsum('mi,mij,mik->mjk', w5, D, D)
    return F, J, D, r

def roots(P, q, rng, ns=NS, X0=None):
    c = P.mean(0)
    if X0 is None:
        cent = np.vstack([P, c[None,:]])[rng.integers(0,n+1,ns)]
        rad = 10**rng.uniform(-3, 2, ns)
        v = rng.normal(size=(ns,3)); v/=np.linalg.norm(v,axis=1)[:,None]
        X = cent + rad[:,None]*v
    else: X = X0.copy()
    for it in range(70):
        F, J, D, r = FJ(X,P,q)
        try: dx = -np.linalg.solve(J, F[:,:,None])[:,:,0]
        except np.linalg.LinAlgError:
            J = J + 1e-14*np.eye(3)[None]; dx = -np.linalg.solve(J, F[:,:,None])[:,:,0]
        step = np.linalg.norm(dx,axis=1); lim = 0.5*r.min(1)
        f = np.minimum(1.0, lim/np.maximum(step,1e-300))
        X = X + f[:,None]*dx
        X = np.where(np.isfinite(X), X, 1e9)
    F, J, D, r = FJ(X,P,q)
    ref = (np.abs(q)[None,:]/r**2).sum(1)
    ok = (np.linalg.norm(F,axis=1) < 1e-10*ref) & (r.min(1)>1e-9) & (np.abs(X).max(1)<1e5)
    X=X[ok]; J=J[ok]; r=r[ok]
    out=[]; 
    for i in range(len(X)):
        tol = 1e-6*r[i].min()
        if all(np.linalg.norm(X[i]-o[0])>tol for o in out):
            ev = np.linalg.eigvalsh(J[i]); sc = (np.abs(q)[None,:]/r[i:i+1]**3).sum()
            out.append((X[i], (ev/sc).tolist()))
    return out

if __name__ == "__main__":
    hist={}
    for k in range(NDRAW):
        P = rng.normal(size=(n,3))
        mode = rng.integers(0,3)
        mag = 10**rng.uniform(*[(-1.5,1.5),(-0.4,0.4),(-3,3)][mode], n)
        q = mag*signs
        R = roots(P,q,rng)
        m = len(R); hist[m]=hist.get(m,0)+1
        if m >= 8:
            print("HIT", m, json.dumps({"P":P.tolist(),"q":q.tolist(),"roots":[r[0].tolist() for r in R],"ev":[r[1] for r in R]}), flush=True)
    print("hist", sorted(hist.items()), flush=True)

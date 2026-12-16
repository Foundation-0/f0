# Numerical scan: three coplanar point charges of mixed sign (+,+,-).
# Counts in-plane zeros of the Coulomb field by multi-start Newton. Search only: can miss roots.
import numpy as np, sys, json
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv)>1 else 0)
NDRAW = int(sys.argv[2]) if len(sys.argv)>2 else 2000
NS = 1500

def field_jac(X, P, q):
    # X: (m,2); P: (3,2); q: (3,)
    D = X[:,None,:]-P[None,:,:]            # m,3,2
    r2 = (D**2).sum(-1); r = np.sqrt(r2)
    w = q[None,:]/(r2*r)                   # q/r^3
    F = (w[:,:,None]*D).sum(1)
    w5 = 3*q[None,:]/(r2*r2*r)
    Jxx = (w - w5*D[:,:,0]**2).sum(1)
    Jyy = (w - w5*D[:,:,1]**2).sum(1)
    Jxy = (-w5*D[:,:,0]*D[:,:,1]).sum(1)
    return F, Jxx, Jxy, Jyy, w.sum(1)

def roots(P, q, rng, ns=NS):
    c = P.mean(0)
    cent = np.vstack([P, c[None,:]])[rng.integers(0,4,ns)]
    rad = 10**rng.uniform(-3, 2.5, ns); th = rng.uniform(0, 2*np.pi, ns)
    X = cent + (rad[:,None]*np.stack([np.cos(th), np.sin(th)],1))
    scale = np.ones(ns)
    for it in range(80):
        F, a, b, d, _ = field_jac(X, P, q)
        det = a*d-b*b
        det = np.where(np.abs(det)<1e-300, 1e-300, det)
        dx = -( d*F[:,0]-b*F[:,1])/det
        dy = -(-b*F[:,0]+a*F[:,1])/det
        step = np.sqrt(dx*dx+dy*dy)
        dmin = np.sqrt(((X[:,None,:]-P[None])**2).sum(-1)).min(1)
        lim = 0.5*dmin
        f = np.minimum(1.0, lim/np.maximum(step,1e-300))
        X = X + f[:,None]*np.stack([dx,dy],1)
    F, a, b, d, tr = field_jac(X, P, q)
    D = np.sqrt(((X[:,None,:]-P[None])**2).sum(-1))
    # scale-free residual: |F| relative to sum |q|/r^2
    ref = (np.abs(q)[None,:]/D**2).sum(1)
    ok = (np.linalg.norm(F,axis=1) < 1e-10*ref) & np.isfinite(X).all(1) & (D.min(1)>1e-9) & (np.abs(X).max(1)<1e6)
    X = X[ok]; det=(a*d-b*b)[ok]; tr=tr[ok]; D=D[ok]
    out=[]
    for i in np.argsort(X[:,0]):
        x=X[i]
        tol = 1e-6*max(1e-6, D[i].min())
        if all(np.linalg.norm(x-o[0])>tol for o in out):
            # scale-free hessian det
            out.append((x, det[i]*D[i].min()**6/ (np.abs(q).max()**2+1e-300), tr[i]))
    return out

best = {}
hist = {}
for k in range(NDRAW):
    P = rng.normal(size=(3,2))
    mode = rng.integers(0,3)
    if mode==0: mag = 10**rng.uniform(-2,2,3)
    elif mode==1: mag = 10**rng.uniform(-0.5,0.5,3)
    else: mag = 10**rng.uniform(-4,4,3)
    q = mag*np.array([1,1,-1.0])
    R = roots(P,q,rng)
    n = len(R)
    hist[n] = hist.get(n,0)+1
    if n>=5:
        print("HIT", n, json.dumps({"P":P.tolist(),"q":q.tolist(),"roots":[r[0].tolist() for r in R],"dets":[float(r[1]) for r in R]}), flush=True)
print("hist", sorted(hist.items()))

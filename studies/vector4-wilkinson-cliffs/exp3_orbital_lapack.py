"""Independent Cartesian covariances and short-encounter Gaussian disk Pc.
The rational construction supplies exact rotations, velocities and reference
axes. Only the production path is allowed to use rounded global coordinates.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from functools import lru_cache
from math import factorial, isqrt
from common import (Q, dump, frob_radius, inertia, la, m, mp, np, pd, rational, require,
                    s, sign, sym_solvers)

RATIOS = (200,1000,10**4,10**5,10**6,3*10**6,10**7,3*10**7,5*10**7,
          7*10**7,10**8,15*10**7,2*10**8,3*10**8,10**9)
DEN = (5,100,*[10**p for p in (4,6,8,10,12,13,14,15,16,17)])


def rotations():
    yield (1,0,0,0)
    for seed in (314159,271828):
        rng = np.random.default_rng(seed)
        for _ in range(8):
            yield tuple(int(round(x*10**6)) for x in rng.normal(size=4))


def frame(q):
    w,x,y,z = q
    d = sum(i*i for i in q)
    A = [[d-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
         [2*(x*y+w*z),d-2*(x*x+z*z),2*(y*z-w*x)],
         [2*(x*z-w*y),2*(y*z+w*x),d-2*(x*x+y*y)]]
    R = np.array([[Q(v,d) for v in r] for r in A],object)
    require(np.array_equal(R.T@R,np.eye(3,dtype=int)), "nonorthogonal")
    return R


def discriminant3(D):
    """Cubic discriminant of det(xI-D) with exact coefficients."""
    a,b,c = D[0]
    _,d,e = D[1]
    f = D[2][2]
    t = a+d+f
    u = a*d+a*f+d*f-b*b-c*c-e*e
    v = a*d*f+2*b*c*e-a*e*e-d*c*c-f*b*b
    return t*t*u*u-4*u**3-4*t**3*v-27*v*v+18*t*u*v


def exact_q(A,x):
    """Compute x^T A^-1 x by an exact SPD Schur recursion."""
    if not x:
        return Q(0)
    p = A[0][0]
    require(p>0,"nonpositive exact pivot")
    b = A[0][1:]
    return x[0]**2/p+exact_q([[v-z*w/p for v,w in zip(r[1:],b)] for r,z in zip(A[1:],b)],
                             [v-x[0]*w/p for v,w in zip(x[1:],b)])


def moments(h,k,n):
    """Even terms of exp(h*x + k*x^2) times (2j)!/(4^j j!)."""
    c = [h*0+1,h]
    for i in range(2,2*n+1):
        c.append((h*c[-1]+2*k*c[-2])/i)
    return [c[2*j]*Q(factorial(2*j),4**j*factorial(j)) for j in range(n+1)]


def disk_sum(h,k,n):
    # E[x^(2i)y^(2j)] on the uniform unit disk is the product of
    # the two moment factors above divided by (i+j+1)!.
    a,b = [moments(x,y,n) for x,y in zip(h,k)]
    return sum(sum(a[i]*b[j-i] for i in range(j+1))/factorial(j+1) for j in range(n+1))


def sqrt_bounds(x):
    scale = 10**50
    l = isqrt((x.numerator*scale**2)//x.denominator)
    return Q(l,scale),Q(l+1,scale)


def exp_bounds(x):
    """Rational bounds on exp(-x) from the positive series for exp(x)."""
    require(0<=x<4, "exponential range")
    term = total = Q(1)
    for j in range(1,31):
        term *= x/j
        total += term
    return 1/(total+term*x/31/(1-x/32)),1/total


@lru_cache(None)
def reference(d,x,r):
    """Pc from 112-digit moments plus an independent rational enclosure.
    Total-degree 2n keeps every monomial from powers <=n of the variable
    exponent. The absolute omitted tail is bounded on the whole disk.
    """
    h = [z*r/u for z,u in zip(x,d)]
    k = [-r*r/(2*u) for u in d]
    q = sum(z*z/u for z,u in zip(x,d))
    M = sum(map(abs,h+k))
    require(M<1,"disk expansion domain")
    n = 14
    total = disk_sum(h,k,n)
    tail = M**(n+1)/factorial(n+1)/(1-M/(n+2))
    l,u = sqrt_bounds(d[0]*d[1])
    a,b = exp_bounds(q/2)
    lo,hi = r*r*a*(total-tail)/(2*u),r*r*b*(total+tail)/(2*l)
    require(lo>0 and hi-lo<lo/Q(10**16), "probability enclosure too wide")
    # At degree 144 the omitted terms begin at power 73 of the exponent.
    require(M**73/factorial(73)/(1-M/74)<Q(1,10**105), "MP series tail")
    pc = (m(r)**2*mp.exp(-m(q)/2)/(2*mp.sqrt(m(d[0]*d[1])))*
          disk_sum(list(map(m,h)),list(map(m,k)),72))
    require(m(lo)<pc<m(hi), "probability outside rational enclosure")
    return pc,lo,hi


def quad_grid(nr,nt):
    z,w = np.polynomial.legendre.leggauss(nr)
    radius = (z+1)/2
    theta = np.arange(nt)*(2*np.pi/nt)
    unit = np.array([np.cos(theta),np.sin(theta)])
    return (radius[:,None]*unit[:,None,:]).reshape(2,-1),np.repeat(w*radius/(2*nt),nt)


DISK,WEIGHTS = quad_grid(10,24)


def pc_score(value,ref):
    p,lo,hi = ref
    require(0<=value<=1 and np.isfinite(value),"invalid probability")
    y = Q(float(value))
    bad = y*10<9*lo or y*10>11*hi
    require(bad or (y*10>=9*hi and y*10<=11*lo),"10 percent gate unresolved")
    return float(abs(m(float(value))/p-1)),bool(bad)


def solvers(C,x,r=None,ref=None):
    """Full spectral decomposition, lower Cholesky and partial-pivot LU.
    Only the 2-D case evaluates disk probabilities. Preserve all rejections.
    """
    D,V,L,info,det = sym_solvers(C)
    stored = inertia(rational(C))
    out = dict(stored=stored,evd=bool(D[0]>0),potrf=info==0,info=info,
               min_eig=float(D[0]),slogdet=det)
    rhs = x[:,None] if r is None else np.column_stack((x,x[:,None]-r*DISK))
    LU,piv,Y,flag = la.lapack.dgesv(C,rhs)
    require(flag>=0,"invalid dgesv argument")
    determinant = (-1)**sum(int(k!=j) for j,k in enumerate(piv))*np.prod(np.diag(LU))
    out["gesv_info"] = flag
    for key in ("potrf","evd","gesv"):
        if key=="potrf":
            if info:
                continue
            Z = la.solve_triangular(L,rhs,lower=True)
            q = np.sum(Z**2,axis=0)
            root = np.prod(np.diag(L))
        elif key=="evd":
            if D[0]<=0:
                continue
            q = np.sum((V.T@rhs)**2/D[:,None],axis=0)
            root = np.sqrt(np.prod(D))
        else:
            if flag:
                continue
            q = np.sum(rhs*Y,axis=0)
            root = np.sqrt(abs(determinant))
        out[key+"_q"] = float(q[0])
        if r is not None:
            if root<=0 or (determinant<=0 and key=="gesv") or C[0,0]<=0 or np.min(q)<0:
                continue
            pc = float((WEIGHTS@np.exp(-q[1:]/2))*(r*r/root))
            if 0<=pc<=1 and np.isfinite(pc):
                err,bad = pc_score(pc,ref)
                out[key+"_pc"] = pc
                out[key+"_rel"] = err
                out[key+"_bad"] = bad
    return out


def projected(C,x,v):
    if np.linalg.norm(v)==0:
        return None,None,None
    h = v/np.linalg.norm(v)
    u = np.cross(h,np.eye(3)[np.argmin(abs(h))])
    u /= np.linalg.norm(u)
    B = np.stack([u,np.cross(h,u)])
    D = B@C@B.T
    return (D+D.T)/2,B@x,h


def model(ratio,null):
    # Combined principal variances from two co-oriented, unequal covariances.
    length = Q(min(5000,5*ratio))
    rad = length/ratio
    d = [2*rad**2,2*length**2,Q(5000)]
    if null:
        d = [d[1]]*3
    return d,[2*rad,length/3],rad/5


def physical(R,ratio,null):
    d,miss,r = model(ratio,null)
    d1 = [u*w for u,w in zip(d,[Q(2,5),Q(3,5),Q(9,20)])]
    d2 = [u-v for u,v in zip(d,d1)]
    C1,C2 = [(R@np.diag(v)@R.T) for v in (d1,d2)]
    C = C1+C2
    C64 = np.array(C1,float)+np.array(C2,float)
    exact = C.tolist()
    require(pd(exact) and np.array_equal(R.T@C@R,np.diag(d)), "covariance construction")
    disc = discriminant3(exact)
    require(disc==((d[0]-d[1])*(d[1]-d[2])*(d[2]-d[0]))**2, "cubic check")
    store = rational(C64)
    rho = frob_radius(exact,store)
    require(pd(store,rho),"Weyl shift insufficient")
    return C,C64,d,miss,r,dict(discriminant=str(disc),stored_discriminant=str(discriminant3(store)),
                              radius=str(rho),min_variance=str(min(d)),weyl_safe=rho<min(d))


def geometry(R,den):
    # Velocities are separated by alpha = 4 atan(1/den).
    h = Q(1,den)
    c,u = (1-h*h)/(1+h*h),2*h/(1+h*h)
    B = np.stack([R[:,0],R[:,1]*c+R[:,2]*u],axis=1)
    n = -R[:,1]*u+R[:,2]*c
    v1 = 7500*R[:,1]
    v2 = 7500*(R[:,1]*(c*c-u*u)+R[:,2]*(2*c*u))
    require(np.array_equal(B.T@B,np.eye(2,dtype=int)) and all(v==0 for v in B.T@n)
            and np.array_equal(v2-v1,15000*u*n),"geometry")
    return B,n,np.array(v2,float)-np.array(v1,float),c,u


def group(rows,plane):
    def count(fn):
        return sum(int(fn(r)) for r in rows)
    valid = [r for r in rows if "stored" in r]
    def stored_pd(r):
        return r["stored"][0]==r["stored"][1]==0
    def minimum(fn):
        return min((r["kappa"] for r in valid if fn(r)),default=None)
    def maximum_angle(fn):
        return min((r["den"] for r in rows if fn(r)),default=None)
    out = dict(n=len(rows),undefined_plane=len(rows)-len(valid),
               stored_nonPD=sum(not stored_pd(r) for r in valid),
               disagree=sum(r["evd"]!=r["potrf"] for r in valid),
               gesv_singular=sum(r["gesv_info"]!=0 for r in valid),
               slogdet_nonpositive=sum(r["slogdet"]<=0 for r in valid))
    for key in ("potrf","evd","gesv"):
        qkey = key+"_q"
        qrows = [r for r in valid if qkey in r]
        z = dict(q_returned=len(qrows),q_nonpositive=sum(r[qkey]<=0 for r in qrows),
                 min_kappa_nonpositive=minimum(lambda r:r.get(qkey,1)<=0),
                 max_q_relative=max((abs(r[qkey]/r["q_ref"]-1) for r in qrows),default=None))
        if key!="gesv":
            z.update(reject=sum(not r[key] for r in valid),
                     accepted_nonPD_storage=sum(r[key] and not stored_pd(r) for r in valid),
                     rejected_PD_storage=sum(not r[key] and stored_pd(r) for r in valid),
                     min_kappa_reject=minimum(lambda r:not r[key]),
                     min_den_reject=maximum_angle(lambda r:key in r and not r[key]))
        if plane:
            pc = [r[key+"_rel"] for r in valid if key+"_rel" in r]
            bad = lambda r:r.get(key+"_bad",False)
            z.update(pc_returned=len(pc),pc_over_10pct=count(bad),
                     max_pc_relative=max(pc,default=None),min_kappa_bad=minimum(bad),
                     min_den_bad=maximum_angle(bad))
        out[key] = z
    return out


def summaries(rows,plane):
    cuts = {}
    for route in (["direct","subtract"] if plane else ["3D"]):
        batch = [r for r in rows if r["route"]==route]
        main = [r for r in batch if not r["null"] and r["rotation"]]
        cuts[route] = dict(random=group(main,plane),
            physical=group([r for r in main if r["kappa"]<=10**6],plane),
            through_1e12=group([r for r in main if r["kappa"]<=10**12],plane),
            aligned=group([r for r in batch if not r["rotation"] and not r["null"]],plane),
            null=group([r for r in batch if r["null"]],plane),
            by_kappa={str(k*k):group([r for r in main if r["ratio"]==k],plane) for k in RATIOS},
            by_angle_through_1e12={str(d):group([r for r in main if r["kappa"]<=10**12 and r["den"]==d],plane)
                                   for d in DEN})
    return cuts


def exact_cells():
    """Two analytically solvable storage cliffs. Each is local to a fixed
    orientation, normalization and order of floating-point operations.
    """
    cov = []
    for k in (-1,0,1):
        delta = Q(1,2**54)+Q(k,2**120)
        A = [[1+delta,1-delta,Q(0)],[1-delta,1+delta,Q(0)],[Q(0),Q(0),Q(1,100)]]
        F = np.array(A,float)
        e,_,_,info,_ = sym_solvers(F)
        require(pd(A) and pd(rational(F))==(k>0) and (info==0)==(k>0),"45 degree cliff")
        cov.append(dict(delta=str(delta),kappa=str(1/delta),evd=float(e[0]),info=info,
                        stored_inertia=inertia(rational(F))))
    # Rotate (4500,6000,0) through 2 atan(t). Loss of the whole direction
    # occurs at the first x-component half-ULP, both original integers even.
    half = Q(1,2**41)
    t0 = 2*m(half)/(12000+mp.sqrt(12000**2+4*(9000-m(half))*m(half)))
    velocities = []
    for k in (0,1):
        t = Q(int(mp.floor(t0*2**190))+k,2**190)
        dx = -(9000*t*t+12000*t)/(1+t*t)
        dy = (9000*t-12000*t*t)/(1+t*t)
        xx,yy = 4500+dx,6000+dy
        vanished = float(xx)==4500 and float(yy)==6000
        require(xx**2+yy**2==7500**2 and abs(dy)<half and (abs(dx)<half)==(k==0)
                and vanished==(k==0),"relative direction cell")
        velocities.append(dict(t=str(t),dx=str(dx),dy=str(dy),vanished=vanished))
    return dict(covariance=cov,kappa_boundary=2**54,velocity=velocities,
                angle_boundary_rad=s(2*mp.atan(t0),70),component_half_ulp=str(half))


def experiment():
    quats = list(rotations())
    spatial,plane,certs,refs = [],[],[],{}
    for idx,q in enumerate(quats):
        R = frame(q)
        geo = {den:geometry(R,den) for den in DEN}
        for ratio in RATIOS:
            for null in (False,True):
                C,F,d,x,r,check = physical(R,ratio,null)
                tag = dict(rotation=idx,ratio=ratio,kappa=1 if null else ratio**2,null=null)
                certs.append(dict(**tag,**check))
                for den,(B,n,dv,c,u) in geo.items():
                    v = B@np.array(x,object)
                    D = B.T@C@B
                    diag = (d[0],d[1]*c*c+d[2]*u*u)
                    require(np.array_equal(D,np.diag(diag)) and n@v==0, "B plane")
                    q3 = exact_q(C.tolist(),v.tolist())
                    q2 = exact_q(D.tolist(),x)
                    require(q3==x[0]**2/d[0]+x[1]**2*(c*c/d[1]+u*u/d[2]) and
                            q2==sum(y*y/z for y,z in zip(x,diag)), "exact LDL residual")
                    ref = reference(diag,tuple(x),r)
                    key = f"{ratio}-{int(null)}-{den}"
                    if key not in refs:
                        # Fast repair: retain physical factors and direct direction.
                        # Exact reconstruction gives a diagonal plane in this frame.
                        clean = solvers(np.diag(np.array(diag,float)),np.array(x,float),float(r),ref)
                        require(clean["potrf"] and clean["evd"] and
                                all(clean[k+"_rel"]<1e-12 for k in ("potrf","evd","gesv")),"factor repair")
                        p,lo,hi = ref
                        # Upper bound on the true relative error of the returned
                        # binary64 values, without relying on the MP central value.
                        bound = max(abs(Q(clean[k+"_pc"])/end-1)
                                    for k in ("evd","potrf","gesv") for end in (lo,hi))
                        require(bound<Q(1,10**12), "uncertified factor repair")
                        refs[key] = dict(q3=str(q3),q2=str(q2),plane_kappa=str(max(diag)/min(diag)),
                                         pc=s(p,105),lo=str(lo),hi=str(hi),repair=clean,repair_bound=str(bound))
                    xx = np.array(v,float)
                    spatial.append(dict(**tag,den=den,route="3D",q_ref=float(q3),**solvers(F,xx)))
                    direct = np.array(n,float)
                    for route,normal in (("direct",direct),("subtract",dv)):
                        A,y,h = projected(F,xx,normal)
                        row = dict(**tag,den=den,route=route,q_ref=float(q2))
                        if h is not None:
                            row.update(sin_direction_error=float(np.linalg.norm(np.cross(direct,h))),
                                       **solvers(A,y,float(r),ref))
                        plane.append(row)
    # 3-D PD does not depend on angle. Count unique matrices separately.
    unique3 = [row for row in spatial if row["den"]==DEN[0] and row["rotation"] and not row["null"]]
    return dict(cells=exact_cells(),unique3=group(unique3,False),quaternions=quats,angles={str(z):s(4*mp.atan(mp.one/z)) for z in DEN},
                certificates=certs,reference=refs,spatial=spatial,plane=plane,
                summary3=summaries(spatial,False),summary2=summaries(plane,True),
                repair=dict(unique=len(refs),verified_geometry_pairs=len(spatial),
                            certified_max_bound=str(max(Q(r["repair_bound"]) for r in refs.values())),
                            max_rel=max(r["repair"][k+"_rel"] for r in refs.values() for k in ("potrf","evd","gesv")),
                            max_enclosure_relative=max(float((Q(r["hi"])-Q(r["lo"]))/Q(r["lo"])) for r in refs.values())))


if __name__ == "__main__":
    dump(experiment())

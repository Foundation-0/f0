"""Continuation and a multiprecision fold oracle for IEEE 14 and IEEE 30."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Q, U, dump, la, m, mp, np, require, s, sign
from ieee_data import network


def factor(rows):
    """Partial pivoting on lists of mpf, retaining sparse elimination operations."""
    a = [list(r) for r in rows]
    n = len(a)
    ops, upper, det = [], [], mp.one
    for k in range(n):
        j = max(range(k,n), key=lambda i: abs(a[i][k]))
        require(a[j][k] != 0, "singular multiprecision pivot")
        if j != k:
            a[k], a[j] = a[j], a[k]
            det = -det
        p = a[k][k]
        det *= p
        u = [(i, a[k][i]) for i in range(k+1,n) if a[k][i]]
        upper.append((p, u))
        elim = []
        for i in range(k+1,n):
            r = a[i]
            if r[k]:
                x = r[k]/p
                elim.append((i,x))
                for l,y in u:
                    r[l] -= x*y
        ops.append((j,elim))

    def solve(rhs):
        x = list(rhs)
        for k,(j,elim) in enumerate(ops):
            x[k], x[j] = x[j], x[k]
            if x[k]:
                for i,t in elim:
                    x[i] -= t*x[k]
        for k in reversed(range(n)):
            p,u = upper[k]
            x[k] = (x[k]-sum((y*x[i] for i,y in u),mp.zero))/p
        return x
    return solve, det


def norm(x):
    return max(map(abs,x))


class Grid:
    def __init__(self, n):
        buses, gen, _, g, b = network(n)
        self.n, self.h = n, n-1
        self.pq = [i for i,r in enumerate(buses) if r[1] == 1]
        self.pv = [i for i,r in enumerate(buses) if r[1] == 2]
        self.order = list(range(1,n))+self.pq
        self.Y = [[mp.mpc(m(x),m(y)) for x,y in zip(r,t)] for r,t in zip(g,b)]
        self.Y64 = np.array(self.Y,dtype=complex)
        self.nz = [[(j,y) for j,y in enumerate(row) if y] for row in self.Y]
        vg = {int(i)-1:v for i,p,v in gen}
        pg = {int(i)-1:p for i,p,v in gen}
        self.slack = mp.mpc(m(vg[0]))
        self.ld = [m(r[2]/100) for r in buses[1:]]+[m(buses[i][3]/100) for i in self.pq]
        self.c = [m(pg.get(i,Q(0))/100) for i in range(1,n)]+[mp.zero]*len(self.pq)
        self.vg2 = [m(vg[i]**2) for i in self.pv]
        self.lc = self.ld+[mp.zero]*len(self.pv)
        self.cc = self.c+self.vg2
        self.lf, self.cf = (np.array(x,float) for x in (self.ld,self.c))
        self.init = np.array([float(vg.get(i,r[6]))*np.exp(1j*np.deg2rad(float(r[7])))
                              for i,r in enumerate(buses)])
        self.vfixed = np.abs(self.init)
        for i,v in vg.items():
            self.vfixed[i] = float(v)

    def rect(self, z, high=False, linear=False):
        """Rectangular power balances with PV magnitude-squared constraints.
        linear=True returns only the homogeneous quadratic's derivative at z.
        """
        h = self.h
        zero = mp.zero if high else 0.
        if high:
            v = [mp.mpc(0) if linear else self.slack]+[mp.mpc(e,f) for e,f in zip(z[:h],z[h:2*h])]
            I = [sum((y*v[j] for j,y in row),0) for row in self.nz]
            ybus = self.Y
        else:
            v = np.r_[0j if linear else self.init[0], z[:h]+1j*z[h:2*h]]
            I, ybus = self.Y64@v, self.Y64
        S = [v[i]*I[i].conjugate() for i in range(self.n)]
        val = [x.real for x in S[1:]]+[S[i].imag for i in self.pq]+[abs(v[i])**2 for i in self.pv]
        f = [x+l*z[-1]-c for x,l,c in zip(val,self.lc,self.cc)] if high else (
            np.array(val)+z[-1]*np.array(self.lc,float)-np.array(self.cc,float))
        J = [[zero]*(2*h+1) for _ in range(2*h)]
        for row,i in enumerate(self.order):
            for j,_ in self.nz[i]:
                if not j:
                    continue
                a = I[i].conjugate() if i == j else 0
                b = v[i]*ybus[i][j].conjugate()
                e, d = a+b, 1j*(a-b)
                J[row][j-1], J[row][j+h-1] = (e.real,d.real) if row<h else (e.imag,d.imag)
        for r,i in enumerate(self.pv, len(self.order)):
            J[r][i-1], J[r][i+h-1] = 2*v[i].real, 2*v[i].imag
        if not linear:
            for r,l in enumerate(self.lc):
                J[r][-1] = l if high else float(l)
        return (f,J) if high else (f,np.array(J,float))

    def trace(self):
        z = np.r_[self.init[1:].real, self.init[1:].imag, 1.]
        v = np.eye(1,len(z),len(z)-1)[0]
        trace = []
        for step in range(240):
            pred = z.copy() if not step else z+0.09*v
            z = pred.copy()
            for _ in range(12):
                f,D = self.rect(z)
                M = np.vstack([D,v])
                r = np.r_[f, v@(z-pred)]
                if norm(r) < 5e-13:
                    break
                z -= np.linalg.solve(M,r)
            else:
                raise ValueError("continuation corrector")
            v = np.linalg.solve(M,np.r_[np.zeros(len(z)-1),1.])
            v /= np.linalg.norm(v)
            V = z[:self.h]+1j*z[self.h:-1]
            trace.append([float(z[-1]),float(min(abs(V))),float(v[-1]),float(norm(r))])
            if v[-1] < 0:
                return z,int(np.argmax(abs(v[:-1]))),trace
        raise ValueError("unbracketed fold")

    def fold(self,z,k):
        """Parameterize by z[k]. Differentiate the bordered tangent solve."""
        z = [m(float(x)) for x in z]
        unit = [mp.zero]*(len(z)-1)+[mp.one]
        border = [mp.mpf(i==k) for i in range(len(z))]
        for _ in range(10):
            f,J = self.rect(z,True)
            solve,det = factor(J+[border])
            t = solve(unit)
            _,H = self.rect(t,True,True)
            def change(dx):
                return solve([-sum(a*b for a,b in zip(r,dx) if a) for r in H]+[mp.zero])
            acc = change(t)
            if max(norm(f),abs(t[-1])) < mp.mpf("1e-136"):
                require(acc[-1]<0 and det, "not a simple local maximum")
                return z,t,acc,[s(norm(f)),s(t[-1]),s(det)]
            dx = solve([-x for x in f]+[mp.zero])
            step = -(t[-1]+change(dx)[-1])/acc[-1]
            z = [x+y+step*v for x,y,v in zip(z,dx,t)]
        raise ValueError("fold convergence")

    def root(self,z,t,a,gap,side):
        dt = side*mp.sqrt(-2*gap/a[-1])
        x = [v+dt*(w+dt*u/2) for v,w,u in zip(z,t,a)]
        x[-1] = z[-1]-gap
        for _ in range(11):
            f,J = self.rect(x,True)
            if norm(f) < mp.mpf("1e-128"):
                v = [self.slack]+[mp.mpc(e,d) for e,d in zip(x[:self.h],x[self.h:-1])]
                return v,norm(f)
            delta = factor([r[:-1] for r in J])[0](f)
            x = [v-y for v,y in zip(x,delta)]+[x[-1]]
        raise ValueError("branch solve")

    def polar_mp(self,v):
        """dS/dtheta and dS/d|V| at a multiprecision Cartesian solution."""
        I = [sum(y*v[j] for j,y in row) for row in self.nz]
        J = []
        for row,i in enumerate(self.order):
            r = []
            for col,j in enumerate(self.order):
                a = v[i]*I[i].conjugate() if i==j else 0
                b = v[i]*(self.Y[i][j]*v[j]).conjugate()
                d = mp.j*(a-b) if col<self.h else (a+b)/abs(v[j])
                r.append(d.real if row<self.h else d.imag)
            J.append(r)
        return J

    def polar64(self,x,lam):
        h = self.h
        V = self.vfixed.copy()
        V[self.pq] = x[h:]
        v = V*np.exp(1j*np.r_[0.,x[:h]])
        S = v*np.conj(self.Y64@v)
        a,b = np.diag(S),v[:,None]*np.conj(self.Y64*v)
        D = np.column_stack(((1j*(a-b))[:,1:],((a+b)/V)[:,self.pq]))
        J = np.vstack([D.real[1:],D.imag[self.pq]])
        return np.r_[S.real[1:],S.imag[self.pq]]+lam*self.lf-self.cf,J

    def state(self,v):
        return np.array([mp.arg(z) for z in v[1:]]+[abs(v[i]) for i in self.pq],float)


def schur_mp(J,h):
    solve,det = factor([r[:h] for r in J[:h]])
    X = [solve(col) for col in zip(*(r[h:] for r in J[:h]))]
    D = [[r[h+j]-sum(v*y for v,y in zip(r[:h],x) if v) for j,x in enumerate(X)]
         for r in J[h:]]
    return D,det


def schur64(J,h):
    _,_,X,info = la.lapack.dgesv(J[:h,:h],J[:h,h:])
    require(info==0, "singular angle block")
    return J[h:,h:]-J[h:,:h]@X


def lu_sign(D):
    P,_,R = la.lu(D)
    p = np.argmax(P,axis=1)
    inv = sum(int(v>w) for i,v in enumerate(p) for w in p[i+1:])
    return (-1)**inv*int(np.prod(np.sign(np.diag(R))))


def stored_det(D):
    """Exact integer determinant sign after a positive row scaling."""
    a = []
    for row in D:
        t = [float(x).as_integer_ratio() for x in row]
        den = max(d for _,d in t)
        a.append([n*(den//d) for n,d in t])
    parity, prev = 1,1
    for k in range(len(a)-1):
        if a[k][k] == 0:
            i = next((j for j in range(k+1,len(a)) if a[j][k]),None)
            if i is None:
                return 0
            parity *= -1
            a[i],a[k] = a[k],a[i]
        pivot = a[k][k]
        for i in range(k+1,len(a)):
            for j in range(k+1,len(a)):
                a[i][j] = (pivot*a[i][j]-a[i][k]*a[k][j])//prev
        prev = pivot
    return parity*sign(a[-1][-1])


def neg_ldl(A, shift=0):
    """Multiprecision symmetric inertia, refusing tiny unpivoted pivots."""
    a = [row.copy() for row in A]
    neg = 0
    for k,r in enumerate(a):
        p = r[k]+shift
        require(abs(p)>mp.mpf("1e-60"), "LDL guard")
        neg += int(p<0)
        for i in range(k+1,len(a)):
            z = a[i][k]/p
            for j in range(k+1,i+1):
                a[i][j] -= z*a[j][k]
    return neg


def critical(D):
    """Find a real eigenpair by bordered Newton and exclude competitors via
    the sum of the two lowest eigenvalues of the Hermitian part (Ky Fan).
    """
    n = len(D)
    S = [[(x+y)/2 for x,y in zip(r,c)] for r,c in zip(D,zip(*D))]
    lower = [[D[max(i,j)][min(i,j)] for j in range(n)] for i in range(n)]
    a,b = (m("0.4"),m(2)) if n==9 else (m(".05"),m(".3"))
    require(neg_ldl(S,a)==0 and neg_ldl(S,-b)==1,"mode separation")
    values,vectors = la.eig(np.array(D,float))
    idx = np.argmin(values.real)
    k = int(np.argmax(abs(vectors[:,idx])))
    v = [m(float(x)) for x in (vectors[:,idx]/vectors[k,idx]).real]
    lam = m(float(values[idx].real))
    for _ in range(7):
        B = [r.copy()+[-x] for r,x in zip(D,v)]
        for i,r in enumerate(B):
            r[i] -= lam
        r = [sum(x*y for x,y in zip(row,v)) for row in B]
        if norm(r) < mp.mpf("1e-127"):
            break
        step = factor(B+[[mp.mpf(i==k) for i in range(n)]+[mp.zero]])[0](r+[v[k]-1])
        v = [x-y for x,y in zip(v,step)]
        lam -= step[-1]
    require(norm(r)<mp.mpf("1e-127") and 2*abs(lam)<b-a,"critical root")
    det = factor(D)[1]
    require(sign(lam)==sign(det) and abs(lam)>mp.mpf("1e-55"),"independent sign gate")
    return lam, det, norm(r), neg_ldl(S),neg_ldl(lower), b-a


def chol(M):
    try:
        la.cholesky(M,lower=True)
        return True
    except la.LinAlgError:
        return False


def distance(A,B):
    return float(mp.sqrt(sum((m(x)-m(y))**2 for r,q in zip(A,B) for x,y in zip(r,q))))


def newton(g,x,lam,tol=1e-13):
    x = x.copy()
    for step in range(41):
        f,J = g.polar64(x,lam)
        if norm(f)<=tol:
            R = schur64(J,g.h)
            return dict(accepted=True,steps=step,residual=float(norm(f)),
                        min_real=float(min(la.eigvals(R).real))),x
        if step == 40:
            break
        _,_,dx,info = la.lapack.dgesv(J,f)
        if info:
            break
        x -= dx
    return dict(accepted=False,steps=step,residual=float(norm(f))),x


def measure(g,z,t,a,gap,side,start):
    v,res = g.root(z,t,a,gap,side)
    J = g.polar_mp(v)
    h = g.h
    D,da = schur_mp(J,h)
    e,det,er,sn,ln,sep = critical(D)
    full_det = factor(J)[1]
    require(abs(full_det/(det*da)-1)<mp.mpf("1e-115"),"full Jacobian determinant check")
    x = g.state(v)
    target = z[-1]-gap
    lam = float(target)
    f,B = g.polar64(x,lam)
    Df = schur64(B,h)
    Dround,_ = schur_mp([[m(y) for y in r] for r in B],h)
    raw = np.array(D,float)
    drift, elimination = distance(Df,D),distance(Df,Dround)
    sigma = la.svdvals(raw)
    ev = min(la.eigvals(Df),key=lambda x:x.real)
    require(ev.imag == 0, "complex critical eigenvalue")
    sym = chol((Df+Df.T)/2)
    triangle = chol(Df)
    nr,xx = newton(g,x if start is None else start,lam)
    nr["state_error_inf"] = float(norm(x-xx))
    nr["wrong_branch_sign"] = nr["accepted"] and sign(nr["min_real"])!=sign(e)
    # sigma_min of the *cast* oracle can itself be inaccurate. Compute the
    # true scale from MP inverse iteration on D^{-1} D^{-T}.
    sv = smallest_sv(D)
    kap = float(m(sigma[0])/sv)
    return dict(gap=s(gap),side=side,load_cast_minus_fold=s(m(lam)-z[-1]),
                min_V=s(min(map(abs,v))),oracle_mode=s(e,40),oracle_det=s(det),
                full_det=s(full_det),angle_det=s(da),pf_residual=s(res),eigen_residual=s(er),ky_fan_sum_lower=s(sep),
                sym_negative=sn,lower_negative=ln,chol_sym=sym,chol_lower=triangle,
                chol_vs_own_oracle_errors=int(sym!=(sn==0))+int(triangle!=(ln==0)),
                fixed_residual=float(norm(f)),eig=float(ev.real),lu=lu_sign(Df),
                eig_abs_error=float(abs(e-m(ev.real))),stored_det_sign=stored_det(Df),
                oracle_cast_eig=float(min(la.eigvals(raw).real)),oracle_cast_lu=lu_sign(raw),
                truth=sign(e),kappa2_angle=float(np.linalg.cond(B[:h,:h])),
                kappa2_reduced=kap,u_kappa=U*kap,schur_drift_F=drift,elimination_drift_F=elimination,
                assembly_drift_F=distance(Dround,D),sigma_min=s(sv),drift_ratio=drift/float(sv),
                mode_over_sqrt_gap=float(abs(e)/mp.sqrt(gap)),newton=nr),xx


def smallest_sv(D):
    solve = factor(D)[0]
    trans = factor(list(zip(*D)))[0]
    v = [mp.one]*len(D)
    last = mp.zero
    for _ in range(24):
        w = solve(trans(v))
        scale = mp.sqrt(sum(x*x for x in w))
        v = [x/scale for x in w]
        if abs(scale-last)<scale*mp.mpf("1e-48"):
            return 1/mp.sqrt(scale)
        last = scale
    raise ValueError("singular value iteration")


def summary(rows):
    def errors(r):
        return [sign(r["eig"])!=r["truth"], r["lu"]!=r["truth"]]
    keys = dict(eig=lambda r:errors(r)[0],lu=lambda r:errors(r)[1],
                eig_or_lu=lambda r:any(errors(r)),
                false_stable=lambda r:any(errors(r)) and r["truth"]<0 and (r["eig"]>0 or r["lu"]>0),
                false_collapse=lambda r:any(errors(r)) and r["truth"]>0,
                cast_eig=lambda r:sign(r["oracle_cast_eig"])!=r["truth"],
                cast_lu=lambda r:r["oracle_cast_lu"]!=r["truth"],
                det_changed_in_assembly=lambda r:r["stored_det_sign"]!=r["truth"],
                lu_vs_stored=lambda r:r["lu"]!=r["stored_det_sign"],
                newton_wrong_sign=lambda r:r["newton"]["wrong_branch_sign"],
                newton_rejected=lambda r:not r["newton"]["accepted"],
                accidental_lower_vs_mode=lambda r:r["chol_lower"]!=(r["truth"]>0),
                sym_vs_mode=lambda r:r["chol_sym"]!=(r["truth"]>0))
    def tally(fn):
        bad = [r["gap"] for r in rows if fn(r)]
        return dict(count=len(bad),max_sampled_gap=max(bad,key=m,default=None))
    def confusion(key):
        return {name:sum(int((r[key]>=1)==pred and any(errors(r))==actual) for r in rows)
                for name,pred,actual in (("TP",True,True),("FP",True,False),("FN",False,True),("TN",False,False))}
    return dict(n=len(rows),events={k:tally(v) for k,v in keys.items()},
                predictions={k:confusion(k) for k in ("u_kappa","drift_ratio")},
                extrema={k:[min(r[k] for r in rows),max(r[k] for r in rows)] for k in
                         ("kappa2_angle","kappa2_reduced","schur_drift_F","elimination_drift_F",
                          "eig_abs_error","mode_over_sqrt_gap","drift_ratio","u_kappa")},
                chol_own_errors=sum(r["chol_vs_own_oracle_errors"] for r in rows))


def run(n):
    g = Grid(n)
    x,k,trace = g.trace()
    z,t,a,check = g.fold(x,k)
    rows = []
    starts = {1:None,-1:None}
    for exp in [4,*range(6,17),18,20,22,24,26,28,29,30,31,32,33,34,36,38]:
        for side in (1,-1):
            row,starts[side] = measure(g,z,t,a,mp.mpf(10)**(-exp),side,starts[side])
            row["exponent"] = exp
            rows.append(row)
    require(all(r["truth"]==rows[int(r["side"]<0)]["truth"] for r in rows)
            and rows[0]["truth"]*rows[1]["truth"]==-1,"branch tracking")
    above = []
    v,_ = g.root(z,t,a,m("1e-6"),rows[0]["truth"])
    for exp in range(6,17):
        lam = float(z[-1]+mp.mpf(10)**(-exp))
        nr,_ = newton(g,g.state(v),lam)
        nr.update(exponent=exp,cast_minus_fold=s(m(lam)-z[-1]))
        nr["tolerance_controls"] = {str(tol):newton(g,g.state(v),lam,tol)[0] for tol in (1e-8,1e-15)}
        above.append(nr)
    require(trace[-2][2]>0>trace[-1][2] and max(q[0] for q in trace)<z[-1],"continuation bracket")
    return dict(lambda_max=s(z[-1],100),parameter_index=k,curvature=s(a[-1]),
                fold_checks=dict(zip(("residual","slope","bordered_det"),check)),
                trace_columns=["lambda","min_non_slack_V","d_lambda_ds","residual_inf"],
                trace=trace,probes=rows,above_fold=above,
                summaries={name:summary([r for r in rows if lo<=r["exponent"]<=hi])
                           for name,lo,hi in (("null",4,4),("requested",6,16),("extended",18,38),("all",4,38))})


def experiment():
    mp.dps = 152
    return {str(n):run(n) for n in (14,30)}


if __name__ == "__main__":
    dump(experiment())

"""Signed swing Hessians, effective conductance and exact inertia."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (Q, dump, frob_radius, inertia, np, pd, rational, require, sign, sym_solvers)
from ieee_data import network


def graphs():
    for n in (4,6):
        yield f"cycle{n}",n,(0,n-1),[(i,i+1,Q(1)) for i in range(n-1)]
    yield "diamond",4,(1,3),[(i,(i+1)%4,Q(1)) for i in range(4)]
    for n,pair in ((14,(1,3)),(30,(1,5))):
        lines = network(n)[2]
        edges = [(int(i)-1,int(j)-1,1/(x*(a or Q(1)))) for i,j,_,x,_,a in lines]
        base = [(i,j,k) for i,j,k in edges if (i,j)!=pair]
        require(len(base)==len(edges)-1, "critical branch missing")
        yield f"IEEE{n}",n,pair,base


def lap(n,edges,exact):
    A = [[Q(0)]*n for _ in range(n)] if exact else np.zeros((n,n))
    for i,j,w in edges:
        A[i][i] += w
        A[j][j] += w
        A[i][j] -= w
        A[j][i] -= w
    return [r[1:] for r in A[1:]] if exact else A[1:,1:]


def positive_network(n,pair,base,t):
    # Endpoint phases +phi, -phi, others zero. phi = 2 atan(t).
    c = (1-t*t)/(1+t*t)
    w = [(i,j,k*c if i in pair or j in pair else k) for i,j,k in base]
    A = lap(n,w,True)
    b = [Q(int(i==pair[0])-int(i==pair[1])) for i in range(1,n)]
    # R = b^T A^-1 b via exact elimination of the bordered block.
    aug = [r+[x] for r,x in zip(A,b)]+[b+[Q(0)]]
    for i in range(n-1):
        require(aug[i][i]>0, "base not connected")
        for j in range(i+1,n):
            if aug[j][i]:
                ratio = aug[j][i]/aug[i][i]
                for k in range(i+1,n):
                    aug[j][k] -= ratio*aug[i][k]
    return w,-1/aug[-1][-1],2*c*c-1


def verify(A,B,truth,ref):
    """Use an exact Weyl test for the physical sign. If ambiguous, return
    to the input model. Also bound a sufficient (not necessarily minimal) shift.
    """
    store = rational(B)
    ins = inertia(store)
    stored = 0 if ins[1] else (-1)**ins[0]
    radius = frob_radius(A,store)
    if pd(store,-radius):
        verdict = "positive"
    elif not pd(store,radius):
        verdict = "nonpositive"
    else:
        verdict = "unresolved"
    require(verdict=="unresolved" or (verdict=="positive")==(truth==1), "bad Weyl call")
    shift = Q(0)
    if verdict!="positive":
        # A + aI >= B + (a-rho)I. Double a until this bound is PD.
        shift = max(2*radius,Q(1,2**80))
        for _ in range(96):
            if pd(store,shift-radius):
                break
            shift *= 2
        else:
            raise ValueError("shift search exhausted")
        require(pd(A,shift), "invalid sufficient shift")
    shifted = B + float(shift)*np.eye(len(B))
    _,_,_,info,_ = sym_solvers(shifted)
    return dict(stored_inertia=ins,stored_sign=stored,model_inertia=ref,shift_float_info=info,
                radius=str(radius),shift=str(shift),weyl=verdict)


def outcomes(B,orders):
    results = []
    for p in orders:
        M = B[np.ix_(p,p)]
        e,_,_,info,d = sym_solvers(M)
        results.append(dict(eig=float(e[0]),evd=sign(e[0]),potrf=info==0,info=info,det=d))
    return results


def stats(rows):
    pairs = [(r,v) for r in rows for v in r["orders"]]
    def counts(fn):
        bars = [abs(Q(r["delta"])) for r,v in pairs if fn(r,v)]
        return dict(count=len(bars),max_abs_delta=str(max(bars)) if bars else None)
    out = dict(n=len(pairs),model_positive=sum(r["truth"]==1 for r,v in pairs),
               model_negative=sum(r["truth"]==-1 for r,v in pairs))
    out["cases"] = len(rows)
    for k in ("positive","nonpositive","unresolved"):
        out["weyl_"+k] = sum(r["weyl"]==k for r in rows)
    out["float_shift_rejections"] = sum(r["shift_float_info"]!=0 for r in rows)
    out["max_shift"] = str(max(Q(r["shift"]) for r in rows))
    out["max_radius"] = str(max(Q(r["radius"]) for r in rows))
    out["assembly"] = counts(lambda r,v:r["truth"]!=r["stored_sign"])
    out["disagree"] = counts(lambda r,v:(v["evd"]>0)!=v["potrf"])
    out["slogdet_zero"] = counts(lambda r,v:v["det"]==0)
    for key in ("potrf","evd","det"):
        def positive(v):
            return v[key]>0
        out[key] = dict(
            false_PD_indefinite=counts(lambda r,v:positive(v) and r["truth"]<0),
            false_PD_singular=counts(lambda r,v:positive(v) and r["truth"]==0),
            false_rejection=counts(lambda r,v:not positive(v) and r["truth"]>0),
            wrong_PD=counts(lambda r,v:positive(v)!=(r["truth"]>0)),
            wrong_stored_PD=counts(lambda r,v:positive(v)!=(r["stored_inertia"][2]==r["size"])),
            false_PD_stored_indefinite=counts(lambda r,v:positive(v) and r["stored_inertia"][0]>0),
            false_rejection_stored=counts(lambda r,v:not positive(v) and r["stored_inertia"][2]==r["size"]),
            wrong_despite_decisive_weyl=counts(lambda r,v:positive(v)!=(r["truth"]>0) and r["weyl"]!="unresolved"))
        if key!="potrf":
            out[key]["strict_flip"] = counts(lambda r,v:v[key]*r["truth"]<0)
            out[key]["sign_error"] = counts(lambda r,v:v[key]!=r["truth"])
    return out


def discriminant():
    """Two grounded buses, one positive line and positive shunts to ground.
    Compare eigenspaces via squared overlaps, invariant under sign changes.
    """
    rows = []
    for label,c,d in (("oblique",Q(7,25),Q(24,25)),("diagonal",Q(1),Q(0))):
        for t in [Q(0)]+[Q(k,2**p) for p in (30,46,48,49,50,51,52,53,54,55,60,80) for k in (-1,1)]:
            A = [[1+t*c,-abs(t)*d],[-abs(t)*d,1-t*c]]
            def disc(A):
                return (A[0][0]-A[1][1])**2+4*A[0][1]**2
            require(disc(A)==4*t*t and pd(A),"discriminant identity")
            B = np.array(A,float)
            e,V,_,info,_ = sym_solvers(B)
            v = [Q(float(x)) for x in V[:,0]]
            # P_min = (I - (A-I)/|t|)/2.
            ov = None
            if t:
                q = (sum(v[i]*v[j]*(A[i][j]-int(i==j)) for i in (0,1) for j in (0,1))
                     / (abs(t)*sum(x*x for x in v)))
                ov = (1-q)/2
            rows.append(dict(path=label,t=str(t),disc=str(disc(A)),stored_disc=str(disc(rational(B))),
                             tie=bool(e[0]==e[1]),overlap2=None if ov is None else str(ov),
                             wrong_mode=bool(ov is not None and ov<Q(1,2)),
                             lost_PD=bool(e[0]<=0 or info)))
    # A simple zero is not a crossing. Shifting a repeated pair away
    # from zero leaves the discriminant invariant.
    diagnostics = []
    for x,y in ((0,2),(1,1),(0,0),(1,3)):
        A = [[Q(x),Q(0)],[Q(0),Q(y)]]
        diagnostics.append(dict(eigenvalues=[x,y],det=x*y,disc=str(disc(A)),inertia=inertia(A)))
    return dict(controls=diagnostics,rows=rows,n_distinct=sum(r["t"]!="0" for r in rows),
                lost_PD=sum(r["lost_PD"] for r in rows),
                ties_distinct=sum(r["tie"] and r["t"]!="0" for r in rows),
                wrong_mode=sum(r["wrong_mode"] for r in rows),
                wrong_resolved=sum(r["wrong_mode"] and not r["tie"] for r in rows))


def experiment():
    rows,settings = [],{}
    offsets = [Q(0)]+[Q(k,2**p) for p in (10,30,40,44,46,*range(48,59),60,64,80) for k in (-1,1)]
    for name,n,pair,base in graphs():
        w,g,cos2 = positive_network(n,pair,base,Q(1,2))
        K0 = -g/cos2
        orders = [np.arange(n-1),np.arange(n-2,-1,-1),np.random.default_rng(770+n).permutation(n-1)]
        settings[name] = dict(edge=[i+1 for i in pair],K0=str(K0),conductance=str(g),
                              permutations=[p.tolist() for p in orders])
        for path in (["coupling","phase"] if n<=6 else ["coupling"]):
            for delta in offsets:
                t = Q(1,2)+(delta if path=="phase" else 0)
                K = K0*(1+delta) if path=="coupling" else K0
                weights,G,c2 = (w,g,cos2) if path=="coupling" else positive_network(n,pair,base,t)
                phi = 2*np.arctan(float(t))
                theta = np.zeros(n)
                theta[pair[0]],theta[pair[1]] = phi,-phi
                fw = [(i,j,float(k)*np.cos(theta[i]-theta[j])) for i,j,k in base]
                for null in (False,True):
                    # A null with both endpoints at +phi and coupling |K*cos(2phi)|
                    # leaves every other weight unchanged. Match absolute weights
                    # even in the production route, then re-equilibrate torques.
                    wt = K*c2*(-1 if null else 1)
                    wf = float(K)*np.cos(2*phi)*(-1 if null else 1)
                    truth = sign(G+wt)
                    A = lap(n,weights+[(*pair,wt)],True)
                    ref = inertia(A)
                    require(ref==(int(truth<0),int(truth==0),n-1-int(truth<=0)), "rank-one criterion")
                    for route,B in (("trig",lap(n,fw+[(*pair,wf)],False)),("cast",np.array(A,float))):
                        checks = verify(A,B,truth,ref)
                        rows.append(dict(graph=name,path=path,delta=str(delta),null=null,route=route,
                                         truth=truth,margin=str(G+wt),orders=outcomes(B,orders),
                                         size=n-1,**checks))
    cuts = {}
    for route in ("trig","cast"):
        subset = [r for r in rows if r["route"]==route]
        cases = [r for r in subset if not r["null"] and r["truth"]]
        cuts[route] = dict(nonsingular=stats(cases),null=stats([r for r in subset if r["null"]]),
                           boundary=stats([r for r in subset if not r["truth"]]),
                           by_graph={g:stats([r for r in cases if r["graph"]==g]) for g in settings},
                           by_path={p:stats([r for r in cases if r["path"]==p]) for p in ("phase","coupling")})
    return dict(graphs=settings,summaries=cuts,probes=rows,discriminant=discriminant())


if __name__ == "__main__":
    dump(experiment())

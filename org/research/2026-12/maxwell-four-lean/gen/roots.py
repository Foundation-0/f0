# Usage: python3 roots.py   (needs mpmath)
# Fresh reproduction: the 11 balance points of the short four-charge certificate, by Newton in 60-digit arithmetic.
import mpmath as mp, json
mp.mp.dps = 60
Q = [mp.mpf(s) for s in ["0.26712","0.28010","1","0.26274"]]
A = [[mp.mpf(s) for s in row] for row in [["-0.35180","-0.27373","-0.20165"],["-0.05642","0.44608","-0.21436"],["-0.00274","0.00705","0.84585"],["0.40862","-0.17404","-0.19749"]]]
def F(x):
    f=[mp.mpf(0)]*3
    for q,a in zip(Q,A):
        d=[x[k]-a[k] for k in range(3)]; r=mp.sqrt(sum(t*t for t in d))
        for k in range(3): f[k]+=q*d[k]/r**3
    return f
def H(x):
    h=mp.zeros(3)
    for q,a in zip(Q,A):
        d=[x[k]-a[k] for k in range(3)]; r=mp.sqrt(sum(t*t for t in d))
        for k in range(3):
            for l in range(3):
                h[k,l]+=q*((1 if k==l else 0)/r**3-3*d[k]*d[l]/r**5)
    return h
starts=[(-0.00021,0.00022,0.00155),(-0.00540,0.00212,-0.00514),(0.00014,-0.00055,-0.00251),(0.00583,-0.00243,0.00455),(0.00041,-0.00328,-0.00342),(0.01945,-0.00805,0.01529),(0.00395,0.00287,-0.00454),(-0.01747,-0.01312,0.01561),(-0.00487,-0.00360,0.00427),(-0.00307,0.02304,0.01606),(-0.00088,0.00615,0.00431)]
out=[]
for s in starts:
    x=mp.matrix(s)
    for it in range(60):
        f=mp.matrix(F(x)); dx=mp.lu_solve(H(x),-f); x=x+dx
        if mp.norm(dx)<mp.mpf(10)**-50: break
    h=H(x); ev=sorted(mp.eigsy(h,eigvals_only=True))
    # field is E ~ grad(-V)... index of V: number of negative eigenvalues of Hess V = -(dF)
    negV=sum(1 for e in ev if -e<0)
    out.append([mp.nstr(t,30) for t in x])
    print([mp.nstr(t,12) for t in x], "start-dist", mp.nstr(mp.norm(x-mp.matrix(s)),3), "eig(dF)", [mp.nstr(e,4) for e in ev], "indexV", negV, "|F|", mp.nstr(mp.norm(mp.matrix(F(x))),3))
import os
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "roots11.json"),"w"), indent=1)

"""Shared CPU-only settings and exact symmetric-matrix diagnostics."""
import json
import os
import resource
import sys
from fractions import Fraction as Q
from math import lcm, isqrt


def require(test, message):
    if not test:
        raise ValueError(message)


require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
require(os.getenv("CUDA_VISIBLE_DEVICES") == "" and os.getenv("PYTHONDONTWRITEBYTECODE") == "1",
        "set CUDA_VISIBLE_DEVICES='' and PYTHONDONTWRITEBYTECODE=1")
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS",
            "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import scipy.linalg as la
from mpmath import mp

mp.dps = 112
U = 2.0**-53
require(np.finfo(np.float64).eps == 2*U, "expected binary64")


def dump(d):
    print(json.dumps(d, allow_nan=False, sort_keys=True, separators=(",", ":")))
    require(resource.getrusage(0).ru_maxrss*1024 < 280000000, "RSS budget")


def m(q):
    if isinstance(q, Q):
        return mp.mpf(q.numerator)/q.denominator
    return mp.mpf(q)


def s(x, digits=22):
    return mp.nstr(x, digits)


def sign(x):
    return int(x > 0) - int(x < 0)


def rational(A):
    return [[Q(float(v)) for v in row] for row in A]


def inertia(A, shift=Q(0)):
    """Return (negative, zero, positive) exactly over Q by symmetric Bareiss.
    Pivots are ratios of successive leading minors. A zero diagonal after
    permutation exhaustion uses a congruence e_i <- e_i + e_j or a zero block.
    """
    n = len(A)
    den = lcm(shift.denominator, *(x.denominator for r in A for x in r))
    a = [[x.numerator*(den//x.denominator) for x in r] for r in A]
    for i in range(n):
        a[i][i] += shift.numerator*(den//shift.denominator)
    neg, prev = 0, 1
    for k in range(n):
        if not a[k][k]:
            j = next((i for i in range(k+1, n) if a[i][i]), None)
            if j is None:
                edge = next(((i,j) for i in range(k,n) for j in range(i+1,n) if a[i][j]), None)
                if edge is None:
                    return neg, n-k, k-neg
                j, v = edge
                a[j][j] = 2*a[j][v]
                for i in range(k,n):
                    if i != j:
                        a[i][j] = a[j][i] = a[i][j]+a[i][v]
            a[j], a[k] = a[k], a[j]
            for r in a:
                r[j], r[k] = r[k], r[j]
        p = a[k][k]
        neg += int((p < 0) != (prev < 0))
        for i in range(k+1, n):
            ai, ak = a[i], a[k]
            for j in range(i, n):
                num = p*ai[j] - ai[k]*ak[j]
                if not num:
                    ai[j] = a[j][i] = 0
                else:
                    z, rem = divmod(num, prev)
                    require(not rem, "inexact Bareiss division")
                    ai[j] = a[j][i] = z
        prev = p
    return neg, 0, n-neg


def pd(A, shift=Q(0)):
    return inertia(A, shift)[2] == len(A)


def frob_radius(A, B):
    """Upward dyadic bound on ||A-B||_F with >= 48 significant bits."""
    r2 = sum(((x-y)**2 for a,b in zip(A,B) for x,y in zip(a,b)), Q(0))
    if not r2:
        return Q(0)
    scale = 2**max(0, 50+(r2.denominator.bit_length()-r2.numerator.bit_length())//2)
    r = Q(1+isqrt((r2.numerator*scale**2)//r2.denominator), scale)
    require(r*r >= r2, "radius rounded inward")
    return r


def sym_solvers(A):
    require(np.array_equal(A, A.T), "asymmetric input")
    vals, vec = la.eigh(A, lower=True, driver="evd", check_finite=True)
    L, info = la.lapack.dpotrf(A, lower=1)
    require(info >= 0, "dpotrf argument")
    d = int(np.linalg.slogdet(A)[0])
    return vals, vec, L, info, d

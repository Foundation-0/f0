#!/usr/bin/env python3
"""Exact checks for the why-peel of the binary64 stability-sign study.

Standard library only. Every number is a Fraction or an int unless a step
deliberately uses binary64 hardware arithmetic, which is then compared with an
exact value. Writes a deterministic JSON certificate.

  python3 -I -B verify_peel.py --write    # build the certificate
  python3 -I -B verify_peel.py            # rebuild, compare byte for byte

--cert NAME selects a certificate file name beside the script (default
PEEL_CERT.json).

An optional --results PATH points to the recorded RESULTS.json of the study.
By default the script looks for results/RESULTS.json, then RESULTS.json, next
to itself. Only the numerical payload (exp1, exp2, exp3) is read.
"""
import argparse
import hashlib
import json
import os
import random
import sys
from fractions import Fraction as Q
from math import isqrt

HERE = os.path.dirname(os.path.abspath(__file__))
CERT_NAME = "PEEL_CERT.json"
U = Q(1, 2 ** 53)
CHECKS = []


def need(cond, label):
    """Record a check; stop with a nonzero exit if it fails."""
    if not cond:
        sys.stderr.write("FAIL: %s\n" % label)
        raise SystemExit(1)
    CHECKS.append(label)


# ---------------------------------------------------------------- binary64 --

def floor_log2(a):
    """e with 2**e <= a < 2**(e+1), for a positive Fraction."""
    n, d = a.numerator, a.denominator
    e = n.bit_length() - d.bit_length()
    below = n < (d << e) if e >= 0 else (n << -e) < d
    return e - 1 if below else e


def pow2(e):
    return Q(2) ** e


def rne(x):
    """Round a rational to binary64, nearest with ties to even (with subnormals)."""
    x = Q(x)
    if x == 0:
        return Q(0)
    s = -1 if x < 0 else 1
    a = abs(x)
    q = max(floor_log2(a), -1022) - 52
    n, d = a.numerator, a.denominator
    num, den = (n, d << q) if q >= 0 else (n << -q, d)
    m, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and m & 1):
        m += 1
    out = Q(m) * pow2(q)
    need_overflow = out < pow2(1024)
    if not need_overflow:
        sys.stderr.write("FAIL: overflow in rne\n")
        raise SystemExit(1)
    return s * out


def gap_up(c):
    """Distance from a positive binary64 value c to the next float above."""
    return pow2(max(floor_log2(c), -1022) - 52)


def gap_down(c):
    """Distance from a positive binary64 value c to the next float below."""
    e = floor_log2(c)
    if c == pow2(e) and e > -1022:
        return pow2(e - 53)
    return pow2(max(e, -1022) - 52)


def significand_even(c):
    """Parity of the integer significand of a positive binary64 value."""
    m = c / pow2(max(floor_log2(c), -1022) - 52)
    return m.denominator == 1 and m.numerator % 2 == 0


def check_rounding_oracle(rng):
    """The integer rounding agrees with CPython's correctly rounded int division."""
    cases = 0
    for _ in range(4000):
        n = rng.randrange(1, 2 ** rng.randrange(1, 200))
        d = rng.randrange(1, 2 ** rng.randrange(1, 200))
        x = Q(n, d) * (1 if rng.random() < 0.5 else -1)
        if abs(x) >= pow2(1023):
            continue
        need(rne(x) == Q(float(x)), "rne matches float() on random rational %d" % cases)
        cases += 1
    ties = 0
    for e in (-1074, -1060, -30, 0, 12, 40):
        base = pow2(e)
        for k in range(1, 40):
            c = rne(base * (1 + Q(k, 64)))
            mid = c + gap_up(c) / 2
            need(rne(mid) == Q(float(mid)), "tie rounding at 2^%d step %d" % (e, k))
            ties += 1
    return {"random_rationals": cases, "exact_ties": ties}


# --------------------------------------------------------- exact inertia --

def inertia_congruence(M):
    """(n_minus, n_zero, n_plus) by symmetric Gaussian congruence over Q."""
    n = len(M)
    A = [list(map(Q, row)) for row in M]
    live = list(range(n))
    neg = zero = pos = 0
    while live:
        k = next((i for i in live if A[i][i] != 0), None)
        if k is None:
            pair = next(((i, j) for i in live for j in live
                         if i < j and A[i][j] != 0), None)
            if pair is None:
                zero += len(live)
                break
            i, j = pair
            for c in live:
                A[i][c] += A[j][c]
            for r in live:
                A[r][i] += A[r][j]
            k = i
        p = A[k][k]
        if p > 0:
            pos += 1
        else:
            neg += 1
        live.remove(k)
        for i in live:
            f = A[i][k] / p
            if f:
                rowk = A[k]
                rowi = A[i]
                for j in live:
                    rowi[j] -= f * rowk[j]
    return (neg, zero, pos)


def charpoly(M):
    """Coefficients [1, c1, ..., cn] of det(xI - M) by Faddeev-LeVerrier over Q."""
    n = len(M)
    A = [list(map(Q, row)) for row in M]
    coeffs = [Q(1)]
    Mk = [[Q(0)] * n for _ in range(n)]
    for k in range(1, n + 1):
        for i in range(n):
            Mk[i][i] += coeffs[-1]
        AM = [[sum(A[i][t] * Mk[t][j] for t in range(n)) for j in range(n)]
              for i in range(n)]
        c = -sum(AM[i][i] for i in range(n)) / k
        coeffs.append(c)
        Mk = AM
    return coeffs


def sign_changes(seq):
    s = [x for x in seq if x != 0]
    return sum(1 for a, b in zip(s, s[1:]) if (a > 0) != (b > 0))


def inertia_descartes(M):
    """Inertia from the real-rooted characteristic polynomial (Descartes is exact)."""
    c = charpoly(M)
    n = len(c) - 1
    nz = 0
    while nz < n and c[n - nz] == 0:
        nz += 1
    core = c[: n + 1 - nz]
    deg = len(core) - 1
    pos = sign_changes(core)
    negc = [core[i] * (-1 if (deg - i) % 2 else 1) for i in range(deg + 1)]
    neg = sign_changes(negc)
    return (neg, nz, pos)


def inertia(M):
    a = inertia_congruence(M)
    b = inertia_descartes(M)
    need(a == b, "two exact inertia methods agree, n=%d" % len(M))
    return a


def matmul(A, B):
    return [[sum(A[i][t] * B[t][j] for t in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]


def transpose(A):
    return [list(r) for r in zip(*A)]


def eye(n, s=1):
    return [[Q(s) if i == j else Q(0) for j in range(n)] for i in range(n)]


def add(A, B, s=1):
    return [[A[i][j] + s * B[i][j] for j in range(len(A))] for i in range(len(A))]


def givens(n, i, j, t):
    """Rational rotation with cos=(1-t^2)/(1+t^2), sin=2t/(1+t^2)."""
    c = (1 - t * t) / (1 + t * t)
    s = 2 * t / (1 + t * t)
    G = eye(n)
    G[i][i] = c
    G[j][j] = c
    G[i][j] = -s
    G[j][i] = s
    return G


def rational_orthogonal(n, rng):
    Qm = eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            t = Q(rng.randrange(1, 40), rng.randrange(1, 40))
            Qm = matmul(Qm, givens(n, i, j, t))
    return Qm


def is_pd(M):
    neg, zero, _ = inertia(M)
    return neg == 0 and zero == 0


# ------------------------------------------------------ storage boundary --

def storage_boundary(rng, results):
    """Block [[a+d, a-d], [a-d, a+d]] loses PD on storage iff both entries round to a."""
    def collapsed(a, d):
        x, y = rne(a + d), rne(a - d)
        return x <= y

    def predicted(a):
        e = floor_log2(a)
        if a == pow2(e):
            return pow2(e - 54), True
        return pow2(e - 53), significand_even(a)

    values = [Q(1), pow2(-30), pow2(20), Q(3), Q(5, 4), 1 + pow2(-52), 1 + pow2(-51),
              2 - pow2(-52), Q(4500), Q(6000), Q(7, 8), Q(100), Q(4096)]
    for _ in range(60):
        m = rng.randrange(2 ** 52, 2 ** 53)
        values.append(Q(m) * pow2(rng.randrange(-80, 40) - 52))
    kappas = []
    for a in values:
        d_star, inclusive = predicted(a)
        need(a == rne(a), "test value is binary64")
        need(collapsed(a, d_star * (1 - pow2(-70))), "collapse just below d* at a=%s" % a)
        need(not collapsed(a, d_star * (1 + pow2(-70))), "no collapse just above d* at a=%s" % a)
        need(collapsed(a, d_star) == inclusive, "tie parity at d* for a=%s" % a)
        kappa = a / d_star
        need(pow2(53) < kappa <= pow2(54), "kappa* in (2^53, 2^54] for a=%s" % a)
        need((kappa == pow2(54)) == (a == pow2(floor_log2(a))),
             "kappa* = 2^54 exactly at powers of two, a=%s" % a)
        kappas.append(kappa)
    # The study block, with the third variance 1/100, through exact inertia.
    for d, lost in ((pow2(-54), True), (pow2(-54) + pow2(-120), False),
                    (pow2(-54) - pow2(-120), True), (pow2(-53), False)):
        S = [[rne(1 + d), rne(1 - d), Q(0)], [rne(1 - d), rne(1 + d), Q(0)],
             [Q(0), Q(0), rne(Q(1, 100))]]
        need((not is_pd(S)) == lost, "study 45-degree block at d=%s" % d)
        need(inertia([[1 + d, 1 - d, 0], [1 - d, 1 + d, 0], [0, 0, Q(1, 100)]]) == (0, 0, 3),
             "exact block is PD at d=%s" % d)
    out = {"values_tested": len(values),
           "kappa_star_min_log2_gt": 53, "kappa_star_max": str(max(kappas)),
           "kappa_star_formula": "2^54 if a is a power of two, else (a/2^floor(log2 a))*2^53"}
    if results is not None:
        cells = results["exp3_orbital_lapack"]["cells"]
        need(cells["kappa_boundary"] == 2 ** 54, "recorded kappa boundary is 2^54")
        need(Q(cells["component_half_ulp"]) == pow2(-41), "recorded half ulp is 2^-41")
    return out


# --------------------------------------------- subtraction collapse angle --

def sqrt_bracket(S, bits=420):
    """lo <= sqrt(S) <= hi for a nonnegative Fraction S."""
    N = 2 ** bits
    r = isqrt((S.numerator * N * N) // S.denominator)
    return Q(r, N), Q(r + 1, N)


def component_threshold(c0, n0, bits=420):
    """Smallest t>0 where c(t)=((1-t^2)c0+2t n0)/(1+t^2) reaches the rounding midpoint.

    Returns (t_lo, t_hi, g) with the root bracketed and g the float gap crossed.
    Valid for c0>0, n0 != 0.
    """
    s = 1 if n0 > 0 else -1
    g = gap_up(c0) if s > 0 else gap_down(c0)
    A = 2 * s * c0 + g / 2
    B = 2 * abs(n0)
    C = g / 2
    D = B * B - 4 * A * C
    need(D > 0, "real threshold root")
    lo, hi = sqrt_bracket(D, bits)
    # t = 2C / (B + sqrt(D)), monotone decreasing in sqrt(D)
    return 2 * C / (B + hi), 2 * C / (B + lo), g


def rotate(c0, n0, t):
    return ((1 - t * t) * c0 + 2 * t * n0) / (1 + t * t)


def atan_bracket(t_lo, t_hi):
    return t_lo - t_lo ** 3 / 3, t_hi


def collapse_angle(results):
    vx, vy = Q(4500), Q(6000)
    nx, ny = Q(-6000), Q(4500)
    h = pow2(-41)
    tx_lo, tx_hi, gx = component_threshold(vx, nx)
    ty_lo, ty_hi, gy = component_threshold(vy, ny)
    need(gx == pow2(-40) and gy == pow2(-40), "both components have gap 2^-40")
    # Same quadratic as the study: (9000-h)t^2 + 12000 t - h = 0.
    f = lambda t: (9000 - h) * t * t + 12000 * t - h
    need(f(tx_lo) < 0 < f(tx_hi), "study quadratic changes sign on the bracket")
    need(tx_hi - tx_lo < pow2(-380), "root bracket narrower than 2^-380")
    need(tx_hi < ty_lo, "first component binds before the second")
    # Rounding on either side of the root.
    need(rne(rotate(vx, nx, tx_lo)) == vx and rne(rotate(vy, ny, tx_lo)) == vy,
         "both components round back below the root")
    need(rne(rotate(vx, nx, tx_hi)) == vx - pow2(-40), "first component moves above the root")
    need(rne(rotate(vy, ny, tx_hi)) == vy, "second component still rounds back above it")
    need(significand_even(vx) and rne(vx - h) == vx, "the tie at the root rounds back")
    a_lo, a_hi = atan_bracket(tx_lo, tx_hi)
    phi_lo, phi_hi = 2 * a_lo, 2 * a_hi
    need(rne(phi_lo) == rne(phi_hi) == Q(7.5791225147744018e-17),
         "angle rounds to 7.5791225147744018e-17")
    first_order = h / 6000
    need(first_order == U * Q(4096, 6000), "first-order angle is u*4096/6000")
    rel = abs(phi_lo - first_order) / first_order
    need(rel < pow2(-50), "exact angle within 2^-50 of first order")
    need(pow2(-54) < phi_lo < phi_hi < pow2(-53), "angle lies in (2^-54, 2^-53)")
    if results is not None:
        rec = Q(results["exp3_orbital_lapack"]["cells"]["angle_boundary_rad"])
        need(phi_lo - Q(1, 10 ** 85) < rec < phi_hi + Q(1, 10 ** 85),
             "recorded angle agrees to 85 decimals")
    # Generalisation: the direction is lost iff t <= min over components.
    sweep = []
    for p, q in ((4500, 6000), (6000, 4500), (4096, 3072), (3072, 4096), (7000, 2000),
                 (5, 12), (1, 1), (8191, 1), (2 ** 30, 3), (12345, 54321)):
        c = (Q(p), Q(q))
        nvec = (Q(-q), Q(p))
        th = [component_threshold(ci, ni) for ci, ni in zip(c, nvec)]
        k = min(range(2), key=lambda i: th[i][1])
        other = 1 - k
        need(th[k][1] < th[other][0], "distinct binding component for (%d,%d)" % (p, q))
        lo, hi = th[k][0], th[k][1]
        need(all(rne(rotate(ci, ni, lo)) == ci for ci, ni in zip(c, nvec)),
             "direction lost just below the threshold for (%d,%d)" % (p, q))
        need(any(rne(rotate(ci, ni, hi)) != ci for ci, ni in zip(c, nvec)),
             "direction survives just above the threshold for (%d,%d)" % (p, q))
        fo = min(th[i][2] / (2 * 2 * abs(nvec[i])) for i in range(2))
        rel = abs(lo - fo) / fo
        need(rel < pow2(-20), "first-order t* = min g_i/(4|n_i|) for (%d,%d)" % (p, q))
        sweep.append({"v": [p, q], "binding_component": k,
                      "gap_direction": "down" if nvec[k] < 0 else "up",
                      "angle_float": repr(float(2 * lo))})
    return {"angle_float": repr(float(phi_lo)),
            "angle_formula": "phi* = min_i g_i / (2 |n_i|) to relative O(phi*), g_i the float gap in the direction of motion",
            "study_angle_first_order": "2^-41/6000 = u*4096/6000",
            "log2_angle_x1e6": int(round(1e6 * __import__("math").log2(float(phi_lo)))),
            "sweep": sweep}


# ------------------------------------------- congruence versus shift --

def grounded_laplacian(n, edges, weights):
    L = [[Q(0)] * n for _ in range(n)]
    for (i, j), w in zip(edges, weights):
        L[i][i] += w
        L[j][j] += w
        L[i][j] -= w
        L[j][i] -= w
    return [row[1:] for row in L[1:]]


def solve(A, b):
    n = len(A)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for k in range(n):
        p = next(i for i in range(k, n) if M[i][k] != 0)
        M[k], M[p] = M[p], M[k]
        for i in range(n):
            if i != k and M[i][k] != 0:
                f = M[i][k] / M[k][k]
                M[i] = [x - f * y for x, y in zip(M[i], M[k])]
    return [M[i][n] / M[i][i] for i in range(n)]


def graphs():
    out = {}
    for n in (4, 6, 8, 10):
        edges = [(i, (i + 1) % n) for i in range(n)]
        out["ring%d" % n] = (n, edges, (1, 2))
    for r in (3, 4):
        idx = lambda a, b: a * r + b
        edges = [(idx(a, b), idx(a, b + 1)) for a in range(r) for b in range(r - 1)]
        edges += [(idx(a, b), idx(a + 1, b)) for a in range(r - 1) for b in range(r)]
        out["mesh%dx%d" % (r, r)] = (r * r, edges, (idx(1, 1), idx(1, 2)))
    return out


def congruence_vs_shift(rng):
    stats = {"covariance_matrices": 0, "congruences": 0, "shift_flips": 0,
             "shift_pairs_indistinguishable": 0, "swing_cases": 0, "swing_shift_flips": 0}
    shifts = [pow2(-80), pow2(-60), pow2(-40), pow2(-20), Q(1)]
    spectra = []
    for d in (3, 4, 5):
        base = [Q(1), Q(2), Q(5, 3), Q(7), Q(11, 2)][:d]
        for low in (pow2(-70), Q(0), -pow2(-70), -pow2(-50), pow2(-50), Q(-1, 3)):
            spectra.append(base[:-1] + [low])
        spectra.append(base[:-2] + [-pow2(-60), -pow2(-61)])
    by_shift = {}
    for D in spectra:
        d = len(D)
        Qm = rational_orthogonal(d, rng)
        need(matmul(transpose(Qm), Qm) == eye(d), "rational Givens product is exactly orthogonal")
        Dm = [[D[i] if i == j else Q(0) for j in range(d)] for i in range(d)]
        S = matmul(matmul(Qm, Dm), transpose(Qm))
        truth = (sum(1 for x in D if x < 0), sum(1 for x in D if x == 0), sum(1 for x in D if x > 0))
        need(inertia(S) == truth, "exact inertia equals the planted spectrum")
        stats["covariance_matrices"] += 1
        for _ in range(3):
            P = eye(d)
            for i in range(d):
                for j in range(i):
                    P[i][j] = Q(rng.randrange(-9, 10), rng.randrange(1, 9))
                P[i][i] = Q(rng.choice([-1, 1]) * rng.randrange(1, 9), rng.randrange(1, 9))
            perm = list(range(d))
            rng.shuffle(perm)
            P = [P[k] for k in perm]
            need(inertia(matmul(matmul(transpose(P), S), P)) == truth,
                 "Sylvester: congruence preserves inertia")
            stats["congruences"] += 1
        lam = min(D)
        for a in shifts:
            In = inertia(add(S, eye(d, a)))
            pd_shift = In[0] == 0 and In[1] == 0
            need(pd_shift == (a > -lam), "H+aI is PD iff a > -lambda_min")
            if pd_shift and lam <= 0:
                stats["shift_flips"] += 1
                need(a >= -lam, "a flipping shift is at least the distance to the boundary")
            by_shift.setdefault((d, a), {}).setdefault(In, set()).add(lam > 0)
    for groups in by_shift.values():
        for verdicts in groups.values():
            if len(verdicts) == 2:
                stats["shift_pairs_indistinguishable"] += 1
    need(stats["shift_pairs_indistinguishable"] > 0,
         "some shifted inertia is shared by a PD and a non-PD original")
    # Swing Hessians H = A + w b b^T on rings and meshes.
    swing = {}
    flips = set()
    for name, (n, edges, crit) in sorted(graphs().items()):
        rest = [e for e in edges if set(e) != set(crit)]
        need(len(rest) == len(edges) - 1, "distinguished edge exists in %s" % name)
        A = grounded_laplacian(n, rest, [Q(1)] * len(rest))
        b = [Q(0)] * (n - 1)
        if crit[0]:
            b[crit[0] - 1] += 1
        if crit[1]:
            b[crit[1] - 1] -= 1
        x = solve(A, b)
        G = 1 / sum(bi * xi for bi, xi in zip(b, x))
        rows = []
        for eps in (Q(0), pow2(-10), -pow2(-10), pow2(-50), -pow2(-50), pow2(-100), -pow2(-100)):
            w = -G + eps
            H = [[A[i][j] + w * b[i] * b[j] for j in range(n - 1)] for i in range(n - 1)]
            In = inertia(H)
            sgn = (G + w > 0) - (G + w < 0)
            expect = {1: (0, 0, n - 1), 0: (0, 1, n - 2), -1: (1, 0, n - 2)}[sgn]
            need(In == expect, "sign lambda_min = sign(G+w) on %s at eps=%s" % (name, eps))
            perm = list(range(n - 1))
            rng.shuffle(perm)
            Hp = [[H[perm[i]][perm[j]] for j in range(n - 1)] for i in range(n - 1)]
            need(inertia(Hp) == In, "bus reordering preserves inertia on %s" % name)
            Hs = add(H, eye(n - 1, pow2(-40)))
            if is_pd(Hs) and sgn <= 0:
                stats["swing_shift_flips"] += 1
                flips.add((name, str(eps)))
            stats["swing_cases"] += 1
            rows.append(sgn)
        swing[name] = {"conductance": str(G), "signs": rows}
    small = {str(Q(0)), str(-pow2(-50)), str(-pow2(-100))}
    need(flips == {(g, e) for g in swing for e in small},
         "shift 2^-40 turns eps in {0, -2^-50, -2^-100} into PD, never eps=-2^-10")
    return stats, swing


def factor_squaring():
    """Gram storage loses PD at kappa=2^54, the retained factor never does."""
    first_singular = None
    for k in range(1, 81):
        s = pow2(-k)
        S = [[1 + s * s, 1 - s * s], [1 - s * s, 1 + s * s]]
        Sf = [[rne(v) for v in row] for row in S]
        F = [[Q(1), s], [Q(1), -s]]
        need(all(rne(v) == v for row in F for v in row), "dyadic factor stored exactly k=%d" % k)
        lost = Sf[0][0] * Sf[1][1] - Sf[0][1] ** 2 <= 0
        need(lost == (k >= 27), "Gram storage singular iff kappa = 2^(2k) >= 2^54, k=%d" % k)
        if lost and first_singular is None:
            first_singular = k
    for k in range(1, 1074, 7):
        s = Q(1, 3) * pow2(-k)
        fs = rne(s)
        need(fs > 0 and -2 * fs < 0, "rounded factor keeps det sign, s=1/(3*2^%d)" % k)
    need(rne(pow2(-1075)) == 0 and rne(pow2(-1075) * (1 + pow2(-60))) == pow2(-1074),
         "sign is lost only by underflow below 2^-1075")
    # Quadratic form through the factor in binary64 hardware arithmetic,
    # with a non-dyadic s so that the factor itself is rounded.
    worst_factor = Q(0)
    gram_errors = {}
    x1, x2 = 1.0, 1.0 - 2.0 ** -20
    X1, X2 = Q(x1), Q(x2)
    for k in range(1, 61):
        S = Q(1, 3) * pow2(-k)
        fs = float(S)
        y1 = (x1 + x2) / 2.0
        y2 = (x1 - x2) / (2.0 * fs)
        qf = y1 * y1 + y2 * y2
        exact = ((X1 + X2) / 2) ** 2 + ((X1 - X2) / (2 * S)) ** 2
        err = abs(Q(qf) - exact) / exact
        worst_factor = max(worst_factor, err)
        if k in (5, 10, 15, 20, 24):
            a, c = rne(1 + S * S), rne(1 - S * S)
            det = a * a - c * c
            qs = (a * X1 * X1 - 2 * c * X1 * X2 + a * X2 * X2) / det
            gram_errors[str(k)] = repr(float(abs(qs - exact) / exact))
    need(worst_factor <= 6 * U, "factor route relative error <= 6u for kappa up to 9*2^120")
    need(Q(gram_errors["20"]) > 2 ** 10 * U, "stored Gram route error exceeds 2^10 u at kappa 9*2^40")
    return {"gram_first_singular_k": first_singular, "gram_singular_kappa": "2^54",
            "factor_worst_relative_error": repr(float(worst_factor)),
            "factor_worst_over_u": repr(float(worst_factor / U)),
            "gram_exact_relative_error_by_k": gram_errors}


# ---------------------------------------------- abstention band --

def abstention(rng):
    rho = pow2(-40)
    lows = [-2 * rho, -rho - pow2(-90), -rho, -rho + pow2(-90), -rho / 2, Q(0), rho / 2,
            rho - pow2(-90), rho, rho + pow2(-90), 2 * rho]
    cases = [[low, Q(1), Q(2)] for low in lows]
    cases.append([-3 * rho / 4, -3 * rho / 4, Q(1)])
    cases.append([-rho / 2, -rho / 2, Q(1)])
    counts = {"decisive": 0, "abstain": 0, "wrong_decisive": 0, "perturbations": 0,
              "forced_abstentions": 0}
    frob = []
    for D in cases:
        Qm = rational_orthogonal(3, rng)
        Dm = [[D[i] if i == j else Q(0) for j in range(3)] for i in range(3)]
        B = matmul(matmul(Qm, Dm), transpose(Qm))
        lam = min(D)
        pd_cert = is_pd(add(B, eye(3, rho), -1))
        np_cert = not is_pd(add(B, eye(3, rho)))
        verdict = "PD" if pd_cert else ("nonPD" if np_cert else "abstain")
        need(not (pd_cert and np_cert), "certificates never conflict")
        expect = "PD" if lam > rho else ("nonPD" if lam <= -rho else "abstain")
        need(verdict == expect, "abstain exactly when lambda_min(B) in (-rho, rho]")
        # Perturbations inside the spectral ball of radius rho.
        Es = [eye(3, rho), eye(3, -rho)]
        for col in range(3):
            v = [Qm[i][col] for i in range(3)]
            for sg in (1, -1):
                Es.append([[sg * rho * v[i] * v[j] for j in range(3)] for i in range(3)])
        for _ in range(12):
            R = [[Q(rng.randrange(-50, 51), 50) for _ in range(3)] for _ in range(3)]
            R = [[R[i][j] + R[j][i] for j in range(3)] for i in range(3)]
            f2 = sum(x * x for row in R for x in row)
            if f2 == 0:
                continue
            c = Q(isqrt(f2.numerator * f2.denominator) + 1, f2.denominator)
            need(c * c >= f2, "rational upper bound on the Frobenius norm")
            Es.append([[x * rho / c for x in row] for row in R])
        for E in Es:
            H = add(B, E)
            truth = is_pd(H)
            counts["perturbations"] += 1
            if verdict == "PD" and not truth or verdict == "nonPD" and truth:
                counts["wrong_decisive"] += 1
        if verdict == "abstain":
            counts["abstain"] += 1
            need(is_pd(add(B, eye(3, rho))) and not is_pd(add(B, eye(3, rho), -1)),
                 "both a PD and a non-PD model lie in the ball, so abstention is forced")
            counts["forced_abstentions"] += 1
        else:
            counts["decisive"] += 1
        negs = [x for x in D if x < 0]
        if len(negs) == 2:
            neg_f2 = sum(x * x for x in negs)
            sharp = "nonPD" if neg_f2 >= rho * rho else "abstain"
            if sharp == "nonPD":
                inside = [E for E in Es if sum(x * x for row in E for x in row) <= rho * rho]
                need(len(inside) >= 6 and all(not is_pd(add(B, E)) for E in inside),
                     "Frobenius-sharp nonPD verdict holds on every sampled E in the ball")
            if sharp == "abstain":
                eps = rho / 8
                W = [[(-D[i] + eps if D[i] < 0 else Q(0)) if i == j else Q(0)
                      for j in range(3)] for i in range(3)]
                E = matmul(matmul(Qm, W), transpose(Qm))
                need(sum(x * x for row in E for x in row) <= rho * rho,
                     "Frobenius witness inside the ball")
                need(is_pd(add(B, E)), "Frobenius witness is PD, so abstention is forced")
            frob.append({"negative_part_frobenius_sq_over_rho_sq": str(neg_f2 / (rho * rho)),
                         "spectral_ball_rule": verdict, "frobenius_ball_sharp_rule": sharp})
    need(counts["wrong_decisive"] == 0, "zero false decisive verdicts")
    return counts, frob


# ------------------------------------------------ recorded separators --

def recorded_separators(results):
    out = {}
    for name in ("14", "30"):
        e = results["exp1_ieee_powerflow"][name]
        tab = {"wrong_and_mode_below_drift": 0, "wrong_and_mode_above_drift": 0,
               "right_and_mode_below_drift": 0, "right_and_mode_above_drift": 0}
        req_min = None
        ratios = []
        max_drift = Q(0)
        for p in e["probes"]:
            mode = abs(Q(p["oracle_mode"]))
            drift = Q(p["schur_drift_F"])
            max_drift = max(max_drift, drift)
            wrong = p["lu"] != p["truth"] or (p["eig"] > 0) != (p["truth"] > 0)
            key = ("wrong" if wrong else "right") + "_and_mode_" + (
                "below" if mode < drift else "above") + "_drift"
            tab[key] += 1
            gap = Q(p["gap"])
            ratios.append(Q(p["mode_over_sqrt_gap"]))
            if Q(1, 10 ** 16) <= gap <= Q(1, 10 ** 6):
                r = mode / drift
                req_min = r if req_min is None else min(req_min, r)
        need(tab["wrong_and_mode_above_drift"] == 0,
             "IEEE %s: every sign error has |mode| below the Schur drift" % name)
        need(req_min > 10 ** 5, "IEEE %s: requested range sits 1e5 drifts from the cliff" % name)
        bmin = min(ratios)
        g_star = (max_drift / bmin) ** 2
        need(g_star < Q(11, 10 ** 27), "IEEE %s: fold cliff gap below 1.1e-26" % name)
        out["ieee" + name] = {"table": tab, "requested_min_mode_over_drift": repr(float(req_min)),
                              "fold_cliff_gap_upper": repr(float(g_star)),
                              "mode_over_sqrt_gap_min": repr(float(bmin))}
    probes = results["exp2_kuramoto_hessian"]["probes"]
    offsets = sorted({abs(Q(p["delta"])) for p in probes if Q(p["delta"]) != 0})
    in_band = sum(1 for d in offsets if d <= pow2(-44))
    wrong_far = 0
    largest_wrong = Q(0)
    decisive = wrong_cert = solver_err_decisive = solver_err = 0
    by_method = {}
    for p in probes:
        truth_pd = p["truth"] > 0
        for o in p["orders"]:
            for method, verdict in (("dpotrf", o["potrf"]), ("dsyevd", o["eig"] > 0),
                                    ("slogdet", o["det"] > 0)):
                if verdict != truth_pd:
                    solver_err += 1
                    d = abs(Q(p["delta"]))
                    largest_wrong = max(largest_wrong, d)
                    if d > pow2(-44):
                        wrong_far += 1
                    if p["weyl"] != "unresolved":
                        solver_err_decisive += 1
                        key = p["route"] + "_" + method
                        by_method[key] = by_method.get(key, 0) + 1
        if p["weyl"] != "unresolved":
            decisive += 1
            if (p["weyl"] == "positive") != truth_pd:
                wrong_cert += 1
    need(wrong_cert == 0, "recorded abstaining certificate: zero wrong decisive verdicts")
    need(decisive == 903, "recorded decisive certificate count 903")
    need(wrong_far == 0, "no recorded swing sign error above |delta| = 2^-44")
    out["swing"] = {"distinct_nonzero_offsets": len(offsets), "offsets_at_or_below_2^-44": in_band,
                    "largest_wrong_offset": str(largest_wrong), "solver_errors": solver_err,
                    "solver_errors_with_decisive_certificate": solver_err_decisive,
                    "solver_errors_with_decisive_certificate_by_route_method": by_method,
                    "decisive_certificates": decisive}
    return out


# -------------------------------------------------------------------- main --

def payload_digest(results):
    sub = {k: results[k] for k in ("exp1_ieee_powerflow", "exp2_kuramoto_hessian",
                                   "exp3_orbital_lapack")}
    blob = json.dumps(sub, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def find_results(arg):
    if arg:
        return arg
    for cand in (os.path.join(HERE, "results", "RESULTS.json"), os.path.join(HERE, "RESULTS.json")):
        if os.path.exists(cand):
            return cand
    return None


def build(results):
    rng = random.Random(20261216)
    cert = {"schema": "vector4-peel-cert.v1",
            "rounding_oracle": check_rounding_oracle(rng),
            "storage_boundary": storage_boundary(rng, results),
            "collapse_angle": collapse_angle(results)}
    stats, swing = congruence_vs_shift(rng)
    cert["congruence_vs_shift"] = {"counts": stats, "swing_graphs": swing,
                                      "factor_vs_gram": factor_squaring()}
    counts, frob = abstention(rng)
    cert["abstention"] = {"rho": "2^-40", "counts": counts, "frobenius_ball": frob,
                             "rule": "PD iff B-rho*I PD; nonPD iff B+rho*I not PD; abstain iff lambda_min(B) in (-rho, rho]"}
    if results is not None:
        cert["recorded_separators"] = recorded_separators(results)
        cert["results_payload_sha256"] = payload_digest(results)
    cert["checks_passed"] = len(CHECKS)
    cert["verdict"] = "PASS"
    return json.dumps(cert, sort_keys=True, indent=1) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="write the certificate")
    ap.add_argument("--results", default=None, help="path to the recorded RESULTS.json")
    ap.add_argument("--cert", default=CERT_NAME, help="certificate file name beside the script")
    ap.add_argument("--require-results", action="store_true",
                    help="fail if no recorded results are found")
    args = ap.parse_args()
    path = find_results(args.results)
    if path is None and args.require_results:
        sys.stderr.write("FAIL: recorded results not found\n")
        return 1
    results = None
    if path is not None:
        with open(path, encoding="utf-8") as fh:
            results = json.load(fh)
    text = build(results)
    target = os.path.join(HERE, os.path.basename(args.cert))
    if args.write:
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        if not os.path.exists(target):
            sys.stderr.write("FAIL: no certificate to compare; run with --write\n")
            return 1
        with open(target, encoding="utf-8") as fh:
            if fh.read() != text:
                sys.stderr.write("FAIL: rebuilt certificate differs\n")
                return 1
    digest = hashlib.sha256(text.encode()).hexdigest()
    print("PASS %d checks, certificate sha256 %s" % (len(CHECKS), digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

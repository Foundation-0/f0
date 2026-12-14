#!/usr/bin/env python3
"""Standalone exact rational and integer oracle for cross-domain operators.

Every check uses Python standard-library exact integers and fractions.Fraction,
except for the IEEE-754 binary64 comparison inside the G7 sign blind-spot
witness, where float is evaluated explicitly against the exact rational value.

All assertions raise ValueError explicitly so behaviour is identical under
python3 -I -B, python3 -I -O -B, and python3 -I -B -W error.
"""

from fractions import Fraction
import itertools
import json
import sys


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _to_q_matrix(matrix):
    return [[Fraction(entry) for entry in row] for row in matrix]


def mat_mul(left, right):
    rows = len(left)
    inner = len(left[0])
    cols = len(right[0])
    _require(inner == len(right), "matrix inner dimensions disagree")
    return [
        [sum(left[i][k] * right[k][j] for k in range(inner)) for j in range(cols)]
        for i in range(rows)
    ]


def mat_add(left, right):
    return [
        [left[i][j] + right[i][j] for j in range(len(left[0]))]
        for i in range(len(left))
    ]


def mat_sub(left, right):
    return [
        [left[i][j] - right[i][j] for j in range(len(left[0]))]
        for i in range(len(left))
    ]


def mat_scale(scalar, matrix):
    s = Fraction(scalar)
    return [[s * entry for entry in row] for row in matrix]


def mat_transpose(matrix):
    return [[matrix[i][j] for i in range(len(matrix))] for j in range(len(matrix[0]))]


def mat_identity(size):
    return [
        [Fraction(1 if i == j else 0) for j in range(size)]
        for i in range(size)
    ]


def mat_trace(matrix):
    return sum(matrix[i][i] for i in range(len(matrix)))


def det_exact(matrix):
    """Exact determinant over Q via Gaussian elimination."""
    n = len(matrix)
    work = _to_q_matrix(matrix)
    sign = Fraction(1)
    for col in range(n):
        pivot = None
        for r in range(col, n):
            if work[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            return Fraction(0)
        if pivot != col:
            work[col], work[pivot] = work[pivot], work[col]
            sign = -sign
        for r in range(col + 1, n):
            factor = work[r][col] / work[col][col]
            for c in range(col, n):
                work[r][c] -= factor * work[col][c]
    result = sign
    for i in range(n):
        result *= work[i][i]
    return result


def mat_inv_exact(matrix):
    """Exact matrix inverse over Q via Gauss-Jordan elimination."""
    n = len(matrix)
    aug = [
        [Fraction(matrix[i][j]) for j in range(n)]
        + [Fraction(1 if i == j else 0) for j in range(n)]
        for i in range(n)
    ]
    for col in range(n):
        pivot = None
        for r in range(col, n):
            if aug[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            raise ValueError("singular matrix cannot be inverted")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]
        piv_val = aug[col][col]
        aug[col] = [entry / piv_val for entry in aug[col]]
        for r in range(n):
            if r != col and aug[r][col] != 0:
                factor = aug[r][col]
                aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(2 * n)]
    return [row[n:] for row in aug]


def per_exact(matrix):
    """Exact permanent over Z by direct permutation expansion."""
    n = len(matrix)
    total = 0
    for perm in itertools.permutations(range(n)):
        term = 1
        for row_idx, col_idx in enumerate(perm):
            term *= matrix[row_idx][col_idx]
        total += term
    return total


def inertia_symmetric_exact(matrix):
    """Exact Sylvester inertia (n_pos, n_neg, n_zero) via symmetric congruence.

    Uses 1x1 diagonal pivots when available and 2x2 hyperbolic pivots
    [[0, b], [b, 0]] (inertia (1, 1, 0)) when all remaining diagonals vanish.
    """
    n = len(matrix)
    work = _to_q_matrix(matrix)
    for i in range(n):
        for j in range(i + 1, n):
            _require(work[i][j] == work[j][i], "matrix is not symmetric")

    n_pos = 0
    n_neg = 0
    n_zero = 0
    k = 0
    while k < n:
        diag_pivot = None
        for i in range(k, n):
            if work[i][i] != 0:
                diag_pivot = i
                break
        if diag_pivot is not None:
            if diag_pivot != k:
                work[k], work[diag_pivot] = work[diag_pivot], work[k]
                for r in range(n):
                    work[r][k], work[r][diag_pivot] = work[r][diag_pivot], work[r][k]
            piv = work[k][k]
            if piv > 0:
                n_pos += 1
            else:
                n_neg += 1
            for i in range(k + 1, n):
                factor = work[i][k] / piv
                for j in range(k + 1, n):
                    work[i][j] -= factor * work[k][j]
            k += 1
        else:
            off_pivot = None
            for i in range(k, n):
                for j in range(i + 1, n):
                    if work[i][j] != 0:
                        off_pivot = (i, j)
                        break
                if off_pivot is not None:
                    break
            if off_pivot is None:
                n_zero += n - k
                break
            i0, j0 = off_pivot
            if i0 != k:
                work[k], work[i0] = work[i0], work[k]
                for r in range(n):
                    work[r][k], work[r][i0] = work[r][i0], work[r][k]
                if j0 == k:
                    j0 = i0
            if j0 != k + 1:
                work[k + 1], work[j0] = work[j0], work[k + 1]
                for r in range(n):
                    work[r][k + 1], work[r][j0] = work[r][j0], work[r][k + 1]
            b = work[k][k + 1]
            n_pos += 1
            n_neg += 1
            for i in range(k + 2, n):
                u_val, v_val = work[i][k], work[i][k + 1]
                for j in range(k + 2, n):
                    work[i][j] -= (u_val * work[k + 1][j] + v_val * work[k][j]) / b
            k += 2
    return (n_pos, n_neg, n_zero)


def _poly_trim(coeffs):
    out = [Fraction(c) for c in coeffs]
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out


def _poly_eval(coeffs, x):
    val = Fraction(0)
    xp = Fraction(x)
    for c in reversed(coeffs):
        val = val * xp + c
    return val


def _poly_deriv(coeffs):
    if len(coeffs) <= 1:
        return [Fraction(0)]
    return [Fraction(i) * coeffs[i] for i in range(1, len(coeffs))]


def _poly_rem(dividend, divisor):
    a = _poly_trim(dividend)
    b = _poly_trim(divisor)
    _require(not (len(b) == 1 and b[0] == 0), "polynomial division by zero")
    deg_b = len(b) - 1
    lead_b = b[-1]
    while len(a) - 1 >= deg_b and not (len(a) == 1 and a[0] == 0):
        shift = (len(a) - 1) - deg_b
        factor = a[-1] / lead_b
        for i in range(deg_b + 1):
            a[shift + i] -= factor * b[i]
        a = _poly_trim(a)
    return a


def sturm_distinct_real_roots_in_open_interval(coeffs, left, right):
    """Exact root count in (left, right) for a square-free polynomial over Q."""
    p0 = _poly_trim(coeffs)
    _require(len(p0) >= 2, "polynomial must have degree >= 1")
    _require(_poly_eval(p0, left) != 0 and _poly_eval(p0, right) != 0,
             "polynomial vanishes at an interval endpoint")
    seq = [p0, _poly_deriv(p0)]
    while len(seq[-1]) > 1:
        rem = _poly_rem(seq[-2], seq[-1])
        if len(rem) == 1 and rem[0] == 0:
            raise ValueError("polynomial is not square-free (repeated root)")
        seq.append([-c for c in rem])

    def _variations(point):
        signs = []
        for poly in seq:
            v = _poly_eval(poly, point)
            if v > 0:
                signs.append(1)
            elif v < 0:
                signs.append(-1)
        count = 0
        for i in range(len(signs) - 1):
            if signs[i] != signs[i + 1]:
                count += 1
        return count

    return _variations(left) - _variations(right)


def _q_str(value):
    f = Fraction(value)
    return f"{f.numerator}/{f.denominator}" if f.denominator != 1 else str(f.numerator)


def _mat_str(matrix):
    return [[_q_str(entry) for entry in row] for row in matrix]


def check_g1(
    schur_sign=-1,
    double_resolvent_power=2,
    noncommuting_v=(Fraction(3, 5), Fraction(4, 5)),
):
    """G1: Cleared-ring congruence, Schur-Haynsworth inertia, resolvents, commutator."""
    # 1. Cleared-ring identity d(a x^2 + 2 b x y + d y^2) = (a d - b^2) x^2 + (b x + d y)^2
    for a, b, d, x, y in [(2, 1, 3, 5, -7), (7, -4, 5, 3, 2), (1, 1, 1, 11, 13)]:
        lhs = d * (a * x * x + 2 * b * x * y + d * y * y)
        rhs = (a * d - b * b) * x * x + (b * x + d * y) ** 2
        _require(lhs == rhs, "cleared-ring identity failed")

    # 2. 3x3 Schur-Haynsworth congruence
    m3 = _to_q_matrix([[2, 1, 0], [1, 2, 1], [0, 1, 2]])
    a_blk = [[Fraction(2)]]
    b_blk = [[Fraction(1), Fraction(0)]]
    d_blk = _to_q_matrix([[2, 1], [1, 2]])
    correction = mat_mul(mat_transpose(b_blk), mat_mul(mat_inv_exact(a_blk), b_blk))
    if schur_sign == -1:
        s_blk = mat_sub(d_blk, correction)
    elif schur_sign == 1:
        s_blk = mat_add(d_blk, correction)
    else:
        raise ValueError("invalid schur_sign")

    p_mat = _to_q_matrix([
        [1, Fraction(-1, 2), 0],
        [0, 1, 0],
        [0, 0, 1],
    ])
    congruent = mat_mul(mat_transpose(p_mat), mat_mul(m3, p_mat))
    expected_block = [
        [Fraction(2), Fraction(0), Fraction(0)],
        [Fraction(0), s_blk[0][0], s_blk[0][1]],
        [Fraction(0), s_blk[1][0], s_blk[1][1]],
    ]
    _require(congruent == expected_block, "congruence P^T M P != block_diag(A, S)")
    _require(det_exact(p_mat) == 1, "congruence matrix P is not unimodular")

    det_m = det_exact(m3)
    det_a = det_exact(a_blk)
    det_s = det_exact(s_blk)
    _require(det_m == 4 and det_a == 2 and det_s == 2, "3x3 Schur determinant mismatch")
    _require(det_m == det_a * det_s, "det(M) != det(A) * det(S)")

    in_m = inertia_symmetric_exact(m3)
    in_a = inertia_symmetric_exact(a_blk)
    in_s = inertia_symmetric_exact(s_blk)
    _require(in_m == (3, 0, 0) and in_a == (1, 0, 0) and in_s == (2, 0, 0),
             "3x3 Haynsworth inertia mismatch")
    _require(
        tuple(in_a[i] + in_s[i] for i in range(3)) == in_m,
        "Haynsworth additivity failed",
    )

    # 3. Singular-pivot regime breaks
    m_hyp = _to_q_matrix([[0, 1], [1, 0]])
    _require(det_exact([[m_hyp[0][0]]]) == 0, "hyperbolic witness top-left block not singular")
    _require(inertia_symmetric_exact(m_hyp) == (1, 1, 0),
             "hyperbolic witness inertia != (1, 1, 0)")

    m_asym = _to_q_matrix([[1, 1], [1, 0]])
    _require(det_exact([[m_asym[1][1]]]) == 0, "asymmetric witness D block not singular")
    s_asym = [[Fraction(0) - Fraction(1) * Fraction(1) * Fraction(1)]]
    _require(
        inertia_symmetric_exact(m_asym) == (1, 1, 0)
        and inertia_symmetric_exact([[Fraction(1)]]) == (1, 0, 0)
        and inertia_symmetric_exact(s_asym) == (0, 1, 0),
        "asymmetric singular-block Haynsworth check failed",
    )

    # 4. Resolvent unification and double-resolvent composition
    for h_val, a_val, a_prime, gamma in [
        (Fraction(4), Fraction(2), Fraction(3), Fraction(1, 5)),
        (Fraction(0), Fraction(2), Fraction(5), Fraction(1, 3)),
    ]:
        lhs = (1 - (1 - gamma) * a_val / (h_val + a_val)) * (h_val + a_prime) / (h_val + a_val)
        rhs = (h_val + a_prime) * (h_val + gamma * a_val) / ((h_val + a_val) ** double_resolvent_power)
        _require(lhs == rhs, "double-resolvent identity failed")
    _require(
        Fraction(1, 3) == Fraction(1, 2) - Fraction(1, 4) / (1 + Fraction(1, 2)),
        "Woodbury 1x1 identity failed",
    )

    # 5. Non-commuting rank-1 perturbation obstruction vs eigenvector commutation
    h_a = _to_q_matrix([[6, 0], [0, 3]])
    eps = Fraction(1, 3)
    v_col = [[Fraction(noncommuting_v[0])], [Fraction(noncommuting_v[1])]]
    r_mix = mat_sub(mat_identity(2), mat_scale(eps, mat_mul(v_col, mat_transpose(v_col))))
    comm_mix = mat_sub(mat_mul(h_a, r_mix), mat_mul(r_mix, h_a))
    _require(comm_mix != [[0, 0], [0, 0]], "non-commuting witness unexpectedly commuted")
    _require(
        comm_mix == [[Fraction(0), Fraction(-12, 25)], [Fraction(12, 25), Fraction(0)]],
        "non-commuting commutator value mismatch",
    )

    v_eig = [[Fraction(1)], [Fraction(0)]]
    r_eig = mat_sub(mat_identity(2), mat_scale(eps, mat_mul(v_eig, mat_transpose(v_eig))))
    comm_eig = mat_sub(mat_mul(h_a, r_eig), mat_mul(r_eig, h_a))
    _require(comm_eig == [[0, 0], [0, 0]], "eigenvector rank-1 map failed to commute")

    return {
        "anchor": "G1",
        "det_M": _q_str(det_m),
        "det_S": _q_str(det_s),
        "inertia_M": list(in_m),
        "inertia_hyperbolic_singular_pivot": list(inertia_symmetric_exact(m_hyp)),
        "commutator_mixed": _mat_str(comm_mix),
        "commutator_eigenvector": _mat_str(comm_eig),
    }


def check_g2(
    witness_matrix=None,
    expected_f2_support=(0, 16, 49),
    css_b=None,
):
    """G2: Characteristic-2 wall (per=det mod 2, Rule 150, CSS, bent-4 Walsh)."""
    if witness_matrix is None:
        witness_matrix = [[1, 1, 1], [1, 1, 0], [0, 1, 1]]
    det_val = int(det_exact(witness_matrix))
    per_val = per_exact(witness_matrix)
    _require(per_val != det_val, "per == det over Z; separation witness failed")
    _require((per_val - det_val) % 2 == 0, "per - det is not even")
    _require(det_val == 1 and per_val == 3 and per_val - det_val == 2,
             "unexpected determinant or permanent on G2 witness")

    # Rule 150 on ring N=65 over Z vs F_2 for 16 steps
    ring_n = 65
    state = [0] * ring_n
    state[0] = 1
    for _ in range(16):
        state = [
            state[(i - 1) % ring_n] + state[i] + state[(i + 1) % ring_n]
            for i in range(ring_n)
        ]
    l1_over_z = sum(abs(v) for v in state)
    f2_support = tuple(sorted(i for i, v in enumerate(state) if v % 2 == 1))
    _require(l1_over_z == 3 ** 16 == 43_046_721, "Rule 150 char-0 L1 weight mismatch")
    _require(f2_support == tuple(expected_f2_support), "Rule 150 F_2 support mismatch")

    # CSS chain complex H_X = [A | B], H_Z = [B^T | A^T]
    a_css = _to_q_matrix([[1, 1], [0, 1]])
    b_css = _to_q_matrix([[1, 2], [0, 1]] if css_b is None else css_b)
    ab_prod = mat_mul(a_css, b_css)
    ba_prod = mat_mul(b_css, a_css)
    _require(ab_prod == ba_prod, "CSS blocks A and B do not commute")
    hx = [a_css[r] + b_css[r] for r in range(2)]
    hz = [mat_transpose(b_css)[r] + mat_transpose(a_css)[r] for r in range(2)]
    css_prod = mat_mul(hx, mat_transpose(hz))
    _require(
        all(entry.denominator == 1 and entry.numerator % 2 == 0 for row in css_prod for entry in row),
        "CSS H_X H_Z^T does not vanish mod 2",
    )
    _require(css_prod == _to_q_matrix([[2, 6], [0, 2]]), "CSS Z-product mismatch")

    # Bent-4 Walsh transform on F_2^4: f(x) = (-1)^(x0 x1 + x2 x3)
    pts = list(itertools.product((0, 1), repeat=4))

    def _bent4(u):
        return (u[0] * u[1] + u[2] * u[3]) & 1

    wht_values = {}
    for s in pts:
        total = 0
        for x in pts:
            dot = (s[0] * x[0] + s[1] * x[1] + s[2] * x[2] + s[3] * x[3]) & 1
            total += 1 if (_bent4(x) ^ dot) == 0 else -1
        wht_values[s] = total
    _require(
        all(abs(val) == 4 and val % 2 == 0 for val in wht_values.values()),
        "bent-4 Walsh spectrum failed flat +/-4 invariant",
    )
    _require(wht_values[(1, 0, 0, 0)] == 4 and wht_values[(1, 1, 0, 0)] == -4,
             "bent-4 Walsh sign witness mismatch")

    return {
        "anchor": "G2",
        "det": det_val,
        "per": per_val,
        "per_minus_det": per_val - det_val,
        "rule150_char0_l1": l1_over_z,
        "rule150_f2_support": list(f2_support),
        "css_product_Z": _mat_str(css_prod),
        "bent4_wht_witnesses": [wht_values[(1, 0, 0, 0)], wht_values[(1, 1, 0, 0)]],
    }


def check_g3(
    d_equal_diag=(1, 2, 3, 4),
    expected_grouped_ratio=Fraction(2),
):
    """G3: Centered/grouped Hadamard DC separation and the A = D barrier."""
    width = 256
    x_vec = [Fraction(2 if i == 0 else 1) for i in range(width)]
    mean_x = sum(x_vec) / Fraction(width)
    dc_uncentered_norm = sum(x_vec) / Fraction(16)
    x_centered = [val - mean_x for val in x_vec]
    dc_centered = sum(x_centered)
    _require(dc_uncentered_norm == Fraction(257, 16), "uncentered DC mismatch")
    _require(dc_centered == 0, "centered DC did not vanish")

    # Equal-mean vector x = 1: full H_256 DC is 256/16 = 16; grouped H_64 DC is 64/8 = 8
    full_dc = Fraction(256, 16)
    grouped_dc = Fraction(64, 8)
    _require(full_dc / grouped_dc == expected_grouped_ratio,
             "grouped H_64 peak reduction ratio mismatch")

    # Block Hadamard H_8 = [[H_4, H_4], [H_4, -H_4]] and A = D zero-lift barrier
    h4 = _to_q_matrix([
        [1, 1, 1, 1],
        [1, -1, 1, -1],
        [1, 1, -1, -1],
        [1, -1, -1, 1],
    ])
    _require(mat_mul(h4, mat_transpose(h4)) == mat_scale(4, mat_identity(4)),
             "H_4 orthogonality failed")

    a_diag = [
        [Fraction(i + 1 if i == j else 0) for j in range(4)]
        for i in range(4)
    ]
    d_eq = [
        [Fraction(d_equal_diag[i] if i == j else 0) for j in range(4)]
        for i in range(4)
    ]
    d_ne = [
        [Fraction((5 if i == 3 else i + 1) if i == j else 0) for j in range(4)]
        for i in range(4)
    ]

    cross_eq = mat_mul(h4, mat_mul(mat_sub(a_diag, d_eq), mat_transpose(h4)))
    cross_ne = mat_mul(h4, mat_mul(mat_sub(a_diag, d_ne), mat_transpose(h4)))
    zero4 = [[Fraction(0) for _ in range(4)] for _ in range(4)]
    expected_ne = _to_q_matrix([
        [-1, 1, 1, -1],
        [1, -1, -1, 1],
        [1, -1, -1, 1],
        [-1, 1, 1, -1],
    ])
    _require(cross_eq == zero4, "A = D cross-block did not vanish")
    _require(cross_ne == expected_ne, "A != D rank-1 cross-block mismatch")

    # Scalar commutator boundary
    scalar_mat = mat_scale(3, mat_identity(4))
    _require(
        mat_sub(mat_mul(h4, scalar_mat), mat_mul(scalar_mat, h4)) == zero4,
        "scalar matrix failed to commute with H_4",
    )
    _require(
        mat_sub(mat_mul(h4, d_ne), mat_mul(d_ne, h4)) != zero4,
        "non-scalar diagonal unexpectedly commuted with H_4",
    )

    return {
        "anchor": "G3",
        "dc_uncentered_norm": _q_str(dc_uncentered_norm),
        "dc_centered": _q_str(dc_centered),
        "grouped_peak_ratio": _q_str(full_dc / grouped_dc),
        "cross_block_A_eq_D_zero": True,
        "cross_block_A_ne_D": _mat_str(cross_ne),
    }


def check_g4(
    expected_nz_flip_sign=-1,
    hyperbolic_c=Fraction(2),
    krawczyk_1d_box=(Fraction(1), Fraction(3, 2)),
    sturm_poly=(-4, 10, -6, 1),
):
    """G4: Al-Biruni shadow/stereographic map, Al-Battani chord, Krawczyk, Sturm."""
    # 1. Al-Biruni two-shadow involution and 3D stereographic chart
    h_gnom = Fraction(5)
    tan_theta = Fraction(3, 4)
    shadow = h_gnom / tan_theta
    inv_shadow = h_gnom * tan_theta
    _require(shadow == Fraction(20, 3) and inv_shadow == Fraction(15, 4),
             "Al-Biruni shadow witness mismatch")
    _require(shadow * inv_shadow == h_gnom ** 2 == 25, "s * s' != h^2")

    def _stereo_3d(u, v, height):
        r_sq = u * u + v * v
        denom = height * height + r_sq
        return (
            2 * height * u / denom,
            2 * height * v / denom,
            (height * height - r_sq) / denom,
        )

    # 3D stereographic chart check at h=5, (u, v) = (3, 0) and h=1, (u, v) = (1/2, 1/3)
    for u_val, v_val, height in [(Fraction(3), Fraction(0), Fraction(5)),
                                 (Fraction(1, 2), Fraction(1, 3), Fraction(1))]:
        r_sq = u_val * u_val + v_val * v_val
        pt = _stereo_3d(u_val, v_val, height)
        inv_pt = _stereo_3d(height * height * u_val / r_sq, height * height * v_val / r_sq, height)
        _require(pt[0] ** 2 + pt[1] ** 2 + pt[2] ** 2 == 1, "stereographic point not on S^2")
        _require(inv_pt[0] == pt[0] and inv_pt[1] == pt[1], "inversion changed horizontal coords")
        _require(inv_pt[2] == expected_nz_flip_sign * pt[2], "stereographic n_z sign flip mismatch")
    # Explicit chart value at h = 1, R = 3/5 vs R' = 5/3
    nz_r = (1 - Fraction(3, 5)) / (1 + Fraction(3, 5))
    nz_inv_r = (1 - Fraction(5, 3)) / (1 + Fraction(5, 3))
    _require(nz_r == Fraction(1, 4) and nz_inv_r == expected_nz_flip_sign * nz_r,
             "n_z(3/5) and n_z(5/3) witness mismatch")

    # 2. Al-Battani chord recurrence (elliptic) vs hyperbolic regime break
    c_ell = Fraction(3, 5)
    s_seq = [Fraction(0), Fraction(4, 5)]
    for _ in range(5):
        s_seq.append(2 * c_ell * s_seq[-1] - s_seq[-2])
    _require(s_seq[2] == Fraction(24, 25) and s_seq[3] == Fraction(44, 125),
             "Al-Battani chord sequence mismatch")
    for n in range(1, len(s_seq)):
        inv_val = s_seq[n] ** 2 - 2 * c_ell * s_seq[n] * s_seq[n - 1] + s_seq[n - 1] ** 2
        _require(inv_val == Fraction(16, 25), "Al-Battani quadratic invariant drifted")

    _require(abs(2 * hyperbolic_c) > 2, "hyperbolic witness requires |2c| > 2")
    s_hyp = [Fraction(0), Fraction(1)]
    for _ in range(4):
        s_hyp.append(2 * hyperbolic_c * s_hyp[-1] - s_hyp[-2])
    _require(s_hyp == [0, 1, 4, 15, 56, 209][: len(s_hyp)], "hyperbolic sequence mismatch")
    for n in range(1, len(s_hyp)):
        inv_h = s_hyp[n] ** 2 - 2 * hyperbolic_c * s_hyp[n] * s_hyp[n - 1] + s_hyp[n - 1] ** 2
        _require(inv_h == 1, "hyperbolic formal invariant drifted")
    _require(s_hyp[4] == 56 > 32, "hyperbolic growth witness failed")

    # 3. 1D Krawczyk contraction for F(x) = x^3 - x - 1 on box [lo, hi]
    lo1, hi1 = Fraction(krawczyk_1d_box[0]), Fraction(krawczyk_1d_box[1])
    _require(lo1 < hi1 and lo1 > 0, "invalid 1D Krawczyk box")
    mid1 = (lo1 + hi1) / 2
    rad1 = (hi1 - lo1) / 2
    f_mid1 = mid1 ** 3 - mid1 - 1
    fp_mid1 = 3 * mid1 ** 2 - 1
    y1 = Fraction(1) / fp_mid1
    # On positive interval [lo1, hi1], F'(x) = 3 x^2 - 1 is strictly increasing
    fp_lo1 = 3 * lo1 ** 2 - 1
    fp_hi1 = 3 * hi1 ** 2 - 1
    q1 = max(abs(1 - y1 * fp_lo1), abs(1 - y1 * fp_hi1))
    _require(q1 < 1, "1D Krawczyk contraction factor q >= 1")
    k1_center = mid1 - y1 * f_mid1
    k1_lo, k1_hi = k1_center - q1 * rad1, k1_center + q1 * rad1
    _require(lo1 < k1_lo and k1_hi < hi1, "1D Krawczyk image not strictly inside box")
    _require((k1_lo, k1_hi) == (Fraction(281, 236), Fraction(347, 236)) and q1 == Fraction(33, 59),
             "1D Krawczyk canonical rational values mismatch")

    # 4. 2D Krawczyk contraction for F(x, y) = (x^2 - 4, y^2 - 1) on [3/2, 5/2] x [1/2, 3/2]
    q2_x = max(abs(1 - Fraction(1, 4) * 3), abs(1 - Fraction(1, 4) * 5))
    q2_y = max(abs(1 - Fraction(1, 2) * 1), abs(1 - Fraction(1, 2) * 3))
    q2 = max(q2_x, q2_y)
    k2_x = (Fraction(2) - q2_x * Fraction(1, 2), Fraction(2) + q2_x * Fraction(1, 2))
    k2_y = (Fraction(1) - q2_y * Fraction(1, 2), Fraction(1) + q2_y * Fraction(1, 2))
    _require(
        q2 == Fraction(1, 2)
        and k2_x == (Fraction(15, 8), Fraction(17, 8))
        and k2_y == (Fraction(3, 4), Fraction(5, 4)),
        "2D Krawczyk witness mismatch",
    )

    # 5. Exact Sturm root count for t^3 - 6 t^2 + 10 t - 4 on (0, 4)
    root_count = sturm_distinct_real_roots_in_open_interval(sturm_poly, Fraction(0), Fraction(4))
    _require(root_count == 3, "Sturm chain did not certify 3 distinct real roots in (0, 4)")

    return {
        "anchor": "G4",
        "biruni_product": _q_str(shadow * inv_shadow),
        "stereo_nz_pair": [_q_str(nz_r), _q_str(nz_inv_r)],
        "battani_s2_s3": [_q_str(s_seq[2]), _q_str(s_seq[3])],
        "hyperbolic_s4": _q_str(s_hyp[4]),
        "krawczyk_1d": [_q_str(k1_lo), _q_str(k1_hi)],
        "krawczyk_1d_q": _q_str(q1),
        "krawczyk_2d": [[_q_str(k2_x[0]), _q_str(k2_x[1])], [_q_str(k2_y[0]), _q_str(k2_y[1])]],
        "krawczyk_2d_q": _q_str(q2),
        "sturm_roots_0_4": root_count,
    }


def check_g5(
    m10_override=None,
    t_cov_sq_upper=Fraction(3, 2),
):
    """G5: Leech lattice 11-design spherical moments, Type-3 witness, covering window."""
    dim = 24
    scale_l = 1_118_208
    moments = [Fraction(1)]
    for k in range(1, 6):
        moments.append(moments[-1] * Fraction(2 * k - 1, dim + 2 * k - 2))
    if m10_override is not None:
        moments[5] = Fraction(m10_override)

    # Verify recurrence (d + 2k - 2) M_{2k} == (2k - 1) M_{2k-2}
    for k in range(1, 6):
        _require(
            (dim + 2 * k - 2) * moments[k] == (2 * k - 1) * moments[k - 1],
            f"spherical moment recurrence failed at k={k}",
        )

    expected_moments = [
        Fraction(1),
        Fraction(1, 24),
        Fraction(1, 208),
        Fraction(5, 5824),
        Fraction(1, 4992),
        Fraction(3, 53248),
    ]
    _require(moments == expected_moments, "S^23 spherical moments mismatch")

    scaled = [scale_l * m for m in moments[1:]]
    _require(
        all(val.denominator == 1 for val in scaled)
        and [val.numerator for val in scaled] == [46592, 5376, 960, 224, 63],
        "L * M_{2k} integer witness mismatch",
    )

    # Type-3 witness, Golay [24, 12, 8] weight sum, and strict covering window
    type3_lhs = 4 * (dim ** 2) * 2
    type3_rhs = 3 * 48 * 32
    _require(type3_lhs == 4608 == type3_rhs, "Type-3 integer identity mismatch")
    golay_total = 1 + 759 + 2576 + 759 + 1
    _require(golay_total == (1 << 12), "Golay [24, 12, 8] weight sum mismatch")

    t_deep_sq = Fraction(2)
    _require(
        Fraction(1) < Fraction(t_cov_sq_upper) < t_deep_sq,
        "strict covering window 1 < t_cov^2_upper < 2 = t_deep^2 violated",
    )

    return {
        "anchor": "G5",
        "moments_M2_to_M10": [_q_str(m) for m in moments[1:]],
        "scaled_L_moments": [val.numerator for val in scaled],
        "type3_witness": type3_lhs,
        "golay_codewords": golay_total,
        "covering_window": f"1 < {_q_str(t_cov_sq_upper)} < {_q_str(t_deep_sq)}",
    }


def check_g6(
    fl_sign=-1,
    crossover_n_lam_d3=10,
):
    """G6: Strassen 7^3 < 8^3 and exact 3x3 Faddeev-LeVerrier amortization."""
    _require(7 ** 3 == 343 < 512 == 8 ** 3, "Strassen integer inequality failed")

    s_mat = _to_q_matrix([[2, 1, 0], [1, 2, 1], [0, 1, 2]])
    eye3 = mat_identity(3)
    b_list = [eye3]
    e_list = []
    for k in range(1, 4):
        sb = mat_mul(s_mat, b_list[-1])
        ek = mat_trace(sb) / Fraction(k)
        if fl_sign == -1:
            bk = mat_sub(mat_scale(ek, eye3), sb)
        elif fl_sign == 1:
            bk = mat_add(sb, mat_scale(ek, eye3))
        else:
            raise ValueError("invalid fl_sign")
        e_list.append(ek)
        b_list.append(bk)

    zero3 = [[Fraction(0) for _ in range(3)] for _ in range(3)]
    _require(e_list == [Fraction(6), Fraction(10), Fraction(4)],
             "elementary symmetric invariants mismatch")
    _require(b_list[1] == _to_q_matrix([[4, -1, 0], [-1, 4, -1], [0, -1, 4]]), "B_1 mismatch")
    _require(b_list[2] == _to_q_matrix([[3, -2, 1], [-2, 4, -2], [1, -2, 3]]), "B_2 mismatch")
    _require(b_list[3] == zero3, "Cayley-Hamilton residual B_3 != 0")

    s_inv = mat_scale(Fraction(1) / e_list[2], b_list[2])
    _require(mat_mul(s_mat, s_inv) == eye3, "S * (B_2 / e_3) != I_3")

    # Cost crossover: FL (d^4) beats n_lam Cholesky solves (n_lam * d^3 / 3) iff n_lam > 3 d
    d3 = 3
    fl_cost_d3 = Fraction(d3 ** 4)
    chol_cost_d3_at_3d = Fraction(3 * d3 * (d3 ** 3), 3)
    chol_cost_d3_candidate = Fraction(crossover_n_lam_d3 * (d3 ** 3), 3)
    _require(fl_cost_d3 == chol_cost_d3_at_3d, "exact tie at n_lam = 3d failed")
    _require(chol_cost_d3_candidate > fl_cost_d3,
             "candidate n_lam does not strictly beat FL cost d^4")

    return {
        "anchor": "G6",
        "strassen_witness": [7 ** 3, 8 ** 3],
        "elementary_invariants": [_q_str(e) for e in e_list],
        "B3_is_zero": True,
        "S_inv": _mat_str(s_inv),
        "strict_crossover_d3": crossover_n_lam_d3,
    }


def check_g7(
    walsh8_exponent_fn=None,
    bin64_h_override=None,
):
    """G7: Gowers U^3 vs 8th Walsh moment separation and binary64 sign blind spot."""
    if walsh8_exponent_fn is None:
        walsh8_exponent_fn = lambda dim: -3 * dim

    def _eval_bent(dim, quad_fn):
        n = 1 << dim
        f_vals = [1 if (quad_fn(x) & 1) == 0 else -1 for x in range(n)]
        # 2^{-d} normalised Walsh spectrum and its 8th moment
        w8_norm_d = Fraction(0)
        w8_norm_half_d = Fraction(0)
        for s in range(n):
            acc = 0
            for x in range(n):
                acc += f_vals[x] * (1 if ((s & x).bit_count() & 1) == 0 else -1)
            f_hat = Fraction(acc, n)
            w8_norm_d += f_hat ** 8
            # Under 2^{-d/2} normalisation, |f_hat_half|^8 = (acc^2 / n)^4
            w8_norm_half_d += Fraction(acc * acc, n) ** 4

        # ||f||_{U^3}^8 = E_h sum_s |hat(Delta_h f)(s)|^4
        u3_acc = Fraction(0)
        for h in range(n):
            delta_h = [f_vals[x] * f_vals[x ^ h] for x in range(n)]
            s4 = Fraction(0)
            for s in range(n):
                acc = 0
                for x in range(n):
                    acc += delta_h[x] * (1 if ((s & x).bit_count() & 1) == 0 else -1)
                s4 += Fraction(acc, n) ** 4
            u3_acc += s4
        u3_8 = u3_acc / Fraction(n)
        return u3_8, w8_norm_d, w8_norm_half_d

    u3_d2, w8_d2, w8_half_d2 = _eval_bent(2, lambda x: (x & 1) * ((x >> 1) & 1))
    u3_d4, w8_d4, w8_half_d4 = _eval_bent(
        4,
        lambda x: ((x & 1) * ((x >> 1) & 1)) + (((x >> 2) & 1) * ((x >> 3) & 1)),
    )

    exp_d2 = Fraction(2) ** walsh8_exponent_fn(2)
    exp_d4 = Fraction(2) ** walsh8_exponent_fn(4)
    _require(u3_d2 == 1 and u3_d4 == 1, "quadratic phase U^3^8 != 1")
    _require(w8_d2 == Fraction(1, 64) and w8_d4 == Fraction(1, 4096),
             "exact 8th Walsh moment values mismatch")
    _require(w8_d2 == exp_d2 and w8_d4 == exp_d4,
             "claimed closed-form 8th Walsh moment exponent disagrees with exact sum")
    _require(w8_half_d2 == 4 and w8_half_d4 == 16,
             "2^{-d/2} normalised 8th Walsh moment mismatch")
    _require(u3_d2 != w8_d2 and u3_d4 != w8_d4, "U^3^8 failed to separate from 8th Walsh moment")

    # Binary64 sign blind spot: exact m^4 - H > 0 vs IEEE-754 binary64 < 0
    m_q = Fraction(1) + Fraction(1, 1 << 27)
    if bin64_h_override is None:
        h_q = Fraction(1) + Fraction(1, 1 << 25) + Fraction(3, 1 << 53) + Fraction(1, 1 << 200)
    else:
        h_q = Fraction(bin64_h_override)
    exact_diff = m_q ** 4 - h_q
    _require(exact_diff > 0, "exact m^4 - H is not strictly positive")
    if bin64_h_override is None:
        _require(
            exact_diff == Fraction((1 << 121) + (1 << 92) - 1, 1 << 200),
            "exact m^4 - H closed form mismatch",
        )

    m_fl = float(m_q)
    h_fl = float(h_q)
    m2_fl = m_fl * m_fl
    m4_fl = m2_fl * m2_fl
    fl_diff = Fraction.from_float(m4_fl) - Fraction.from_float(h_fl)
    _require(fl_diff < 0, "binary64 evaluation did not flip sign")
    _require(fl_diff == -Fraction(1, 1 << 52), "binary64 sign flip magnitude != -2^-52")

    return {
        "anchor": "G7",
        "u3_8_d2_d4": [_q_str(u3_d2), _q_str(u3_d4)],
        "walsh8_norm_d_d2_d4": [_q_str(w8_d2), _q_str(w8_d4)],
        "walsh8_norm_half_d_d2_d4": [_q_str(w8_half_d2), _q_str(w8_half_d4)],
        "exact_m4_minus_H_positive": True,
        "binary64_m4_minus_H": _q_str(fl_diff),
    }


def check_g8(
    d_block_override=None,
    expected_psd_rank1_inertia=(1, 0, 1),
):
    """G8: 4x4 homogenised Schur stiffness and inertia tuple-order witness."""
    a_blk = _to_q_matrix([[2, 1], [1, 3]])
    b_blk = mat_identity(2)
    d_blk = _to_q_matrix([[4, 1], [1, 5]] if d_block_override is None else d_block_override)
    m4 = [
        a_blk[0] + b_blk[0],
        a_blk[1] + b_blk[1],
        mat_transpose(b_blk)[0] + d_blk[0],
        mat_transpose(b_blk)[1] + d_blk[1],
    ]

    d_inv = mat_inv_exact(d_blk)
    s_d = mat_sub(a_blk, mat_mul(b_blk, mat_mul(d_inv, mat_transpose(b_blk))))
    a_inv = mat_inv_exact(a_blk)
    s_a = mat_sub(d_blk, mat_mul(mat_transpose(b_blk), mat_mul(a_inv, b_blk)))

    det_m = det_exact(m4)
    det_a = det_exact(a_blk)
    det_d = det_exact(d_blk)
    det_sd = det_exact(s_d)
    det_sa = det_exact(s_a)

    _require(det_m == det_d * det_sd == det_a * det_sa,
             "4x4 Schur determinant factorisation failed")
    _require(
        det_m == 71 and det_d == 19 and det_a == 5
        and det_sd == Fraction(71, 19) and det_sa == Fraction(71, 5),
        "4x4 homogenised stiffness determinant witness mismatch",
    )
    _require(
        s_d == [[Fraction(33, 19), Fraction(20, 19)], [Fraction(20, 19), Fraction(53, 19)]],
        "4x4 D-side Schur complement S_D mismatch",
    )
    _require(
        s_a == [[Fraction(17, 5), Fraction(6, 5)], [Fraction(6, 5), Fraction(23, 5)]],
        "4x4 A-side Schur complement S_A mismatch",
    )

    in_m = inertia_symmetric_exact(m4)
    in_d = inertia_symmetric_exact(d_blk)
    in_sd = inertia_symmetric_exact(s_d)
    _require(in_m == (4, 0, 0) and in_d == (2, 0, 0) and in_sd == (2, 0, 0),
             "4x4 Haynsworth inertia mismatch")

    # Explicit inertia tuple-order (n_pos, n_neg, n_zero) witnesses:
    # rank-1 PSD [[1, 1], [1, 1]] has (1, 0, 1), distinct from hyperbolic (1, 1, 0);
    # diag(2, 1, -1) has (2, 1, 0), distinct from degenerate PSD (2, 0, 1).
    in_psd_rank1 = inertia_symmetric_exact([[1, 1], [1, 1]])
    in_indef_3 = inertia_symmetric_exact([[2, 0, 0], [0, 1, 0], [0, 0, -1]])
    _require(in_psd_rank1 == tuple(expected_psd_rank1_inertia),
             "rank-1 PSD inertia tuple order (n_pos, n_neg, n_zero) mismatch")
    _require(in_indef_3 == (2, 1, 0), "3x3 indefinite inertia tuple order mismatch")

    return {
        "anchor": "G8",
        "S_D": _mat_str(s_d),
        "S_A": _mat_str(s_a),
        "det_M": _q_str(det_m),
        "det_S_D": _q_str(det_sd),
        "det_S_A": _q_str(det_sa),
        "inertia_M": list(in_m),
        "inertia_psd_rank1_pos_neg_zero": list(in_psd_rank1),
        "inertia_indef3_pos_neg_zero": list(in_indef_3),
    }


def run_all():
    results = [
        check_g1(),
        check_g2(),
        check_g3(),
        check_g4(),
        check_g5(),
        check_g6(),
        check_g7(),
        check_g8(),
    ]
    return {
        "status": "VERIFIED",
        "anchors_passed": len(results),
        "anchors_total": len(results),
        "inertia_tuple_order": "(n_pos, n_neg, n_zero)",
        "results": results,
    }


def main():
    payload = run_all()
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
